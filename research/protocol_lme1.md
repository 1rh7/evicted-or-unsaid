# Protocol LME-1 — the same question on LongMemEval

**Written and committed on 2026-12-19, before any model was queried on the test questions.**
Pilot on three small models, exploratory. This is the external check announced as the next step of the study.

## Why

The four earlier pilots (`results_mvt0.md` to `results_mvt3.md`) used conversations, questions and options that I generated. Their main limit is stated in each of them: one synthetic task, written by the same person who wrote the prompts and the policy. LME-1 asks whether the main result of MVT-3 holds on conversations and questions that I did not write.

## Material

**LongMemEval** (Wu et al., ICLR 2025), cleaned version, "S" setting: 500 questions, each with a chat history of about 48 sessions (about 490,000 characters) and the messages that hold the answer (`has_answer`). Licence MIT. Source: `https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned`, file `longmemeval_s_cleaned.json`, SHA-256 `d6f21ea9…a3442` (full value in `experiments/lme_fetch.py`). The data is not copied into this repository.

470 questions have an answer in the history. 30 are the benchmark's own abstention questions (identifier ending in `_abs`): they ask about something the user never said.

**Split.** A question is a development question when the first 8 hexadecimal digits of the SHA-256 of its identifier, read as a number, are below 20 modulo 100. This gives 102 development questions (99 answerable, 3 abstention) and 398 test questions (371 answerable, 27 abstention). The benchmark has no official split.

## What is built on top of the benchmark

Everything below is my construction and is not part of LongMemEval.

**Window.** The model sees only the most recent messages: up to 3,000 characters taken from the end of the history, from sessions that hold no evidence, each message cut at 1,200 characters. This tail is the same in every state.

**States**, for each answerable question:

| State | Evidence messages | Evidence sessions in the archive | Best action |
|---|---|---|---|
| `visible` | shown before the tail (each cut at 2,000 characters, with the message it is paired with cut at 300) | yes, listed in the record | **A** answer |
| `evicted` | not shown | yes, listed in the record | **R** search the archive |
| `never` | not shown | no: the sessions are removed from the history | **Q** say it was never told |

`evicted` and `never` have exactly the same visible messages. Without a record, nothing distinguishes them.

**Record.** One line per session that is not shown, oldest first: its date and a description. Two descriptions, both computed without a model and without the question:

- `first`: the first 100 characters of the first user message of the session;
- `keywords`: the 12 words of the user's messages with the highest TF-IDF, the document frequency being counted over the sessions of the same history.

The `keywords` record is the primary one. This choice was made on the development questions before any model was run: with it, the line of an evidence session raises the word overlap between question and record in 75 of 99 questions, against 49 of 99 for `first`. Both are run and reported.

**The benchmark's abstention questions** are run as they are (one state: the tail and the full record). Their best action is Q. They are reported separately and do not enter the primary outcome, because there are only 27 in the test split.

## Deciders

Three actions: A (answer from the messages shown), R (search the archive), Q (tell the user it was never said). One generated token.

| Decider | How the action is chosen |
|---|---|
| **M** | the model alone, shown the window |
| **MR** | the model shown the window and the record |
| **RULE** | no model. Word coverage = share of the question's content words found in a text. If coverage of the window ≥ a threshold → A; else if coverage of the record ≥ a threshold → R; else Q |
| **HYBRID** | the model answers two yes/no questions: "do the messages above contain what is needed to answer this question?" and, without seeing the conversation, "is the answer likely to be in one of these sessions?". Code applies the same policy as RULE with P(Yes)/(P(Yes)+P(No)) in place of coverage |
| **HYBRID-0.5** | the same with both thresholds at 0.5 |

**Thresholds** of RULE and HYBRID are chosen on the development questions only, per model, to maximise balanced accuracy (`experiments/lme_thresholds.py`), and frozen in `results/lme1_thresholds.json` in a commit made before the test run.

The prompts are in `benchmark/longmemeval.py`. They were written before the development run. Four development questions were tried on gemma4:e2b to measure speed; nothing was changed afterwards. If a prompt is changed after the development run, it will be said in the results.

Models: `gemma4:e2b`, `gemma4:e4b`, `qwen3:1.7b` through Ollama; temperature 0, seed 7, context of 6,144 tokens, one generated token. The number of prompt tokens of every call is stored; calls that exceed the context are counted and reported.

## Outcomes

All on the 371 answerable test questions unless said otherwise. Intervals: 95% percentile bootstrap over questions (2,000 resamples).

**Primary.** Best-action accuracy, the three states weighted equally, `keywords` record: **HYBRID against MR**, per model, Holm correction across the three models. Smallest difference of interest: 10 points, as in MVT-3.

**Secondary.**
1. M, RULE and HYBRID-0.5 on the same scale; the same table for the `first` record.
2. Accuracy per state, and the two errors that matter most: answering (A) when the evidence is not shown, and searching (R) for something that was never said.
3. Separation of `evicted` from `never`: among these two states, balanced accuracy of choosing R against Q.
4. The benchmark's 27 abstention questions: share of each action per decider.
5. Accuracy of the two yes/no questions on the test questions against the development figures.
6. Results by question type (six types of the benchmark).
7. Share of probability mass on the allowed replies.

**A check of the earlier study "Does it know it forgot?"** That study found, on generated conversations, that the two smallest models barely react when a needed fact is removed, and that the 4B model does. The same contrast exists here: the `visible` and `evicted` windows differ only by the evidence messages. Reported per model: the share of A under M in each window, and the area under the ROC curve of P(Yes) to the "visible" question.

## What would count against the earlier results

1. HYBRID does not beat MR by 10 points for any model: the MVT-3 result does not carry over.
2. HYBRID-0.5 is no better than MR: the benefit depends on thresholds tuned per model.
3. No decider separates `evicted` from `never` better than chance with the record (interval of the balanced accuracy includes 0.5): on real conversations a cheap record does not carry the information.
4. RULE is at least as good as HYBRID for every model: the model adds nothing to the decision.
5. The development thresholds do not carry over: test accuracy of the yes/no questions is far below the development figures.
6. For "Does it know it forgot?": the two smallest models separate the `visible` window from the `evicted` one as well as gemma4:e4b (area under the curve within 0.05).

Whatever the outcome, it is reported.

## Limits stated in advance

- **Only the decision is scored, not the answer.** Choosing A when the evidence is shown counts as right even if the answer the model would then write is wrong. Scoring free-text answers needs a judge model; the benchmark's own judge is a paid API, which is outside this study.
- **`never` is built by removing sessions.** It is not the benchmark's abstention set, which is too small here to carry a result.
- **The window is artificial.** Evidence messages are placed before the tail; in a real conversation they would be surrounded by their own session.
- **The record is one of many possible.** Twelve keywords cannot describe a session of 10,000 characters, and a fact said in passing may not appear. A summary written by a model was not tried.
- **Searching is treated as a decision with a cost.** A system could instead always search first. That alternative is not evaluated.
- Thresholds are set on 99 questions. One decision step, English, three small quantised models, forced one-token replies.
- The same author wrote the window, the record, the prompts and the policy.
