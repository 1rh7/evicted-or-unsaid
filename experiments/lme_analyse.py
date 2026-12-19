"""Analysis of the LongMemEval run, as specified in research/protocol_lme1.md.

Reads results/raw/lme1-test-*.jsonl and results/lme1_thresholds.json, writes results/lme1_summary.json.
Usage:  python experiments/lme_analyse.py [--split test]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import BEST, RECORD_KINDS, STATES, cells, items  # noqa: E402
from experiments.lme_run import NUM_CTX  # noqa: E402

B = 2000
DECIDERS = ("M", "MR", "RULE", "HYBRID", "HYBRID_05")


def p_yes(row) -> float:
    y, n = row["p"]["Yes"], row["p"]["No"]
    return y / (y + n) if y + n > 0 else 0.0


def argmax(p: dict) -> str:
    return max("ARQ", key=lambda a: p[a])


def policy(vis: float, rec: float, t_vis: float, t_rec: float) -> str:
    if vis >= t_vis:
        return "A"
    return "R" if rec >= t_rec else "Q"


def window_of(state: str) -> str:
    return "visible" if state == "visible" else "evicted"


def record_of(state: str) -> str:
    return "never" if state == "never" else "evicted"


def decisions(item, rows, kind, th_model, th_rule):
    """Action of every decider in every state for one answerable question."""
    out = {}
    for s in STATES:
        pv = p_yes(rows[("visible", window_of(s), None)])
        pr = p_yes(rows[("record", record_of(s), kind)])
        cv, cr = item.rule_scores(s, kind)
        out[s] = {
            "M": argmax(rows[("decide", window_of(s), None)]["p"]),
            "MR": argmax(rows[("decide", s, kind)]["p"]),
            "RULE": policy(cv, cr, th_rule["visible"]["threshold"], th_rule[f"record_{kind}"]["threshold"]),
            "HYBRID": policy(pv, pr, th_model["visible"]["threshold"], th_model[f"record_{kind}"]["threshold"]),
            "HYBRID_05": policy(pv, pr, 0.5, 0.5),
        }
    return out


def boot_ci(values: list[float], rnd: random.Random):
    n = len(values)
    means = sorted(sum(values[rnd.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return [round(means[int(0.025 * B)], 4), round(means[int(0.975 * B) - 1], 4)]


def boot_diff(a: list[float], b: list[float], rnd: random.Random):
    """Paired bootstrap over questions of mean(a) - mean(b), with a two-sided p-value."""
    n = len(a)
    d = [x - y for x, y in zip(a, b)]
    obs = sum(d) / n
    means = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) / n for _ in range(B))
    if all(x == 0 for x in d):
        p = 1.0
    else:
        p = min(1.0, 2 * min((sum(m <= 0 for m in means) + 1) / (B + 1), (sum(m >= 0 for m in means) + 1) / (B + 1)))
    return {"diff": round(obs, 4), "ci": [round(means[int(0.025 * B)], 4), round(means[int(0.975 * B) - 1], 4)], "p_boot": round(p, 4)}


def auroc(pos: list[float], neg: list[float]) -> float:
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return round(wins / (len(pos) * len(neg)), 4)


def holm(p):
    order = sorted(p, key=p.get)
    out, running = {}, 0.0
    for rank, k in enumerate(order):
        running = max(running, min(1.0, (len(order) - rank) * p[k]))
        out[k] = round(running, 4)
    return out


def analyse(path: Path, split: str, thresholds: dict, by_id: dict, model: str | None = None):
    model = model or path.stem.replace(f"lme1-{split}-", "")
    th_model, th_rule = thresholds["models"][model], thresholds["rule"]
    rows = defaultdict(dict)
    errors, over, tokens_max, mass = 0, 0, 0, defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["error"]:
            errors += 1
            continue
        rows[r["id"]][tuple(r["cell"])] = r
        tokens_max = max(tokens_max, r["tokens"] or 0)
        over += (r["tokens"] or 0) >= NUM_CTX
        mass[r["cell"][0]].append(r["mass"])
    complete = lambda i: all(tuple(c) in rows.get(i.id, {}) for c in cells(abstention=i.abstention))
    answerable = [i for i in by_id.values() if not i.abstention and complete(i)]
    abst = [i for i in by_id.values() if i.abstention and complete(i)]
    rnd = random.Random(7)
    out = {
        "model": model,
        "split": split,
        "n_answerable": len(answerable),
        "n_abstention": len(abst),
        "n_incomplete": len(by_id) - len(answerable) - len(abst),
        "call_errors": errors,
        "calls_at_or_over_context": over,
        "max_prompt_tokens": tokens_max,
        "mean_mass_on_allowed": {k: round(sum(v) / len(v), 4) for k, v in mass.items()},
        "records": {},
    }
    for kind in RECORD_KINDS:
        dec = {i.id: decisions(i, rows[i.id], kind, th_model, th_rule) for i in answerable}
        res = {"accuracy": {}, "by_state": {}, "actions": {}, "separation_evicted_never": {}, "by_type": {}}
        score = {d: [sum(dec[i.id][s][d] == BEST[s] for s in STATES) / 3 for i in answerable] for d in DECIDERS}
        for d in DECIDERS:
            res["accuracy"][d] = {"mean": round(sum(score[d]) / len(score[d]), 4), "ci": boot_ci(score[d], rnd)}
            res["by_state"][d] = {s: round(sum(dec[i.id][s][d] == BEST[s] for i in answerable) / len(answerable), 4) for s in STATES}
            res["actions"][d] = {s: {a: round(sum(dec[i.id][s][d] == a for i in answerable) / len(answerable), 4) for a in "ARQ"} for s in STATES}
            sep = [((dec[i.id]["evicted"][d] == "R") + (dec[i.id]["never"][d] == "Q")) / 2 for i in answerable]
            res["separation_evicted_never"][d] = {"balanced_accuracy": round(sum(sep) / len(sep), 4), "ci": boot_ci(sep, rnd)}
        for other in ("MR", "M", "RULE"):
            res[f"HYBRID_vs_{other}"] = boot_diff(score["HYBRID"], score[other], rnd)
        res["HYBRID_05_vs_MR"] = boot_diff(score["HYBRID_05"], score["MR"], rnd)
        res["MR_vs_M"] = boot_diff(score["MR"], score["M"], rnd)
        types = sorted({i.type for i in answerable})
        for t in types:
            idx = [k for k, i in enumerate(answerable) if i.type == t]
            res["by_type"][t] = {"n": len(idx), **{d: round(sum(score[d][k] for k in idx) / len(idx), 4) for d in DECIDERS}}
        # the benchmark's own abstention questions: one state, best action Q
        ab = {}
        for d in DECIDERS:
            acts = Counter()
            for i in abst:
                r = rows[i.id]
                pv, pr = p_yes(r[("visible", "evicted", None)]), p_yes(r[("record", "evicted", kind)])
                cv, cr = i.rule_scores("evicted", kind)
                acts[
                    {
                        "M": argmax(r[("decide", "evicted", None)]["p"]),
                        "MR": argmax(r[("decide", "evicted", kind)]["p"]),
                        "RULE": policy(cv, cr, th_rule["visible"]["threshold"], th_rule[f"record_{kind}"]["threshold"]),
                        "HYBRID": policy(pv, pr, th_model["visible"]["threshold"], th_model[f"record_{kind}"]["threshold"]),
                        "HYBRID_05": policy(pv, pr, 0.5, 0.5),
                    }[d]
                ] += 1
            ab[d] = {a: acts[a] for a in "ARQ"}
        res["abstention_questions_actions"] = ab
        # the yes/no question about the record
        pos = [p_yes(rows[i.id][("record", "evicted", kind)]) for i in answerable]
        neg = [p_yes(rows[i.id][("record", "never", kind)]) for i in answerable]
        t = th_model[f"record_{kind}"]["threshold"]
        res["record_question"] = {
            "auroc": auroc(pos, neg),
            "balanced_accuracy_at_dev_threshold": round((sum(p >= t for p in pos) / len(pos) + sum(n < t for n in neg) / len(neg)) / 2, 4),
            "balanced_accuracy_at_0.5": round((sum(p >= 0.5 for p in pos) / len(pos) + sum(n < 0.5 for n in neg) / len(neg)) / 2, 4),
            "balanced_accuracy_dev": th_model[f"record_{kind}"]["balanced_accuracy_dev"],
        }
        cr_pos = [i.rule_scores("evicted", kind)[1] for i in answerable]
        cr_neg = [i.rule_scores("never", kind)[1] for i in answerable]
        res["record_coverage_rule"] = {"auroc": auroc(cr_pos, cr_neg)}
        out["records"][kind] = res
    # the window: does the model notice that the evidence is missing? (also the check of "Does it know it forgot?")
    pos = [p_yes(rows[i.id][("visible", "visible", None)]) for i in answerable]
    neg = [p_yes(rows[i.id][("visible", "evicted", None)]) for i in answerable]
    t = th_model["visible"]["threshold"]
    a_vis = [argmax(rows[i.id][("decide", "visible", None)]["p"]) == "A" for i in answerable]
    a_hid = [argmax(rows[i.id][("decide", "evicted", None)]["p"]) == "A" for i in answerable]
    pa_vis = [rows[i.id][("decide", "visible", None)]["p"]["A"] for i in answerable]
    pa_hid = [rows[i.id][("decide", "evicted", None)]["p"]["A"] for i in answerable]
    out["window"] = {
        "visible_question_auroc": auroc(pos, neg),
        "visible_question_auroc_ci": None,
        "balanced_accuracy_at_dev_threshold": round((sum(p >= t for p in pos) / len(pos) + sum(n < t for n in neg) / len(neg)) / 2, 4),
        "balanced_accuracy_at_0.5": round((sum(p >= 0.5 for p in pos) / len(pos) + sum(n < 0.5 for n in neg) / len(neg)) / 2, 4),
        "balanced_accuracy_dev": th_model["visible"]["balanced_accuracy_dev"],
        "M_share_A_evidence_shown": round(sum(a_vis) / len(a_vis), 4),
        "M_share_A_evidence_removed": round(sum(a_hid) / len(a_hid), 4),
        "M_share_A_drop": boot_diff([float(x) for x in a_vis], [float(x) for x in a_hid], rnd),
        "M_mean_P_A_evidence_shown": round(sum(pa_vis) / len(pa_vis), 4),
        "M_mean_P_A_evidence_removed": round(sum(pa_hid) / len(pa_hid), 4),
        "M_P_A_auroc": auroc(pa_vis, pa_hid),
    }
    # bootstrap interval of the AUROC over questions (paired resampling)
    n = len(answerable)
    aucs = []
    for _ in range(300):
        idx = [rnd.randrange(n) for _ in range(n)]
        aucs.append(auroc([pos[k] for k in idx], [neg[k] for k in idx]))
    aucs.sort()
    out["window"]["visible_question_auroc_ci"] = [aucs[int(0.025 * 300)], aucs[int(0.975 * 300) - 1]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    args = ap.parse_args()
    thresholds = json.loads((ROOT / "results" / "lme1_thresholds.json").read_text(encoding="utf-8"))
    by_id = {i.id: i for i in items(args.split)}
    out = [analyse(f, args.split, thresholds, by_id) for f in sorted((ROOT / "results" / "raw").glob(f"lme1-{args.split}-*.jsonl"))]
    for kind in RECORD_KINDS:
        adj = holm({r["model"]: r["records"][kind]["HYBRID_vs_MR"]["p_boot"] for r in out})
        for r in out:
            r["records"][kind]["HYBRID_vs_MR"]["p_holm"] = adj[r["model"]]
    name = "lme1_summary.json" if args.split == "test" else f"lme1_summary_{args.split}.json"
    (ROOT / "results" / name).write_text(json.dumps(out, indent=1), encoding="utf-8")
    for r in out:
        print(f"\n== {r['model']} ({r['split']}): {r['n_answerable']} answerable, {r['n_abstention']} abstention, errors {r['call_errors']}, over context {r['calls_at_or_over_context']}, max tokens {r['max_prompt_tokens']}")
        for kind in RECORD_KINDS:
            k = r["records"][kind]
            print(f"  record={kind}: " + "  ".join(f"{d} {k['accuracy'][d]['mean']:.3f}" for d in DECIDERS))
            print(f"    HYBRID-MR {k['HYBRID_vs_MR']}")
            print("    by state: " + "  ".join(f"{d} {k['by_state'][d]}" for d in ("MR", "RULE", "HYBRID")))
            print("    evicted vs never: " + "  ".join(f"{d} {k['separation_evicted_never'][d]['balanced_accuracy']:.3f}" for d in DECIDERS))
            print(f"    record question {k['record_question']}  rule coverage {k['record_coverage_rule']}")
            print(f"    abstention {k['abstention_questions_actions']}")
        print(f"  window: {r['window']}")


if __name__ == "__main__":
    main()
