# Deviations from PREREGISTRATION.md

No change to the design, analysis or exclusions. One interruption (below). All 150 runs finished 2026-12-25; none excluded.

Before preregistration (not deviations): PLAN.md was a draft that was never run (it had 200 test states; the
preregistration fixed 100). Pilots used validation seed 999 and test seed 998. The oneDNN backend was disabled for
BC-RNN after a pilot crash.

Add each later change here with date, reason, and whether any test result had been seen.

2026-12-23: the run job stopped at 21 of 150 finished runs when the assistant session restarted; resumed the same day from
saved checkpoints with the same seeds, as preregistered. No setting changed.

Not in the preregistration text: the noise-augmented against human comparison (in analyze4.py as committed before the runs; reported as exploratory) and the same comparison at 60,000 steps (post hoc).
