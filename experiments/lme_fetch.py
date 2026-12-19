"""Download LongMemEval (cleaned, "S" setting) from Hugging Face and check the files.

The dataset is under the MIT licence (https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned).
It is not copied into this repository. Files go to data/longmemeval/ (ignored by git), or to the folder
named by the environment variable LONGMEMEVAL_DIR.

Usage:  python experiments/lme_fetch.py
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import DATA_DIR  # noqa: E402

BASE = "https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/"
FILES = {  # SHA-256 of the files used for the reported runs (downloaded on 2026-12-19)
    "longmemeval_s_cleaned.json": "d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442",
    "longmemeval_oracle.json": "821a2034d219ab45846873dd14c14f12cfe7776e73527a483f9dac095d38620c",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = DATA_DIR / name
        if not path.exists():
            print("downloading", name)
            urllib.request.urlretrieve(BASE + name, path)
        got = sha256(path)
        print(name, "OK" if got == expected else f"DIFFERENT FILE (sha256 {got}): results may not match")


if __name__ == "__main__":
    main()
