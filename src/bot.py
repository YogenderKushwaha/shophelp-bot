import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from config import MODEL_NAME, LOW_CONFIDENCE_THRESHOLD, VARIANTS
from search import search
from escalation import check_before_answering

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

NO_ANSWER_TAG = "[NO_ANSWER]"

SYSTEM_PROMPT = f"""You are ShopHelp's customer support assistant for a retail store.

Rules:
1. Answer ONLY using the CONTEXT provided with each question. Never use outside knowledge about policies, prices, or times.
2. If the context does not contain the answer, or the question is not about ShopHelp orders, shipping, returns, payments, stores, or warranty, reply with the exact text {NO_ANSWER_TAG} followed by one short, polite sentence saying you don't have that information. Do not guess.
3. Be friendly, clear, and brief (2 to 4 sentences unless steps are needed).
4. Quote exact numbers, fees, and time limits from the context.
5. A RECENT CONVERSATION section may be included. Use it only to understand what the customer is referring to. Facts must still come from the CONTEXT.
"""

HANDOFF_MESSAGE = (
    "I'm sorry I couldn't fully help with this. I'm connecting you with a human "
    "support agent now. (Demo: in a real deployment, this would open a live chat "
    "or support ticket.)"
)

FALLBACK_MESSAGE = (
    "I'm sorry, I don't have information about that. I can help with ShopHelp "
    "orders, shipping, returns, payments, stores, and warranty. Could you rephrase, "
    "or ask about one of those topics?"
)


def format_history(history):
    """Turn recent messages into plain text for the prompt."""
    if not history:
        return ""
    lines = []
    for m in history:
        speaker = "Customer" if m["role"] == "user" else "Assistant"
        lines.append(f"{speaker}: {m['content']}")
    return "RECENT CONVERSATION:\n" + "\n".join(lines) + "\n\n"


def build_search_query(question, history):
    """Short follow-ups like 'what about shipping it back?' need the earlier question for context."""
    if history and len(question.split()) <= 6:
        earlier = [m["content"] for m in history if m["role"] == "user"]
        if earlier:
            return earlier[-1] + " " + question
    return question


def build_prompt(question, chunks, history=None):
    """Combine the history, retrieved chunks, and the question into one message for the model."""
    context = "\n\n".join(
        f"[Source: {c['source']} > {c['heading']}]\n{c['text']}" for c in chunks
    )
    return f"{format_history(history)}CONTEXT:\n{context}\n\nCUSTOMER QUESTION:\n{question}"


def make_result(question, answer, sources, top_score, outcome, reason):
    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "top_score": top_score,
        "outcome": outcome,   # "answered", "fallback", or "escalated"
        "reason": reason,     # why it was a fallback or escalation (None if answered)
    }


def answer_question(question, failed_count=0, history=None, variant="A"):
    """Handle one customer message. failed_count = unanswered messages in a row so far."""

    # Triggers 1 and 2: rules that need no search and no AI call.
    reason = check_before_answering(question)
    if reason:
        return make_result(question, HANDOFF_MESSAGE, [], None, "escalated", reason)

    # Retrieval
    chunks = search(build_search_query(question, history), k=VARIANTS[variant]["top_k"])
    top_score = chunks[0]["score"]
    sources = [f"{c['source']} > {c['heading']}" for c in chunks]

    # Trigger 3: nothing in our documents is close to the question.
    if top_score < LOW_CONFIDENCE_THRESHOLD:
        unanswered, answer, why = True, FALLBACK_MESSAGE, "low_retrieval_score"
    else:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=build_prompt(question, chunks, history),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.2,
            ),
        )
        text = response.text.strip()
        unanswered = text.startswith(NO_ANSWER_TAG)
        answer = text.replace(NO_ANSWER_TAG, "").strip()
        why = "model_no_answer"

    if not unanswered:
        return make_result(question, answer, sources, top_score, "answered", None)

    # Trigger 4: the bot failed before in this conversation, so stop trying.
    if failed_count >= 1:
        return make_result(question, HANDOFF_MESSAGE, sources, top_score,
                           "escalated", "repeated_failure")

    return make_result(question, answer, sources, top_score, "fallback", why)


if __name__ == "__main__":
    print("ShopHelp bot ready. Type 'quit' to exit.\n")
    failed_count = 0   # the bot's short-term memory of how many misses in a row

    while True:
        question = input("You: ").strip()
        if question.lower() in ("quit", "exit"):
            break
        if not question:
            continue

        result = answer_question(question, failed_count)
        print(f"\nBot: {result['answer']}")
        print(f"     [outcome: {result['outcome']} | reason: {result['reason']} | "
              f"score: {result['top_score']}]\n")

        if result["outcome"] == "escalated":
            print("--- Conversation transferred to a human agent ---")
            break
        elif result["outcome"] == "fallback":
            failed_count += 1
        else:
            failed_count = 0   # a good answer resets the counter