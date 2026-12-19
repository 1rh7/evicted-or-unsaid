"""LME-2: a local judge marks every answer with the benchmark's own answer-checking prompts.

Usage:  python experiments/lme2_judge.py <judge model> --split dev|test [--sample 300]
With --sample, only a fixed random sample is judged (used for a second judge).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.lme_judge_prompts import get_anscheck_prompt  # noqa: E402
from benchmark.longmemeval import items  # noqa: E402

HOST = "http://127.0.0.1:11434"


def ask(model: str, prompt: str) -> str:
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "think": False, "keep_alive": "5m", "options": {"temperature": 0, "seed": 7, "num_predict": 6, "num_ctx": 2048}}
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("judge")
    ap.add_argument("--split", choices=("dev", "test"), required=True)
    ap.add_argument("--sample", type=int, default=0)
    args = ap.parse_args()
    by_id = {i.id: i for i in items(args.split)}
    todo = []
    for f in sorted((ROOT / "results" / "raw").glob(f"lme2-answers-{args.split}-*.jsonl")):
        reader = f.stem.replace(f"lme2-answers-{args.split}-", "")
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r["error"]:
                todo.append((reader, r["id"], r["context"], r["answer"]))
    if args.sample:
        todo = random.Random(7).sample(sorted(todo), min(args.sample, len(todo)))
    out = ROOT / "results" / "raw" / f"lme2-judged-{args.split}-{args.judge.replace(':', '-')}.jsonl"
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r["error"]:
                done.add((r["reader"], r["id"], r["context"]))
    started, calls = time.time(), 0
    with out.open("a", encoding="utf-8") as fh:
        for reader, qid, context, answer in todo:
            if (reader, qid, context) in done:
                continue
            item = by_id[qid]
            prompt = get_anscheck_prompt(item.type, item.question, item.q["answer"], answer, abstention=item.abstention)
            try:
                verdict = ask(args.judge, prompt)
                row = {"verdict": verdict, "correct": "yes" in verdict.lower(), "error": None}
            except Exception as e:
                row = {"verdict": None, "correct": None, "error": str(e)[:200]}
            row.update({"reader": reader, "id": qid, "context": context})
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            calls += 1
            if calls % 500 == 0:
                print(f"{calls} judged, {round(time.time() - started)} s", flush=True)
    print(f"{args.judge} {args.split}: {calls} new verdicts, file {out}")


if __name__ == "__main__":
    main()
