# Phase 4 preregistration (local file committed before any Phase 4 test rollout; not a third-party registry)

Date: 2026-12-23. Supersedes PLAN.md (a draft that was never run). Phases 1-3 are frozen at their tags.

## Question
When each data source gets the same training budget and the same validation-based checkpoint selection, how far is
policy success from controller demonstrations from success from human demonstrations, on untouched test states?
Phase 3 motivates it: there the human-data policies peaked early and the comparison with their best step was
exploratory and used test states.

## Design
- Tasks: robomimic Can and Square, robosuite 1.5.2. Frame budget: the 180 training human demonstrations of Phase 3.
- Observations: current object pose ("fixed") in training and rollouts for every arm. This removes a documented
  defect (robosuite issue 841) that Phases 2 and 3 kept; results are therefore not paired with Phase 3.
- Arms: human; ctrl (controller programs a, b, c); noisy (same programs, Gaussian noise on executed motion commands,
  clean intended action as label). Noise level chosen from 0.05/0.1/0.2 by development success only (rule in
  collect_noisy.py): Can 0.2, Square 0.05. Collection: seed 6000, 294 to 299 of 300 successful.
- Policies: mlp (Phase 3 policy), checkpoints 20, 40, 60, 100, 150, 200, 300, 400, 500 thousand steps;
  rnn (robomimic BC-RNN settings), checkpoints to 200 thousand.
- States: controller development seed 5000, collection 6000, validation 9000 (50 states), test 9100 (100 states).
  None of 9000 or 9100 was used before. Pilots used 999 and 998.
- Selection, identical for all arms: highest validation success among checkpoints within the budget, ties to the
  earlier step. Test rollouts happen only after a run's training and validation are complete, at the selected
  checkpoints, at 60k and 200k, and at the last step.
- Runs (150): mlp human and ctrl, training seeds 20-29, per task 10 + 30 (80); mlp noisy, seeds 20-24 (30);
  rnn human and ctrl, seeds 20-24 (40). Run in that order.

## Analysis (analyze4.py, committed with this file)
Unit: training seed. For ctrl and noisy a seed's value is the mean over the three programs. Paired by seed, 95% t.
- **Primary, per task:** mlp ctrl minus human, each at its selected checkpoint within 500k. Two-sided test, Holm over
  two tasks; noninferiority with margin -10 points, one-sided, Holm over two tasks. 10 points is the margin used
  since Phase 2; it is a judgement that a 10-point loss matters.
- Secondary (no multiplicity correction): the same within 200k; at fixed 60k, 200k and 500k; the selected steps;
  validation curves to 500k.
- Coverage ablation (hypothesis: scripted data covers too few states): noisy minus ctrl at 60k and at the selected
  checkpoint, seeds 20-24. Directional expectation: positive. A null or negative result is reported as not
  supporting the hypothesis. mech.py (descriptive, training data only, run before this file) motivated it.
- Second architecture: rnn ctrl minus human at selected, 60k and 200k. n = 5; described, not used to rescue or
  overturn the primary result. If it differs from mlp, report that as a boundary.
- Sensitivity: bootstrap resampling seeds, programs and test states together.

## Precision
Phase 3's paired controller-minus-human difference had a 95% half-width of about 7 to 9 points with 10 seeds.
Noninferiority is likely to be established only if the true difference is above about -3.

## Stopping and exclusions
Exactly 150 runs. No extra seeds, steps, noise levels, architectures or selection rules after test results are seen;
anything later is labelled exploratory. A crashed run resumes or reruns with the same seed. No exclusions for results.
If the machine budget runs out, the later groups are reported as incomplete and not analysed partially.

## Claim limits
Simulation, state observations, two tasks, programs from one model. No physical robot, video or price claim.
