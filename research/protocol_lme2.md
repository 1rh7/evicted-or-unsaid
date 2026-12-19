# Protocol LME-2 — answers, an always-search baseline, and a corrected reading for one model

**Written and committed on 2026-12-19, after LME-1 was analysed and before any answer was generated on the test questions.**
Pilot on three small models, exploratory. It addresses three things LME-1 left open.

## Why

LME-1 (`results_lme1.md`) scored decisions only. Three gaps were stated there:

1. **The answers were not scored.** Choosing to answer counted as right even if the answer would be wrong.
2. **The obvious alternative was not evaluated:** a system that searches the archive on every question and never decides.
3. **One measurement was empty.** qwen3:1.7b starts its reply to one of the two yes/no questions with reasoning tags, so reading the first token gave no usable probability.

## Part A — answers on the benchmark as it is

**Questions.** The 398 test questions of LongMemEval (same split as LME-1): 371 with an answer, 27 abstention questions. The history is the benchmark's, unchanged. Nothing is removed here: the "never said" state built in LME-1 is not used. The window is the one of LME-1 (the most recent 3,000 characters), so for the 371 questions the evidence is in the archive and not on screen.

**Readers.** `gemma4:e2b`, `gemma4:e4b`, `qwen3:1.7b`; temperature 0, seed 7, at most 150 generated tokens. The instruction asks for one or two sentences and says to tell the user when what is needed was never said. The date of the question is given.

**Three contexts**, one answer each (`benchmark/longmemeval.py`):

| Context | What the reader receives |
|---|---|
| `window` | the recent messages only |
| `search` | the recent messages and the 5 rounds (a user message and the reply) that BM25 ranks highest for the question, each with its date; user messages cut at 1,000 characters, replies at 500 |
| `evidence` | the recent messages and the rounds that hold the benchmark's evidence. A perfect search: a reference, not a system. Not run for abstention questions |

BM25 is the one already in `baselines/bm25.py`. The number of rounds (5) is fixed here and not tuned.

**Systems.** Each is a decision followed by what the decision implies:

| System | Decision | Then |
|---|---|---|
| NO-MEMORY | always answer | the `window` answer |
| ALWAYS-SEARCH | always search | the `search` answer |
| M, MR, RULE, HYBRID, HYBRID-0.5 | the decision recorded in LME-1 for this question (history as it is, keywords record, thresholds frozen in LME-1) | A: the `window` answer. R: the `search` answer. Q: the fixed reply "You have not told me this." |
| EVIDENCE | (reference) | the `evidence` answer |

No decision is taken again: the decisions are those of LME-1.

**Scoring.** Each generated answer is marked by a judge model with the benchmark's own answer-checking prompts, copied word for word (`benchmark/lme_judge_prompts.py`): one prompt per question type, and the abstention prompt for the 27 abstention questions. The fixed reply of action Q is not sent to the judge: it is counted wrong on a question that has an answer and right on an abstention question.

**Judge.** `gemma4:12b`, run locally; it is not one of the readers. The benchmark's results use GPT-4o as judge, so the accuracies here are **not comparable with published LongMemEval numbers**. Three checks of the judge are reported:

1. a second judge, `qwen3:8b`, on a fixed random sample of 300 answers: agreement between the two;
2. on the answers that contain the gold answer word for word (gold answers of at least 4 characters, questions with an answer): share marked correct;
3. a file of 60 answers drawn at random with both verdicts hidden, for labelling by hand (`research/judge_sample_to_label.csv`). **It is not labelled when this protocol is written.** Until it is, the judge is not validated against a human.

**Outcomes** (398 questions; 95% percentile bootstrap over questions).

*Primary:* accuracy of **HYBRID against ALWAYS-SEARCH**, per reader, Holm correction across the three readers.

*Secondary:* all systems on the same scale; accuracy on the 371 questions with an answer and on the 27 abstention questions separately; by question type; share of questions on which a search is launched; recall of the search (share of questions with at least one, and with all, evidence rounds among the 5); `search` against `evidence` and against `window` for each reader.

**What I expect, written before the run.** On the 371 questions with an answer, the evidence is never on screen, so searching is always the right action and a decision can only lose. A decision can win only on the 27 abstention questions and on cost (searches not launched). I therefore expect ALWAYS-SEARCH to be at least as accurate as HYBRID overall.

**What would count against a decision layer** in this setting:

1. ALWAYS-SEARCH is at least as accurate as HYBRID for every reader.
2. HYBRID is not more accurate than ALWAYS-SEARCH on the abstention questions either.
3. The `search` answers are barely better than the `window` answers (less than 10 points): then the bottleneck is the reader or the search, and no decision matters.

## Part B — LME-1b: reading the yes/no answer where the model gives it

For qwen3:1.7b only, the two yes/no questions of LME-1 are asked again on the development and test questions with up to 8 generated tokens. The probabilities of Yes and No are read at the first position whose most probable token is Yes or No (`experiments/lme1b_run.py`). Thresholds are set again on the development questions and the analysis of LME-1 is rerun for this model with the new readings.

This is a correction made after seeing the test results of LME-1. It is reported as such, next to the original figures, which stay as they are. If no Yes or No appears within 8 tokens, the reading counts as "No".

## Limits stated in advance

- The judge is a 12B model that runs on the same machine. Its errors are not measured against a human until the 60-answer file is labelled.
- One search method (BM25 over rounds, 5 results), one window size, answers of at most 150 tokens.
- The decisions come from LME-1 with its limits: thresholds set on 99 questions, a keyword record, one generated token.
- The window never holds the evidence here, by construction. A setting where part of the evidence is recent would be more favourable to deciding.
- Three small quantised models, English, one run each.
