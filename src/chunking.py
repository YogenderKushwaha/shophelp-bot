from load_docs import load_documents

def chunk_document(doc):
    """Split one document inot chunks, one per '## heading'  section."""

    text = doc["text"]

    # Splitting on "\n## " separates the document at every section heading. 

    parts = text.split("\n## ")

    # parts[0] is the title block, e.g. '#ShopHelp Returns and refunds Policy ...'

    title = parts[0].split("\n")[0].lstrip("# ").strip() 

    chunks = []

    for i, part in enumerate(parts[1:]):
        # The first line of each part is the heading, the rest is the body 

        heading, _, body= part.partition("\n")
        heading = heading.strip()
        body = body.strip()

        if not body:
            continue
        chunks.append({
            "id": f"{doc["source"]}#{i}", 
            "source": doc["source"], 
            "heading":  heading, 
            # we put the title and heading in the text so the chunk
            # Keeps its contxt when its read on its own. 

            "text": f"{title} - {heading}\n{body}",
        })
    return chunks

def chunk_all_documents():
    all_chunks = []
    for doc in load_documents():
        all_chunks.extend(chunk_document(doc))
    return all_chunks

if __name__ == "__main__":
    chunks = chunk_all_documents()
    print(f"Created {len(chunks)} chunks\n")
    for c in chunks:
        print(f"[{c['id']}] {c['heading']}  ({len(c['text'])} characters)")
