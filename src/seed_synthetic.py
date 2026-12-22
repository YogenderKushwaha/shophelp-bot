import json
import random
from datetime import datetime, timedelta, timezone

from config import BASE_DIR
from db import db, init_db

SYNTHETIC_DB_PATH = BASE_DIR / "logs" / "synthetic.db"
N_CONVERSATIONS = 6000
DAYS = 30

# The two bot versions. B is slightly better at answering and slightly slower
# (imagine it retrieves more chunks). These numbers are invented for the demo.
PARAMS = {
    "A": {"p_escalate": 0.08, "p_fallback": 0.12, "up_if_answered": 0.85, "latency_mu": 7.45},
    "B": {"p_escalate": 0.06, "p_fallback": 0.10, "up_if_answered": 0.88, "latency_mu": 7.60},
}
RATE_PROB = {"answered": 0.35, "fallback": 0.40, "escalated": 0.25}   # chance a user clicks a thumb
UP_PROB = {"fallback": 0.25, "escalated": 0.10}                        # chance that click is a thumbs-up


def simulate_conversation(rng, variant, start):
    p = PARAMS[variant]
    rows = []
    failed = 0
    n_turns = rng.choice([1, 1, 2, 2, 2, 3, 4])
    t = start

    for turn in range(1, n_turns + 1):
        r = rng.random()
        if r < p["p_escalate"]:
            outcome = "escalated"
            reason = rng.choices(["user_requested_human", "frustrated"], weights=[55, 45])[0]
        elif r < p["p_escalate"] + p["p_fallback"]:
            if failed >= 1:
                outcome, reason = "escalated", "repeated_failure"
            else:
                outcome = "fallback"
                reason = rng.choice(["low_retrieval_score", "model_no_answer"])
                failed += 1
        else:
            outcome, reason = "answered", None
            failed = 0

        if reason in ("user_requested_human", "frustrated"):
            latency = rng.randint(3, 15)        # rule-based handoff: no AI call
            score = None
        else:
            latency = int(rng.lognormvariate(p["latency_mu"], 0.35))
            mean = 0.68 if outcome == "answered" else 0.55
            score = round(min(0.95, max(0.3, rng.gauss(mean, 0.05))), 3)

        feedback = None
        if rng.random() < RATE_PROB[outcome]:
            up = p["up_if_answered"] if outcome == "answered" else UP_PROB[outcome]
            feedback = 1 if rng.random() < up else 0

        t += timedelta(seconds=rng.randint(30, 120))
        rows.append((turn, t.isoformat(timespec="seconds"), "[synthetic question]",
                     "[synthetic answer]", outcome, reason, score, json.dumps([]),
                     latency, feedback))
        if outcome == "escalated":
            break
    return rows


def generate(path=SYNTHETIC_DB_PATH, seed=42):
    """Rebuild the synthetic database from scratch. The same seed gives the same data."""
    if path.exists():
        path.unlink()
    init_db(path)
    rng = random.Random(seed)
    now = datetime.now(timezone.utc)

    with db(path) as conn:
        for i in range(N_CONVERSATIONS):
            conv_id = f"syn{i:04d}"
            variant = rng.choice(["A", "B"])
            start = now - timedelta(seconds=rng.randint(0, DAYS * 24 * 3600))
            rows = simulate_conversation(rng, variant, start)
            escalated = int(any(r[4] == "escalated" for r in rows))

            conn.execute(
                "INSERT INTO conversations (conv_id, started_at, variant, escalated) VALUES (?, ?, ?, ?)",
                (conv_id, start.isoformat(timespec="seconds"), variant, escalated),
            )
            conn.executemany(
                """INSERT INTO messages (conv_id, turn, created_at, user_message, bot_answer,
                   outcome, reason, top_score, sources, latency_ms, feedback)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [(conv_id, *row) for row in rows],
            )


if __name__ == "__main__":
    generate()
    with db(SYNTHETIC_DB_PATH) as conn:
        n_c = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        n_m = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    print(f"Generated {n_c} synthetic conversations and {n_m} messages in {SYNTHETIC_DB_PATH}")