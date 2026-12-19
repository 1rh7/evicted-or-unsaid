"""LME-2: accuracy of each system once answers are written and judged (research/protocol_lme2.md).

Decisions are read from the LME-1 test files (history as it is, keywords record, frozen thresholds).
Usage:  python experiments/lme2_analyse.py [--split test]
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark.longmemeval import NEVER_TOLD, items, search_recall  # noqa: E402
from experiments.lme_analyse import argmax, boot_ci, boot_diff, holm, p_yes, policy  # noqa: E402

RAW = ROOT / "results" / "raw"
JUDGE, SECOND = "gemma4-12b", "qwen3-8b"
KIND = "keywords"
SYSTEMS = ("NO_MEMORY", "ALWAYS_SEARCH", "M", "MR", "RULE", "HYBRID", "HYBRID_05", "EVIDENCE")


def read(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def decisions(item, rows, th_model, th_rule):
    pv, pr = p_yes(rows[("visible", "evicted", None)]), p_yes(rows[("record", "evicted", KIND)])
    cv, cr = item.rule_scores("evicted", KIND)
    return {
        "M": argmax(rows[("decide", "evicted", None)]["p"]),
        "MR": argmax(rows[("decide", "evicted", KIND)]["p"]),
        "RULE": policy(cv, cr, th_rule["visible"]["threshold"], th_rule[f"record_{KIND}"]["threshold"]),
        "HYBRID": policy(pv, pr, th_model["visible"]["threshold"], th_model[f"record_{KIND}"]["threshold"]),
        "HYBRID_05": policy(pv, pr, 0.5, 0.5),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    args = ap.parse_args()
    split = args.split
    all_items = items(split)
    by_id = {i.id: i for i in all_items}
    thresholds = json.loads((ROOT / "results" / "lme1_thresholds.json").read_text(encoding="utf-8"))
    judged = {(r["reader"], r["id"], r["context"]): r["correct"] for r in read(RAW / f"lme2-judged-{split}-{JUDGE}.jsonl") if not r["error"]}
    second = {(r["reader"], r["id"], r["context"]): r["correct"] for r in read(RAW / f"lme2-judged-{split}-{SECOND}.jsonl") if not r["error"]}
    recall = {i.id: search_recall(i) for i in all_items if not i.abstention}
    rnd = random.Random(7)
    out = {
        "split": split,
        "judge": JUDGE,
        "search": {
            "questions": len(recall),
            "at_least_one_evidence_round_in_top5": round(sum(r["any"] for r in recall.values()) / len(recall), 4),
            "all_evidence_rounds_in_top5": round(sum(r["all"] for r in recall.values()) / len(recall), 4),
        },
        "readers": {},
    }
    answers_all = {}
    for f in sorted(RAW.glob(f"lme2-answers-{split}-*.jsonl")):
        reader = f.stem.replace(f"lme2-answers-{split}-", "")
        answers = {(r["id"], r["context"]): r for r in read(f) if not r["error"]}
        answers_all[reader] = answers
        variants = [("", RAW / f"lme1-{split}-{reader}.jsonl", thresholds["models"][reader])]
        b = ROOT / "results" / "lme1b_thresholds.json"
        if reader == "qwen3-1.7b" and b.exists() and (RAW / f"lme1b-merged-{split}-{reader}.jsonl").exists():
            variants.append(("_corrected_reading", RAW / f"lme1b-merged-{split}-{reader}.jsonl", json.loads(b.read_text(encoding="utf-8"))["thresholds"]))
        for suffix, path, th_model in variants:
            rows = defaultdict(dict)
            for r in read(path):
                if not r["error"]:
                    rows[r["id"]][tuple(r["cell"])] = r
            needed = [("decide", "evicted", None), ("decide", "evicted", KIND), ("visible", "evicted", None), ("record", "evicted", KIND)]
            usable = []
            for i in all_items:
                contexts = ("window", "search") if i.abstention else ("window", "search", "evidence")
                if all(c in rows.get(i.id, {}) for c in needed) and all((reader, i.id, c) in judged for c in contexts):
                    usable.append(i)
            score = {s: [] for s in SYSTEMS}
            launched = {s: [] for s in SYSTEMS}
            for i in usable:
                ok = {c: bool(judged.get((reader, i.id, c))) for c in ("window", "search", "evidence")}
                dec = decisions(i, rows[i.id], th_model, thresholds["rule"])
                for s in SYSTEMS:
                    action = {"NO_MEMORY": "A", "ALWAYS_SEARCH": "R", "EVIDENCE": "E"}.get(s) or dec[s]
                    if action == "A":
                        right = ok["window"]
                    elif action == "R":
                        right = ok["search"]
                    elif action == "E":  # reference; an abstention question has no evidence, the search answer is used
                        right = ok["search"] if i.abstention else ok["evidence"]
                    else:  # Q: the fixed reply, right only on an abstention question
                        right = i.abstention
                    score[s].append(float(right))
                    launched[s].append(float(action in ("R", "E")))
            ans_idx = [k for k, i in enumerate(usable) if not i.abstention]
            abs_idx = [k for k, i in enumerate(usable) if i.abstention]
            mean = lambda v: round(sum(v) / len(v), 4) if v else None
            res = {
                "n": len(usable),
                "n_answerable": len(ans_idx),
                "n_abstention": len(abs_idx),
                "accuracy": {s: {"mean": mean(score[s]), "ci": boot_ci(score[s], rnd)} for s in SYSTEMS},
                "accuracy_answerable": {s: mean([score[s][k] for k in ans_idx]) for s in SYSTEMS},
                "correct_on_abstention": {s: int(sum(score[s][k] for k in abs_idx)) for s in SYSTEMS},
                "searches_launched": {s: mean(launched[s]) for s in SYSTEMS},
                "HYBRID_vs_ALWAYS_SEARCH": boot_diff(score["HYBRID"], score["ALWAYS_SEARCH"], rnd),
                "RULE_vs_ALWAYS_SEARCH": boot_diff(score["RULE"], score["ALWAYS_SEARCH"], rnd),
                "MR_vs_ALWAYS_SEARCH": boot_diff(score["MR"], score["ALWAYS_SEARCH"], rnd),
                "ALWAYS_SEARCH_vs_NO_MEMORY": boot_diff(score["ALWAYS_SEARCH"], score["NO_MEMORY"], rnd),
                "EVIDENCE_vs_ALWAYS_SEARCH": boot_diff(score["EVIDENCE"], score["ALWAYS_SEARCH"], rnd),
                "by_type": {},
            }
            for t in sorted({i.type for i in usable}):
                idx = [k for k, i in enumerate(usable) if i.type == t and not i.abstention]
                res["by_type"][t] = {"n": len(idx), **{s: mean([score[s][k] for k in idx]) for s in ("NO_MEMORY", "ALWAYS_SEARCH", "HYBRID", "EVIDENCE")}}
            found = [k for k in ans_idx if recall[usable[k].id]["any"]]
            missed = [k for k in ans_idx if not recall[usable[k].id]["any"]]
            res["search_answer_when_evidence_found"] = {"n": len(found), "accuracy": mean([score["ALWAYS_SEARCH"][k] for k in found])}
            res["search_answer_when_evidence_missed"] = {"n": len(missed), "accuracy": mean([score["ALWAYS_SEARCH"][k] for k in missed])}
            out["readers"][reader + suffix] = res
    adj = holm({r: v["HYBRID_vs_ALWAYS_SEARCH"]["p_boot"] for r, v in out["readers"].items() if not r.endswith("_corrected_reading")})
    for r, p in adj.items():
        out["readers"][r]["HYBRID_vs_ALWAYS_SEARCH"]["p_holm"] = p

    # ── checks of the judge ──
    both = [k for k in second if k in judged]
    agree = sum(judged[k] == second[k] for k in both)
    exact = []
    for reader, answers in answers_all.items():
        for (qid, context), r in answers.items():
            i = by_id[qid]
            gold = str(i.q["answer"]).strip().lower()
            if not i.abstention and len(gold) >= 4 and gold in (r["answer"] or "").lower() and (reader, qid, context) in judged:
                exact.append(judged[(reader, qid, context)])
    out["judge_checks"] = {
        "second_judge": SECOND,
        "answers_marked_by_both": len(both),
        "agreement": round(agree / len(both), 4) if both else None,
        "first_yes_second_no": sum(judged[k] and not second[k] for k in both),
        "first_no_second_yes": sum(not judged[k] and second[k] for k in both),
        "answers_containing_the_gold_string": len(exact),
        "of_which_marked_correct": round(sum(exact) / len(exact), 4) if exact else None,
        "share_marked_correct_overall": round(sum(judged.values()) / len(judged), 4) if judged else None,
    }
    if split == "test":
        sample = random.Random(11).sample(sorted(judged), min(60, len(judged)))
        path = ROOT / "research" / "judge_sample_to_label.csv"
        if not path.exists():  # never overwrite labels
            with path.open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["reader", "question_id", "context", "question_type", "abstention_question", "question", "gold_answer_or_rubric", "model_answer", "human_correct_yes_or_no"])
                for reader, qid, context in sample:
                    i = by_id[qid]
                    w.writerow([reader, qid, context, i.type, "yes" if i.abstention else "no", i.question, i.q["answer"], answers_all[reader][(qid, context)]["answer"], ""])
    name = "lme2_summary.json" if split == "test" else f"lme2_summary_{split}.json"
    (ROOT / "results" / name).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("search", out["search"])
    for r, v in out["readers"].items():
        print(f"\n== {r}: n {v['n']} ({v['n_answerable']} + {v['n_abstention']})")
        print("  accuracy    " + "  ".join(f"{s} {v['accuracy'][s]['mean']:.3f}" for s in SYSTEMS))
        print("  answerable  " + "  ".join(f"{s} {v['accuracy_answerable'][s]:.3f}" for s in SYSTEMS))
        print("  abstention  " + "  ".join(f"{s} {v['correct_on_abstention'][s]}" for s in SYSTEMS))
        print("  searches    " + "  ".join(f"{s} {v['searches_launched'][s]:.2f}" for s in SYSTEMS))
        for k in ("HYBRID_vs_ALWAYS_SEARCH", "RULE_vs_ALWAYS_SEARCH", "MR_vs_ALWAYS_SEARCH", "ALWAYS_SEARCH_vs_NO_MEMORY", "EVIDENCE_vs_ALWAYS_SEARCH"):
            print("  ", k, v[k])
        print("   found/missed", v["search_answer_when_evidence_found"], v["search_answer_when_evidence_missed"])
        print("   by type", v["by_type"])
    print("\njudge", out["judge_checks"])


if __name__ == "__main__":
    main()
