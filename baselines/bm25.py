"""Okapi BM25, written out so that nothing is hidden in a library."""
from __future__ import annotations

import math
from collections import Counter

from .text import terms


class BM25:
    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [terms(d) for d in documents]
        self.k1, self.b = k1, b
        self.n = len(self.docs)
        self.avg_len = sum(len(d) for d in self.docs) / max(1, self.n)
        self.tf = [Counter(d) for d in self.docs]
        df = Counter(t for d in self.docs for t in set(d))
        self.idf = {t: math.log(1 + (self.n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> list[float]:
        q = terms(query)
        out = []
        for d, tf in zip(self.docs, self.tf):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / (self.avg_len or 1)))
            out.append(s)
        return out

    def rank(self, query: str) -> list[int]:
        """Document indices, best first. Ties (including all-zero scores) keep the most recent document first."""
        s = self.scores(query)
        return sorted(range(self.n), key=lambda i: (-s[i], -i))
