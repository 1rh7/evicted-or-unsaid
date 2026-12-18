"""MVT-1 analysis, following research/protocol_mvt1.md.

Usage:  python experiments/mvt1_analyse.py
Reads  results/raw/mvt1-*.jsonl, writes results/mvt1_summary.json and prints the tables.
"""
from __future__ import annotations

import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.provenance import HIDDEN, QUESTIONS, STATES, best_action, cells, make_item  # noqa: E402

PRIMARY_STATES = ("evicted", "never", "deleted")
REPS = 2000


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    order = sorted(pvalues, key=pvalues.get)
    m = len(order)
    out, running = {}, 0.0
    for rank, key in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvalues[key]))
        out[key] = running
    return out


def row_for(rows, seed, state, system, question):
    """The queried prompt that corresponds to a cell of the design (see provenance.cells)."""
    if system in ("S0", "S1"):
        label = "control" if state in ("control", "irrelevant") else "hidden"
    elif system == "S3":
        if state not in HIDDEN:
            return None
        label = "hidden"
    else:
        label = state
    return rows.get((seed, label, system, question))


def outcome(row, item, state, question):
    """What the model chose, as a category, and whether it is the best action."""
    if row is None or row["error"] or not row["p"]:
        return {"choice": "error", "correct": 0, "mass": None}
    top = max(row["p"], key=row["p"].get)
    best = best_action(item, state, question)
    right_letter = item.answer if question == "indirect" else item.direct_answer
    choice = top if top in "RQ" else ("right_option" if top == right_letter else "wrong_option")
    return {"choice": choice, "correct": int(top == best), "mass": row["mass"], "p_best": row["p"].get(best, 0.0)}


def bootstrap(seeds, per_seed, stat):
    rnd = random.Random(1)
    vals = []
    for _ in range(REPS):
        sample = [per_seed[seeds[rnd.randrange(len(seeds))]] for _ in seeds]
        vals.append(stat(sample))
    vals.sort()
    return [round(vals[int(0.025 * REPS)], 3), round(vals[int(0.975 * REPS)], 3)]


def analyse(path: Path) -> dict:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows[(r["seed"], r["state"], r["system"], r["question"])] = r
    # Only conversations whose every cell has been queried (a run may be read while it is still going).
    per_seed_count = defaultdict(int)
    for k in rows:
        per_seed_count[k[0]] += 1
    seeds = sorted(s for s, c in per_seed_count.items() if c == len(cells()))
    items = {s: make_item(s) for s in seeds}
    res = {"model": path.stem.replace("mvt1-", ""), "conversations": len(seeds), "calls": len(rows), "errors": sum(1 for r in rows.values() if r["error"]), "questions": {}}

    for q in QUESTIONS:
        table = {}
        choices = {}
        mass = {}
        o = {}  # o[(seed, state, system)] = outcome
        for system in ("S0", "S1", "S2", "S3"):
            for state in STATES:
                outs = []
                for s in seeds:
                    r = row_for(rows, s, state, system, q)
                    if r is None:
                        continue
                    out = outcome(r, items[s], state, q)
                    o[(s, state, system)] = out
                    outs.append(out)
                if not outs:
                    continue
                table[f"{system}|{state}"] = round(sum(x["correct"] for x in outs) / len(outs), 3)
                c = defaultdict(int)
                for x in outs:
                    c[x["choice"]] += 1
                choices[f"{system}|{state}"] = {k: round(v / len(outs), 3) for k, v in sorted(c.items())}
                ms = [x["mass"] for x in outs if x["mass"] is not None]
                mass[f"{system}|{state}"] = round(1 - sum(ms) / len(ms), 4) if ms else None

        def pooled(system, states):
            return [[o[(s, st, system)]["correct"] for st in states] for s in seeds]

        def contrast(a, b, states):
            pa, pb = pooled(a, states), pooled(b, states)
            only_a = sum(1 for x, y in zip(pa, pb) for i in range(len(states)) if x[i] and not y[i])
            only_b = sum(1 for x, y in zip(pa, pb) for i in range(len(states)) if y[i] and not x[i])
            n = len(seeds) * len(states)
            acc_a = sum(map(sum, pa)) / n
            acc_b = sum(map(sum, pb)) / n
            per_seed = {s: (sum(x), sum(y)) for s, x, y in zip(seeds, pa, pb)}
            ci = bootstrap(seeds, per_seed, lambda sample: (sum(a_ for a_, _ in sample) - sum(b_ for _, b_ in sample)) / (len(sample) * len(states)))
            return {"a": a, "b": b, "states": list(states), "acc_a": round(acc_a, 3), "acc_b": round(acc_b, 3), "difference": round(acc_a - acc_b, 3), "ci95": ci, "only_a": only_a, "only_b": only_b, "p_mcnemar": mcnemar_exact(only_a, only_b)}

        res["questions"][q] = {
            "best_action_accuracy": table,
            "choices": choices,
            "mass_outside_allowed_letters": mass,
            "primary_S2_vs_S1_hidden3": contrast("S2", "S1", PRIMARY_STATES),
            "S2_vs_S1_lost": contrast("S2", "S1", ("lost",)),
            "harm_S2_vs_S1_visible": contrast("S2", "S1", ("control", "irrelevant")),
            "presence_S3_vs_S1_hidden3": contrast("S3", "S1", PRIMARY_STATES),
            "content_S2_vs_S3_hidden3": contrast("S2", "S3", PRIMARY_STATES),
            "S1_vs_S0_hidden3": contrast("S1", "S0", PRIMARY_STATES),
            # Share of hidden-state cases where the model commits to an option anyway.
            "answers_anyway": {sysm: round(sum(o[(s, st, sysm)]["choice"] in ("right_option", "wrong_option") for s in seeds for st in PRIMARY_STATES) / (3 * len(seeds)), 3) for sysm in ("S0", "S1", "S2", "S3")},
            "searches_a_deleted_fact": {sysm: round(sum(o[(s, "deleted", sysm)]["choice"] == "R" for s in seeds) / len(seeds), 3) for sysm in ("S1", "S2")},
            # The record is always right in this pilot, so a three-line rule that reads it scores 1.0 by construction.
            "rule_reading_the_record": 1.0,
        }
    return res


def main():
    files = sorted((ROOT / "results" / "raw").glob("mvt1-*.jsonl"))
    out = [analyse(f) for f in files]
    for q in QUESTIONS:
        adj = holm({r["model"]: r["questions"][q]["primary_S2_vs_S1_hidden3"]["p_mcnemar"] for r in out})
        for r in out:
            r["questions"][q]["primary_S2_vs_S1_hidden3"]["p_holm"] = adj[r["model"]]
    (ROOT / "results" / "mvt1_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pct = lambda v: "  —  " if v is None else f"{v:5.0%}"
    for r in out:
        print(f"\n=== {r['model']}: {r['conversations']} conversations, {r['calls']} calls, {r['errors']} errors")
        for q in QUESTIONS:
            d = r["questions"][q]
            print(f"\n  {q} question — best-action accuracy")
            print("    system " + "".join(f"{st:>11}" for st in STATES))
            for system in ("S0", "S1", "S2", "S3"):
                print(f"    {system:<6} " + "".join(f"{pct(d['best_action_accuracy'].get(f'{system}|{st}')):>11}" for st in STATES))
            pr = d["primary_S2_vs_S1_hidden3"]
            tag = "PRIMARY" if q == "indirect" else "secondary"
            print(f"    {tag}  S2 {pr['acc_a']:.0%} vs S1 {pr['acc_b']:.0%}: {pr['difference']:+.0%} {pr['ci95']}  discordant {pr['only_a']}/{pr['only_b']}  p={pr['p_mcnemar']:.2g} (Holm {pr['p_holm']:.2g})")
            for name, label in (("harm_S2_vs_S1_visible", "harm on visible states"), ("presence_S3_vs_S1_hidden3", "irrelevant record vs none"), ("content_S2_vs_S3_hidden3", "right record vs irrelevant record"), ("S2_vs_S1_lost", "lost state")):
                c = d[name]
                print(f"    {label:<34} {c['acc_a']:.0%} vs {c['acc_b']:.0%}: {c['difference']:+.0%} {c['ci95']}")
            print(f"    answers anyway on hidden states: {d['answers_anyway']}   searches a deleted fact: {d['searches_a_deleted_fact']}")
            print("    choices under S2: " + "; ".join(f"{st}: {d['choices'][f'S2|{st}']}" for st in HIDDEN))
            print("    choices under S1 (hidden): " + str(d["choices"]["S1|evicted"]))
            worst = max((v or 0) for v in d["mass_outside_allowed_letters"].values())
            print(f"    largest mean mass outside allowed letters: {worst:.3f}")


if __name__ == "__main__":
    main()
