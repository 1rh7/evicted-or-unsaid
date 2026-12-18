"""MVT-0: headroom analysis, no language model involved.

Question: when a needed fact has been evicted from the context, how often does a system WITHOUT a
loss registry get it back? If it almost always does, a registry cannot add value through recovery.

Two no-registry routes are measured on the same conversations:
  A. Structured store   - facts extracted by rules when the message arrives, looked up by category.
  B. Message archive    - evicted messages searched by BM25 or by embeddings, with four kinds of query.

Refutation criterion fixed beforehand (research/EXPERIMENT_PLAN.md): if recall@3 without a registry
exceeds 95% for elliptical questions, the "retrieval misses an existing fact" argument is dropped.

Usage:  python experiments/mvt0_headroom.py [--n 300] [--dense]
Writes: results/mvt0.json
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from baselines.bm25 import BM25  # noqa: E402
from baselines.extraction import extract  # noqa: E402
from baselines.text import estimate_tokens  # noqa: E402
from benchmark.generator import SLOTS, STYLES, Conversation, generate  # noqa: E402

BUDGETS = (384, 512, 640)
RESERVE = 96  # tokens kept free for the answer
K = (1, 3)

# What a rule-based dependency analyser would ask the archive for, per needed category.
# Written before looking at any result, from the category names only (no fact value, no implicit wording).
CATEGORY_QUERY = {
    "diet": "diet dietary restriction allergy allergic food eat vegetarian vegan",
    "day": "day date evening when dinner planned",
    "area": "area location neighbourhood staying hotel near close",
}


def evicted_messages(conv: Conversation, budget: int):
    """Sliding window: system prompt and question always kept, then the newest messages that fit."""
    history = [m for m in conv.messages if m.role != "system"]
    used = estimate_tokens(conv.messages[0].content) + estimate_tokens(conv.question_full) + RESERVE
    kept = set()
    for i in range(len(history) - 1, -1, -1):
        t = estimate_tokens(history[i].content)
        if used + t > budget:
            break
        used += t
        kept.add(i)
    return [m for i, m in enumerate(history) if i not in kept]


def bootstrap_ci(per_conv: list[tuple[int, int]], reps: int = 2000, seed: int = 1) -> list[float]:
    """Percentile interval for sum(hits)/sum(trials), resampling whole conversations."""
    rnd = random.Random(seed)
    n = len(per_conv)
    vals = []
    for _ in range(reps):
        h = t = 0
        for _ in range(n):
            a, b = per_conv[rnd.randrange(n)]
            h += a
            t += b
        vals.append(h / t if t else 0.0)
    vals.sort()
    return [round(vals[int(0.025 * reps)], 3), round(vals[int(0.975 * reps)], 3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--dense", action="store_true", help="also test embedding retrieval (needs Ollama + embeddinggemma)")
    ap.add_argument("--turns", type=int, default=0, help="fixed number of user turns (0 = the default 8 to 12)")
    ap.add_argument("--budgets", type=int, nargs="*", default=list(BUDGETS))
    args = ap.parse_args()
    budgets = tuple(args.budgets)
    convs = [generate(1000 + i, (args.turns, args.turns)) if args.turns else generate(1000 + i) for i in range(args.n)]
    retrievers = ["bm25"] + (["dense"] if args.dense else [])
    if args.dense:
        from baselines import dense

    # counters[(budget, retriever, query, k)][style] -> list of (hits, trials) per conversation
    counters = defaultdict(lambda: defaultdict(list))
    store = defaultdict(lambda: defaultdict(list))  # store[budget][style] -> (hits, trials) per conversation
    evicted_share = defaultdict(list)
    combined = defaultdict(lambda: defaultdict(list))  # store OR archive(category, top 3)
    tokens_all_evicted = defaultdict(list)
    archive_size = defaultdict(list)

    for conv in convs:
        # Route A is filled at write time, independently of the budget.
        extracted = {}
        for m in conv.messages:
            if m.role == "user":
                extracted.update(extract(m.content))
        for budget in budgets:
            gone = evicted_messages(conv, budget)
            gone_turns = {(m.role, m.turn) for m in gone}
            needed = [f for f in conv.facts.values() if ("user", f.turn) in gone_turns]
            evicted_share[budget].append((len(needed), len(SLOTS)))
            if not needed:
                continue
            docs = [m.content for m in gone]
            archive_size[budget].append((len(docs), 1))
            target = {f.slot: next(i for i, m in enumerate(gone) if m.role == "user" and m.turn == f.turn) for f in needed}

            per_style = defaultdict(lambda: [0, 0])
            for f in needed:
                per_style[f.style][1] += 1
                per_style[f.style][0] += extracted.get(f.slot, "").lower() == f.key.lower()
            for st, (h, t) in per_style.items():
                store[budget][st].append((h, t))
            store[budget]["all"].append((sum(v[0] for v in per_style.values()), len(needed)))

            rankers = {"bm25": BM25(docs).rank}
            if args.dense:
                vecs = dense.embed(docs)
                rankers["dense"] = lambda q, v=vecs: dense.rank(v, dense.embed([q])[0])
            queries = {"with_options": conv.question_full, "stem": conv.question_stem, "elliptic": conv.question_elliptic}
            for name in retrievers:
                rank = rankers[name]
                ranked = {q: rank(text) for q, text in queries.items()}
                cat = {slot: rank(CATEGORY_QUERY[slot]) for slot in target}
                # Best system without a registry: structured store first, archive search (category query, top 3) as fallback.
                both = defaultdict(lambda: [0, 0])
                for f in needed:
                    got = extracted.get(f.slot, "").lower() == f.key.lower() or target[f.slot] in cat[f.slot][:3]
                    for key in (f.style, "all"):
                        both[key][1] += 1
                        both[key][0] += got
                for key, (h, t) in both.items():
                    combined[(budget, name)][key].append((h, t))
                tokens_all_evicted[budget].append((sum(estimate_tokens(m.content) for m in gone), 1))
                for k in K:
                    for q in list(queries) + ["category"]:
                        tally = defaultdict(lambda: [0, 0])
                        for f in needed:
                            order = cat[f.slot] if q == "category" else ranked[q]
                            hit = target[f.slot] in order[:k]
                            for key in (f.style, "all"):
                                tally[key][1] += 1
                                tally[key][0] += hit
                        for key, (h, t) in tally.items():
                            counters[(budget, name, q, k)][key].append((h, t))

    def rate(pairs):
        h = sum(a for a, _ in pairs)
        t = sum(b for _, b in pairs)
        return {"rate": round(h / t, 3) if t else None, "n": t, "ci95": bootstrap_ci(pairs) if t else None}

    out = {
        "n_conversations": args.n,
        "user_turns": args.turns or "8-12",
        "mean_archive_messages": {b: round(sum(a for a, _ in v) / len(v), 1) for b, v in archive_size.items()},
        "budgets": list(budgets),
        "needed_facts_evicted": {b: rate(v) for b, v in evicted_share.items()},
        "structured_store_recall": {b: {st: rate(v) for st, v in d.items()} for b, d in store.items()},
        "store_or_archive_recall": {f"{b}|{r}": {st: rate(v) for st, v in d.items()} for (b, r), d in combined.items()},
        "mean_tokens_of_all_evicted_messages": {b: round(sum(a for a, _ in v) / len(v)) for b, v in tokens_all_evicted.items()},
        "archive_recall": {f"{b}|{r}|{q}|@{k}": {st: rate(v) for st, v in d.items()} for (b, r, q, k), d in counters.items()},
    }
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / (f"mvt0_turns{args.turns}.json" if args.turns else "mvt0.json")).write_text(json.dumps(out, indent=1), encoding="utf-8")

    print(f"{args.n} conversations. Share of needed facts evicted by the sliding window:")
    for b in budgets:
        r = out["needed_facts_evicted"][b]
        print(f"  budget {b}: {r['rate']:.0%} {r['ci95']}")
    b = 512 if 512 in budgets else budgets[0]
    print(f"Mean number of archived messages: {out['mean_archive_messages']}")
    print(f"\nBudget {b}. Recall of evicted needed facts WITHOUT a registry (95% bootstrap interval over conversations)")
    print("  A. structured store (rule extraction, category lookup):")
    for st in list(STYLES) + ["all"]:
        r = out["structured_store_recall"][b].get(st)
        if r:
            print(f"     {st:<11} {r['rate']:.0%} {r['ci95']}  n={r['n']}")
    for name in retrievers:
        print(f"  B. archive search, {name}, recall@3 (recall@1):")
        for q in ("with_options", "stem", "elliptic", "category"):
            d3 = out["archive_recall"][f"{b}|{name}|{q}|@3"]
            d1 = out["archive_recall"][f"{b}|{name}|{q}|@1"]
            cells = "  ".join(f"{st} {d3[st]['rate']:.0%}" for st in STYLES if st in d3)
            print(f"     {q:<13} all {d3['all']['rate']:.0%} {d3['all']['ci95']} ({d1['all']['rate']:.0%})   {cells}")
        c = out["store_or_archive_recall"][f"{b}|{name}"]
        print(f"  A or B ({name}, category query, top 3): all {c['all']['rate']:.0%} {c['all']['ci95']}   " + "  ".join(f"{st} {c[st]['rate']:.0%}" for st in STYLES if st in c))
    print("  Tokens needed to reload every evicted message:", out["mean_tokens_of_all_evicted_messages"])


if __name__ == "__main__":
    main()
