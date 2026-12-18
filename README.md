# Evicted or unsaid?

**A controlled study: does a record of what left the context change what a small language model does?**

Status: research project in progress. Local and unpublished. No claim of novelty is made; see `research/novelty_assessment.md`.
(Earlier working title: TRACE. Dropped because the name is heavily used, including by an existing memory system.)

Author: Ryad Hamzaoui.

## Where things are

- `research/PROJECT_STATE.md`, `research/NEXT_STEPS.md` — state of the project (French working notes)
- `research/preliminary_studies.md` — audit of the three preliminary studies
- `research/novelty_assessment.md`, `research/literature/` — literature review
- `research/results_mvt0.md` — first result: what a system without a loss record already recovers
- `research/protocol_mvt1.md` — protocol of the decision experiment, committed before it was run

## Run

`uv` is installed at `E:\tools\uv`. From this folder:

```bash
set UV_CACHE_DIR=E:\tools\uv\cache
E:\tools\uv\uv.exe sync
E:\tools\uv\uv.exe run python -m unittest discover -s tests
E:\tools\uv\uv.exe run python experiments/mvt0_headroom.py --n 300 --dense
```
