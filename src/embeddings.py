import os
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types
from config import EMBED_MODEL, EMBED_DIMENSIONS

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def embed_texts(texts):
    """Turn a list of strings into a numpy array of shape (len(texts), dimensions)."""
    result = client.models.embed_content(
        model=EMBED_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(output_dimensionality=EMBED_DIMENSIONS),
    )
    vectors = np.array([e.values for e in result.embeddings], dtype=float)

    # Normalize: scale every vector to length 1. After this, a simple
    # multiplication of two vectors gives their cosine similarity.
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / norms