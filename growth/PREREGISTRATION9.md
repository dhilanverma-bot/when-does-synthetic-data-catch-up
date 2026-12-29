# Preregistration 9: labeling rule x environment source, in one testbed

Written 2026-12-21 after simulated reviews, before this run. Local file only.
Maze navigation, seeds 600-609, 2 x 4: label rule (successes only, or successes plus relabeled failures) x source of
(walls, start, goal): random; a pool of the 120 Sonnet 5.6 and Opus 5.6 map layouts (random start and goal); programs
written by Sonnet 5.6; programs written by Opus 5.6 (seed i uses program i mod 5; agents and noise ignored).
Data volume is matched: within a seed and source, both rules add as many pairs per round as successes-only produced.
Seed demonstrations and test sets are those of study 7 (tests come from the random source, which favours it). A seed-only
arm is added as a floor.
- **X1:** relabeling beats successes-only, averaged over sources.
- **X2:** that effect is larger in size than the largest difference between sources (averaged over label rules).
