# Converter-improvement pilot (approved by the author 2026-12-23, parallel to Phase 4)

**Question.** Can the fingertip-to-robot converter reproduce robot teleoperation demonstrations (Can, proficient-human)
reduced to thumb-tip and index-tip points in at least 90% of held-out demonstrations?

**Inputs allowed to the converter (unchanged from the HO-Cap pilot's `hand` arm):** the two fingertip paths, the move
onset and end, and the robot's own end-effector pose. No object pose, no object size, no demonstration actions.

**Data split.** Development: demos 0-99 (demos 0-59 were already replayed in the pilot). Validation: demos 100-199,
never replayed by any converter before the frozen converter is run on them.

**Primary outcome.** Success on demos 100-199, no noise, one run of one frozen converter. Target: at least 90 of 100.
Reported with a Wilson 95% interval. **Secondary:** the pilot's converter on the same 100 demos (paired), and both
converters with 1 cm Gaussian fingertip noise.

**Freeze.** The chosen converter and its parameters are hashed into FROZEN.sha256 and committed before validation.
No change after validation. If the target is missed, that is the result.

**Budget.** 7200 CPU-seconds of simulation, all development and validation together, one process at background priority.
When it is used up, work stops. $0, local machine only, no training.

**Non-interference.** Phase 4's total CPU rate is measured before and during this pilot. If it falls by more than 5%,
the pilot is paused. Phase 4 code, preregistration and results, and the HO-Cap pilot files, are not modified or read for
results.

**Scope.** A simulator positive control for the converter. It says nothing about human data by itself and does not
change the HO-Cap pilot's results. Applying the converter to HO-Cap would be a separate, separately approved step.

## Amendments (made during development, before any validation run)
- 2026-12-23: the pilot runs 20 s in every 80 (throttle.sh). Full-time running lowered Phase 4's CPU rate by about 11%
  in one window; throttled windows showed no drop.
- 2026-12-24: the v0 development run (68/100) cost 1409 CPU-s, 14 s a demo. Validating both converters on 100 demos needs
  about 3000 CPU-s, so development variants are screened on v0's 32 failures, then the chosen one is checked on 30 of
  v0's successes. The noise secondary (about 2800 CPU-s more) runs only if budget remains; otherwise it is not run.

## Frozen converter (2026-12-24, before any validation run)
v1.py with frozen_params.json: release at the low point of the far end of the carry, grasp at the low point near the
start; everything else as in v0. Development: v0 68/100; on v0's 32 failures the frozen converter succeeds on 14; on 12
of v0's 68 successes it succeeds on 12 (the other 56 were not rerun). Keeping the recorded tilt was screened and left out.
Validation order: v1 on demos 100-199, then v0 on the same demos; if the budget ends during v0, the paired comparison
uses the demos both finished.
