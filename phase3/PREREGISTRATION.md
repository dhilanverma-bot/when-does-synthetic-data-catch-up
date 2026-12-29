# Phase 3 preregistration (local file, committed before any confirmatory run; not registered with a third party)

Date: 2026-12-22. Phase 1 and Phase 2 are frozen (tags phase1-checkpoint, phase2-checkpoint). Nothing from them is reused as
confirmatory evidence: every run here is new, with new seeds and new test states. The hypotheses come from Phase 2's
exploratory follow-up.

## Question
Does the success gap between policies trained on AI-written-controller demonstrations and on human demonstrations change
with training length?

## Design
- Tasks: robomimic Can and Square (robosuite 1.5.2). Lagged observation convention, as in the public data.
- Policy: the Phase 2 policy (memoryless MLP, 5-mode mixture), Adam 1e-4, batch 100. One training run per cell, evaluated at
  20k, 40k, 60k, 100k, 150k and 200k steps. No checkpoint is selected; every one is reported.
- Test states: 100 per task from state seed 8000 (never used before), shared by all arms and checkpoints.
- Training seeds: 10 to 19.
- First frame: recomputed from the current pose in all human training data, matching controller data and rollouts.
- Held out from training (for losses only): 20 human demonstrations (split seed 12345) and each controller's last 20.
- Frame budget: all frames of the other 180 human demonstrations.
- Controllers: three per task. a = Phase 2's program; b and c = two further programs from the same model, prompt and revision
  rule in fresh contexts. All successful attempts out of 300 are its demonstrations.

| Arm | Data | Runs per task |
|---|---|---|
| h100 | human | 10 |
| h0 | controller only, frame-matched; every controller at every seed | 30 |
| h50 | half human, half controller frames; controller = "abc"[seed % 3] | 10 |
| t0 | controller only, 180 whole trajectories (trajectory-matched); controller as h50 | 10 |
| h100raw | human with the published first frame; seeds 10 to 14 | 5 |

130 runs in total.

## Analysis
Success is a percentage over the 100 test states. Unit: training seed. For h0 the value of a seed is the mean over the three
controllers. gap(step) = h0 minus h100, paired by seed. 95% t intervals, 9 degrees of freedom.

Primary (per task, two-sided, Holm over the two tasks): the interaction gap(200k) minus gap(60k).

Secondary (per task):
1. Noninferiority at 200k: one-sided test that gap(200k) is above -10 points (Holm over the two tasks). If the lower 95%
   one-sided bound is not above -10, the result is reported as "noninferiority not established", never as equivalence.
2. gap(60k) itself, two-sided.
3. Where a change in gap comes from: h100(200k) minus h100(60k), and h0(200k) minus h0(60k).

Descriptive, no tests claimed: the full curves; h50 minus h100; the gap for each controller and the range across controllers
(three programs cannot describe a population of programs); t0 against h0 with the same controller; h100raw against h100
(5 seeds); training and held-out negative log-likelihood (to separate slow learning from overfitting); CPU seconds of training
per checkpoint; authoring time and tokens per controller.

## Power, stated in advance
In Phase 2 the paired change in gap had a standard deviation of roughly 30 to 35 points across five seeds. With ten seeds the
95% half-width is then about 23 points: a change of 35 points should be detectable, a change of 15 probably not.
Noninferiority at a 10-point margin is unlikely to be established unless the true gap favours the controller data.

## Stopping and exclusions
Exactly the 130 runs above. No added seeds, arms or steps after test results are seen; anything later is labelled
exploratory. A run that crashes is rerun with the same seed. No run is excluded for its result. A controller is used if it
reached 14 of 20 development attempts within six versions and succeeded on at least 200 of 300 collection attempts.

## Claim limits
Simulation, state observations, two tasks, one authoring model and prompt. No physical robot, video or price claim. Training
CPU time is a measurement on one laptop, not an economic cost comparison.
