# Closest works, read in full: what a "loss record" has and has not been tested for

Read on 2026-12-18. Source for every paper: the arXiv HTML version (`https://arxiv.org/html/<id>`), downloaded and read locally as plain text.

Hypothesis under test in our project: a deterministic record of what was evicted from an LLM's context (a "loss registry") changes what a small conversational model does (answer / retrieve / ask the user / abstain) and how calibrated it is, when the memory store, the retriever and the token budget are held fixed.

## Reading coverage (what "from full text" means here)

| # | Paper | Main body | Appendices |
|---|---|---|---|
| 1 | Context Bookmarking, 2612.12493 | read in full | A-D read in full; E (prompt templates) only its first lines |
| 2 | ARC, 2607.25066 | read in full | Appendix A (proofs) and B (ablation) prose read; hardware/HBM tables and Appendix C (AMD) not read |
| 3 | TierMem, 2602.17913 | read in full | A-E prose read; prompt figures (F) not rendered in HTML text; hyperparameter tables skimmed |
| 4 | MemR3, 2512.20237 | read in full | B.3 and C read; other appendices searched by keyword only |
| 5 | Knowing the Store, 2610.04794 | read in full | the appendix is about 12,000 lines; searched by keyword and read the passages on the answer stage, abstention, calibration and budgets; not read end to end |
| 6 | What Eviction Destroys, 2609.08279 | read in full | not read (A-D) |
| 7 | Evidence-retention benchmark, 2612.22551 | read in full | supplementary material (S1-S13) is not part of the HTML and was not read |
| 8 | Will My Assistant Remember My Allergy?, 2609.05767 | read in full | no appendix |
| 9 | AbsenceBench, 2506.11440 | read in full | appendices A-D not read |

Caveats that apply throughout:
- Table cells were read from the HTML-to-text conversion; numbers quoted below come from prose or from tables I read line by line. Where I rely on a table I did not read cell by cell, I say so.
- All quotes are verbatim and under 25 words; the section name follows each quote.
- No answer below comes from an abstract alone. Where a detail was not found in what I read, I write "not found in the text read" instead of guessing.

---

## 1. Recoverable Context Compression for Long-Horizon LLM Agents (Context Bookmarking, CB) - arXiv:2612.12493

All answers: **from full text**.

**a. What is stored when something leaves the context; code or model?**
- The full original tool output goes to a key-value "bookmark store"; a typed pointer ID stays in context (e.g. `b1.s1`, with a type tag for search / read / test / edit / other).
- "Each removed piece leaves a typed pointer in the active context, and the agent recovers the original verbatim through load." (Introduction)
- Stage 0 (masking outputs to pointers) is code: "This step is deterministic and requires no LLM call." (Method, Context Bookmarking)
- The replaced line records length and pointer: "replace every tool observation with a line that records the output length and typed pointer." (Appendix B, Branch state)
- Stages 1 and 3 are model-written summaries that cite pointer IDs; the pre-summary transcript is also stored under a pointer (`b1`, `m1`).
- So: pointer + type tag + output length written by code; summaries written by the model.

**b. Ablation that removes the pointer/record with the same store and retriever?**
- Yes, the closest thing in the set, in two forms (RQ3, Table 5 and "Pointer lookup vs. search and revisiting"):
  1. Remove the `load` tool, keep branches and cascade: BC-Plus 71.8 vs 73.4 with load; Verified 71.0 vs 72.6. "adding load raises it by 1.6 pp more, the same gain as on Verified" (RQ3).
  2. Keep the same store, replace pointer lookup with search: "replacing load with embedding or BM25 search over the same store scores 69.4 and 71.9 ... against 73.4 for CB." (RQ3)
- Also: "+ load" on plain summarization does not help on BC-Plus (68.9 vs 69.4 baseline, Table 5), and "Summarization with search over its own original outputs scores 69.2 to 69.5" (RQ3).
- What it is not: the ablation removes the retrieval tool or swaps the retrieval mechanism. It never keeps the retriever fixed while removing only the in-context record.

**c. Token budgets equalised; pointer space counted?**
- All methods share one cap on model input ("We set max_input_tokens from 16K to 200K", Implementation Details; primary 32K). Pointers and branch records live in the active context, so they sit inside that cap.
- No separate accounting of tokens spent on pointers. Reported instead: "loaded text is 1.2% of input tokens there and 0.04 to 0.09% on the code benchmarks." (RQ1, Efficiency)
- Cost caps differ slightly across conditions ("$5 for Summarization on Verified at 16K to 64K", Implementation Details).

**d. Ask-the-user / clarification / abstention; calibration or risk-coverage?**
- None. Only metric is resolve rate with paired McNemar tests. No user in the loop.

**e. Evicted vs never provided vs deleted on request?**
- Not tested. The only related axis is persistent vs ephemeral observations (whether the environment can return the content again).

**f. Models, benchmarks, setting**
- Claude Sonnet 4.5 (main); Claude Haiku 4.5 and Claude Opus 4.6 on BrowseComp-Plus only.
- SWE-bench Verified (500), SWE-bench Pro (731), TerminalBench 2 (89), BrowseComp-Plus (830).
- Tool-agent setting (mini-SWE-agent with bash; custom search/open_page agent). Not conversational. No small open model.

**g. Main results and stated limitations**
- At 32K: CB 72.6 / 49.2 / 48.3 / 73.4 on Verified / Pro / TB2 / BC-Plus (Table 2). Lead over the strongest irrecoverable baseline: 1.2, 0.1, 5.6, 3.9 pp.
- Gains concentrate where observations are ephemeral; on persistent benchmarks "CB, Summarization, and Context-Folding stay within 1.8 pp" (RQ2).
- Load use is sparse: "our method makes only 2.57 load calls per instance in the main context" (RQ1).
- Failure analysis: "19% opened such a page but never loaded it, and 44% loaded one but still answered wrongly." (RQ1, Recovery behavior)
- Limitations (Appendix D): "the summaries that remain in active context are still LLM-generated and lossy"; "CB relies on the model to open branches and to name the pointers it needs."; "A model that does not follow the branch and load tool protocol gains little from it".
- "Main results are single runs at temperature 0" (Implementation Details).

**h. Threat or support for our hypothesis**
- Threat to novelty: a deterministic, code-written, typed record of evicted content with a same-store comparison against search already exists, and it shows an end-task gain (pointer 73.4 vs BM25 over the same store 71.9).
- Support: the gain is modest and depends on the model following the protocol; the paper says nothing about small models, conversation, asking the user, abstention or calibration.
- Caution for our design: the benefit came from exact addressing (pointer resolves to verbatim content), not from the model merely knowing something was lost. A registry without an addressable store behind it is a different treatment.

---

## 2. Addressable Recall Compaction for Long Context-Window Control in AI Agents (ARC) - arXiv:2607.25066

All answers: **from full text**.

**a. What is stored; code or model?**
- Full observation in an append-only store under a hash ID; in context a citation stub remains.
- "ARC leaves a citation §id containing its fixed head preview, tail preview, metadata, and a _recall §id hint." (Proposed Method, ARC Algorithm)
- ID is computed by code: "SHA1 over the action signature, an ASCII unit-separator byte, and the observation." (ARC Algorithm)
- Compaction is code: "Summarize is deterministic and does not call an LLM" (ARC Algorithm).
- Note the stub is more than a pointer: it carries head and tail previews of the content.
- Under pressure, stubs shrink: "older already-cited entries are collapsed from full citation stubs to bare §id references." (ARC Algorithm)

**b. Same-store ablation removing the pointer?**
- No. The ablations (Appendix B) sweep recall budget, forced-compaction schedule and fixture size. RAG_memory is a separate baseline system, not ARC's store with citations removed.
- Nothing isolates "citation in context" from "store + recall tool".

**c. Token budgets equalised; pointer space counted?**
- Same context window per model: "each method is compared under the same model scale, context budget, and per-call generation cap." (Models Configuration)
- Citation overhead is acknowledged but not quantified in the paper: "Each ARC citation ... also adds a small, fixed token overhead relative to discarding an observation outright" (Discussion and Limitations, Scope and overhead).
- The conclusion lists "quantifying ARC's own token overhead" among "The main open questions" (Conclusion).

**d. Ask / clarify / abstain; calibration?**
- No such action. `no_ans` counts runs with no accepted submission and "is diagnostic rather than a separate success metric" (Benchmarks, Evaluation metrics). No calibration metric.
- The harness actively removes hesitation: needle evaluations "can be confounded by self-doubt"; "a model may find a random token but hesitate to submit it." (Benchmarks)

**e. Evicted vs never provided vs deleted?**
- Not tested. Store is append-only by assumption.

**f. Models, benchmarks, setting**
- "Qwen3-8B with a 16k context window and Qwen3-32B with a 32k context window" (Abstract), served with vLLM. These are small open models.
- Synthetic needle-in-a-haystack (3 seeds x 1000 tasks) and LongBench-v2 hard subset (311 tasks, 3 seeds).
- Tool-agent loop with a `_recall` action. LongBench-v2 includes a long-dialogue-history category, but the setting is not an interactive conversation.

**g. Main results and stated limitations**
- Needle: ARC 99.00% (8B) and 99.80% (32B) vs RAG_memory 79.57% and 96.67% (Table 2, read cell by cell).
- LongBench-v2 hard: 27.47% (8B) and 32.47% (32B), "improving over the strongest baselines by +1.64 and +1.80 points" (Results).
- At the smallest recall budget ARC loses its lead: "ARC is competitive but not the top performer" (Appendix B, Recall_budget for Longbench task).
- The guarantee is mechanism-level only: "it does not ensure that the language model will choose the correct address or reason accurately once the content is retrieved." (System-Level Guarantee)
- Limitations: "All experiments use the Qwen3 model family" (Discussion and Limitations).
- Open question stated by the authors: "understanding why implicit retrieval still wins on dialogue-history tasks" (Conclusion).

**h. Threat or support**
- Threat to novelty: code-written eviction stubs with small open models (8B) already exist and beat RAG-style memory on verbatim recall.
- Support: no same-store ablation, no accounting of stub tokens, no ask/abstain, no calibration.
- Specific warning: the authors report that implicit retrieval wins on dialogue-history tasks, which is our setting. The largest ARC gain is on a synthetic needle task where the stub's head/tail preview and a banner-labelled needle make the right ID easy to pick.

---

## 3. From Lossy to Verified: A Provenance-Aware Tiered Memory for Agents (TierMem) - arXiv:2602.17913

All answers: **from full text**.

**a. What is stored; code or model?**
- Nothing is "evicted from context" here. The loss is write-time summarisation. Raw history is kept as immutable ~1000-token pages (Tier-2); each Tier-1 summary entry carries page IDs.
- Entry contents: "(i) a concise summary, (ii) a dense embedding for retrieval, and (iii) provenance links (ρ)" (2.1 Architecture).
- Summary is model-written; the link is attached by code as metadata: "We set raw_log_id ← page_id in Mem0 metadata" (Appendix A.2, Provenance).
- The pointer says where the source is. It does not say what the summary dropped.

**b. Same-store ablation removing the pointer?**
- Yes (5.3, Table 4). "No-Linked, an otherwise identical system where escalation performs global retrieval (BM25) without prioritizing linked raw pages." (5.3)
- Result on LoCoMo: "Linked achieves 85.1% accuracy compared to 83.6% for No-Linked (+1.5pp), with similar routing rates." (5.3)
- "Acc.@R rises from 77.5% to 81.7% (+4.2pp), while the Answer path remains unchanged." (5.3)
- Paired detail: when both escalate, "Linked answers 31 queries correctly that No-Linked answers incorrectly, whereas the reverse occurs in 25 cases." (Appendix C.2) No significance test is reported for the ablation in the text read.
- Caveat: the pointer changes which pages are read first, so the retrieval path differs between arms. The stores are the same; the retriever behaviour is not.

**c. Token budgets equalised?**
- No. Tokens are reported, not matched: Linked 3980 vs No-Linked 3832 input tokens per query (Table 4). "Linked incurs slightly higher token usage" (Appendix C.3).
- Router overhead is accounted: "Routing overhead is 678 tokens/query on average" (5.1).

**d. Ask / clarify / abstain; calibration?**
- Binary router: "outputs a binary decision: Answer or Escalate." (2.2, Router Policy). No ask-the-user, no abstain action.
- Router scored by escalation rate, recall on oracle-hard cases and F1. No calibration, selective-prediction or risk-coverage metric.
- Calibration appears only as future work: "better calibration and sufficiency detection" (Appendix E).

**e. Evicted vs never provided vs deleted?**
- Not tested. Closest: an error taxonomy separating "missing information" (41.3% of summary-only errors) from "over-generalization" (28.8%) (5.5.2), and the Unverifiable Omission Rate.

**f. Models, benchmarks, setting**
- "We use GPT-4.1-mini as the backbone in memory systems." (4.1.1) Router is a small LoRA-fine-tuned model (SFT from a GPT-5 teacher, then GRPO); its base model name was not found in the text read.
- LoCoMo (n=1540) and LongMemEval. Conversational memory QA, not tool-agent.

**g. Main results and stated limitations**
- LoCoMo: router 0.851 vs raw-only 0.873, "reducing average input tokens by 54.1% and latency by 60.7%" (4.2).
- LongMemEval overall: summary-only 0.678, router 0.752, raw-only 0.808 (Table 2).
- Summary-centric baselines "exhibit high omission rates (14.7%–23.3%)" on LoCoMo (4.2).
- Router failure mode: "148 of these are false cache hits—the router answers from Tier-1 although summaries do not contain the gold evidence" (5.6).
- Escalation does not rescue most cases: "In 240 cases (55.7%), the router correctly escalates, yet the final answer remains wrong." (5.6)
- No dedicated limitations section; main evaluation disables write-back.

**h. Threat or support**
- Threat to novelty: a same-store pointer ablation in a conversational setting exists, with a small positive effect confined to the retrieve path.
- Support: the effect is +1.5 pp without a reported test, budgets are not matched, and the outcome is accuracy only.
- Strong support for studying action choice: about a third of summary-only errors are cases where the model answers although evidence is missing. That is exactly the decision a loss record would target, and TierMem addresses it with a trained router, not with a record.

---

## 4. Knowing What is Missing: Efficient Conversational Memory via Explicit Evidence-Gap Tracking (MemR3) - arXiv:2512.20237

All answers: **from full text**.

**a. What is stored; code or model?**
- The title is misleading for our purpose. "Missing" means evidence a query still needs, not content evicted from context.
- State is "grounded information (evidence) and unresolved information requirements (gaps)" (Abstract), written by the model: "The deployable system approximates this behavior with an LLM state estimator" (3.2).
- Retrieved snippets are dropped after absorption: "Once newly retrieved snippets are assimilated into the state ..., the raw retrieved texts are explicitly masked from future contexts." (3.3)
- No record of what was masked is shown to the model. Snippet IDs are used by code only to avoid re-retrieval: "Retrieval excludes previously retrieved snippets by their stable identifiers" (3.3).

**b. Same-store ablation removing the record?**
- Not for a loss record. Ablations (Table 4, 4.5) are: without masking, without refinement query, without reflection.
- "Disabling the “absorb and discard” masking (w/o mask) causes a severe degradation (81.55% → 68.54%)" (4.5). This shows that keeping raw history hurt in their loop; it does not test a record of what was dropped.
- Backend swap (RAG vs Zep) holds the controller fixed, the reverse of what we need.

**c. Token budgets equalised?**
- No. Token use is an outcome, not a controlled variable ("retrieving only 1%-5% of the full conversation tokens", Abstract).

**d. Ask / clarify / abstain; calibration?**
- Actions are "retrieve, reflect, and answer" (Abstract). No ask-the-user, no abstain.
- When the budget runs out the system answers anyway: "a maximum iteration budget nmax that forces termination (answer) once exhausted" (Appendix C).
- LoCoMo's unanswerable items are removed: "we exclude the adversarial category." (4.1)
- No calibration metric. The related-work section credits another system (MemGuide) with "missing-slot tracking to select memories and guide user elicitation" (2), which MemR3 does not do.

**e. Evicted vs never provided vs deleted?**
- Not tested.

**f. Models, benchmarks, setting**
- GPT-4o-mini (main), GPT-4.1-mini, GPT-5-mini, DeepSeek-V3.2, Claude-haiku-4.5, Gemini-2.5-flash; GPT-5.6 Terra in an appendix table. Judge: GPT-4.1. No small open model.
- LongMemEval-S (500 questions, about 115k tokens) and LoCoMo. Conversational memory QA.

**g. Main results and stated limitations**
- LoCoMo, GPT-4o-mini: "the RAG-backed MemR3 achieves an overall score of 81.55% (+6.01% over vanilla RAG)" (4.3).
- Human audit: "The state preserves answer-critical evidence in 105 of 129 retrieval-success cases (81.4%)." (4.5)
- Oracle state "raises human answer accuracy from 63.2% to 84.2%, identifying state estimation as a remaining bottleneck." (4.5)
- Limitations (5): "the current system lacks a rollback mechanism, so errors or omissions introduced during state compression may persist"; "we leave provenance-guided replay as future work".

**h. Threat or support**
- Not a competitor on the loss-record question despite the title. No false novelty risk from it, provided we do not describe it as tracking evicted content.
- Support: the authors name the absence of a path back to masked snippets as a limitation and leave provenance-guided replay open. About 19% of retrieval-success cases lose answer-critical evidence in the model-written state, with nothing telling the model so.
- Threat to a naive design: the w/o-mask result shows that putting more history-related text back in the prompt can cost 13 points. Registry tokens are not free.

---

## 5. Knowing the Store: What a Memory Backend Must Write Down Before an Agent Can Read It - arXiv:2610.04794

All answers: **from full text** (main body in full; appendix by targeted reading, see coverage table).

**a. What is stored; code or model?**
- A "lifecycle summary" of the store, shown before retrieval: "record counts by lifecycle state and a list of attribute names." (Abstract) Values are removed.
- States are "active, superseded, retracted and expired" (3, Records and intent). These are store lifecycle states, not context eviction.
- "The lifecycle summary is maintained outside query time." (3, Names and counts)
- In the experiments it is rendered by code, either from ground-truth manifests or from fields the backend exposes ("a store-written summary uses fields the backend exposes", 4). Backend fields are themselves produced by each backend's (model-driven) write path.
- No backend maintains it: "no backend tested here is shown maintaining the summary" (9 Limitations).

**b. Same-store ablation removing the record?**
- Yes, on a monitoring judgment (not on answers). "A question-only prompt omits the summary; a prompt with the summary adds only that text." (4)
- Same store, same retriever, record on/off: "Mini scores 0.73 with the default summary, 0.69 with the retrieved records and their ground-truth tags, and 0.83 with both" (7). The gain of both over summary alone is called reliable.
- Not uniform across models: "Haiku’s score with both stays within tolerance of its summary alone" (7).
- Names vs counts ablated: "With every count deleted, mini and Haiku score as before ...; given the counts alone, they fall by 0.14." (5.1)
- Critical control: a no-model baseline. "none of five language models reliably beats a cosine-similarity lookup over the names" on short lists (Abstract).

**c. Token budgets equalised?**
- Partly. The retrieval comparison matches line budgets ("the always-on fetch reaching as far as the model-gated one at the matched budget", 7).
- The summary's own tokens are not charged against a budget in the summary vs question-only comparison (it "adds only that text").

**d. Ask / clarify / abstain; calibration?**
- No ask-the-user action.
- Main metric is AUROC of an elicited probability; the paper explicitly studies "monitoring only" and leaves control out: "nothing here shows that a better judgment changes an answer." (9 Limitations)
- Abstention is counted in an exploratory answer stage (Appendix E.10), e.g. "15 of GPT-4.1 mini’s 28 in-view misses under retrieval alone are abstentions with the record on the page".
- Calibration is reported post hoc (Appendix G): "Expected calibration error on the intact-summary score falls from 0.1741 to 0.0146 under an isotonic map"; raw scores are "about 3.9× over-confident"; selective risk improves "from 0.0615 to 0.0373".
- Authors' reading: "the elicited number behaves as a ranker rather than a probability." (Appendix G, Figure 5 caption)

**e. Evicted vs never provided vs deleted on request?**
- The nearest test in the whole set. Labels separate present / present-negative / absent, and states separate superseded / retracted / expired. A user cancelling a plan is a retraction; "absent" is never-provided.
- Each question is asked "against three versions of one store that differ in one attribute" (Abstract).
- Not covered: context eviction (no such state), and true deletion ("where deletion or access revocation is not required", 10).

**f. Models, benchmarks, setting**
- GPT-4.1 mini, Haiku 4.5, GPT-5.6 Luna, GPT-5.6 Sol, Opus 5; Kimi K3 (open weights) for cross-vendor replication. No small local model.
- Synthetic: "one bank of 40 synthetic personas" (9); 148 questions x 3 store versions = 444 items; 661-question full obligation set. Backends: FR-Bank, Mem0, A-MEM, Graphiti.
- Conversational personal-memory setting, pre-retrieval judgment.

**g. Main results and stated limitations**
- Stronger readers gain from counts; smaller ones do not: "The stronger readers’ lead comes from counts the smaller models do not use." (10)
- Smaller models fail to apply a stated rule: "mini and Haiku, told the same rule, score 0.48 and 0.55." (5.3)
- Real backends write poor records: under FR-Bank's own metadata scores "fall from 0.73, 0.82 and 0.75 to 0.60, 0.71 and 0.59." (Abstract)
- "34 of 106" registered predictions "came out otherwise" (4).
- Limitations: "All stores are synthetic; control, whether a better judgment yields a better answer, is left to a later study." (Abstract)
- Answer stage is exploratory with unvalidated detector: "its human validation is specified ..., with its workbooks built and no label collected at submission" (9).
- An explicit instruction to respect tags barely moved answers: "GPT-4.1 mini’s answers are byte-identical under it on 310 of the 452 views." (Appendix E.10)

**h. Threat or support**
- Strongest methodological threat. Any gain from a record must be compared with a no-model baseline that reads the same record; here a cosine lookup over the names matched the models on short lists.
- Strongest threat to the "small model" part: the smaller readers did not use count information and did not follow an explicit rule.
- Support: the paper stops at monitoring. Whether a record changes the action or the answer, with calibration measured as a primary outcome, is declared out of scope. Context eviction is not one of its states.

---

## 6. What Eviction Destroys: A Restore-Counterfactual Audit of Forgetting in Agent Memory - arXiv:2609.08279

All answers: **from full text** (main body; appendices not read).

**a. What is stored when something is evicted?**
- Nothing. Evicted units are gone from the store and no marker is left. The paper is a measurement instrument: "We do not propose a new memory system or rank policies." (1 Introduction)

**b. Same-store ablation removing a pointer?**
- No pointer exists, so no such ablation. The intervention is the opposite: put the gold evidence back and rerun the same reader ("reinstates the question’s gold evidence in the read-time context and reruns the same reader", Abstract).

**c. Token budgets equalised?**
- Yes for the store: caps of "8k, 30k, and 80k tokens are all binding" (4, Budgets), identical across policies.
- Restoration is under a fixed cap: "Restoration forces Gq ahead of ranker results under a fixed cap" (3.1). An equal-length placebo control is reported (3.3, A3).

**d. Ask / clarify / abstain; calibration?**
- Excluded by design: "We use all 470 evidence-labeled questions and exclude abstention questions, which have no gold location to restore." (4, Data)
- The oracle-answerable filter excludes "abstention behavior" (3.3, A1).
- The reader's behaviour after eviction is shown only anecdotally: "FIFO has evicted the session that records it, and the reader answers “I don’t know.”" (3.1, A worked case)
- No calibration metric for the reader ("calibrated the judge" refers to grading stability).

**e. Evicted vs never provided vs deleted on request?**
- Separates evicted (irreversible) from retained-but-not-retrieved (recoverable) from present-but-unused (residual).
- Does not test never-provided or deleted-on-request. Deletion is discussed only as ethics: forgetting "may be necessary to meet privacy and data-protection requirements" (6, Ethics).

**f. Models, benchmarks, setting**
- GPT-4o-mini as reader and judge; GPT-5.4-mini as robustness reader; GPT-5.5 as audit judge.
- LongMemEval-S, 470 evidence-labelled questions, histories of about 102k tokens. Conversational memory QA.
- Policies: FIFO, random, redundancy-aware, LLM-importance, plus a destructive control.

**g. Main results and stated limitations**
- At 80k under top-k retrieval the irreversible share of restorable errors is "0.67–0.73 for FIFO, random, and redundancy-aware eviction, compared with 0.60 for LLM-importance. At 8k tokens, it reaches 1.00" (Abstract).
- "98% of irreversible cases are not latent in retained memory" (3.3, A3).
- Retrieval regime matters: "budget–accuracy frontiers are not directly comparable unless their retrieval regimes are reported." (6)
- Residual errors are reader failures: "the gold is present, but the reader fails to reason correctly over it" (5.4).
- Limitations: "The study uses a single benchmark, two readers, and one primary judge"; "The audit requires gold labels and an oracle-answerable filter" (6).

**h. Threat or support**
- Support, and a design constraint. Under tight budgets most loss is destruction that no retriever can fix, so "retrieve" is often the wrong action and ask/abstain is the only correct one. That is where a loss record could matter.
- The paper removes exactly the questions (abstention) and behaviours our hypothesis is about, so it leaves them untested.
- Constraint: our comparison must report the retrieval regime and separate evicted-and-destroyed from retained-but-unretrieved, or the result will not be comparable.

---

## 7. Testing Context Compression for Long AI Agent Runs: An Evidence-Retention Benchmark - arXiv:2612.22551

Title found: **"Testing Context Compression for Long AI Agent Runs: An Evidence-Retention Benchmark"**.

All answers: **from full text** (main body; the supplementary sections S1-S13 were not available in the HTML and were not read).

**a. What is stored when something leaves the context?**
- Content is removed; some methods leave a marker in the compressed text. The compressed context is defined as "including the method’s header or omission marker" (3.5 Metrics). Marker format is in the supplement, not read.
- The prompt names the method: "The prompt named the method identifier, which lets a runner condition its caveats on the label" (3.4 Runners).
- Rule-based conditions are code; LLMLingua-2 and summaries are model-based. Nothing is addressable or recoverable: "Each runner answered in one turn, so evidence that compression removed was gone." (5.4)
- In the compaction arm the model itself is asked what it lost.

**b. Same-store ablation removing the marker/record?**
- No. There is no store or retriever, and no condition varies the omission marker or the method label alone. The authors list the label as a validity threat instead (6, Internal validity).

**c. Token budgets equalised; marker space counted?**
- Yes, the best budget control in the set. Compressors are held to about the same savings, and the marker is inside the counted compressed context (3.5).
- Matched on average only: "The savings are matched on average and not per case" (3.3).

**d. Ask / clarify / abstain; calibration?**
- Partial. The prompt requires a statement of "any missing evidence caused by compression" (3.4). This is reported "as a diagnostic outside Q" (3.5).
- The authors found their own acknowledgment score was an artefact: it "matched the prompt’s own wording in 131 of 132 runs" (4.5).
- Self-report of loss is unreliable: "The model’s own statement of what it had lost matched the measured loss in only 35 of the 85 runs." (4.7)
- No ask-the-user action, no calibration or risk-coverage metric. Judges score an element 0 when "declared undeterminable" (3.6).

**e. Evicted vs never provided vs deleted?**
- Not tested. Every gold phrase is in the original context by construction ("full-context retention is 1 by construction", 3.2).

**f. Models, benchmarks, setting**
- Batch 1: Codex CLI with gpt-5.4-mini; Claude Code with claude-sonnet-4-6. Batch 2: Claude Code with claude-sonnet-5-5 and claude-haiku-4-5. No small open model as answerer.
- 17 cases: 9 short (6 authored, 3 public excerpts) and 8 SWE-agent trajectories from SWE-bench Verified; 1,630 runs.
- Agent CLI tools answering in a single turn with tools disabled. Not conversational.

**g. Main results and stated limitations**
- "At the same savings the share of evidence kept ran from none to all of it" (Abstract).
- Retention predicts the answer: judges "credited 0.929 of the elements whose identifier survived compression and 0.014 of those whose identifier was removed." (4.6)
- Model-written summaries invent content: "137 of the 870 distinct identifier-like tokens" in the trace summaries occur in neither trace nor task (4.2).
- Smaller model loses more: "the smaller batch-2 model lost more under compression than the larger one" (4.3).
- Native compaction "kept about four fifths of the gold phrases verbatim (0.78)" (4.7).
- Limitations: single-turn design ("the runs model only the step after compression", 6); small case set; informed filters are an upper bound; model-tier contrast confounded with extended thinking.
- Recommendation by the authors: an agent "should leave a record of what was presented, what was removed, by which method" (5.4). This is for auditors, not tested as model input.

**h. Threat or support**
- Support for the premise: without a deterministic record, the model's own account of its loss is right in 35 of 85 runs.
- Threat to measurement: an instruction to report missing evidence makes nearly every compressed run report it. Our ask/abstain measure must not be something a prompt label alone can trigger; we need a control where the registry is present but wrong or uninformative.
- The paper recommends a loss record but only as an audit artefact; it never feeds one to the model and measures the effect.

---

## 8. Will My Assistant Remember My Allergy? What Personal LLM Assistants Forget When Conversation Memory Is Compressed - arXiv:2609.05767

All answers: **from full text**.

**a. What is stored when something is evicted?**
- Nothing. The paper studies KV-cache eviction: blocks are dropped and no marker remains. "each keeps exactly B blocks" (4).
- A separate proof-of-concept episodic store holds model-extracted facts: "a single untuned prompt asking the same model to extract durable facts, re-injected at query time" (6).

**b. Same-store ablation removing a pointer?**
- No pointer and no such ablation. The store proof of concept is one number: it "recovers the allergy in 0.51 of cases, against 0.00 for any compressed cache." (6)

**c. Token budgets equalised?**
- Yes among eviction policies: "the attention sinks and the recency window counted inside B, so no policy gets extra capacity" (4).
- The authors show how nominal budgets mislead: "A nominal 20% cache is a 4% scoring cache" (5.3).
- The episodic store's tokens are not budget-matched against the cache conditions (not discussed in the text read).

**d. Ask / clarify / abstain; calibration?**
- Asking is observed, not designed and not a controlled outcome: "on PA-Bench 99% (196/198) of failures were repair requests—the assistant asked the user to re-supply the fact" (6).
- "not one confabulated a different drug or contact." (6)
- The authors warn it is not guaranteed: "That benign mode is the model’s honesty, not a policy guarantee." (6)
- They propose but do not test surfacing the gap: "“I have no record of medication allergies, is that right?”" (6).
- No calibration or risk-coverage metric; outcome is substring recall.

**e. Evicted vs never provided vs deleted?**
- Not tested. One remark: "“the cache probably evicted it” is not a deletion guarantee." (6)

**f. Models, benchmarks, setting**
- Small open models: Qwen2.5-7B-Instruct (main), Llama-3.2-3B, Qwen3-8B.
- Synthetic multi-turn needle benchmark, PA-Bench (100 templated 30-round assistant conversations, six safety-critical fact types), plus LongBench, RULER, LongMemEval, LoCoMo.
- Conversational personal-assistant setting, on-device framing. Eviction is at KV-cache level, not text level.

**g. Main results and stated limitations**
- With the question hidden at compression time, recall collapses: on PA-Bench "hiding the question turns query-visible recall of 0.83–0.87 into 0.00–0.01, against 0.97 with full memory." (8)
- Recall returns only with budget: 0.00 at 20%, 0.43 at 40%, 0.80 at 60%, 0.965 at 80% (Table 4).
- The store moves the problem: "its recall equals its extraction coverage (0.51)" (6).
- Limitations: "PA-Bench is templated"; "One-shot selection is an optimistic abstraction" (7).

**h. Threat or support**
- The most direct threat to our expected effect size. With small open models and no loss record at all, 99% of failures were already requests to the user and none was a confabulation. If the baseline already asks, a registry has little room to increase asking.
- That figure comes from templated direct-recall questions ("Which medication am I allergic to?"). It says nothing about indirect questions where the missing fact is not named (the Friday sinus-infection case in their own introduction), nor about over-asking when the fact was never given.
- Support: the authors call for exactly this ("an interface that asks rather than invents", Abstract) and leave it untested. The setting, model sizes and safety framing match ours.

---

## 9. AbsenceBench: Language Models Can't Tell What's Missing - arXiv:2506.11440

All answers: **from full text** (main body; appendices not read).

**a. What is stored when something is removed?**
- By default nothing. In one analysis a placeholder string is inserted by code at each omission: "we explicitly mark omissions in the modified context using placeholders" (4.2). Two forms: "<missing line>" and ten underscores.
- The placeholder marks position only. It carries no ID, category or content, and nothing is recoverable from it.

**b. Ablation with and without the marker?**
- Yes, on the same documents, but there is no store or retriever. "using “<missing line>” as the placeholder performs better, with an average boost in performance of 41.9%." (4.2)
- "Llama-4-Maverick achieves the highest improvement of 54.5% overall." (4.2) These are percentage increases in F1 over the no-placeholder baseline (Table 5 caption).

**c. Token budgets equalised?**
- No. Placeholders add tokens and this is not controlled or discussed.

**d. Ask / clarify / abstain; calibration?**
- None. Metric is micro F1 over the set of omitted elements.

**e. Evicted vs never provided vs deleted?**
- Not tested. Only deliberate deletion from a document the model also sees in full.

**f. Models, benchmarks, setting**
- 14 models, including Gemini-2.5-flash, Claude-3.7-Sonnet, o3-mini, GPT-4.1-mini, Llama-3.3-70B, Qwen2.5-72B, QwQ-32B, Mixtral-8x7B. The smallest open-weights models are QwQ-32B and Mixtral-8x7B; no 3B-8B model.
- 4,302 instances over poetry, numerical sequences and GitHub PRs; average context 5K tokens.
- Single-prompt document comparison. Neither conversational nor tool-agent.

**g. Main results and stated limitations**
- "even state-of-the-art models like Claude-3.7-Sonnet achieve only 69.6% F1-score" (Abstract).
- Small-model gap: Mixtral-8x7B "attains only a 14.7% F1-score on the AbsenceBench" despite a perfect needle score (3.2).
- Insertions are easy, omissions hard: "a substantial average performance drop of 56.9% under the AbsenceBench task setting" (3.2).
- Limitations (7): "Our benchmark exclusively evaluates surface-form omission"; the side-by-side format "may not reflect naturalistic settings"; "we did not compute error bars or significance testing".

**h. Threat or support**
- Support for the mechanism: an explicit code-inserted token standing for absent content gives a large gain, consistent with "Transformer self-attention struggles to anchor on information gaps." (4.2)
- Limits of that support: the original is in the prompt, the task is to list omissions, and the marker adds tokens with no budget control. It does not show that a marker changes downstream action or calibration.

---

## Summary table (questions b, c, d, e)

Legend: yes / no / partial / unclear. "Partial" is explained in the notes column.

| # | Paper | b. Same-store ablation of the pointer/record | c. Budgets equalised, record tokens counted | d. Ask / abstain action, or calibration metric | e. Evicted vs never-provided vs deleted tested | Notes |
|---|---|---|---|---|---|---|
| 1 | Context Bookmarking | partial (yes for lookup mechanism) | partial | no | no | Pointer load vs BM25/embedding over the same store: 73.4 vs 71.9/69.4. Retriever is what changes. Shared input cap; pointer tokens not itemised. |
| 2 | ARC | no | partial | no | no | Same context window for all methods; stub overhead acknowledged, not quantified. |
| 3 | TierMem | partial (yes, retrieval path differs) | no | no | no | Linked vs No-Linked: 85.1 vs 83.6. Answer/Escalate router, no ask/abstain, no calibration. |
| 4 | MemR3 | no | no | no | no | "Gap" is query-evidence gap, not eviction. Unanswerable category excluded. |
| 5 | Knowing the Store | yes (monitoring AUROC only) | partial | partial | partial | Summary on/off with same store and retriever. ECE and selective risk post hoc in appendix; abstention counted in an exploratory stage. Retracted vs absent vs superseded tested; eviction and deletion not. |
| 6 | What Eviction Destroys | no | yes | no | partial | Nothing stored on eviction. Separates evicted from retained-but-unretrieved. Abstention questions excluded. |
| 7 | Evidence-retention benchmark | no | yes | partial | no | Omission marker inside the counted context. Missing-evidence statement is a diagnostic; self-report correct in 35/85 runs. |
| 8 | Will My Assistant Remember My Allergy? | no | yes (among cache policies) | partial | no | Asking is observed (99% of failures), not a designed or calibrated outcome. |
| 9 | AbsenceBench | partial (marker on/off, no store) | no | no | no | Placeholder gives +41.9% average F1 increase; adds unaccounted tokens. |

---

## What remains untested after reading these in full

None of the nine papers runs the experiment our hypothesis describes, but several of its parts exist and must be cited as prior art. Code-written, deterministic records of evicted content with an ID are already published (Context Bookmarking, ARC), including with small open models (ARC, Qwen3-8B). A same-store comparison of pointer lookup against search exists for tool agents (Context Bookmarking, +1.5 pp over BM25 on the same store), a pointer on/off ablation exists for conversational memory (TierMem, +1.5 pp, retrieval path not held fixed), and a record on/off comparison with store and retriever fixed exists for a pre-retrieval monitoring score (Knowing the Store). So "first loss record", "first deterministic pointer" and "first same-store ablation" would all be false claims. What I did not find in any of the nine is the following combination. First, no paper holds the store, the retriever and the token budget fixed at once while toggling only the in-context record, with the record's tokens charged to the budget; the two papers with real budget control (the evidence-retention benchmark and the allergy paper) have no record to toggle, and the papers with a record do not itemise its tokens. Second, no paper treats the four-way action (answer / retrieve / ask the user / abstain) as the outcome: the pointer papers have no user and score task success only, TierMem and MemR3 offer answer-or-retrieve only, the eviction audit and MemR3 delete the abstention questions, and the one paper that sees asking (allergy) only counts it after the fact. Third, calibration, selective prediction or risk-coverage is nowhere a primary outcome for the answering model; the only numbers are a post-hoc appendix analysis in Knowing the Store, on a monitoring score, with no small local model. Fourth, the contrast between evicted, never provided and deleted on request is not tested anywhere; Knowing the Store comes closest with retracted versus absent versus superseded, but has no eviction state and sets deletion aside. Fifth, a record that says what was lost without making it recoverable (a registry with no addressable store behind it, or with the content truly destroyed) is untested, although the eviction audit shows that destroyed evidence is the majority case under tight budgets. Three findings from these papers constrain how the gap can honestly be claimed and tested: the baseline may already ask (99% of failures in the allergy paper, small models, direct-recall questions), so the effect has to be sought on indirect questions and on over-asking when nothing was lost; a no-model lookup over the record matched the language models in Knowing the Store and its smaller readers ignored counts and stated rules, so a no-model baseline and a small-model manipulation check are required; and a prompt label alone can trigger "missing evidence" statements (131 of 132 runs in the evidence-retention benchmark), so a control with an uninformative or wrong registry is needed to show the model reads the record's content.
