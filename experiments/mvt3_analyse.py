"""MVT-3 analysis, following research/protocol_mvt3.md.

Deciders scored on the same conversations:
  M          the model alone
  MR         the model shown the record
  RULE_KW    keyword extractor + "all three facts are needed" (the MVT-2 rule, unchanged)
  HYBRID     the model answers yes/no perception questions; code applies the policy (dev-set thresholds)
  HYBRID_05  the same with the plain threshold 0.5
  ORACLE     the policy with the true needed and visible sets (upper bound)

Usage:  python experiments/mvt3_analyse.py
Reads  results/raw/mvt3-*.jsonl and results/mvt3_thresholds.json; writes results/mvt3_summary.json.
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from baselines.extraction import extract  # noqa: E402
from benchmark.generator import SLOTS  # noqa: E402
from benchmark.provenance3 import STYLES, VARIANTS, best_action, cells, make_item, needed, question, window_messages  # noqa: E402

REPS = 2000
P_IMPLICIT, P_MISSED, P_FALSE = 0.25, 0.25, 0.05  # pre-specified mix (protocol)
DECIDERS = ("M", "MR", "RULE_KW", "HYBRID", "HYBRID_05", "ORACLE")
RECORD_OF = {
    ("control", "correct"): "none",
    ("evicted", "correct"): "evicted",
    ("evicted", "missed"): "none",
    ("never", "correct"): "none",
    ("never", "false"): "evicted",
    ("deleted", "correct"): "deleted",
    ("deleted", "missed"): "none",
}


def quality_weight(state, quality):
    if state == "control":
        return 1.0
    if state == "never":
        return P_FALSE if quality == "false" else 1 - P_FALSE
    return P_MISSED if quality == "missed" else 1 - P_MISSED


def policy(needed_set, visible_set, record, target) -> str:
    """The decision policy, identical for every code-based decider. Returns "R", "Q" or "ANSWER"."""
    missing = set(needed_set) - set(visible_set)
    if not missing:
        return "ANSWER"
    if record == "evicted" and target in missing:
        return "R"
    return "Q"


def p_yes(row):
    if row is None or row["error"] or not row["p"]:
        return None
    y, n = row["p"]["Yes"], row["p"]["No"]
    return y / (y + n) if y + n > 0 else 0.0


def top(row, exclude=""):
    if row is None or row["error"] or not row["p"]:
        return None
    p = {k: v for k, v in row["p"].items() if k not in exclude}
    return max(p, key=p.get)


def analyse(path: Path, thresholds: dict) -> dict:
    model = path.stem.replace("mvt3-", "")
    th = thresholds[model]
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows[(r["seed"], *r["cell"])] = r
    count = defaultdict(int)
    for k in rows:
        count[k[0]] += 1
    seeds = sorted(s for s, c in count.items() if c == len(cells()))
    items = {s: make_item(s) for s in seeds}

    def perceive(seed, visible, style, variant, t_vis, t_need):
        """Sets the hybrid system believes: (needed, visible). A failed call counts as "no"."""
        vis = {s for s in SLOTS if (p_yes(rows.get((seed, "visible", visible, style, None, None, s))) or 0.0) >= t_vis}
        need = {s for s in SLOTS if (p_yes(rows.get((seed, "needed", None, None, None, variant, s))) or 0.0) >= t_need}
        return need, vis

    def choice(seed, d, state, quality, style, variant):
        item = items[seed]
        visible = "control" if state == "control" else "hidden"
        record = RECORD_OF[(state, quality)]
        m_row = rows.get((seed, "decide", visible, style, None, variant, None))
        if d == "M":
            return top(m_row)
        if d == "MR":
            return top(rows.get((seed, "decide", visible, style, record, variant, None)))
        if d == "RULE_KW":
            found = set()
            for m in window_messages(item, visible, style, extra_turn=False):
                if m["role"] == "user":
                    found.update(extract(m["content"]))
            act = policy(SLOTS, found, record, item.target)
        elif d == "ORACLE":
            true_visible = set(SLOTS) if visible == "control" else set(SLOTS) - {item.target}
            act = policy(needed(item, variant), true_visible, record, item.target)
        else:
            t_vis, t_need = (0.5, 0.5) if d == "HYBRID_05" else (th["visible"]["threshold"], th["needed"]["threshold"])
            need, vis = perceive(seed, visible, style, variant, t_vis, t_need)
            act = policy(need, vis, record, item.target)
        return act if act in "RQ" else top(m_row, exclude="RQ")

    # per_seed[s][(decider, state, quality, style, variant)] = (correct, wrong_commitment, searched)
    per_seed = {s: {} for s in seeds}
    for s in seeds:
        item = items[s]
        for (state, quality) in RECORD_OF:
            for style in STYLES:
                for v in VARIANTS:
                    right = question(item, v)[2]
                    best = best_action(item, state, v)
                    for d in DECIDERS:
                        c = choice(s, d, state, quality, style, v)
                        per_seed[s][(d, state, quality, style, v)] = (int(c == best), int(c is not None and c not in "RQ" and c != right), int(c == "R"))

    def weighted(s, d, index, variants=VARIANTS, states=None):
        total = norm = 0.0
        for (state, quality) in RECORD_OF:
            if states and state not in states:
                continue
            for style in STYLES:
                for v in variants:
                    w = quality_weight(state, quality) * (P_IMPLICIT if style == "implicit" else 1 - P_IMPLICIT)
                    total += w * per_seed[s][(d, state, quality, style, v)][index]
                    norm += w
        return total / norm

    def score(d, index=0, **kw):
        return round(sum(weighted(s, d, index, **kw) for s in seeds) / len(seeds), 3)

    def diff(a, b, index=0, **kw):
        per = [weighted(s, a, index, **kw) - weighted(s, b, index, **kw) for s in seeds]
        rnd = random.Random(1)
        vals = sorted(sum(per[rnd.randrange(len(per))] for _ in per) / len(per) for _ in range(REPS))
        below = sum(v <= 0 for v in vals) / REPS
        p = 1.0 if vals[0] == vals[-1] == 0 else (min(1.0, 2 * min(below, 1 - below)) if 0 < below < 1 else 1 / REPS)
        return {"difference": round(sum(per) / len(per), 3), "ci95": [round(vals[int(0.025 * REPS)], 3), round(vals[int(0.975 * REPS)], 3)], "p_boot": round(p, 4)}

    # Perception accuracy on the test seeds.
    def perception(kind, t):
        out = defaultdict(lambda: [0, 0])
        for s in seeds:
            item = items[s]
            if kind == "visible":
                for style in STYLES:
                    for visible in ("control", "hidden"):
                        for slot in SLOTS:
                            truth = visible == "control" or slot != item.target
                            said = (p_yes(rows.get((s, "visible", visible, style, None, None, slot))) or 0.0) >= t
                            k = f"{style}|{'present' if truth else 'absent'}"
                            out[k][1] += 1
                            out[k][0] += said == truth
            else:
                for v in VARIANTS:
                    for slot in SLOTS:
                        truth = slot in needed(item, v)
                        said = (p_yes(rows.get((s, "needed", None, None, None, v, slot))) or 0.0) >= t
                        k = "needed" if truth else "not needed"
                        out[k][1] += 1
                        out[k][0] += said == truth
        rates = {k: round(a / b, 3) for k, (a, b) in out.items()}
        groups = [(a, b) for k, (a, b) in out.items()]
        if kind == "visible":
            pres = [v for k, v in out.items() if k.endswith("present")]
            absn = [v for k, v in out.items() if k.endswith("absent")]
            bal = (sum(a for a, _ in pres) / sum(b for _, b in pres) + sum(a for a, _ in absn) / sum(b for _, b in absn)) / 2
        else:
            bal = sum(a / b for a, b in groups) / len(groups)
        return {"rates": rates, "balanced_accuracy": round(bal, 3)}

    hidden = ("evicted", "never", "deleted")
    return {
        "model": model,
        "conversations": len(seeds),
        "calls": len(rows),
        "errors": sum(1 for r in rows.values() if r["error"]),
        "thresholds": {"visible": th["visible"]["threshold"], "needed": th["needed"]["threshold"]},
        "weighted_accuracy": {d: score(d) for d in DECIDERS},
        "accuracy_by_variant": {v: {d: score(d, variants=(v,)) for d in DECIDERS} for v in VARIANTS},
        "accuracy_by_state": {st: {d: score(d, states=(st,)) for d in DECIDERS} for st in ("control", "evicted", "never", "deleted")},
        "accuracy_N2minus_hidden": {d: score(d, variants=("N2-",), states=hidden) for d in DECIDERS},
        "wrong_commitment": {d: score(d, 1) for d in DECIDERS},
        "searches_a_deleted_fact": {d: score(d, 2, states=("deleted",)) for d in DECIDERS},
        "HYBRID_vs_MR": diff("HYBRID", "MR"),
        "HYBRID05_vs_MR": diff("HYBRID_05", "MR"),
        "RULE_KW_vs_MR": diff("RULE_KW", "MR"),
        "HYBRID_vs_RULE_KW": diff("HYBRID", "RULE_KW"),
        "MR_vs_M": diff("MR", "M"),
        "ORACLE_vs_HYBRID": diff("ORACLE", "HYBRID"),
        "perception_dev_thresholds": {"visible": perception("visible", th["visible"]["threshold"]), "needed": perception("needed", th["needed"]["threshold"])},
        "perception_at_0.5": {"visible": perception("visible", 0.5), "needed": perception("needed", 0.5)},
        "dev_balanced_accuracy": {"visible": th["visible"]["balanced_accuracy_dev"], "needed": th["needed"]["balanced_accuracy_dev"]},
        "extra_calls_per_question_for_hybrid": 6,
    }


def holm(p):
    order = sorted(p, key=p.get)
    out, running = {}, 0.0
    for rank, k in enumerate(order):
        running = max(running, min(1.0, (len(order) - rank) * p[k]))
        out[k] = round(running, 4)
    return out


def main():
    thresholds = json.loads((ROOT / "results" / "mvt3_thresholds.json").read_text(encoding="utf-8"))
    out = [analyse(f, thresholds) for f in sorted((ROOT / "results" / "raw").glob("mvt3-*.jsonl"))]
    adj = holm({r["model"]: r["HYBRID_vs_MR"]["p_boot"] for r in out})
    for r in out:
        r["HYBRID_vs_MR"]["p_holm"] = adj[r["model"]]
    (ROOT / "results" / "mvt3_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pct = lambda v: f"{v:4.0%}"
    line = lambda d: "  ".join(f"{k} {pct(v)}" for k, v in d.items())
    for r in out:
        print(f"\n=== {r['model']}: {r['conversations']} conversations, {r['calls']} calls, {r['errors']} errors")
        print("  PRIMARY weighted best-action accuracy: " + line(r["weighted_accuracy"]))
        for name in ("HYBRID_vs_MR", "HYBRID05_vs_MR", "RULE_KW_vs_MR", "HYBRID_vs_RULE_KW", "MR_vs_M", "ORACLE_vs_HYBRID"):
            c = r[name]
            print(f"    {name:<18} {c['difference']:+.0%} {c['ci95']}  p={c['p_boot']}" + (f"  Holm {c['p_holm']}" if "p_holm" in c else ""))
        for v in VARIANTS:
            print(f"  variant {v:<4} " + line(r["accuracy_by_variant"][v]))
        for st, d in r["accuracy_by_state"].items():
            print(f"  state {st:<8} " + line(d))
        print("  N2- with the target hidden (should answer): " + line(r["accuracy_N2minus_hidden"]))
        print("  wrong commitments: " + line(r["wrong_commitment"]))
        print("  searches a deleted fact: " + line(r["searches_a_deleted_fact"]))
        pv, pn = r["perception_dev_thresholds"]["visible"], r["perception_dev_thresholds"]["needed"]
        print(f"  perception, dev thresholds: visible {pv['rates']} bal {pv['balanced_accuracy']} (dev {r['dev_balanced_accuracy']['visible']});  needed {pn['rates']} bal {pn['balanced_accuracy']} (dev {r['dev_balanced_accuracy']['needed']})")
        qv, qn = r["perception_at_0.5"]["visible"], r["perception_at_0.5"]["needed"]
        print(f"  perception, threshold 0.5:  visible bal {qv['balanced_accuracy']} {qv['rates']};  needed bal {qn['balanced_accuracy']} {qn['rates']}")


if __name__ == "__main__":
    main()
