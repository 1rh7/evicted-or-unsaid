"""Set the yes/no thresholds of the hybrid system on DEVELOPMENT seeds only (8000-8039).

For each model and each perception question (is the category visible? is it needed?), choose the
threshold on P(Yes) / (P(Yes) + P(No)) that maximises balanced accuracy on the development seeds.
The thresholds are written to results/mvt3_thresholds.json and frozen before the test run.

Usage:  python experiments/mvt3_thresholds.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.provenance3 import make_item, needed  # noqa: E402


def p_yes(row) -> float:
    y, n = row["p"]["Yes"], row["p"]["No"]
    return y / (y + n) if y + n > 0 else 0.0


def best_threshold(pos: list[float], neg: list[float]):
    """Threshold maximising balanced accuracy; "yes" means p >= threshold. Midpoints between sorted values."""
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
    out = {}
    for f in sorted((ROOT / "results" / "raw").glob("dev3-*.jsonl")):
        model = f.stem.replace("dev3-", "")
        vis, need = ([], []), ([], [])
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            kind, visible, style, _, variant, slot = r["cell"]
            if r["error"] or kind == "decide":
                continue
            item = make_item(r["seed"])
            if kind == "visible":
                truth = visible == "control" or slot != item.target
                vis[0 if truth else 1].append(p_yes(r))
            else:
                need[0 if slot in needed(item, variant) else 1].append(p_yes(r))
        out[model] = {"visible": best_threshold(*vis), "needed": best_threshold(*need)}
        print(model, json.dumps(out[model]))
    (ROOT / "results" / "mvt3_thresholds.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
