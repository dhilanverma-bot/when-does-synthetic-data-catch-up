# Statistical audit

Generated from the raw results by `paper/build.py:holm_table`. Paired by seed, t distribution with 9 degrees of freedom;
noninferiority one-sided. Holm over the tests listed. A small adjusted p says the difference is unlikely to be seed noise, not that it
generalizes beyond these fixed test sets.

| Test | p | Holm p |
|---|---|---|
| H2 self-generated noninferior to planner | 0.4909 | 1.0000 |
| H3 verification and loop cutting help | 0.0000 | 0.0000 |
| H4 failure-targeted maps help (controlled) | 0.1050 | 1.0000 |
| H5 far-goal errors differ from random | 0.0247 | 0.2713 |
| H6 rounds beat one static batch | 0.0077 | 0.1003 |
| H8 fresh beats fixed wall pool | 0.7283 | 1.0000 |
| H9 Sonnet 5.5 maps beat random | 0.7869 | 1.0000 |
| H7b adaptive differs (ball) | 0.0000 | 0.0005 |
| H10b adaptive differs (open world) | 0.1192 | 1.0000 |
| R1 relabeling beats successes only | 0.0001 | 0.0013 |
| R2 relabeling noninferior to planner | 0.0000 | 0.0000 |
| V1 same, matched data volume | 0.0001 | 0.0011 |
| V2 noninferior to planner, matched | 0.0000 | 0.0000 |
| X1 relabeling beats, over four sources | 0.0000 | 0.0007 |
| X2 labeling effect exceeds source gap | 0.2837 | 1.0000 |
| F1 landing beats pass/fail | 0.0005 | 0.0087 |
| F2 landing > short/long > pass/fail | 0.0046 | 0.0647 |
| F3 shortfall at 400 attempts | 0.0041 | 0.0610 |
| F4 noisy landing differs from pass/fail | 0.0165 | 0.1978 |
| G1 Opus 5.6 maps beat random | 0.5994 | 1.0000 |
| G2 Opus 5.6 maps beat Sonnet 5.5 | 0.1352 | 1.0000 |
| K2 Sonnet programs noninferior (2 points) | 0.6167 | 1.0000 |
| K2 Opus programs noninferior (2 points) | 0.9182 | 1.0000 |

## Limits
- Seeds share test sets; nothing is sampled over tasks or architectures.
- No power analysis; null results are not evidence of no effect.
- Study 6 programs and study 5 map pools are single generation sessions.
- Pairing is loose where arms' random streams diverge.
- Left out of the family: H1, weak-sampler H7/H10, K1 (a count), study 10; H5 by its far-goal test only.
- Exploratory: the relabeling x source interaction and the neutral-test source gaps.
