import json
from chunking import chunk_all_documents
from embeddings import embed_texts
from config import INDEX_PATH


def build_index():
    chunks = chunk_all_documents()
    print(f"Embedding {len(chunks)} chunks...")

    vectors = embed_texts([c["text"] for c in chunks])

    for chunk, vector in zip(chunks, vectors):
        chunk["embedding"] = vector.tolist()   # numpy array -> plain list so JSON can store it

    INDEX_PATH.parent.mkdir(exist_ok=True)     # create the "index" folder if needed
    INDEX_PATH.write_text(json.dumps(chunks), encoding="utf-8")
    print(f"Saved index to {INDEX_PATH}")


if __name__ == "__main__":
    build_index()