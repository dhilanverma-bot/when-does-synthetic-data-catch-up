# Preregistration 8: does relabeling still help with equal data volume?

Written 2026-12-21 after a simulated review raised the volume confound, before this run. Local file only.
Maze navigation as study 7, seeds 500-509. Each round every arm (verified, hindsight, planner) adds the same number of
state-action pairs: the number the `verified` arm of the same seed produced that round, sampled uniformly from the arm's own
round data (all of it if it has fewer).
- **V1:** hindsight > verified on held-out success.
- **V2:** hindsight is noninferior to planner (margin 5 points).
