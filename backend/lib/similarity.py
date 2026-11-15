# backend/lib/similarity.py
import json
import numpy as np


def cosine_similarity(a: list, b: list) -> float:
    """Compute cosine similarity between two embedding vectors."""
    va, vb = np.array(a), np.array(b)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(np.dot(va, vb) / denom) if denom else 0.0


def find_top_k(query_embedding: list, clauses: list, k: int = 3) -> list:
    """Return the top-k clauses most similar to query_embedding."""
    scored = []
    for c in clauses:
        emb = json.loads(c["embedding"]) if isinstance(c["embedding"], str) else c["embedding"]
        score = cosine_similarity(query_embedding, emb)
        scored.append({**c, "score": score})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:k]

