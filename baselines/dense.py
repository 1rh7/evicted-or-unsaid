"""Dense retrieval with a local embedding model served by Ollama (optional)."""
from __future__ import annotations

import json
import urllib.request

import numpy as np


def embed(texts: list[str], model: str = "embeddinggemma", host: str = "http://127.0.0.1:11434") -> np.ndarray:
    req = urllib.request.Request(f"{host}/api/embed", data=json.dumps({"model": model, "input": texts}).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        v = np.array(json.loads(r.read())["embeddings"], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def rank(doc_vectors: np.ndarray, query_vector: np.ndarray) -> list[int]:
    s = doc_vectors @ query_vector
    return sorted(range(len(s)), key=lambda i: (-float(s[i]), -i))
