"""MVT-3: decisions by the model (alone or with the record) and the yes/no perception calls used by the hybrid system.

One generated token per call, appended to a JSONL file (an interrupted run resumes).
Usage:  python experiments/mvt3_run.py <model> [--n 150] [--first-seed 7000] [--tag mvt3]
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

from benchmark.provenance3 import cells, decision_prompt, make_item, needed_prompt, visible_prompt  # noqa: E402

HOST = "http://127.0.0.1:11434"


def probabilities(model: str, messages: list[dict], allowed, prefill: str):
    """Probability of each allowed reply for the first generated token after `prefill`."""
    body = {
        "model": model,
        "messages": [*messages, {"role": "assistant", "content": prefill}],
        "stream": False,
        "think": False,
        "logprobs": True,
        "top_logprobs": 20,
        "keep_alive": "5m",
        "options": {"temperature": 0, "seed": 7, "num_predict": 1, "num_ctx": 4096},
    }
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        top = json.loads(r.read())["logprobs"][0]["top_logprobs"]
    p = {a: 0.0 for a in allowed}
    yes_no = set(allowed) == {"Yes", "No"}
    for t in top:
        s = t["token"].strip()
        key = s.capitalize() if yes_no else s  # "yes", " Yes" and "Yes" are the same reply
        if key in p:
            p[key] += math.exp(t["logprob"])
    return p, top[0]["token"]


def build(item, cell):
    kind, visible, style, record, variant, slot = cell
    if kind == "decide":
        return decision_prompt(item, visible, style, record, variant)
    if kind == "visible":
        return visible_prompt(item, visible, style, slot)
    return needed_prompt(item, variant, slot)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--first-seed", type=int, default=7000)
    ap.add_argument("--tag", default="mvt3")
    ap.add_argument("--perception-only", action="store_true", help="only the yes/no calls (used to set thresholds on development seeds)")
    args = ap.parse_args()
    out = ROOT / "results" / "raw" / f"{args.tag}-{args.model.replace(':', '-')}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["seed"], *r["cell"]))
    design = [c for c in cells() if not args.perception_only or c[0] != "decide"]
    started, calls = time.time(), 0
    with out.open("a", encoding="utf-8") as fh:
        for i in range(args.n):
            item = make_item(args.first_seed + i)
            for cell in design:
                if (item.seed, *cell) in done:
                    continue
                messages, allowed, prefill = build(item, cell)
                try:
                    p, first = probabilities(args.model, messages, allowed, prefill)
                    row = {"p": {k: float(f"{v:.6g}") for k, v in p.items()}, "mass": round(sum(p.values()), 5), "first": first, "error": None}
                except Exception as e:  # recorded; handled in the analysis
                    row = {"p": None, "mass": None, "first": None, "error": str(e)[:200]}
                row.update({"seed": item.seed, "cell": list(cell)})
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                calls += 1
            if (i + 1) % 25 == 0:
                print(f"{i + 1}/{args.n} conversations, {calls} calls, {round(time.time() - started)} s", flush=True)
    print(f"{args.model}: {calls} new calls, file {out}")


if __name__ == "__main__":
    main()
