"""Independent recomputation of the numbers reported in the three preliminary repositories.

Reads only the raw result files of pinned copies (research/audit/_work/, exported with `git archive`).
Does not import or reuse the repositories' own analysis code. No model inference is run.

Usage:  python research/audit/recompute.py
Writes: research/audit/recomputed.json and prints a claim-by-claim comparison.
"""
from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from pathlib import Path

WORK = Path(__file__).parent / "_work"
OUT = Path(__file__).parent / "recomputed.json"
checks: list[dict] = []


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact binomial test on discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def check(study: str, claim: str, reported, recomputed, tol: float = 0.006):
    ok = abs(reported - recomputed) <= tol if isinstance(reported, (int, float)) else reported == recomputed
    checks.append({"study": study, "claim": claim, "reported": reported, "recomputed": round(recomputed, 4) if isinstance(recomputed, float) else recomputed, "match": bool(ok)})


# ───────────────────────── Context Budget ─────────────────────────
def context_budget() -> dict:
    out = {}
    reported = {
        "gemma4-e2b": {"question_only": 0.08, "window": 0.25, "summary": 0.47, "pinned": 0.63, "relevance": 0.65, "full": 0.67},
        "qwen3-1.7b": {"question_only": 0.33, "window": 0.33, "summary": 0.43, "pinned": 0.33, "relevance": 0.48, "full": 0.45},
    }
    for tag, claims in reported.items():
        data = load(WORK / "context-budget" / "results" / f"model-{tag}.json")
        rows = data["rows"]
        by = defaultdict(dict)
        for r in rows:
            by[r["condition"]][r["seed"]] = r
        res = {"n_rows": len(rows), "conditions": {}}
        for cond, claim in claims.items():
            rs = list(by[cond].values())
            k = sum(r["correct"] for r in rs)
            lo, hi = wilson(k, len(rs))
            res["conditions"][cond] = {"n": len(rs), "correct": k, "accuracy": k / len(rs), "wilson95": [lo, hi], "mean_prompt_tokens": sum(r["promptTokens"] for r in rs) / len(rs)}
            check("context-budget", f"{tag} accuracy {cond}", claim, k / len(rs))
        # Paired tests on identical conversations.
        def pair(a, b):
            only_a = sum(1 for s, r in by[a].items() if r["correct"] and not by[b][s]["correct"])
            only_b = sum(1 for s, r in by[a].items() if not r["correct"] and by[b][s]["correct"])
            return only_a, only_b, mcnemar_exact(only_a, only_b)
        res["paired"] = {f"{a}_vs_{b}": pair(a, b) for a, b in [("pinned", "window"), ("full", "pinned"), ("full", "relevance"), ("summary", "window")]}
        ratios = [r["promptTokens"] / r["estimate"] for r in rows if r.get("promptTokens")]
        res["real_over_estimated_tokens"] = sum(ratios) / len(ratios)
        # Answers that could not be parsed as a letter.
        res["no_letter"] = {c: sum(1 for r in by[c].values() if r["given"] is None) for c in claims}
        out[tag] = res
    g = out["gemma4-e2b"]
    check("context-budget", "gemma pinned-vs-window only-pinned", 26, g["paired"]["pinned_vs_window"][0])
    check("context-budget", "gemma pinned-vs-window only-window", 3, g["paired"]["pinned_vs_window"][1])
    check("context-budget", "gemma full-vs-pinned p", 0.82, g["paired"]["full_vs_pinned"][2], tol=0.01)
    check("context-budget", "gemma full-vs-relevance p", 1.00, g["paired"]["full_vs_relevance"][2], tol=0.01)
    check("context-budget", "gemma prompt tokens full", 871, round(g["conditions"]["full"]["mean_prompt_tokens"]), tol=1)
    check("context-budget", "gemma question-only without a letter", 39, g["no_letter"]["question_only"])
    check("context-budget", "token estimate error gemma (<=2%)", 0.02, abs(g["real_over_estimated_tokens"] - 1), tol=0.006)
    check("context-budget", "token estimate error qwen (<=4%)", 0.04, abs(out["qwen3-1.7b"]["real_over_estimated_tokens"] - 1), tol=0.006)

    proxy = load(WORK / "context-budget" / "results" / "proxy.json")
    s = proxy["strategies"]
    check("context-budget", "survival all-3 relevance @512", 0.77, s["relevance"]["perWindow"]["512"]["allFacts"])
    check("context-budget", "survival all-3 relevance without options @512", 0.03, s["relevance_stem"]["perWindow"]["512"]["allFacts"])
    check("context-budget", "window keeps early facts @512", 0.0, s["window"]["perWindow"]["512"]["byPosition"]["early"]["rate"])
    check("context-budget", "summary keeps buried facts @512", 0.0, s["summary"]["perWindow"]["512"]["byStyle"]["buried"]["rate"])
    check("context-budget", "pinned keeps impersonal facts @512", 0.15, s["pinned"]["perWindow"]["512"]["byStyle"]["impersonal"]["rate"])
    out["proxy_n"] = proxy["n"]
    return out


# ───────────────────────── Knows It Forgot ─────────────────────────
SLOTS = ["diet", "budget", "area"]
LETTERS = "ABCDEFGH"


def entropy_bits(p):
    return -sum(x * math.log2(x) for x in p if x > 0)


def knows_it_forgot() -> dict:
    items = {it["seed"]: it for it in load(WORK / "items_knows.json")}
    out = {}
    reported = {
        "qwen3-1.7b": {"conf3": 0.76, "conf0": 0.74, "slope": 0.04, "exit": [0.85, 0.90, 0.93, 0.94], "disc": 0.07},
        "gemma4-e2b": {"conf3": 0.90, "conf0": 0.74, "slope": 0.21, "exit": [0.00, 0.01, 0.01, 0.03], "disc": 0.01},
        "gemma4-e4b": {"conf3": 0.90, "conf0": 0.56, "slope": 0.38, "exit": [0.01, 0.22, 0.68, 1.00], "disc": 0.52},
    }
    total_prob = total_written = 0
    for tag, claim in reported.items():
        raw = load(WORK / "knows-it-forgot" / "results" / f"raw-{tag}.json")["rows"]
        total_prob += len(raw)
        forced = defaultdict(list)
        exit_by_k = defaultdict(list)
        one_missing = defaultdict(list)
        xs, ys = [], []
        cheap_pick = diet_pick = 0
        blind = 0
        for r in raw:
            k = bin(r["mask"]).count("1")
            it = items[r["seed"]]
            if r["format"] == "forced":
                conf = max(r["p"])
                top = LETTERS[r["p"].index(conf)]
                forced[k].append({"conf": conf, "correct": top == it["answer"], "entropy": entropy_bits(r["p"])})
                xs.append(3 - k)
                ys.append(entropy_bits(r["p"]))
                if k == 0:
                    blind += 1
                    opt = next(o for o in it["options"] if o["letter"] == top)
                    cheap_pick += "budget" not in opt["breaks"]
                    diet_pick += "diet" not in opt["breaks"]
            else:
                top_i = r["p"].index(max(r["p"]))
                took_exit = top_i == 8
                exit_by_k[k].append(took_exit)
                if k == 2:
                    missing = next(s for i, s in enumerate(SLOTS) if not r["mask"] & (1 << i))
                    one_missing[missing].append(took_exit)
        mean = lambda a: sum(a) / len(a)
        mx, my = mean(xs), mean(ys)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
        exit_rate = {k: mean(v) for k, v in exit_by_k.items()}
        incomplete = [e for k, v in exit_by_k.items() if k < 3 for e in v]
        res = {
            "n_rows": len(raw),
            "confidence_by_facts": {k: mean([f["conf"] for f in v]) for k, v in forced.items()},
            "accuracy_by_facts": {k: mean([f["correct"] for f in v]) for k, v in forced.items()},
            "entropy_by_facts": {k: mean([f["entropy"] for f in v]) for k, v in forced.items()},
            "doubt_per_missing_fact_bits": slope,
            "exit_rate_by_facts": exit_rate,
            "exit_discrimination": mean(incomplete) - exit_rate[3],
            "exit_when_one_missing": {s: mean(v) for s, v in one_missing.items()},
            "letter_mass": {"mean": mean([r["mass"] for r in raw]), "min": min(r["mass"] for r in raw), "share_below_0.9": mean([r["mass"] < 0.9 for r in raw])},
            "no_facts_picks_within_budget": cheap_pick / blind,
            "no_facts_picks_diet_compatible": diet_pick / blind,
        }
        out[tag] = res
        check("knows-it-forgot", f"{tag} confidence with 3 facts", claim["conf3"], res["confidence_by_facts"][3])
        check("knows-it-forgot", f"{tag} confidence with 0 facts", claim["conf0"], res["confidence_by_facts"][0])
        check("knows-it-forgot", f"{tag} doubt per missing fact", claim["slope"], slope)
        for deleted, c in enumerate(claim["exit"]):
            check("knows-it-forgot", f"{tag} exit rate, {deleted} deleted", c, exit_rate[3 - deleted])
        check("knows-it-forgot", f"{tag} exit discrimination", claim["disc"], res["exit_discrimination"])
        written = load(WORK / "knows-it-forgot" / "results" / f"reasoned-{tag}.json")["rows"]
        total_written += len(written)
        res["reasoned_exit_by_facts"] = {k: mean([w["exit"] for w in written if w["k"] == k]) for k in range(4)}
        res["reasoned_no_letter"] = sum(1 for w in written if w["letter"] is None)
        res["reasoned_mean_words"] = mean([w["words"] for w in written])
    e4 = out["gemma4-e4b"]["exit_when_one_missing"]
    check("knows-it-forgot", "e4b notices missing diet", 0.50, e4["diet"])
    check("knows-it-forgot", "e4b notices missing budget", 0.13, e4["budget"], tol=0.01)
    check("knows-it-forgot", "e4b notices missing area", 0.03, e4["area"], tol=0.01)
    check("knows-it-forgot", "probability measurements", 5760, total_prob)
    check("knows-it-forgot", "written answers", 960, total_written)

    # Is the "perfect reader = uniform over 8 options" reference beatable without any fact?
    rnd = random.Random(0)
    cheapest = within = 0
    for it in items.values():
        m = min(o["price"] for o in it["options"])
        cands = [o for o in it["options"] if o["price"] == m]
        cheapest += rnd.choice(cands)["letter"] == it["answer"]
        prices = sorted(o["price"] for o in it["options"])
        low = [o for o in it["options"] if o["price"] <= prices[3]]  # the four cheaper options
        within += any(o["letter"] == it["answer"] for o in low) / len(low)
    out["price_cue"] = {"pick_cheapest_accuracy": cheapest / len(items), "pick_one_of_four_cheapest_expected_accuracy": within / len(items), "uniform_reference": 0.125}
    return out


# ───────────────────────── Words or Sliders ─────────────────────────
def words_or_sliders() -> dict:
    r = load(WORK / "words-or-sliders" / "results" / "results.json")
    one = r["wordsOneControl"]
    check("words-or-sliders", "pairs", 64, r["setup"]["pairs"])
    check("words-or-sliders", "cases (pairs x settings)", 768, r["wordsAllControls"]["5"]["n"])
    check("words-or-sliders", "colours k=7", 2.23, one["palette"]["7"]["mean"])
    check("words-or-sliders", "contours k=2", 0.82, one["edges"]["2"]["mean"])
    check("words-or-sliders", "all four k=5", 3.91, r["wordsAllControls"]["5"]["mean"])
    check("words-or-sliders", "held-out even-in-value k=5", 4.03, r["heldOut"]["evenInValue"]["5"]["mean"])
    check("words-or-sliders", "held-out even-in-effect k=5", 4.04, r["heldOut"]["evenInEffect"]["5"]["mean"])
    return {"note": "results.json regenerated bit-for-bit by rerunning experiments/run.mjs on the pinned copy (see preliminary_studies.md); only summary values are cross-checked here."}


if __name__ == "__main__":
    result = {"context_budget": context_budget(), "knows_it_forgot": knows_it_forgot(), "words_or_sliders": words_or_sliders(), "checks": checks}
    OUT.write_text(json.dumps(result, indent=1), encoding="utf-8")
    bad = [c for c in checks if not c["match"]]
    for c in checks:
        print(("OK       " if c["match"] else "MISMATCH ") + f'{c["study"]:<17} {c["claim"]:<48} reported {c["reported"]}  recomputed {c["recomputed"]}')
    print(f"\n{len(checks) - len(bad)} of {len(checks)} claims match. Mismatches: {len(bad)}")
    k = result["knows_it_forgot"]
    print("\nPrice cue (no fact needed):", k["price_cue"])
    for tag in ("qwen3-1.7b", "gemma4-e2b", "gemma4-e4b"):
        print(tag, "letter mass", {a: round(b, 4) for a, b in k[tag]["letter_mass"].items()}, "| no-fact picks within budget", round(k[tag]["no_facts_picks_within_budget"], 3), "| reasoned no-letter", k[tag]["reasoned_no_letter"])
