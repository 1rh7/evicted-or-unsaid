# Evicted or unsaid?

Does a record of what left the context change what a small language model does? And if not, who should take the decision?

**[Live page](https://1rh7.github.io/evicted-or-unsaid/)** · runs locally with [Ollama](https://ollama.com)

> **Work in progress.** These are pilot experiments on one synthetic task and three small local models. The next step is an external benchmark (LongMemEval, see [What comes next](#what-comes-next)). Nothing here should be read as a general result yet.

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

## What the four experiments say together

For models of this size, on this task: a record of what left the context does not help when it is shown to the model, and can make it search for something the user deleted. Separating "understand" (the model) from "decide" (code) helps when a needed fact is missing and makes errors less harmful, at the price of needless questions and extra calls. The advantage depends on how well the model answers narrow questions, and it gets smaller as the model gets larger.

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

1. **LongMemEval.** Run the same comparison on a public benchmark of long conversational memory (MIT licence, 500 questions, 30 of them abstention questions), so that neither the conversations nor the questions are mine. This is the test that decides whether anything above holds outside the task I built.
2. **Let the system discover the categories** instead of being given their names.
3. **Simulate what follows the decision:** does the search succeed, does the user answer, how many extra turns does it cost?
4. **Other model families and larger sizes,** to see whether the margin keeps shrinking.

## Reproduce

Requires [uv](https://docs.astral.sh/uv/) and, for the experiments with models, Ollama with the three models pulled.

```bash
uv sync
uv run python -m unittest discover -s tests            # 18 offline tests of the designs

uv run python experiments/mvt0_headroom.py --n 300 --dense          # experiment 0 (needs embeddinggemma for --dense)
uv run python experiments/mvt1_run.py gemma4:e2b --n 150            # experiment 1, one model
uv run python experiments/mvt1_analyse.py
uv run python experiments/mvt2_run.py gemma4:e2b --n 150            # experiment 2
uv run python experiments/mvt2_analyse.py
uv run python experiments/mvt3_thresholds.py                        # thresholds, development seeds only
uv run python experiments/mvt3_run.py gemma4:e2b --n 150            # experiment 3
uv run python experiments/mvt3_analyse.py
uv run python experiments/build_page_data.py                        # numbers for index.html
```

Every measurement is in `results/raw/*.jsonl` (60,300 test measurements, plus the development runs). The analyses can be rerun from those files without any model.

## Files

```
benchmark/     conversation generators: generator.py (exp. 0), provenance{,2,3}.py (exp. 1-3)
baselines/     BM25, embedding search, rule-based extraction, token estimate
experiments/   one runner and one analysis script per experiment
results/       summaries (JSON), raw measurements (results/raw/), thresholds
research/      protocols, result notes, audit of the earlier studies, literature review
learning/      study notes on uncertainty and calibration
tests/         offline tests of the experimental designs
index.html     the page; every figure is drawn from results/results.js
```

Most of `research/` and `learning/` is in French: they are my working notes, kept as they were written. The protocols (`research/protocol_mvt*.md`), the audit (`research/preliminary_studies.md`) and the literature notes (`research/literature/`, `research/novelty_assessment.md`) are in English.

## Citing

See `CITATION.cff`.

## Licence

MIT.
