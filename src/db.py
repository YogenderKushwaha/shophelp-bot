import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone 

from config import BASE_DIR

DB_PATH=BASE_DIR / "logs" / "Chatlogs.db"

@contextmanager
def db(path=DB_PATH):
    """Open the database, save changes when done, and always close it."""
    path.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db(path=DB_PATH):
    """Create the tables if they don't exist yet. Safe to run many times."""
    with db(path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
                conv_id    TEXT PRIMARY KEY,
                started_at TEXT,
                variant    TEXT,
                escalated  INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS messages (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                conv_id      TEXT,
                turn         INTEGER,
                created_at   TEXT,
                user_message TEXT,
                bot_answer   TEXT,
                outcome      TEXT,
                reason       TEXT,
                top_score    REAL,
                sources      TEXT,
                latency_ms   INTEGER,
                feedback     INTEGER
            );
        """)

def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log_message(conv_id, turn, user_message, result, latency_ms, variant="A"):
    """Save one question/answer pair. Returns the new row's id."""
    with db() as conn:
        # Create the conversation row the first time we see this conv_id.
        conn.execute(
            "INSERT OR IGNORE INTO conversations (conv_id, started_at, variant) VALUES (?, ?, ?)",
            (conv_id, _now(), variant),
        )
        cursor = conn.execute(
            """INSERT INTO messages
               (conv_id, turn, created_at, user_message, bot_answer, outcome,
                reason, top_score, sources, latency_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                conv_id, turn, _now(), user_message, result["answer"],
                result["outcome"], result["reason"], result["top_score"],
                json.dumps(result["sources"]), latency_ms,
            ),
        )
        if result["outcome"] == "escalated":
            conn.execute(
                "UPDATE conversations SET escalated = 1 WHERE conv_id = ?", (conv_id,)
            )
        return cursor.lastrowid


def set_feedback(message_id, value):
    """value: 1 = thumbs up, 0 = thumbs down, None = the user removed their vote."""
    with db() as conn:
        conn.execute("UPDATE messages SET feedback = ? WHERE id = ?", (value, message_id))     