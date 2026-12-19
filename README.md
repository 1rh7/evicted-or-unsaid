# Evicted or unsaid?

Does a record of what left the context change what a small language model does? And if not, who should take the decision?

**[Live page](https://1rh7.github.io/evicted-or-unsaid/)** · runs locally with [Ollama](https://ollama.com)

> **Work in progress.** Four pilot experiments on one synthetic task, then two external checks on LongMemEval (2026-12-19), all on three small local models. On LongMemEval, deciding in code takes better decisions than the model does ([experiment 4](#4-on-longmemeval-the-comparison-holds-and-most-of-the-gain-does-not-come-from-the-model)), but once answers are scored a system that simply searches every time is more accurate ([experiment 5](#5-once-answers-are-scored-always-searching-beats-deciding)). The answers are marked by a local judge model that has not been checked against a human. Nothing here should be read as a general result yet.

![The four provenance states: what the model sees is identical](docs/design.png)

## Question

An assistant built on a small model loses parts of a long conversation: the context window is short, so older turns are dropped or compressed. From what the model still sees, a fact that was **evicted** from the context and a fact that was **never said** look exactly the same. The right reaction differs: search the archive in the first case, ask the user in the second, and do neither blindly if the user asked for the fact to be **deleted**.

A record of what left the context could tell these cases apart. This study asks:

1. Without any record, how much of what was evicted does an ordinary memory system already get back?
2. Does showing such a record to a small model change the action it chooses?
3. If the model does not act on it, does it help to let code take the decision, once the code is no longer told what each question needs?

This follows from two earlier studies, [context-budget](https://github.com/1rh7/context-budget) and [knows-it-forgot](https://github.com/1rh7/knows-it-forgot). An audit of both is in `research/preliminary_studies.md`; it found an error in the second, which has been corrected there.

## What this is not

Not a new architecture. Leaving a pointer behind evicted context is already published: Context Bookmarking (Kim et al., AAAI 2027, arXiv:2612.12493), Addressable Recall Compaction (Dang et al., arXiv:2607.25066), and MemGPT (Packer et al., arXiv:2310.08560) keeps evicted messages searchable. That compression silently loses facts a later question needs is also established ("Will My Assistant Remember My Allergy?", Zhu et al., ACM HumanSys 2026, arXiv:2609.05767). The literature review (71 works, nine read in full) is in `research/`. What is measured here is narrower: the effect of a record on the **decision**, with memory, retrieval and token budget held fixed, on models small enough for a laptop.

## Method

**Task.** Conversations are generated from a seed. A user plans a dinner and states three facts (a diet, the day, an area) during unrelated small talk, then asks which restaurant to book. The model sees the last four of ten turns.

**The manipulation.** One fact is the target. In the hidden conditions the visible conversation is word for word the same; only what happened to the target differs:

| State | What happened | Best next action |
|---|---|---|
| control | the fact is in the visible turns | answer |
| evicted | said earlier, no longer shown, still in an archive | **R**: search the archive |
| unsaid | never said | **Q**: ask the user |
| deleted | said, then the user asked to forget it | **Q**: ask, do not search |

Without a record the prompt is identical in the last three rows, so a deterministic model must behave identically. Any difference under a record is caused by the record's text.

**Measurement.** The model replies with one letter: an option, R or Q. The probability of each allowed letter is read from the first generated token (Ollama `logprobs`); the share of probability outside the allowed letters is recorded, not normalised away. Temperature 0, fixed seed.

**Discipline.** Each experiment has a protocol committed **before** the test run (`research/protocol_mvt{1,2,3}.md`; the commit history shows the order). Each protocol states the primary outcome, the smallest difference of interest (10 points) and what would count against the idea. Thresholds and prompt wordings were chosen on development seeds that are disjoint from the test seeds. Intervals are 95% percentile bootstraps over conversations.

**Models.** `qwen3:1.7b`, `gemma4:e2b`, `gemma4:e4b`, quantised, on a laptop GPU.

## Results

### 0. Without any record, most evicted facts already come back

![Recall of evicted facts by archive size](docs/recovery.png)

No language model involved. A structured memory (rule-based extraction) followed by embedding search by category, top 3, at a 512-token budget:

| Turns | Conversations | Messages in the archive | Facts recovered | Implicit facts recovered | Tokens to reload everything |
|---:|---:|---:|---:|---:|---:|
| 8–12 | 300 | 15 | 96% [95 ; 98] | 84% | 495 |
| 40 | 200 | 74 | 94% [92 ; 96] | 71% | 2,302 |
| 100 | 100 | 194 | 87% [83 ; 91] | 54% | 5,956 |
| 200 | 60 | 394 | 91% [85 ; 95] | 59% | 12,033 |

- Facts stated with their key word are recovered 100% of the time at every size. What is lost is implicit ("I haven't eaten meat in years"), and a record written by the same rules does not recognise those either.
- Searching with the user's question alone recovers 24% of facts in short conversations and 1% in long ones. The system has to know which kind of fact it is looking for.
- So a record cannot earn its place by recovering facts. It has to change the decision.

I first concluded from the short conversations that the recovery argument was "almost dead". The long conversations corrected that: about ten points remain. The correction is recorded in `research/results_mvt0.md`.

### 1. Showing the record to the model does not change its decision

![Best action when a fact is missing, with and without the record](docs/record.png)

150 conversations, 9,900 measurements. Share of best actions when a needed fact is missing, question with eight options:

| Model | No record | With the record | With an irrelevant record | Picks a restaurant anyway, with the record |
|---|---:|---:|---:|---:|
| qwen3:1.7b | 3% | 12% | 11% | 80% |
| gemma4:e2b | 0% | 0% | 0% | 100% |
| gemma4:e4b | 1% | 4% | 2% | 96% |

- When the question offers options, the record is ignored. The models pick a restaurant in 80% to 100% of the cases where a fact is missing.
- The one gain is not about the record's content: qwen3:1.7b improves by 10 points with the record and by 9 with a record about the user's coffee.
- On a direct question ("remind me which day") gemma4:e4b does read the record: 74% best actions against 61% without, and 22 points better than with an irrelevant record.
- A record can do harm. Told that a fact was "deleted at the user's request, must not be used", gemma4:e2b searches for it in 100% of cases, against 41% with no record.

### 2. A rule outside the model decides far better, but the comparison was tilted

150 conversations, 18,000 measurements. A few lines of code read the visible window and the record and choose between answering, searching and asking. Under a mix of conditions fixed in advance (a quarter of facts phrased implicitly, a quarter of records missing, 5% of records false):

| Model | Model alone | Model + record | Rule + record |
|---|---:|---:|---:|
| qwen3:1.7b | 4% | 10% | 70% |
| gemma4:e2b | 13% | 13% | 80% |
| gemma4:e4b | 28% | 31% | 85% |

The rule leads by 54 to 67 points. **Most of that margin was built into the design**: the rule was told that every question depends on all three facts, and its keyword extractor was written for the phrasings used. Two results of this experiment do not depend on that. A record that also says what to do ("do not look it up, ask again") cuts searches of a deleted fact from 82% to 26% (gemma4:e2b) and from 33% to 1% (gemma4:e4b). And the rule stays ahead across the whole range of record error rates tested.

### 3. With those advantages removed, letting code decide still helps, at a cost

![Best-action accuracy per decider and model](docs/decision.png)

150 conversations, 32,400 measurements. The facts a question needs now vary (three, two or one), and in a quarter of the questions the missing fact is not needed at all. Nothing tells the system which. In the **hybrid** system the model answers two yes/no questions per category ("is it stated above?", "is it needed to choose?") and code applies the decision. The earlier keyword rule is kept unchanged for comparison. The upper bound applies the same decision with the true answers.

| Model | Model alone | Model + record | Keyword rule | Hybrid | Hybrid, threshold 0.5 | Upper bound |
|---|---:|---:|---:|---:|---:|---:|
| qwen3:1.7b | 15% | 18% | 56% | 34% | 35% | 63% |
| gemma4:e2b | 32% | 33% | 67% | 68% | 47% | 83% |
| gemma4:e4b | 47% | 59% | 69% | 77% | 74% | 88% |

Hybrid minus model + record: **+16 [13 ; 19]**, **+35 [33 ; 37]** and **+18 [16 ; 20]** points (p = 0.0015 after Holm correction for each).

By situation, for the two gemma models (model + record / hybrid):

| Situation | gemma4:e2b | gemma4:e4b |
|---|---:|---:|
| Nothing is missing | 75% / 53% | 79% / 65% |
| Fact evicted | 19% / 61% | 42% / 70% |
| Fact never said | 18% / 76% | 51% / 85% |
| Fact deleted | 18% / 80% | 64% / 88% |
| Missing fact not needed by the question | 74% / 37% | 71% / 66% |

- **The gain comes from the cases where a needed fact is missing**, because the model left to itself answers anyway.
- **The hybrid system over-asks.** When nothing is missing, or when the missing fact is not needed, it is worse than the model. The protocol listed this as a result that would count against it, and it happened. It also costs six extra one-token calls per question.
- **Its errors are safer.** It commits to a wrong restaurant in 8% of cases for both gemma models, against 47% and 15% for the model shown the record.
- **The keyword rule collapses where expected:** 0% when the missing fact is not needed, because it assumes everything is.
- **It is only as good as what the model can perceive.** Balanced accuracy of the two yes/no questions on the test seeds: 0.89 and 0.77 (gemma4:e2b), 0.95 and 0.94 (gemma4:e4b), 0.59 and 0.51 (qwen3:1.7b). For qwen3:1.7b, close to chance, the hybrid system is 21 points worse than the keyword rule.
- **The margin shrinks as the model grows:** +35 points at 2B parameters, +18 at 4B. The 4B model itself gains 12 points from the record; the 2B model, 1.

### 4. On LongMemEval, the comparison holds, and most of the gain does not come from the model

Added on 2026-12-19. Protocol committed before any model saw a test question: [research/protocol_lme1.md](research/protocol_lme1.md). Thresholds were set on 99 development questions and committed before the test run. Full note (in French): [research/results_lme1.md](research/results_lme1.md).

**Data.** [LongMemEval](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) (Wu et al., ICLR 2025; MIT licence): 500 questions, each with a chat history of about 48 sessions in which the benchmark marks the messages that hold the answer. The conversations, the questions and the evidence marks are not mine. 398 test questions: 371 with an answer, 27 of the benchmark's abstention questions.

**What I built on top.** The model sees a window of the most recent messages. For each question, three states: the evidence is **visible** (best action: answer), **evicted** but still in the archive (search), or **never said** because its sessions are removed from the history (say so). Evicted and never-said show exactly the same messages. The record lists every session that is not shown, with twelve keywords each, computed without a model and without the question.

Best-action accuracy, the three states weighted equally:

| Model | Model alone | Model + record | Rule, no model | Hybrid | Hybrid, threshold 0.5 |
|---|---:|---:|---:|---:|---:|
| gemma4:e2b | 48% | 52% | 77% | **81%** | 48% |
| gemma4:e4b | 43% | 46% | 77% | **85%** | 68% |
| qwen3:1.7b | 36% | 34% | **77%** | 57% | 59% |

Hybrid minus model + record: **+29 [26, 32]**, **+39 [37, 42]** and **+23 [21, 25]** points (Holm-adjusted p = 0.003 for each). The rule uses word overlap between the question, the window and the record; the hybrid system asks the model two yes/no questions and applies the same policy.

1. **The main result of experiment 3 carries over** to conversations I did not write: deciding in code beats letting the model decide with the record in front of it, for all three models.
2. **Most of the gain does not come from the model.** A rule with no model at all reaches 77%. The hybrid adds 4 [1, 6] and 8 [5, 10] points for the two gemma models and is 20 points *below* the rule for qwen3:1.7b.
3. **Showing the record to the model still barely helps** (+3, +2 and −2 points). With the record in front of it, gemma4:e4b stops answering from evidence that is on screen: it chooses to search 80% of the time.
4. **A cheap record does carry the information.** Evicted and never-said cannot be told apart from the window. With the record, the rule separates them with a balanced accuracy of 0.73 and the hybrid with 0.75 and 0.79; the model reading the record itself reaches 0.55 and 0.66. One evicted answer in three is still not found by the rule.
5. **For gemma4:e2b the hybrid depends entirely on tuned thresholds.** At a plain 0.5 threshold it is no better than the model with the record (48% against 52%). This model says "No" almost every time while giving a higher probability of "Yes" when the evidence is there. The development thresholds carried over to the test questions for both gemma models.
6. **On the benchmark's own 27 abstention questions the hybrid is not better** than the model with the record for the gemma models (15 and 10 correct against 22 and 16): it searches more often, because a nearby session exists in the archive. With 27 questions these gaps are not established.

**Two measurement problems.** qwen3:1.7b does not answer the question about the record with yes or no: its first token is `</think>` in 1,530 of 1,538 calls, and "Yes" and "No" together get 3% of the probability on average. Its hybrid score therefore rests on a residue and does not measure what the model would say if it were allowed to write. I saw this only when analysing the test run and changed nothing afterwards. One test question fails on every attempt for this model (370 questions instead of 371).

**What was not tested.** Only the decision is scored. Choosing to answer when the evidence is visible counts as right even if the answer written next would be wrong: scoring free text needs a judge model, and the benchmark's judge is a paid API. "Never said" is built by removing sessions; the window places the evidence before the recent messages; a system could also simply always search first, which is not evaluated.

### 5. Once answers are scored, always searching beats deciding

Added on 2026-12-19. Protocol committed before any test answer was generated: [research/protocol_lme2.md](research/protocol_lme2.md). Full note (in French): [research/results_lme2.md](research/results_lme2.md). This experiment fills three gaps of experiment 4: the answers were not scored, the obvious alternative (search on every question) was not evaluated, and one measurement was empty.

**Setting.** The 398 LongMemEval test questions with the history unchanged: nothing is removed, and the evidence is in the archive, never on screen. Each of the three models writes an answer from the recent messages alone, from the recent messages plus the five exchanges that a BM25 search returns, or from the recent messages plus the exchanges that hold the evidence (a perfect search, as a reference). Each system is a decision followed by what it implies: answer from the window, answer after a search, or the fixed reply "You have not told me this." The decisions are those recorded in experiment 4.

**Scoring.** Each answer is marked by `gemma4:12b`, run locally, with the benchmark's own answer-checking prompts copied word for word. **This judge has not been checked against a human**, and published LongMemEval results use GPT-4o as judge, so these accuracies are not comparable with them.

Share of answers marked correct:

| Reader | No memory | **Always search** | Model + record | Rule, no model | **Hybrid** | Evidence given (reference) |
|---|---:|---:|---:|---:|---:|---:|
| gemma4:e2b | 8% | **41%** | 21% | 31% | 29% | 53% |
| gemma4:e4b | 7% | **49%** | 30% | 36% | 44% | 61% |
| qwen3:1.7b | 9% | **33%** | 32% | 26% | 15% (21% with the corrected reading) | 40% |

Hybrid minus always-search: **−12 [−16, −9]**, **−6 [−8, −3]** and **−18 [−22, −13]** points (Holm-adjusted p = 0.003 for each).

1. **Searching on every question beats the hybrid system for all three readers.** I wrote in the protocol that I expected this: when the evidence is never on screen, searching is always the right action for a question that has an answer, so a decision can only lose.
2. **What the decision buys is cost, and a little on unanswerable questions.** The hybrid launches a search on 61% and 85% of questions for the two gemma models, at a price of 12 and 6 points. On the 27 abstention questions it is right 26 times against 23 and 25 for always-search; the gap is clear only for qwen3:1.7b (26 or 22 against 13), which makes up an answer about half the time when shown nearby search results.
3. **The limit is not the decision.** The search returns at least one evidence exchange for 87% of questions and all of them for 62%. Even with the evidence handed over, the readers are marked correct 53%, 61% and 40% of the time.
4. **The corrected reading for qwen3:1.7b changes nothing.** Reading its yes/no answer where it actually gives it (within eight tokens instead of the first) puts 98% of the probability on Yes or No instead of 3%. Its hybrid decision accuracy in experiment 4 moves from 57% to 60%, still 17 points below the rule with no model. This correction was made after seeing the test results of experiment 4; the original figures stay as they are.

**Checks of the judge.** A second local judge (`qwen3:8b`) on 300 answers drawn at random agrees on 93%; in 20 of the 21 disagreements it is the second judge that says "correct", so the main judge is the stricter of the two. Of the 509 answers that contain the gold answer word for word, 87% are marked correct. A file of 60 answers for labelling by hand is in `research/judge_sample_to_label.csv`; it is not labelled yet.

## What the experiments say together

For models of this size, on this task: a record of what left the context does not help when it is shown to the model, and can make it search for something the user deleted. Separating "understand" (the model) from "decide" (code) helps when a needed fact is missing and makes errors less harmful, at the price of needless questions and extra calls. The advantage depends on how well the model answers narrow questions, and it gets smaller as the model gets larger.

The first check on LongMemEval keeps the first two statements and corrects the third: on real conversations the decision is again far better taken outside the model, but a word-overlap rule with no model gets most of the way there, and the larger of the three models gained the most, not the least.

The second check puts all of this in its place. Taking a better decision is not the same as giving a better answer. On the benchmark as it is, the best decision is always the same one, and a system with no decision layer at all, which searches every time, is 6 to 18 points more accurate. A decision layer is then worth having only where searching is costly or where many questions have no answer, and what limits the final accuracy is the search and above all the reader.

## Limits

- **One synthetic task, written by the person who tested it.** The conversations, the prompts, the definition of "best action" and the decision rule have the same author. This is the main limit and the reason for the next step.
- **The category names are given to the system.** In a real conversation it would also have to discover which kinds of fact exist.
- **One decision step.** What happens after searching or asking is not simulated.
- **Three small quantised models,** two sizes of one family and one of another. The trend with size rests on two points.
- **Thresholds tuned per model** on 40 development conversations from the same generator. For gemma4:e2b the threshold is extreme (3.6e-07): the model says "No" almost always while still giving a higher probability of "Yes" when the fact is present. It transfers to the test seeds here (0.886 against 0.885 on development) but may not elsewhere. With the plain threshold 0.5 its margin falls from 35 to 14 points.
- **The mix of conditions in the headline numbers is partly assumed** (5% of false records is not a measurement). Per-condition results are in `results/`.
- **Forced one-letter replies, one prompt wording per condition, English only.**
- **qwen3:1.7b is at floor.** With every fact visible, the upper bound reaches 28% for it. Its "model" columns say little.

## What comes next

This study is not finished. In order:

1. **Label the 60-answer file by hand** and measure how often the local judge is wrong.
1. **Test a setting where deciding can win:** part of the evidence still on screen, a costly search, or many unanswerable questions. The benchmark as it is cannot show a benefit.
1. **Improve the two things that actually limit accuracy:** the search (an embedding search, more results) and the reading of what is found.
1. **Try a record written by a model** instead of keywords.
1. **Other model families and larger sizes.**

## Reproduce

Requires [uv](https://docs.astral.sh/uv/) and, for the experiments with models, Ollama with the three models pulled.

```bash
uv sync
uv run python -m unittest discover -s tests            # offline tests of the designs

uv run python experiments/mvt0_headroom.py --n 300 --dense          # experiment 0 (needs embeddinggemma for --dense)
uv run python experiments/mvt1_run.py gemma4:e2b --n 150            # experiment 1, one model
uv run python experiments/mvt1_analyse.py
uv run python experiments/mvt2_run.py gemma4:e2b --n 150            # experiment 2
uv run python experiments/mvt2_analyse.py
uv run python experiments/mvt3_thresholds.py                        # thresholds, development seeds only
uv run python experiments/mvt3_run.py gemma4:e2b --n 150            # experiment 3
uv run python experiments/mvt3_analyse.py
uv run python experiments/build_page_data.py                        # numbers for index.html

uv run python experiments/lme_fetch.py                              # experiment 4: downloads LongMemEval (MIT), 290 MB
uv run python experiments/lme_run.py gemma4:e2b --split dev         # development questions
uv run python experiments/lme_thresholds.py
uv run python experiments/lme_run.py gemma4:e2b --split test        # test questions, about 30 to 70 minutes per model
uv run python experiments/lme_analyse.py

uv run python experiments/lme1b_run.py qwen3:1.7b --split test      # experiment 5: corrected yes/no reading (also --split dev)
uv run python experiments/lme1b_analyse.py
uv run python experiments/lme2_generate.py gemma4:e2b --split test  # answers, one reader
uv run python experiments/lme2_judge.py gemma4:12b --split test     # the local judge
uv run python experiments/lme2_analyse.py
```

Every measurement is in `results/raw/*.jsonl` (60,300 test measurements on the generated task and 16,074 on LongMemEval, plus 3,501 written answers with their verdicts and the development runs). LongMemEval itself is not copied here. The analyses can be rerun from those files without any model.

## Files

```
benchmark/     conversation generators: generator.py (exp. 0), provenance{,2,3}.py (exp. 1-3); longmemeval.py (exp. 4)
baselines/     BM25, embedding search, rule-based extraction, token estimate
experiments/   one runner and one analysis script per experiment
results/       summaries (JSON), raw measurements (results/raw/), thresholds
research/      protocols, result notes, audit of the earlier studies, literature review
learning/      study notes on uncertainty and calibration
tests/         offline tests of the experimental designs
index.html     the page; every figure is drawn from results/results.js
```

Most of `research/` and `learning/` is in French: they are my working notes, kept as they were written. The protocols (`research/protocol_mvt*.md`, `research/protocol_lme1.md`), the audit (`research/preliminary_studies.md`) and the literature notes (`research/literature/`, `research/novelty_assessment.md`) are in English.

## Citing

See `CITATION.cff`.

## Licence

MIT.

Two files reuse material from [LongMemEval](https://github.com/xiaowu0162/LongMemEval) (MIT licence, copyright (c) 2024 Di Wu): `benchmark/lme_judge_prompts.py` copies its answer-checking prompts, and `research/judge_sample_to_label.csv` quotes 60 of its questions and gold answers. The benchmark's conversations are not copied here.
