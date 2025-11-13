from __future__ import annotations
from typing import List, Dict
from sentence_transformers import SentenceTransformer
import numpy as np

# Load the model once (384-dim embeddings). First run will download the model.
_model = SentenceTransformer("all-MiniLM-L6-v2")


def embed(text: str) -> list[float]:
    """
    Create a 384-dim sentence embedding for a given string.
    Returns a Python list (JSON serializable, OK for Cosmos DB).
    """
    text = text or ""
    # model.encode returns np.ndarray; convert to list
    return _model.encode([text], normalize_embeddings=False)[0].tolist()


def _cosine(a: list[float], b: list[float]) -> float:
    """
    Cosine similarity between two vectors.
    """
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    na = np.linalg.norm(va)
    nb = np.linalg.norm(vb)
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


def _combine_text(it: Dict, text_key: str = "summary") -> str:
    """
    Combine main summary + all correlated log messages for richer embeddings.
    """
    base = it.get(text_key, "") or ""
    logs = " ".join((log or {}).get("message", "") for log in it.get("correlated_logs", []))
    return f"{base} {logs}".strip()


def rank(query: str, items: List[Dict], text_key: str = "summary", top_k: int = 10) -> List[Dict]:
    """
    Rank incidents by semantic similarity to the query.
    If an item doesn't have an 'embedding', we compute it on the fly.
    """
    q_emb = embed(query or "")
    scored: list[tuple[float, Dict]] = []

    for it in items:
        emb = it.get("embedding")
        if not emb:
            # Generate an embedding for the combined text and attach it back
            txt = _combine_text(it, text_key)
            emb = embed(txt)
            it["embedding"] = emb
        score = _cosine(q_emb, emb)
        scored.append((score, it))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [it for score, it in scored[:top_k] if score > 0.0]
