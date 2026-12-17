import os
from typing import List
import numpy as np
from openai import OpenAI

_client = None


def _get_client() -> OpenAI:
    """Lazily initializes and caches the OpenAI client."""
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client


def get_embedding(text: str, model: str = "text-embedding-3-small") -> List[float]:
    """
    Returns the embedding vector for a single piece of text.
    Uses OpenAI's text-embedding-3-small (cheap, fast, good enough for clustering).
    """
    client = _get_client()
    text = text.replace("\n", " ").strip()
    if not text:
        text = "empty"
    response = client.embeddings.create(input=[text], model=model)
    return response.data[0].embedding


def get_embeddings_batch(texts: List[str], model: str = "text-embedding-3-small") -> List[List[float]]:
    """
    Returns embedding vectors for a batch of texts in a single API call.
    More efficient than calling get_embedding() in a loop.
    """
    client = _get_client()
    cleaned = [t.replace("\n", " ").strip() or "empty" for t in texts]
    response = client.embeddings.create(input=cleaned, model=model)
    return [item.embedding for item in response.data]


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Computes cosine similarity between two embedding vectors."""
    a = np.array(vec_a)
    b = np.array(vec_b)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)