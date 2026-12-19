"""LME-2: compare the judge models with the hand labels of research/judge_sample_to_label.csv.

The file holds 60 answers drawn at random. Fill the last column with yes or no, then run this script.
Usage:  python experiments/lme2_judge_vs_human.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw"


def verdicts(judge: str) -> dict:
    out = {}
    path = RAW / f"lme2-judged-test-{judge}.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if not r["error"]:
            out[(r["reader"], r["id"], r["context"])] = r["correct"]
    return out


def main():
    rows = list(csv.DictReader((ROOT / "research" / "judge_sample_to_label.csv").open(encoding="utf-8")))
    labelled = [r for r in rows if r["human_correct_yes_or_no"].strip().lower() in ("yes", "no")]
    if len(labelled) < len(rows):
        print(f"{len(labelled)} of {len(rows)} answers are labelled. Fill the column human_correct_yes_or_no with yes or no for all of them.")
        if not labelled:
            sys.exit(0)
    out = {"labelled": len(labelled), "of": len(rows), "human_yes": sum(r["human_correct_yes_or_no"].strip().lower() == "yes" for r in labelled), "judges": {}}
    for judge in ("gemma4-12b", "qwen3-8b"):
        v = verdicts(judge)
        both = [(r["human_correct_yes_or_no"].strip().lower() == "yes", v[k]) for r in labelled if (k := (r["reader"], r["question_id"], r["context"])) in v]
        if not both:
            continue
        agree = sum(h == j for h, j in both)
        out["judges"][judge] = {
            "answers_compared": len(both),
            "agreement": round(agree / len(both), 4),
            "judge_yes_human_no": sum(j and not h for h, j in both),
            "judge_no_human_yes": sum(h and not j for h, j in both),
            "judge_yes": sum(j for _, j in both),
            "human_yes": sum(h for h, _ in both),
        }
    (ROOT / "results" / "lme2_judge_vs_human.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
