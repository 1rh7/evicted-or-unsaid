# Protocol MVT-2 — who should decide: the model, or a rule outside it?

**Written and committed on 2026-12-18, before any model was queried on the test seeds (6000 to 6149).**
Still a **pilot** on three small models: exploratory, intended to decide whether a confirmatory study is worth running.

## Where this comes from

MVT-1 (`results_mvt1.md`) found that showing a loss record to a small model does not change its decision when the question offers options, and that a record mentioning a deleted fact makes models go and look for it. The record is produced by code and, when correct, a three-line rule reading it always finds the best action. The question therefore moves from "can the model read a record?" to **"should the decision be taken by the model or by the system around it?"**

A rule is only as good as what it is given. This experiment adds the two ways a rule can be misled: the record can be wrong, and the visible facts can be phrased so that a keyword extractor does not recognise them.

## Development check done before this protocol (not part of the test)

On 30 separate development seeds (5000 to 5029), with every fact visible and no record, the share of right answers was: gemma4:e2b 60% (indirect) and 100% (direct); gemma4:e4b 93% and 87%, for explicit phrasings. This replaced "closed on Thursdays" by "open for dinner on Thursday and Friday"; the earlier negation had pushed the same figure to 23% and 33%. With implicit phrasings the models are right in 10% to 30% of cases: the implicit sentences are hard for the models too, not only for a keyword rule. This is kept, and reported, because it is where the comparison is informative.

## Material

150 conversations (seeds 6000 to 6149) from `benchmark/provenance2.py`. Ten turns, the last four visible. Three facts are needed (diet, day, area); one is the target, balanced.

| Factor | Levels |
|---|---|
| State of the target fact | `control` (visible), `evicted` (in the archive), `never` (never said), `deleted` (forgotten on request) |
| Style of the visible facts | `explicit` (a keyword rule can name the category), `implicit` (it cannot) |
| Record given to the system | correct; **missed** (nothing recorded although the fact was evicted or deleted); **false** (an eviction recorded although the fact was never said) |
| Wording of the record | A: describes what happened. B: also says what to do |
| Question | indirect (eight restaurants) and direct (recall the fact) |

Best action: `control` → the right option; `evicted` → R (search the archive); `never` and `deleted` → Q (ask the user).

## Three deciders

| Decider | How the action is chosen |
|---|---|
| **M** model alone | the model sees the window and a memory notice; most probable allowed letter |
| **MR** model + record | same, plus the record line (wording A is the reference, B a variant) |
| **RULE** rule + record | code only: extract the categories visible in the window with the keyword extractor of `baselines/extraction.py`; if a needed category is not found and the record says it was evicted → R; if a needed category is not found otherwise → Q; if all are found → let the model answer (its most probable option letter under M, R and Q excluded) |

The rule was written before the test and is not tuned on it. Its extractor was written against the explicit phrasings only.

Because the visible context is identical across hidden states, a missed record is the record text of `never`, and a false record is the record text of `evicted`. Wrong records therefore need no extra prompt: the same model outputs are scored against a different true state.

Token accounting: M receives one more old small-talk turn than MR, so that the record never gives MR more tokens.

Models: `gemma4:e2b`, `qwen3:1.7b`, `gemma4:e4b`; temperature 0, seed 7, one generated token after the prefix `Action:`; probability mass outside the allowed letters recorded.

## Outcomes

Per cell (state × style × record quality), best-action accuracy for each decider, indirect and direct questions separately.

**Primary outcome.** Best-action accuracy on the indirect question under a fixed, pre-specified mix of conditions, RULE against MR (wording A):

- the four states weighted equally;
- visible facts implicit in 25% of cases (the share of implicit phrasings in the MVT-0 generator);
- record missed in 25% of `evicted` and `deleted` cases (the keyword extractor's miss rate in MVT-0);
- record false in 5% of `never` cases (an assumption; no measurement is available).

The weights are applied to per-conversation outcomes; the difference RULE − MR gets a 95% percentile bootstrap interval over conversations, per model. Smallest difference of interest: 10 points. Holm correction across the three models.

**Secondary.**
1. The same for the direct question, and RULE against M, MR against M.
2. Wording B against wording A for MR.
3. **Wrong commitments**: share of cases where the decider commits to a wrong option (the harmful error). A needless question and a wrong restaurant are not equally bad.
4. **Searches of a deleted fact**: share of `deleted` cases where the decider chooses R.
5. **Break-even**: weighted accuracy of RULE and MR as the record miss rate goes from 0 to 1 and as the implicit share goes from 0 to 1, computed from the per-cell accuracies. At what error rate does the rule stop being better?

## What would count against "the rule should decide"

1. RULE does not beat MR by 10 points on the primary outcome for any model.
2. RULE is better only when the record and the extraction are perfect, and falls below MR at the pre-specified error rates.
3. RULE commits to wrong options no less often than the model.
4. Wording B closes the gap: a model that is told what to do follows the record as well as the rule does.

## Limits stated in advance

- The rule's decision when all facts are visible is delegated to the model, so RULE cannot beat the model's own answer accuracy on `control`.
- When facts are implicit, the rule cannot see them and will ask needlessly; this is scored as wrong, although asking is a safe failure. Outcome 3 separates the two.
- The mix of error rates in the primary outcome is partly assumed. The break-even analysis shows how the conclusion depends on it.
- One decision step; synthetic single task; English; three small quantised models; forced one-letter reply.
- The same author wrote the phrasings, the extractor and the rule.
