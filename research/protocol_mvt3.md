# Protocol MVT-3 — the same question, without telling the system what the question needs

**Written and committed on 2026-12-18, before any model was queried on the test seeds (7000 to 7149).**
Pilot on three small models, exploratory.

## Why

MVT-2 (`results_mvt2.md`) found that a rule outside the model chooses the best action far more often than the model. Part of that result was built into the design: the rule was told that every question depends on the diet, the day and the area, and its keyword extractor was written for the explicit phrasings. MVT-3 removes both advantages:

1. **The needed facts vary** from question to question and are not given to the system.
2. **The system reads the conversation with the model itself**, through narrow yes/no questions, not with hand-written keywords.

The only things the hybrid system is given are the three category names and the decision policy.

## Material

150 conversations (seeds 7000 to 7149) from `benchmark/provenance3.py`. Same conversations as MVT-2 in structure: ten turns, four visible, three facts, one target.

**Question variants** (same wording, different options):

| Variant | Options differ on | Target needed? | Options |
|---|---|---|---:|
| N3 | diet, day, area | yes | 8 |
| N2+ | the target and one other fact | yes | 4 |
| N2− | the two other facts | **no** | 4 |
| N1+ | the target only | yes | 2 |

An attribute that does not distinguish the options takes the right value in all of them.

**States** of the target: `control`, `evicted`, `never`, `deleted`. **Style** of the visible facts: explicit or implicit. **Record**: correct, missed or false, as in MVT-2. The record uses wording B of MVT-2 (it says what to do), the stronger of the two wordings.

**Best action.** If the target is visible, or not needed (N2−): the right option. Otherwise: R when evicted, Q when never said or deleted.

## Deciders

| Decider | How the action is chosen |
|---|---|
| **M** | the model alone |
| **MR** | the model shown the record (wording B) |
| **RULE-KW** | the MVT-2 rule unchanged: keyword extractor, and all three facts assumed needed |
| **HYBRID** | for each category the model answers two yes/no questions: "is it stated in the messages above?" and "is it needed to choose among these options?" (the second without seeing the conversation). Code then applies the policy: if a needed category is not visible and the record says it was evicted → R; if a needed category is not visible otherwise → Q; else let the model answer (most probable option letter under M) |
| **ORACLE** | the same policy with the true needed and visible sets. An upper bound, not a system |

**Thresholds of HYBRID.** A reply counts as "yes" when P(Yes)/(P(Yes)+P(No)) is at least a threshold. Thresholds were chosen per model and per question on 40 development conversations (seeds 8000 to 8039) to maximise balanced accuracy, and are frozen in `results/mvt3_thresholds.json`:

| Model | "visible" threshold | balanced accuracy on dev | "needed" threshold | balanced accuracy on dev |
|---|---:|---:|---:|---:|
| gemma4:e2b | 3.6e-07 | 0.885 | 0.0089 | 0.770 |
| gemma4:e4b | 0.00014 | 0.951 | 0.211 | 0.947 |
| qwen3:1.7b | 0.875 | 0.654 | 0.911 | 0.533 |

The same system with the plain threshold 0.5 is reported as **HYBRID-0.5**. Three wordings of the "visible" question were tried on development seeds; none worked with a 0.5 threshold for gemma4:e2b, which answers "No" almost always while still giving a higher P(Yes) when the fact is present. The first wording was kept.

Models: `gemma4:e2b`, `gemma4:e4b`, `qwen3:1.7b`; temperature 0, seed 7, one generated token.

## Outcomes

**Primary.** Best-action accuracy under the pre-specified mix of MVT-2 (25% implicit, record missed in 25% of evicted or deleted cases, record false in 5% of never cases, states weighted equally) with the four variants weighted equally: **HYBRID against MR**, per model, 95% percentile bootstrap over conversations, Holm across models. Smallest difference of interest: 10 points.

**Secondary.**
1. HYBRID-0.5, RULE-KW and ORACLE on the same scale; MR against M.
2. Accuracy on N2− alone: does a decider ask or search for a fact the question does not need?
3. Wrong commitments (committing to a wrong option) and searches of a deleted fact.
4. Accuracy of the two perception questions on the test seeds, by style and by variant.

## What would count against a hybrid system

1. HYBRID does not beat MR by 10 points for any model.
2. HYBRID-0.5 is no better than MR: the benefit depends entirely on thresholds tuned per model.
3. The dev-chosen thresholds do not carry over: perception accuracy on test seeds is far below the dev figures.
4. HYBRID over-asks on N2− more than MR does.
5. HYBRID commits to wrong options no less often than MR.

## Limits stated in advance

- The hybrid system needs about six extra one-token calls per question (three categories, two questions). Cost is not part of the accuracy outcome and is reported separately.
- The thresholds were set on only 40 conversations, from the same generator as the test.
- The "needed" question includes a hint ("it is needed only if the restaurants differ on it"); it is part of the system, written before the test.
- One decision step; one synthetic task; English; three small quantised models; forced one-token replies; category names given.
- The same author wrote the generator, the prompts and the policy.
