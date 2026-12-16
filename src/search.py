import json
import numpy as np
from embeddings import embed_texts
from config import INDEX_PATH, TOP_K


def load_index():
    chunks = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    matrix = np.array([c["embedding"] for c in chunks])   # one row per chunk
    return chunks, matrix


# Load once when this file is imported, not on every question.
CHUNKS, MATRIX = load_index()


def search(question, k=TOP_K):
    """Return the k chunks closest in meaning to the question, with scores."""
    q_vector = embed_texts([question])[0]
    scores = MATRIX @ q_vector              # similarity of the question to every chunk
    best = np.argsort(scores)[::-1][:k]     # indexes of the highest scores
    return [{**CHUNKS[i], "score": float(scores[i])} for i in best]


if __name__ == "__main__":
    questions = [
        "Can I return a mattress?",
        "Can I send back a bed I bought?",
        "How much does standard shipping cost?",
        "Do you sell gift wrapping?",
        "What is the weather like today?",
    ]
    for q in questions:
        print(f"\nQUESTION: {q}")
        for r in search(q):
            print(f"  {r['score']:.3f}  {r['source']} > {r['heading']}")