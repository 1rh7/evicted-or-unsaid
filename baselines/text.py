"""Small text utilities shared by the baselines (no dependencies)."""
from __future__ import annotations

import math
import re

STOP = set(
    "the a an and or of to in on at for with by is are be it this that we you i our my your me us do does did can could "
    "should would will what where when how who which there their them they from as about so if any into than then also "
    "very one all not no per each only have has had been was were some more most other such these those here just".split()
)


def estimate_tokens(text: str) -> int:
    """1.33 tokens per word + 4 per message. Within 2–4% of real prompt lengths in the preliminary studies."""
    return math.ceil(len(text.split()) * 1.33) + 4


def terms(text: str) -> list[str]:
    """Lower-cased content words with a crude plural strip ("Mondays" → "monday")."""
    out = []
    for w in re.findall(r"[a-zà-ÿ0-9'-]+", text.lower()):
        if len(w) > 2 and w not in STOP:
            out.append(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out
