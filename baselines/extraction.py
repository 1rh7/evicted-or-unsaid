"""Rule-based fact extraction for the structured-memory baseline.

The rules were written against the "direct", "impersonal" and "buried" phrasings only.
The "implicit" phrasings were written separately and the rules were NOT adjusted to them:
they measure what a keyword extractor misses. Both were written by the same author, so this is
an optimistic estimate for the seen phrasings and should not be read as extraction quality in the wild.
"""
from __future__ import annotations

import re

DIET = re.compile(r"\b(vegetarian|vegan|gluten-free)\b|allergic to (\w+)|anything with (\w+) is ruled out", re.I)
DAY = re.compile(r"\b(?:on|for) (Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b", re.I)
AREA = re.compile(r"(?:next to|walking distance of|close to|near) (the [a-z]+(?: [a-z]+)?)", re.I)


def extract(text: str) -> dict[str, str]:
    """Facts found in one user message, as {slot: value}."""
    out: dict[str, str] = {}
    m = DIET.search(text)
    if m:
        out["diet"] = next(g for g in m.groups() if g).lower()
    m = DAY.search(text)
    if m:
        out["day"] = m.group(1).capitalize()
    m = AREA.search(text)
    if m:
        out["area"] = m.group(1).lower().replace(", and", "").strip()
    return out
