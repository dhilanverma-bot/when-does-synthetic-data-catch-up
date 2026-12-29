# Phase 2 preregistration (local file; committed before any test run; not registered with a third party)

Date: 2026-12-21. Benchmark: robomimic v1.5 proficient-human (PH) low-dimensional data, robosuite 1.5.2, Can and Square.
Lift was dropped before testing: the pilot reached 100%, leaving no room to measure a difference.

## Fixed settings
Policy: behaviour cloning, 1024x1024 MLP, 5-mode Gaussian mixture, Adam 1e-4, batch 100, 60,000 steps, last checkpoint
(a reimplementation of robomimic's low-dim BC defaults; published numbers use the best checkpoint). 5 training seeds.
Test: the same 100 initial states per task for every arm (state seed 7000), horizon 400. Success rate per seed is the unit;
differences are paired by seed, 95% t intervals (4 degrees of freedom), Holm correction over the 8 tests below.
Pilot (seed 999, states 999) was used only to choose 60,000 steps and the tasks.

## Observation timing (robosuite issue 841; not our discovery)
"lagged": object-to-gripper pose uses the previous step's object pose, as stored in the public data. "fixed": current pose.
Field layout is unchanged in both (pull request 845 would also reorder fields; that is not tested).
- P1: fixed train + fixed test differs from lagged train + lagged test. Two-sided, per task. We expect a small difference.
- P2: lagged-trained policies score lower on fixed observations than on lagged ones. Per task.

## Human versus AI-written-controller demonstrations (all lagged convention, matched in frames)
Frame budget = all 200 human demonstrations of the task. Human share 100, 75, 50, 25, 0%; the rest are successful runs of the
controller Claude Opus 5.6 wrote (state seed 6000). Which demonstrations are drawn depends on the training seed.
- S1: 0% human is noninferior to 100% human (margin -10 points, one-sided). Per task.
- S2: 50% human differs from 100% human. Two-sided, per task.
The 75% and 25% arms are descriptive.

## Stopping
No extra seeds, arms or steps after test results are seen; anything added later is labeled exploratory.

## Known limits, fixed in advance
State observations, not images or egocentric video. "Human" means teleoperation with a simulated robot. The controller reads
exact simulator state, including object pose, that the human operator saw only on screen.

## Addendum, 2026-12-22, written AFTER the 60 preregistered results were seen (exploratory)
The mixed arms cannot separate "AI data hurts" from "less human data". Added: arms o75, o50, o25 = only the human part of
h75, h50, h25 (same demonstrations, same seed, no controller data), 5 seeds, both tasks, otherwise identical.
Contrast of interest: hX minus oX (the effect of adding the controller data). Reported with intervals, not added to the Holm family.

## Second addendum, 2026-12-22: follow-ups after internal AI review, written BEFORE any follow-up run
The headline (all-controller data far below all-human) could be an artefact of this learner: no action chunking, and
60,000 steps where robomimic's code default is 200,000 (we had not checked this before). Two follow-ups, arms h100 and h0
only, both tasks, seeds 0-4, same data draws and test states, lagged observations, 40 runs:
- chunk: predict and execute 8 actions at a time, 60,000 steps.
- long: the original policy, 200,000 steps, last checkpoint.
Quantity: h0 minus h100, paired by seed, two-sided 95% t interval, per task and variant (no multiplicity correction; four
estimates, all reported). Reading fixed now: if the interval lies entirely below -10 points, the failure persists under that
variant; if it lies entirely above -10, the controller data is noninferior under it and the headline must be restated as
specific to the original learner; otherwise inconclusive. These are follow-ups chosen after seeing results, not part of the
original eight tests.
