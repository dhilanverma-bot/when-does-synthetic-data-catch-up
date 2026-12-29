# Second study: written before running it (21 Dec 2026)

Testbed: the grid navigation loop in `nav.py`, unchanged. 12 rounds, 300 attempts per round, 10 new seeds (100-109) not used in the first study. Primary metric: success on the 500 held-out 12x12 maps after round 12. Comparisons are paired by seed with 95% t intervals. No correction for multiple comparisons; everything outside H1-H4 is exploratory.

This is a toy analog of questions in "The Data Moat Illusion in Physical AI". It has no video, no computer vision, no human data and no robot. The "expert" is a shortest-path planner.

- **H1 (noisy verifier).** The verifier accepts a failed attempt with probability FP, and rejects a success with probability FN. Prediction: success falls as FP rises; at FP = 0.10 the loop still beats seed demonstrations alone; FN up to 0.50 costs less than 5 points.
- **H2 (substitution, the report's H1).** With 100 added trajectories per round, 0% expert / 100% self-generated is noninferior to 100% expert, margin 5 points.
- **H3 (validation, the report's H3).** Verified and cleaned > verified only > unfiltered. A replication on new seeds.
- **H4 (failure-driven generation).** Making half of each round's new maps small variations of maps failed in the previous round beats all-random maps, with the same number of attempts.

Exploratory: noise without loop removal; 25/75, 50/50 and 75/25 mixes; larger and denser maps.
