import os 
from dotenv import load_dotenv
from google import genai
from google.genai import types
from config import MODEL_NAME
from search import search

load_dotenv()

client = genai.Client(api_key= os.getenv("GEMINI_API_KEY"))

SYSTEM_PROMPT = """You are ShopHelp's cutomer support assistant for a retail store

Rules:
1. Answer ONLY using the CONTEXT provided with each question. Never use outside knowledge about policies, prices, or times.
2. If the context does not contain the answer, say you don't have that information and suggest contacting a support agent. Do not guess.
3. If the question is not about ShopHelp orders, shipping, returns, payments, stores, or warranty, politely say you can only help with ShopHelp questions.
4. Be friendly, clear, and brief (2 to 4 sentences unless steps are needed).
5. Quote exact numbers, fees, and time limits from the context.
"""


def build_prompt(question, chunks): 
    """Combine the retrieved chunks and the questions into one message for the model ."""
    context = "\n\n".join(
        f"[Source: {c['source']}> {c['heading']}]\n{c['text']}" for c in chunks
    )
    return f"CONTEXT:\n{context}\n\nCUSTOMER QUESTION: \n{question}"

def answer_question(question):
    """Retrieve relevant chunks, ask the model, and return the answer with details."""
    chunks = search(question)
    prompt = build_prompt(question, chunks)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,   # low = more consistent, less creative
        ),
    )

    return {
        "question": question,
        "answer": response.text,
        "sources": [f"{c['source']} > {c['heading']}" for c in chunks],
        "top_score": chunks[0]["score"],   # we'll use this for escalation in Phase 6
    }

if __name__ == "__main__":
    print("ShopHelp bot ready. Type 'quit' to exit.\n")
    while True:
        question = input("You: ").strip()
        if question.lower() in ("quit", "exit"):
            break
        if not question:
            continue
        result = answer_question(question)
        print(f"\nBot: {result['answer']}")
        print(f"     (sources: {', '.join(result['sources'])})\n")   