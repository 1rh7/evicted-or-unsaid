"""LongMemEval run: decisions by the model (alone or with the record) and the yes/no calls of the hybrid system.

One generated token per call, appended to a JSONL file (an interrupted run resumes).
Usage:  python experiments/lme_run.py <model> --split dev|test
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import cells, items  # noqa: E402

HOST = "http://127.0.0.1:11434"
NUM_CTX = 6144


def probabilities(model: str, messages: list[dict], allowed, prefill: str):
    body = {
        "model": model,
        "messages": [*messages, {"role": "assistant", "content": prefill}],
        "stream": False,
        "think": False,
        "logprobs": True,
        "top_logprobs": 20,
        "keep_alive": "5m",
        "options": {"temperature": 0, "seed": 7, "num_predict": 1, "num_ctx": NUM_CTX},
    }
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        reply = json.loads(r.read())
    top = reply["logprobs"][0]["top_logprobs"]
    p = {a: 0.0 for a in allowed}
    yes_no = set(allowed) == {"Yes", "No"}
    for t in top:
        s = t["token"].strip()
        key = s.capitalize() if yes_no else s
        if key in p:
            p[key] += math.exp(t["logprob"])
    return p, top[0]["token"], reply.get("prompt_eval_count")


def build(item, cell):
    kind, state, record = cell
    if kind == "decide":
        return item.decision_prompt(state, record)
    if kind == "visible":
        return item.visible_prompt(state)
    return item.record_prompt(state, record)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--split", choices=("dev", "test"), required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    out = ROOT / "results" / "raw" / f"lme1-{args.split}-{args.model.replace(':', '-')}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r["error"]:
                done.add((r["id"], *r["cell"]))
    todo = items(args.split)
    if args.limit:
        todo = todo[: args.limit]
    started, calls = time.time(), 0
    with out.open("a", encoding="utf-8") as fh:
        for n, item in enumerate(todo):
            for cell in cells(abstention=item.abstention):
                if (item.id, *cell) in done:
                    continue
                messages, allowed, prefill = build(item, cell)
                try:
                    p, first, tokens = probabilities(args.model, messages, allowed, prefill)
                    row = {"p": {k: float(f"{v:.6g}") for k, v in p.items()}, "mass": round(sum(p.values()), 5), "first": first, "tokens": tokens, "error": None}
                except Exception as e:  # recorded; handled in the analysis
                    row = {"p": None, "mass": None, "first": None, "tokens": None, "error": str(e)[:200]}
                row.update({"id": item.id, "cell": list(cell)})
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                calls += 1
            if (n + 1) % 50 == 0:
                print(f"{n + 1}/{len(todo)} questions, {calls} calls, {round(time.time() - started)} s", flush=True)
    print(f"{args.model} {args.split}: {calls} new calls, file {out}")


if __name__ == "__main__":
    main()
