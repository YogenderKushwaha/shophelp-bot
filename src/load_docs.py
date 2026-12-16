from pathlib import Path 
from config import DATA_DIR


def load_documents():
    """Read every .md file in the data folder and return a list of documents."""
    documents = []
    for file_path in sorted(Path(DATA_DIR).glob("*.md")):
        text = file_path.read_text(encoding= "utf-8")
        documents.append({"source": file_path.name, "text": text})
    return documents

if __name__ == "__main__":
    docs = load_documents()
    print(f"Loaded {len(docs)} documents: \n")
    for doc in docs:
        print(f"-{doc['source']}: {len(doc['text'])} characters")


