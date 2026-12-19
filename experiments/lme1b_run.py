"""LME-1b: the yes/no questions of LME-1 asked again, reading the answer where the model gives it.

In LME-1 the probability of Yes and No was read on the first generated token. qwen3:1.7b starts its reply to
one of the two questions with reasoning tags, so that reading was empty. Here up to 8 tokens are generated
and the probabilities are read at the first position whose most probable token is Yes or No.
Usage:  python experiments/lme1b_run.py <model> --split dev|test
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import cells, items  # noqa: E402
from experiments.lme_run import HOST, NUM_CTX, build  # noqa: E402

MAX_TOKENS = 8


def yes_no(model: str, messages: list[dict], prefill: str):
    body = {"model": model, "messages": [*messages, {"role": "assistant", "content": prefill}], "stream": False, "think": False, "logprobs": True, "top_logprobs": 20, "keep_alive": "5m", "options": {"temperature": 0, "seed": 7, "num_predict": MAX_TOKENS, "num_ctx": NUM_CTX}}
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        reply = json.loads(r.read())
    steps = reply["logprobs"]
    position = next((k for k, s in enumerate(steps) if s["token"].strip().capitalize() in ("Yes", "No")), None)
    p = {"Yes": 0.0, "No": 0.0}
    if position is not None:
        for t in steps[position]["top_logprobs"]:
            key = t["token"].strip().capitalize()
            if key in p:
                p[key] += math.exp(t["logprob"])
    return p, position, "".join(s["token"] for s in steps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--split", choices=("dev", "test"), required=True)
    args = ap.parse_args()
    out = ROOT / "results" / "raw" / f"lme1b-{args.split}-{args.model.replace(':', '-')}.jsonl"
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r["error"]:
                done.add((r["id"], *r["cell"]))
    calls = 0
    with out.open("a", encoding="utf-8") as fh:
        for item in items(args.split):
            for cell in cells(abstention=item.abstention):
                if cell[0] == "decide" or (item.id, *cell) in done:
                    continue
                messages, _, prefill = build(item, cell)
                try:
                    p, position, text = yes_no(args.model, messages, prefill)
                    row = {"p": {k: float(f"{v:.6g}") for k, v in p.items()}, "mass": round(sum(p.values()), 5), "position": position, "text": text, "tokens": None, "first": text[:12], "error": None}
                except Exception as e:
                    row = {"p": None, "mass": None, "position": None, "text": None, "tokens": None, "first": None, "error": str(e)[:200]}
                row.update({"id": item.id, "cell": list(cell)})
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                calls += 1
    print(f"{args.model} {args.split}: {calls} new calls, file {out}")


if __name__ == "__main__":
    main()
