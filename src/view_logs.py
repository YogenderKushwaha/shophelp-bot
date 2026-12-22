from db import db

FEEDBACK_ICON = {1: "👍", 0: "👎", None: "-"}


def main():
    with db() as conn:
        n_conv = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        n_msg = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        print(f"{n_conv} conversations, {n_msg} messages\n")

        print("Messages by outcome:")
        rows = conn.execute(
            "SELECT outcome, COUNT(*) FROM messages GROUP BY outcome"
        ).fetchall()
        for outcome, n in rows:
            print(f"  {outcome}: {n}")

        print("\nLast 10 messages:")
        rows = conn.execute(
            """SELECT conv_id, turn, outcome, feedback, latency_ms, user_message
               FROM messages ORDER BY id DESC LIMIT 10"""
        ).fetchall()
        for conv_id, turn, outcome, feedback, latency, text in rows:
            print(f"  {conv_id} #{turn} | {outcome:<9} | {FEEDBACK_ICON[feedback]} | "
                  f"{latency} ms | {text[:50]}")


if __name__ == "__main__":
    main()