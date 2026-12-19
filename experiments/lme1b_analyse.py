"""LME-1b: thresholds and analysis of LME-1 for qwen3:1.7b with the corrected yes/no readings.

Thresholds are set on the development questions with the new readings (results/lme1b_thresholds.json).
The decisions of the model (M, MR) are those of LME-1; only the two yes/no questions are replaced.
Usage:  python experiments/lme1b_analyse.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import RECORD_KINDS, items  # noqa: E402
from experiments.lme_analyse import analyse  # noqa: E402
from experiments.lme_thresholds import best_threshold, p_yes  # noqa: E402

MODEL = "qwen3-1.7b"
RAW = ROOT / "results" / "raw"


def read(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def merged(split: str) -> Path:
    """LME-1 rows for the decisions, LME-1b rows for the yes/no questions."""
    rows = [r for r in read(RAW / f"lme1-{split}-{MODEL}.jsonl") if r["cell"][0] == "decide"] + read(RAW / f"lme1b-{split}-{MODEL}.jsonl")
    out = RAW / f"lme1b-merged-{split}-{MODEL}.jsonl"
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return out


def main():
    base = json.loads((ROOT / "results" / "lme1_thresholds.json").read_text(encoding="utf-8"))
    dev_ids = {i.id for i in items("dev") if not i.abstention}
    vis, rec = ([], []), {k: ([], []) for k in RECORD_KINDS}
    positions = {"dev": [], "test": []}
    for r in read(RAW / f"lme1b-dev-{MODEL}.jsonl"):
        if r["error"]:
            continue
        positions["dev"].append(r["position"])
        kind, state, record = r["cell"]
        if r["id"] not in dev_ids:
            continue
        if kind == "visible":
            vis[0 if state == "visible" else 1].append(p_yes(r))
        else:
            rec[record][0 if state == "evicted" else 1].append(p_yes(r))
    th = {"visible": best_threshold(*vis), **{f"record_{k}": best_threshold(*rec[k]) for k in RECORD_KINDS}}
    positions["test"] = [r["position"] for r in read(RAW / f"lme1b-test-{MODEL}.jsonl") if not r["error"]]
    reading = {s: {"calls": len(v), "no_yes_or_no_within_8_tokens": sum(x is None for x in v), "answer_at_first_token": sum(x == 0 for x in v)} for s, v in positions.items()}
    (ROOT / "results" / "lme1b_thresholds.json").write_text(json.dumps({"model": MODEL, "thresholds": th, "reading": reading}, indent=1), encoding="utf-8")
    print("thresholds", json.dumps(th))
    print("reading", json.dumps(reading))
    thresholds = {"rule": base["rule"], "models": {MODEL: th}}
    by_id = {i.id: i for i in items("test")}
    out = analyse(merged("test"), "test", thresholds, by_id, model=MODEL)
    (ROOT / "results" / "lme1b_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for kind in RECORD_KINDS:
        k = out["records"][kind]
        print(f"record={kind}: " + "  ".join(f"{d} {k['accuracy'][d]['mean']:.3f}" for d in k["accuracy"]))
        print("   HYBRID-MR", k["HYBRID_vs_MR"], " HYBRID-RULE", k["HYBRID_vs_RULE"])
        print("   by state", {d: k["by_state"][d] for d in ("HYBRID", "HYBRID_05")}, " separation", {d: k["separation_evicted_never"][d] for d in ("HYBRID", "HYBRID_05")})
        print("   record question", k["record_question"], " abstention", k["abstention_questions_actions"])
    print("window", out["window"], "n", out["n_answerable"], out["n_abstention"], "mass", out["mean_mass_on_allowed"])


if __name__ == "__main__":
    main()
