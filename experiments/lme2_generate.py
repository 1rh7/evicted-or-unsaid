"""LME-2: the readers write answers, from the window alone, with a BM25 search, or with the evidence.

One answer per question and per context, appended to a JSONL file (an interrupted run resumes).
Usage:  python experiments/lme2_generate.py <model> --split dev|test
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import CONTEXTS, answer_prompt, items  # noqa: E402

HOST = "http://127.0.0.1:11434"
NUM_CTX = 6144
MAX_TOKENS = 150


def clean(text: str) -> str:
    """Remove reasoning tags that some models print even when thinking is switched off."""
    text = re.sub(r"<think>.*?</think>", " ", text, flags=re.S)
    return re.sub(r"</?think>", " ", text).strip()


def generate(model: str, messages: list[dict]):
    body = {"model": model, "messages": messages, "stream": False, "think": False, "keep_alive": "5m", "options": {"temperature": 0, "seed": 7, "num_predict": MAX_TOKENS, "num_ctx": NUM_CTX}}
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        reply = json.loads(r.read())
    return reply["message"]["content"], reply.get("prompt_eval_count"), reply.get("eval_count")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--split", choices=("dev", "test"), required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    out = ROOT / "results" / "raw" / f"lme2-answers-{args.split}-{args.model.replace(':', '-')}.jsonl"
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r["error"]:
                done.add((r["id"], r["context"]))
    todo = items(args.split)
    if args.limit:
        todo = todo[: args.limit]
    started, calls = time.time(), 0
    with out.open("a", encoding="utf-8") as fh:
        for n, item in enumerate(todo):
            for context in CONTEXTS:
                if (item.id, context) in done or (context == "evidence" and item.abstention):
                    continue
                try:
                    raw, tokens, written = generate(args.model, answer_prompt(item, context))
                    row = {"answer": clean(raw), "raw": raw, "tokens": tokens, "written": written, "error": None}
                except Exception as e:
                    row = {"answer": None, "raw": None, "tokens": None, "written": None, "error": str(e)[:200]}
                row.update({"id": item.id, "context": context})
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                calls += 1
            if (n + 1) % 50 == 0:
                print(f"{n + 1}/{len(todo)} questions, {calls} calls, {round(time.time() - started)} s", flush=True)
    print(f"{args.model} {args.split}: {calls} new answers, file {out}")


if __name__ == "__main__":
    main()
