import os 
from pathlib import Path

# Project root = the folder that contains "src"
BASE_DIR = Path(__file__).resolve().parent.parent

# Central settings. Change things here, not all over the code.
MODEL_NAME = "gemini-3.5-flash-lite"            # the chat model
EMBED_MODEL = "gemini-embedding-001"            # turns text into numbers 
EMBED_DIMENSIONS= 768                           # size if each embedding (smaller = lighter) 


DATA_DIR = BASE_DIR / "data"         
INDEX_PATH = BASE_DIR / "index" / "chunks.json" # where we save the searchable index

TOP_K = 3                                       # how many chunks to retrieve per question 

LOW_CONFIDENCE_THRESHOLD = 0.52   # catches the weather question (0.497); the NO_ANSWER tag handles near-misses

# A/B test variants. Each variant changes one setting.
VARIANTS = {
    "A": {"top_k": 3},   # control: the current bot
    "B": {"top_k": 5},   # treatment: retrieve more chunks
}

def get_api_key():
    """Find the Gemini key: environment variable first, then Streamlit secrets."""
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None