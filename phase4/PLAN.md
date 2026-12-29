# Phase 4 plan (DRAFT: not approved, nothing run)

Written 2026-12-23. Phase 3 stays frozen at tag `phase3-checkpoint`. Get a faculty reader's comments on this plan
before running it; the design becomes a preregistration only when approved and committed.

## Question
When each data source picks its own stopping point on validation states, and may train up to 400,000 steps, how far is
controller-data performance from human-data performance on untouched test states?

## Core study (experiments 1 and 2 together)
- Tasks: Can, Square. Same policy, data budget, first-frame handling and observation convention as Phase 3.
- Arms: human; controllers (programs a, b, c, averaged per seed). Training seeds 20 to 29. 80 runs.
- Checkpoints: 20, 40, 60, 100, 150, 200, 300, 400 thousand steps. Both arms get the same budget.
- Selection: highest success on 50 validation states (seed 9000), ties to the earlier checkpoint. Same rule for both.
- Test: only the selected checkpoint, on 200 new states (seed 9100). Weights are saved (Phase 3 saved none, so all
  runs are new).
- Primary, per task: controllers minus human at the selected checkpoints; two-sided 95% interval; noninferiority with a
  10-point margin, one-sided; Holm over the two tasks.
- Secondary: the same at a budget of 200,000; the selected step for each arm.

## One test of why controller data is learned more slowly (experiment 3)
Hypothesis: scripted trajectories cover too narrow a set of states, so the policy cannot recover when it drifts.
(Suggested by a post hoc Phase 2 nearest-neighbour check; untested.)
- Arm: the same programs, with random noise added to the executed action while the program's intended action is recorded
  as the label. 60 runs, same rules as above.
- Noise size: the largest of three preset levels at which every program still succeeds on at least 80% of development
  states. Chosen without training any policy.
- Test: noisy minus clean controllers at 60,000 steps and at the selected checkpoint.
- If it does not help, report that. No second explanation is tried in this phase.

## Deferred
A second policy architecture or a third task (experiment 4). Decide after faculty feedback; it is not needed to answer
the question above, and the paper must keep saying the result is about one policy family.

## Stopping rule
Exactly 140 runs. No extra steps, seeds, arms, noise levels or selection rules after any test result is seen. If the
controller curves are still rising at 400,000 steps, say so and stop. Crashed runs rerun with the same seed.

## Cost
No money: local laptop, saved programs, no model calls for data. About one day of machine time for the 140 runs,
possibly a day and a half, estimated from Phase 3 timings (a 100-state evaluation took 4 to 6 minutes under load).
Plug in, keep the lid open and prevent sleep.

## Reading the outcome
| Result at selected checkpoints | What may be said |
|---|---|
| Noninferior | In this setup, more compute and validation-based stopping compensate for the source difference |
| Clearly behind | Human data keeps an advantage within this budget |
| Inconclusive | Neither |

## Outside this plan, and required before submission
A person reproduces a sample of runs, checks the analysis code and opens the cited sources.
