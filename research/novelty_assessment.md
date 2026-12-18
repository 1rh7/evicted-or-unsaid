# Novelty assessment

Written 2026-12-18 from two search axes (71 distinct works, `related_work_matrix.csv`). Abstract pages and search results were read, not full PDFs. Treat every statement below as provisional until the five closest papers have been read in full.

## Verdict

**The architecture is not new. A controlled empirical question is still open.**

### Already published (cannot be claimed)

| Claim | Prior work |
|---|---|
| Evicted context should leave a pointer so it can be restored | Context Bookmarking (AAAI 2027, arXiv:2612.12493); Addressable Recall Compaction (arXiv:2607.25066); Pichay demand paging (arXiv:2603.09023); MemGPT keeps evicted messages searchable (arXiv:2310.08560) |
| Compression silently destroys facts a later question needs | "Will My Assistant Remember My Allergy?" (ACM HumanSys 2026, arXiv:2609.05767); "What Eviction Destroys" (arXiv:2609.08279) |
| Models are poor at telling what is missing | AbsenceBench (arXiv:2506.11440); "Sufficient Context" (ICLR 2025, arXiv:2411.06037) |
| Track an explicit "gap" state and gate the answer on sufficiency | MemR3 evidence-gap tracking (arXiv:2512.20237); TierMem provenance-aware tiered memory (arXiv:2602.17913) |
| A memory backend should write down metadata about what it stores | "Knowing the Store" (arXiv:2610.04794), with a largely negative result on compact store summaries |

### Not found in the search (could be claimed, if it survives a full reading)

1. A **write-time loss record used as an epistemic signal** for a four-way decision: answer, retrieve, ask the user, abstain.
2. **Calibration and risk-coverage metrics** for such a system.
3. A **controlled ablation of the record itself**, with the store, the retriever and the token budget held fixed.
4. The distinction between **evicted, never provided and deliberately deleted** facts under an identical visible context.
5. Any of the above on **conversational models under 8B parameters** on consumer hardware.

### Threats to the hypothesis

- "Knowing the Store" reports that compact summaries of the store mostly did not help. A loss registry is a kind of store summary.
- An evidence-retention benchmark (arXiv:2612.22551, to be read) reportedly found that a compressor's self-reported loss matched measured loss in 35 of 85 runs. If so, the registry must be filled deterministically by code, never by the model.
- Context Bookmarking and ARC may already contain a "no pointer, same store" ablation. If they do, point 3 above is gone.

## Consequence for the project

Following the master prompt ("if an equivalent exists, redirect the contribution to a controlled comparison, a replication or a benchmark"), the first paper should be framed as:

> A controlled study of whether a deterministic record of evicted facts changes what a small conversational model *does* (answer, retrieve, ask, abstain) and how well calibrated it is, with memory, retrieval and budget held fixed.

Realistic target: a short paper or workshop paper. Not a new architecture.

## Name

"TRACE" is heavily used: a continual-learning benchmark for LLMs (arXiv:2310.06762), a video-LLM (ICLR 2025), "TRACE the Evidence" (Findings of EMNLP 2024), a transparent-RAG system (arXiv:2505.13258), **TRACE-Memory** (arXiv:2608.08446, memory admission with a retrieve-nothing option, submitted to AAAI 2027, verified), and others. The planned package name `trace_memory` collides directly with TRACE-Memory. **Renaming is recommended.**

## Before any novelty claim is written

- Read in full: Context Bookmarking, ARC, TierMem, MemR3, "Knowing the Store", "What Eviction Destroys", arXiv:2612.22551.
- Rerun the search: most of the closest works appeared between July and December 2026.

## Update after reading the nine closest papers in full (2026-12-18)

Source: `literature/closest_works_full_read.md` (main bodies read in full; several appendices only partly).

- **No longer safely claimable as new:** a deterministic loss record, an ID pointer, a same-store pointer ablation (Context Bookmarking reports load vs search over the same store; TierMem reports linked vs not linked), eviction stubs on small models (ARC, Qwen3-8B).
- **Still untested in all nine:** toggling only the in-context record with store, retriever and budget fixed and the record's tokens charged; the four-way action as the outcome; calibration as a primary outcome; evicted vs never provided vs deleted; a record with nothing recoverable behind it.
- **Strongest threat:** in "Will My Assistant Remember My Allergy?", a 7B model with no loss record already asked the user in 196 of 198 failures on direct-recall questions. A record may add nothing when the question names what it needs.
- **Strongest support:** in "What Eviction Destroys", most eviction errors are irreversible, so asking or abstaining is the only correct action; in TierMem, 148 of 431 summary-only errors are answers given although the evidence was missing.
- **Own result (MVT-0):** on the pilot benchmark, a system without a registry recovers 96% of evicted needed facts. The recovery argument is dropped; only the decision effect remains to be tested.
