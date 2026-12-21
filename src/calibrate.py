import time 
from config import DATA_DIR
from search import search 

def run():
    path = DATA_DIR / "test_questions.txt"
    questions = [q.strip() for q in path.read_text(encoding="utf-8").splitlines() if q.strip()]

    rows = []
    for q in questions:
        top = search(q)[0]
        rows.append((top["score"], q, f"{top['source']} > {top['heading']}"))
        time.sleep(1)

    # Print from highest to lowest score
    for score, q, source in sorted(rows, reverse=True):
        print(f"{score:.3f}  {q[:55]:<55}  -> {source}")


if __name__ == "__main__":
    run()