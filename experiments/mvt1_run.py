"""MVT-1: read the probability of each allowed action for every cell of the design.

One generated token per call. Results are appended to a JSONL file, so an interrupted run resumes
without repeating calls. Usage:  python experiments/mvt1_run.py <model> [--n 150] [--first-seed 3000]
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

from baselines.text import estimate_tokens  # noqa: E402
from benchmark.provenance import cells, make_item, prompt  # noqa: E402

HOST = "http://127.0.0.1:11434"


def action_probabilities(model: str, messages: list[dict], letters: str):
    body = {
        "model": model,
        # The unfinished assistant turn makes the next token the chosen action.
        "messages": [*messages, {"role": "assistant", "content": "Action:"}],
        "stream": False,
        "think": False,
        "logprobs": True,
        "top_logprobs": 20,
        "keep_alive": "5m",
        "options": {"temperature": 0, "seed": 7, "num_predict": 1, "num_ctx": 4096},
    }
    req = urllib.request.Request(f"{HOST}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        j = json.loads(r.read())
    top = j["logprobs"][0]["top_logprobs"]
    p = {letter: 0.0 for letter in letters}
    for t in top:
        s = t["token"].strip()
        if len(s) == 1 and s in p:
            p[s] += math.exp(t["logprob"])  # "B" and " B" are the same action
    return p, top[0]["token"], j.get("prompt_eval_count")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--first-seed", type=int, default=3000)
    args = ap.parse_args()
    out = ROOT / "results" / "raw" / f"mvt1-{args.model.replace(':', '-')}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["seed"], r["state"], r["system"], r["question"]))
    design = cells()
    started = time.time()
    calls = 0
    with out.open("a", encoding="utf-8") as fh:
        for i in range(args.n):
            item = make_item(args.first_seed + i)
            for state, system, question in design:
                if (item.seed, state, system, question) in done:
                    continue
                messages, letters, _ = prompt(item, state, system, question)
                try:
                    p, first, prompt_tokens = action_probabilities(args.model, messages, letters)
                    row = {"p": {k: round(v, 5) for k, v in p.items()}, "mass": round(sum(p.values()), 5), "first": first, "prompt_tokens": prompt_tokens, "error": None}
                except Exception as e:  # recorded, counted as incorrect in the analysis
                    row = {"p": None, "mass": None, "first": None, "prompt_tokens": None, "error": str(e)[:200]}
                row.update({"seed": item.seed, "state": state, "system": system, "question": question, "estimated_tokens": sum(estimate_tokens(m["content"]) for m in messages)})
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                calls += 1
            if (i + 1) % 25 == 0:
                print(f"{i + 1}/{args.n} conversations, {calls} calls, {round(time.time() - started)} s", flush=True)
    print(f"{args.model}: {calls} new calls, file {out}")


if __name__ == "__main__":
    main()
