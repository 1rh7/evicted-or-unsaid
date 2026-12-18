"""Dense retrieval with a local embedding model served by Ollama (optional)."""
from __future__ import annotations

import json
import time
import urllib.request

import numpy as np


def embed(texts: list[str], model: str = "embeddinggemma", host: str = "http://127.0.0.1:11434", batch: int = 32) -> np.ndarray:
    """Unit-length embeddings. Sent in small batches: the server rejects very large requests."""
    out = []
    for i in range(0, len(texts), batch):
        req = urllib.request.Request(f"{host}/api/embed", data=json.dumps({"model": model, "input": texts[i : i + batch]}).encode(), headers={"Content-Type": "application/json"})
        for attempt in range(4):  # the local server occasionally rejects a request under load
            try:
                with urllib.request.urlopen(req, timeout=240) as r:
                    out.extend(json.loads(r.read())["embeddings"])
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2 * (attempt + 1))
    v = np.array(out, dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def rank(doc_vectors: np.ndarray, query_vector: np.ndarray) -> list[int]:
    s = doc_vectors @ query_vector
    return sorted(range(len(s)), key=lambda i: (-float(s[i]), -i))
