# Novelty and benchmark audit (2026-12-22)

| Claim | Status |
|---|---|
| Relabelling failures improves goal-conditioned learning | Known (HER, GCSL, TossingBot). Not claimed. |
| Language models generate environments, tasks or demonstration code | Known (RoboGen, GenSim2, Scaling Up and Distilling Down, Agentic Data Curation). Not claimed. |
| Mixing data sources at swept ratios | Known (sim-and-real co-training). Not claimed. |
| Scripted, non-Markovian demonstrators can be hard to clone | Known (Behavioral Cloning Mystery, 2610.07056). Not claimed. |
| Robosuite 1.5 observation-order defect | Known (issue 841, PR 845). **Not our discovery.** |
| Frame-matched ratio study of human teleoperation vs model-written controllers on robomimic Can/Square, with a human-only control | Not found in a limited search. Narrow. The ratio sweep exists at 60,000 steps only. |
| The human-vs-controller gap narrows with longer training (two tasks, 5 seeds) | A narrow observation; that training length and checkpoint choice affect imitation results is already known (robomimic). |
| Policy-success cost of the 841 defect for policies trained on the public files | Not found in the issue, PR or our search. Narrow. |

Benchmark: established (robomimic PH, robosuite). Departures: own BC reimplementation; last checkpoint, not best; so our numbers (Can 86, Square 53) are below the published 95.3 and 78.7.

Verdict: a modest, honest workshop contribution. Not a main-conference contribution. "Not found" is not proof of priority; search again before submitting.
