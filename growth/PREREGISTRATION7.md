# Preregistration 7: fixes for two problems an audit found in study 3

Written 2026-12-21, after an AI audit of study 3 and before these runs. Local file only.

## Why
1. The audit measured that study 3's failure and difficulty samplers differed from random in only 2-10% of draws, so H7 and H10 were not really tested.
2. Grid navigation "gave only pass or fail" because we did not relabel there, not because the simulator could not. The basketball/navigation contrast was therefore built into the method.

## N. Hindsight relabeling in grid navigation (seeds 400-409, study-1 settings, loop-cut)
Arms: `verified` (successful attempts only), `hindsight` (successes, plus each failed attempt relabeled with the goal set to where it ended), `planner` (a shortest path for each of the same 300 tasks per round). Arms differ in data volume.
- **R1:** hindsight > verified on held-out success.
- **R2:** hindsight is noninferior to planner (margin 5 points).

## P. Sharper adaptive sampling (seeds 400-409)
Basketball and open world as study 3, but cells are ranked by score (failure: 1-p; difficulty: p(1-p)) and drawn with weight (1/rank)^2, with a 10% random floor. The total variation distance from uniform is recorded.
- **H7b / H10b:** each adaptive arm beats random (basketball in-range and farther; open world held-out).
If the mean distance is below 0.3 the manipulation counts as too weak and the result as inconclusive.

H5 (concentrated verifier errors) is not rerun: its arms added different numbers of bad state-action pairs, so it is now reported as inconclusive.
