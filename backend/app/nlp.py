"""Loads the two ML models once and shares them.

- spaCy `en_core_web_sm`: tokenising, part-of-speech tags (to spot action verbs), lemmas,
  noun chunks (to find JD keywords) and person names.
- sentence-transformers `all-MiniLM-L6-v2`: turns sentences into 384-number vectors so we can
  measure how similar a resume line is to a job requirement (cosine similarity).

Both are loaded lazily, so importing this module is cheap and tests that don't need the
models stay fast.
"""

from functools import lru_cache

import numpy as np

SPACY_MODEL = "en_core_web_sm"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_nlp():
    import spacy

    return spacy.load(SPACY_MODEL)


@lru_cache(maxsize=1)
def get_embedder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(EMBEDDING_MODEL)


def embed(texts: list[str]) -> np.ndarray:
    """Returns one unit-length vector per text (so a dot product = cosine similarity)."""
    if not texts:
        return np.zeros((0, 384), dtype=np.float32)
    return get_embedder().encode(texts, normalize_embeddings=True, convert_to_numpy=True)


def similarity_matrix(a: list[str], b: list[str]) -> np.ndarray:
    """Cosine similarity of every text in `a` against every text in `b` (shape: len(a) x len(b))."""
    if not a or not b:
        return np.zeros((len(a), len(b)), dtype=np.float32)
    return embed(a) @ embed(b).T


def warm_up() -> None:
    """Load both models up front so the first request isn't slow."""
    get_nlp()
    embed(["warm up"])
