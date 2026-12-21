import uuid
import streamlit as st
from bot import answer_question

st.set_page_config(page_title="ShopHelp Support", page_icon="🛍️")


def new_conversation():
    """Reset everything for a fresh chat."""
    st.session_state.conv_id = uuid.uuid4().hex[:8]
    st.session_state.messages = []
    st.session_state.failed_count = 0
    st.session_state.escalated = False


def save_feedback(index):
    """Runs when the user clicks thumbs up/down on message number `index`."""
    key = f"fb_{st.session_state.conv_id}_{index}"
    st.session_state.messages[index]["feedback"] = st.session_state[key]


def show(text):
    # Streamlit treats $...$ as math, which would garble "$5.99 ... $50".
    # A backslash before each dollar sign turns that off.
    st.markdown(text.replace("$", "\\$"))


# --- Memory: set up once per browser session ---
if "conv_id" not in st.session_state:
    new_conversation()

# --- Sidebar ---
with st.sidebar:
    st.header("🛍️ ShopHelp")
    st.write(
        "A demo support bot for a fictional retailer. Ask about orders, "
        "shipping, returns, payments, stores, or warranty."
    )
    show_debug = st.checkbox("Show debug info", value=True)
    st.button("Start new conversation", on_click=new_conversation)
    st.caption(f"Conversation ID: {st.session_state.conv_id}")

# --- Main page ---
st.title("ShopHelp Support")
st.caption("Demo project. ShopHelp is a fictional company.")

if not st.session_state.messages:
    st.info("Hi! I'm the ShopHelp assistant. Try asking: *Can I return a mattress?*")

# --- Draw the conversation so far ---
for i, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        show(msg["content"])
        if msg["role"] == "assistant":
            if show_debug:
                score = "n/a" if msg["score"] is None else f"{msg['score']:.3f}"
                sources = ", ".join(msg["sources"]) or "none"
                st.caption(
                    f"outcome: {msg['outcome']} | reason: {msg['reason']} | "
                    f"score: {score} | sources: {sources}"
                )
            st.feedback(
                "thumbs",
                key=f"fb_{st.session_state.conv_id}_{i}",
                on_change=save_feedback,
                args=(i,),
            )

if st.session_state.escalated:
    st.warning(
        "You've been transferred to a human agent (demo). "
        "Click **Start new conversation** in the sidebar to begin again."
    )

# --- Handle a new message ---
user_input = st.chat_input(
    "Type your question here...", disabled=st.session_state.escalated
)

if user_input:
    history = st.session_state.messages[-6:]   # recent turns, taken BEFORE adding the new one
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        show(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                result = answer_question(
                    user_input, st.session_state.failed_count, history
                )
            except Exception as e:
                st.session_state.messages.pop()   # remove the unanswered question
                st.error(
                    f"Sorry, something went wrong ({type(e).__name__}). "
                    "Please try again in a moment."
                )
                st.stop()

    # Update the bot's short-term memory
    if result["outcome"] == "escalated":
        st.session_state.escalated = True
    elif result["outcome"] == "fallback":
        st.session_state.failed_count += 1
    else:
        st.session_state.failed_count = 0

    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "outcome": result["outcome"],
        "reason": result["reason"],
        "score": result["top_score"],
        "sources": result["sources"],
        "feedback": None,   # filled in if the user clicks thumbs up/down
    })
    st.rerun()   # redraw so the new answer appears with its feedback button