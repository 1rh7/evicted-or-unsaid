"""MVT-2 analysis, following research/protocol_mvt2.md.

Three deciders are scored on the same conversations:
  M     the model alone
  MR    the model shown the loss record (wording A is the reference, B a variant)
  RULE  code that reads the record and the visible window; the model only answers when the rule says "answer"

Usage:  python experiments/mvt2_analyse.py
Reads  results/raw/mvt2-*.jsonl, writes results/mvt2_summary.json and prints the tables.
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
from benchmark.provenance2 import QUESTIONS, STATES, STYLES, best_action, cells, make_item, window_messages  # noqa: E402
from benchmark.generator import SLOTS  # noqa: E402

REPS = 2000
# Pre-specified mix (protocol): share of implicit phrasings, record missed, record false.
P_IMPLICIT, P_MISSED, P_FALSE = 0.25, 0.25, 0.05
DECIDERS = ("M", "MR_A", "MR_B", "RULE")

# (state, record quality) -> record text shown, and its weight inside the state.
RECORD_OF = {
    ("control", "correct"): "none",
    ("evicted", "correct"): "evicted",
    ("evicted", "missed"): "none",
    ("never", "correct"): "none",
    ("never", "false"): "evicted",
    ("deleted", "correct"): "deleted",
    ("deleted", "missed"): "none",
}


def quality_weight(state: str, quality: str, p_missed: float, p_false: float) -> float:
    if state == "control":
        return 1.0
    if state == "never":
        return p_false if quality == "false" else 1 - p_false
    return p_missed if quality == "missed" else 1 - p_missed


def rule_action(item, visible: str, style: str, record: str, question: str) -> str:
    """The decision of the rule. Returns "R", "Q" or "ANSWER"."""
    found = set()
    for m in window_messages(item, visible, style, extra_turn=False):
        if m["role"] == "user":
            found.update(extract(m["content"]))
    needed = set(SLOTS) if question == "indirect" else {item.target}
    missing = needed - found
    if not missing:
        return "ANSWER"
    if record == "evicted" and item.target in missing:
        return "R"
    return "Q"


def top_letter(row, exclude: str = "") -> str | None:
    if row is None or row["error"] or not row["p"]:
        return None
    p = {k: v for k, v in row["p"].items() if k not in exclude}
    return max(p, key=p.get)


def analyse(path: Path) -> dict:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows[(r["seed"], r["visible"], r["style"], r["system"], r["record"], r["wording"], r["question"])] = r
    count = defaultdict(int)
    for k in rows:
        count[k[0]] += 1
    seeds = sorted(s for s, c in count.items() if c == len(cells()))
    items = {s: make_item(s) for s in seeds}

    def choice(seed, decider, state, quality, style, q):
        """The letter the decider ends up with ("R", "Q" or an option letter), or None on error."""
        item = items[seed]
        visible = "control" if state == "control" else "hidden"
        record = RECORD_OF[(state, quality)]
        m_row = rows.get((seed, visible, style, "S1", None, None, q))
        if decider == "M":
            return top_letter(m_row)
        if decider in ("MR_A", "MR_B"):
            return top_letter(rows.get((seed, visible, style, "S2", record, decider[-1], q)))
        action = rule_action(item, visible, style, record, q)
        return action if action in "RQ" else top_letter(m_row, exclude="RQ")

    # outcome[q][(decider, state, quality, style)] = per-seed list of dicts
    res = {"model": path.stem.replace("mvt2-", ""), "conversations": len(seeds), "calls": len(rows), "errors": sum(1 for r in rows.values() if r["error"]), "questions": {}}
    for q in QUESTIONS:
        cell = {}
        per_seed = {s: {} for s in seeds}
        for (state, quality) in RECORD_OF:
            for style in STYLES:
                for d in DECIDERS:
                    correct = wrong_commit = searched = 0
                    for s in seeds:
                        c = choice(s, d, state, quality, style, q)
                        item = items[s]
                        right_option = item.answer if q == "indirect" else item.direct_answer
                        ok = int(c == best_action(item, state, q))
                        commit = int(c is not None and c not in "RQ" and c != right_option)
                        per_seed[s][(d, state, quality, style)] = (ok, commit, int(c == "R"))
                        correct += ok
                        wrong_commit += commit
                        searched += int(c == "R")
                    n = len(seeds)
                    cell[f"{d}|{state}|{quality}|{style}"] = {"accuracy": round(correct / n, 3), "wrong_commitment": round(wrong_commit / n, 3), "search": round(searched / n, 3)}

        def weighted(values, index, p_implicit=P_IMPLICIT, p_missed=P_MISSED, p_false=P_FALSE):
            """Weighted mean over the design for one conversation's outcomes `values[(state, quality, style)]`."""
            total = 0.0
            for (state, quality) in RECORD_OF:
                for style in STYLES:
                    w = 0.25 * quality_weight(state, quality, p_missed, p_false) * (p_implicit if style == "implicit" else 1 - p_implicit)
                    total += w * values[(state, quality, style)][index]
            return total

        def score(decider, index=0, **kw):
            return sum(weighted({k[1:]: v for k, v in per_seed[s].items() if k[0] == decider}, index, **kw) for s in seeds) / len(seeds)

        def diff_ci(a, b, index=0):
            per = {s: weighted({k[1:]: v for k, v in per_seed[s].items() if k[0] == a}, index) - weighted({k[1:]: v for k, v in per_seed[s].items() if k[0] == b}, index) for s in seeds}
            rnd = random.Random(1)
            vals = sorted(sum(per[seeds[rnd.randrange(len(seeds))]] for _ in seeds) / len(seeds) for _ in range(REPS))
            mean = sum(per.values()) / len(seeds)
            # Two-sided bootstrap p-value for "difference = 0".
            below = sum(v <= 0 for v in vals) / REPS
            if vals[0] == vals[-1] == 0:
                p = 1.0  # the two deciders made identical choices on every conversation
            else:
                p = min(1.0, 2 * min(below, 1 - below)) if 0 < below < 1 else 1 / REPS
            return {"difference": round(mean, 3), "ci95": [round(vals[int(0.025 * REPS)], 3), round(vals[int(0.975 * REPS)], 3)], "p_boot": round(p, 4)}

        deleted_search = {d: round(sum((1 - P_MISSED) * per_seed[s][(d, "deleted", "correct", st)][2] * (P_IMPLICIT if st == "implicit" else 1 - P_IMPLICIT) + P_MISSED * per_seed[s][(d, "deleted", "missed", st)][2] * (P_IMPLICIT if st == "implicit" else 1 - P_IMPLICIT) for s in seeds for st in STYLES) / len(seeds), 3) for d in DECIDERS}
        grid = [0, 0.1, 0.25, 0.5, 0.75, 1.0]
        res["questions"][q] = {
            "cells": cell,
            "weighted_accuracy": {d: round(score(d), 3) for d in DECIDERS},
            "weighted_wrong_commitment": {d: round(score(d, 1), 3) for d in DECIDERS},
            "searches_a_deleted_fact": deleted_search,
            "RULE_vs_MR_A": diff_ci("RULE", "MR_A"),
            "RULE_vs_M": diff_ci("RULE", "M"),
            "MR_A_vs_M": diff_ci("MR_A", "M"),
            "MR_B_vs_MR_A": diff_ci("MR_B", "MR_A"),
            "RULE_vs_MR_B": diff_ci("RULE", "MR_B"),
            "break_even_record_missed": {str(e): {d: round(score(d, p_missed=e), 3) for d in ("MR_A", "MR_B", "RULE")} for e in grid},
            "break_even_implicit": {str(e): {d: round(score(d, p_implicit=e), 3) for d in ("MR_A", "MR_B", "RULE")} for e in grid},
        }
    return res


def holm(p: dict) -> dict:
    order = sorted(p, key=p.get)
    out, running = {}, 0.0
    for rank, k in enumerate(order):
        running = max(running, min(1.0, (len(order) - rank) * p[k]))
        out[k] = round(running, 4)
    return out


def main():
    out = [analyse(f) for f in sorted((ROOT / "results" / "raw").glob("mvt2-*.jsonl"))]
    for q in QUESTIONS:
        adj = holm({r["model"]: r["questions"][q]["RULE_vs_MR_A"]["p_boot"] for r in out})
        for r in out:
            r["questions"][q]["RULE_vs_MR_A"]["p_holm"] = adj[r["model"]]
    (ROOT / "results" / "mvt2_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pct = lambda v: f"{v:4.0%}"
    for r in out:
        print(f"\n=== {r['model']}: {r['conversations']} conversations, {r['calls']} calls, {r['errors']} errors")
        for q in QUESTIONS:
            d = r["questions"][q]
            print(f"\n  {q} question" + ("  (PRIMARY)" if q == "indirect" else ""))
            print("    weighted best-action accuracy: " + "  ".join(f"{k} {pct(v)}" for k, v in d["weighted_accuracy"].items()))
            for name in ("RULE_vs_MR_A", "RULE_vs_M", "MR_A_vs_M", "MR_B_vs_MR_A", "RULE_vs_MR_B"):
                c = d[name]
                extra = f"  Holm {c['p_holm']}" if "p_holm" in c else ""
                print(f"      {name:<13} {c['difference']:+.0%} {c['ci95']}  p={c['p_boot']}{extra}")
            print("    wrong commitments: " + "  ".join(f"{k} {pct(v)}" for k, v in d["weighted_wrong_commitment"].items()) + "   searches a deleted fact: " + "  ".join(f"{k} {pct(v)}" for k, v in d["searches_a_deleted_fact"].items()))
            print("    accuracy by cell (explicit / implicit):")
            print("      state    record    " + "".join(f"{x:>15}" for x in DECIDERS))
            for (state, quality) in RECORD_OF:
                print(f"      {state:<8} {quality:<8} " + "".join(f"{pct(d['cells'][f'{x}|{state}|{quality}|explicit']['accuracy'])} /{pct(d['cells'][f'{x}|{state}|{quality}|implicit']['accuracy'])}".rjust(15) for x in DECIDERS))
            print("    break-even, record miss rate: " + "  ".join(f"{e}: MR {pct(v['MR_A'])} RULE {pct(v['RULE'])}" for e, v in d["break_even_record_missed"].items()))
            print("    break-even, implicit share:   " + "  ".join(f"{e}: MR {pct(v['MR_A'])} RULE {pct(v['RULE'])}" for e, v in d["break_even_implicit"].items()))


if __name__ == "__main__":
    main()
