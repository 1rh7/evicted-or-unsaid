# Axis: long-context use, context compression, conversational memory, benchmarks, small models

Literature search for TRACE (working title), run on 2026-12-18. Companion table: `axis_memory_compression.csv` (37 entries).

**How to read this.** Every entry has a primary URL that was opened or that appeared in search results. Only abstract pages and summaries were read at this stage, so numbers come from abstracts, official repositories, or search summaries of the paper, not from a full read of each PDF. Anything not confirmed is marked "unverified" in the CSV. Before citing a 2026 preprint in a paper, read it in full: this area is moving weekly and several of the closest works are less than six months old.

## 1. What is established

**Long contexts are used unevenly.** Liu et al. (TACL 2024) show a U-shaped position effect: facts in the middle of the context are used worst. RULER (COLM 2024) shows that most models degrade well before their nominal window; only about half of 17 models hold up at 32K. Keeping everything in context is therefore not a safe alternative to compression, least of all for small models.

**Compression saves tokens but loses specifics, silently.** LLMLingua, LongLLMLingua, Selective Context and RECOMP report large savings with small average loss. Work that looks at what is lost is less reassuring:
- Łajewska et al. (Findings of EMNLP 2025) find that several compressors fail to preserve key details and entities.
- Zhang et al. (ICLR 2025 workshop) link information loss to hallucination.
- Kyrkewood (2026 preprint) finds that conversation summaries on LoCoMo drop dates and times in particular.
- Yao et al. (2026 preprint) find that compaction tuned for the current question does not reliably beat random deletion on later questions.
- Zhu et al. (ACM HumanSys 2026) find that when the question is hidden until after compression, a passing safety-critical fact survives 0–1% of the time, against 97% with full memory.
- Wang et al. (2026 preprint) find that compactors keep about 17% of user constraints.

**Memory systems store and retrieve; they rarely account for loss.** MemGPT/Letta, Mem0, MemoryBank, A-MEM, Zep and recursive summarisation differ in structure (paging, extracted facts, notes, temporal graph, running summary). None gives the model an itemised record of what its summariser or extractor discarded. Zep keeps superseded facts with validity intervals, which is a record of updates, not of evictions.

**Quantisation matters for context use.** Mekala et al. (EMNLP 2025) report that 8-bit is nearly lossless but 4-bit can lose up to 59% on inputs above 64K tokens. A study of 7–8B models in shorter RAG contexts (arXiv 2406.10251) is more optimistic. Neither covers models below 7B. Quantisation level should be a controlled factor in TRACE experiments.

**Small models on memory benchmarks.** MemFlow (2026 preprint) reports that a frozen Qwen3-1.7B nearly doubles its accuracy over full-context baselines on LongMemEval, LoCoMo and LongBench when memory planning is moved out of the model. It has no loss tracking.

## 2. Fairest baselines for TRACE

The claim under test is the marginal benefit of the loss log. The baseline that matters most is therefore internal, not a framework:

1. **Same pipeline minus the registry** (identical compressor, store, retriever, prompts, token budget). This is the only comparison that isolates the log. Give the no-log arm the freed tokens (for example extra retrieved passages), otherwise the log arm wins on budget alone.
2. **MemGPT-style baseline (recommended external reference).** Recursive summary plus a searchable recall store of evicted messages, reimplemented on the same small model. It is the closest classical design: evicted content stays retrievable and the model is warned about memory pressure, but it sees a summary, not a list of losses. Letta is Apache-2.0. Using Letta unmodified is risky with a small model because it depends on reliable function calling; that is my judgement, not a cited result.
3. **Pointer-in-context baseline** in the style of Context Bookmarking or ARC: each evicted item leaves a deterministic stub with an ID. This is the strongest competitor and reviewers will ask for it. If TRACE's registry is no better than stubs, the contribution reduces to the decision policy.
4. **Reference points:** full context (upper bound where it fits), plain truncation, RAG over the raw history, and optionally Mem0 (Apache-2.0). The current Mem0 repository describes ADD-only extraction, so it is not a good test of deletion handling.

## 3. Usable external benchmarks

| Benchmark | Licence | Size | What it tests | Insufficient-information cases |
|---|---|---|---|---|
| LongMemEval (ICLR 2025) | MIT (repository) | 500 questions; S ≈ 115k tokens, M ≈ 500 sessions | extraction, multi-session, temporal, knowledge updates, abstention | Yes: 30 items (`_abs` suffix) |
| LoCoMo (ACL 2024) | CC BY-NC 4.0 (LICENSE file) | 10 conversations released; ≈ 300 turns, ≈ 9K tokens each | single-hop, multi-hop, temporal, open-domain, adversarial QA | Yes: adversarial category, often dropped by later papers |
| BEAM (ICLR 2026) | code MIT, data CC BY-SA 4.0 | 100 conversations, 2,000 questions; 128K to 10M tokens | ten abilities incl. contradiction resolution, knowledge update | Yes: abstention ability |
| MemoryAgentBench (ICLR 2026) | MIT (repository) | size unverified | retrieval, test-time learning, long-range understanding, conflict resolution | unverified |
| RULER (COLM 2024) | Apache-2.0 | 13 synthetic tasks, 4K–128K | context utilisation | No |
| LongBench v2 | MIT (repository) | 503 multiple-choice questions | general long-context understanding | No |
| MSC (ACL 2022) | unverified | up to 5 sessions | multi-session chat consistency | No |

Recommendation: LongMemEval as the primary benchmark, LoCoMo with the adversarial category kept as the second, and the BEAM 128K tier as the third. LongMemEval has only 30 abstention items, too few for calibration curves on their own, so a controlled synthetic set with known evicted facts is still needed. PA-Bench (Zhu et al.) and CONPACT (Wang et al.) match the setting closely; PA-Bench availability and licence are unverified.

## 4. Name-collision report for "TRACE"

The name is heavily used, including in this exact sub-area.

| Existing work | Domain | Status |
|---|---|---|
| TRACE: A Comprehensive Benchmark for Continual Learning in LLMs (arXiv 2310.06762, github BeyonderXX/TRACE) | continual learning, catastrophic forgetting | preprint, widely cited |
| TRACE: Temporal Grounding Video LLM via Causal Event Modeling (arXiv 2410.05643) | video LLM | ICLR 2025 |
| TRACE the Evidence (arXiv 2406.11460) | RAG reasoning chains | Findings of EMNLP 2024 |
| TRACE, "Transparent RAG with Evidence Tracing" (arXiv 2505.13258) | RAG | seen in search results only |
| TRACE-Memory (arXiv 2608.08446) | personal memory retrieval with a "retrieve nothing" option | submitted to AAAI 2027 |
| "TRACE: Trajectory Risk-Aware Compression" (arXiv 2606.00611 v1) | context compression for agent safety | renamed GAVEL in v2 (Dec 2026) |
| Trace / OptoPrime (arXiv 2406.16218) | generative optimisation library | preprint |
| TraceMem (2602.09712), MemTrace (2605.28732) | agent memory | near-names |

Assessment: the name is not searchable and collides with a memory paper (TRACE-Memory) and a forgetting benchmark. I recommend a different name, or at least a distinctive suffix. That one compression paper already abandoned the name is a signal.

## 5. The five closest works and how they differ

1. **Context Bookmarking** (Kim et al., AAAI 2027, arXiv 2612.12493). Evicted observations leave deterministic typed pointers in context; a load call restores them. This is a record of what was dropped, used to trigger retrieval. Differences: tool-agent trajectories, not conversations; pointers serve recovery only; no answer/ask/abstain policy; no calibration; no small-model focus (the last point unverified).
2. **ARC** (Dang et al., preprint, arXiv 2607.25066). Append-only ID-addressable log; older content replaced by citations; recall by ID, including metadata-only recall. Tested on Qwen3-8B and 32B. Differences: same as above; goal is retention and serving cost.
3. **Pichay / demand paging** (Mason, preprint, arXiv 2603.09023). Eviction with retrieval handles, page-fault detection and pinning. Differences: a systems proxy for coding agents; the fault log tunes eviction, it does not inform the model's confidence.
4. **MemGPT** (Packer et al., preprint, arXiv 2310.08560). Evicted messages go to recall storage and a recursive summary stays in context. Differences: no itemised loss record; the model must guess that something relevant was evicted; no abstention behaviour evaluated.
5. **"Will My Assistant Remember My Allergy?"** (Zhu et al., ACM HumanSys 2026, arXiv 2609.05767). Same setting (on-device personal assistant, question unknown at compression time) and same conclusion: an auditable store plus asking the user instead of guessing. Differences: it diagnoses and recommends; from the abstract it does not build or evaluate the remedy.

Also close: the OpenHands SDK records each condensation as an event (bookkeeping without decision use); SELD detects silent evidence loss post hoc; the evidence-retention benchmark (Sokolov) reports, per a search summary, that a compressor's self-reported loss matched measured loss in only 35 of 85 runs.

## 6. Frank novelty assessment

**Not novel:** keeping evicted content recoverable; leaving a stub, pointer or tombstone in context; showing that compression silently loses facts. All three were published repeatedly in 2026, one of them at AAAI 2027.

**Not found in this search:**
- using the loss record as an explicit signal for a four-way decision (answer, retrieve, ask, abstain), evaluated with calibration metrics;
- a controlled ablation isolating the record's marginal value over an identical store and retriever;
- this question studied on small or quantised models in conversation.

Several searches aimed at this combination returned nothing, but absence in a web search is not proof; a paper could exist under different vocabulary.

**Verdict:** moderate, empirical novelty. TRACE is defensible as a careful measurement study ("does a loss log add anything beyond pointers and retrieval, and for which model sizes?"), not as a new architecture. Three risks:
1. A reviewer may see the registry as Context Bookmarking or ARC under another name. The pointer baseline and the decision-policy evaluation are what separate them.
2. The marginal effect may be small or null; plan to report a null result honestly.
3. If the registry is written by the small model itself, it may be unreliable (see the 35-of-85 finding above). A deterministic registry, filled by the compression code and not by the model, avoids this.
