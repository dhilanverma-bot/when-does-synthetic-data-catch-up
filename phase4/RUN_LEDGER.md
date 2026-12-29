# Phase 4 run ledger (150 preregistered runs; one run = one task, data source, program, seed, architecture)

| Architecture | Data | Tasks | Programs | Seeds | Runs | Checkpoints per run |
|---|---|---|---|---|---|---|
| MLP | human | Can, Square | none | 20-29 | 20 | 9 (20k to 500k) |
| MLP | controller | Can, Square | a, b, c | 20-29 | 60 | 9 |
| MLP | controller + noise | Can, Square | a, b, c | 20-24 | 30 | 9 |
| BC-RNN | human | Can, Square | none | 20-24 | 10 | 6 (20k to 200k) |
| BC-RNN | controller | Can, Square | a, b, c | 20-24 | 30 | 6 |
| **Total** | | | | | **150** | |

**Not identical across arms**
- Frames are matched within a task (Can 20,867; Square 27,121, checked on finished runs). Trajectory counts are not:
  human 180; controller 103 to 131 (Can) and 124 to 155 (Square), all 150 runs (corrected 2026-12-25 from an interim count made while runs were in progress). One row per run: `RUN_LEDGER.csv`.
- Seeds: 10 for the primary MLP comparison, 5 for noise and BC-RNN.
- A seed's controller value is the mean over three programs; the unit of analysis is the seed.
- Test states: 100 per tested checkpoint. Validation: 50. Only preset and validation-selected checkpoints are tested.
- Phase 4 therefore has no "peak observed on test" baseline across all checkpoints; that comparison exists only for
  Phase 3.

**Preregistration record:** PREREGISTRATION.md and analyze4.py, commit c1cafc3 (2026-12-23 10:23:29 -0500); runs
launched 10:23:34. It fixes hypotheses, the 10-point margin, selection, test procedure, sample sizes and stopping.
This is a local git record, not a third-party registry. Phase 4 was designed after Phase 2 and 3 results were known.
