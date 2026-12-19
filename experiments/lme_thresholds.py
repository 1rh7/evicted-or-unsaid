"""Set every threshold of the LongMemEval run on DEVELOPMENT questions only, then freeze them.

For each model: the threshold on P(Yes)/(P(Yes)+P(No)) for "is it in the window?" and, per record kind,
for "is it in one of the listed sessions?". For the rule without a model: the same two thresholds on
word coverage. Each maximises balanced accuracy on the development questions.
Written to results/lme1_thresholds.json.

Usage:  python experiments/lme_thresholds.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import RECORD_KINDS, items  # noqa: E402


def p_yes(row) -> float:
    y, n = row["p"]["Yes"], row["p"]["No"]
    return y / (y + n) if y + n > 0 else 0.0


def best_threshold(pos: list[float], neg: list[float]):
    """Threshold maximising balanced accuracy; "yes" means value >= threshold. Midpoints between sorted values;
    ties go to the candidate closest to 0.5."""
    values = sorted(set(pos + neg))
    candidates = [0.5] + [(a * b) ** 0.5 if a > 0 else b / 2 for a, b in zip(values, values[1:])]
    best = (-1.0, 0.5)
    for t in candidates:
        bal = (sum(p >= t for p in pos) / len(pos) + sum(n < t for n in neg) / len(neg)) / 2
        if bal > best[0] + 1e-12 or (abs(bal - best[0]) <= 1e-12 and abs(t - 0.5) < abs(best[1] - 0.5)):
            best = (bal, t)
    at_half = (sum(p >= 0.5 for p in pos) / len(pos) + sum(n < 0.5 for n in neg) / len(neg)) / 2
    return {"threshold": float(f"{best[1]:.4g}"), "balanced_accuracy_dev": round(best[0], 3), "balanced_accuracy_dev_at_0.5": round(at_half, 3), "n_yes": len(pos), "n_no": len(neg)}


def main():
    dev = [i for i in items("dev") if not i.abstention]
    out = {"n_dev_questions": len(dev), "rule": {}, "models": {}}
    vis = ([i.rule_scores("visible", "first")[0] for i in dev], [i.rule_scores("evicted", "first")[0] for i in dev])
    out["rule"]["visible"] = best_threshold(*vis)
    for k in RECORD_KINDS:
        out["rule"][f"record_{k}"] = best_threshold([i.rule_scores("evicted", k)[1] for i in dev], [i.rule_scores("never", k)[1] for i in dev])
    print("rule", json.dumps(out["rule"]))
    ids = {i.id for i in dev}
    for f in sorted((ROOT / "results" / "raw").glob("lme1-dev-*.jsonl")):
        model = f.stem.replace("lme1-dev-", "")
        vis = ([], [])
        rec = {k: ([], []) for k in RECORD_KINDS}
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            kind, state, record = r["cell"]
            if r["error"] or r["id"] not in ids or kind == "decide":
                continue
            if kind == "visible":
                vis[0 if state == "visible" else 1].append(p_yes(r))
            else:
                rec[record][0 if state == "evicted" else 1].append(p_yes(r))
        out["models"][model] = {"visible": best_threshold(*vis), **{f"record_{k}": best_threshold(*rec[k]) for k in RECORD_KINDS}}
        print(model, json.dumps(out["models"][model]))
    (ROOT / "results" / "lme1_thresholds.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
