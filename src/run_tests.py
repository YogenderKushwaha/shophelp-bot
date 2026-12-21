import time
from config import DATA_DIR
from bot import answer_question


def run():
    path = DATA_DIR / "test_questions.txt"
    questions = [q.strip() for q in path.read_text(encoding="utf-8").splitlines() if q.strip()]

    for q in questions:
        result = answer_question(q)
        print(f"Q: {q}")
        print(f"A: {result['answer']}")
        print(f"   outcome: {result['outcome']} | reason: {result['reason']} | top score: {result['top_score']}\n")
        time.sleep(2)   # pause so we don't hit the free-tier rate limit


if __name__ == "__main__":
    run()