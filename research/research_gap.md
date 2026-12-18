# Research gap

What is established (see `literature/axis_*.md` for detail and sources):

- Language models use long contexts unevenly, and facts in the middle are used less ("Lost in the Middle").
- Compression and eviction lose facts that later questions need; on-device assistants lose incidental facts almost always.
- Models rarely detect that something is absent, and often answer when the context is insufficient.
- Recoverable eviction (pointers, addressable logs, paging) improves task success for tool-using agents on mid-size and large models.

What is missing:

1. **Decision, not recovery.** Existing pointer systems evaluate whether the item can be restored. They do not evaluate whether knowing that something was lost changes the choice between answering, retrieving, asking and abstaining.
2. **Attribution.** Comparisons are between whole systems. No study found isolates the record of losses while holding the store, the retriever and the budget fixed.
3. **Provenance under identical context.** No study found contrasts "evicted", "never said" and "deleted on request" when the visible context is the same.
4. **Reliability metrics.** Calibration and selective-prediction metrics are absent from the recoverable-compression line of work.
5. **Small models.** The closest systems are tested on 8B to 32B models and on agent benchmarks, not on sub-8B conversational assistants.

Usable external benchmarks: LongMemEval (MIT, 500 questions, 30 abstention items) as primary; LoCoMo (CC BY-NC 4.0); BEAM (code MIT, data CC BY-SA 4.0). RULER and LongBench v2 contain no insufficient-information cases. Licences and versions must be rechecked before use.
