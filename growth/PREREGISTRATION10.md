# Preregistration 10: does the relabeling x source interaction survive neutral test sets?

Written 2026-12-21 after re-reviews, before this run. Local file only.
Rerun of study 9 with identical seeds (training is deterministic), scoring the same policies on two test sets no training
source produced: `rooms` (openworld.walls_for, straight wall segments, 25% density) and `mazes` (depth-first-search mazes
on the odd lattice, with 30% of remaining interior walls removed). 500 tasks each.
- **X3:** on each neutral set, relabel-minus-successes is larger for each program source than for random (interaction > 0).
- Also reported: the source gaps on neutral sets. If the interaction vanishes, the main message is withdrawn.
