# Protocol

## What runs on this machine (done in `growth/`)

Grid-world navigation on an Apple M4, 16 GB, Python 3.9 standard library. Hypotheses: `growth/PREREGISTRATION2.md`.

## What does not run here (not done)

| Mission item | Blocker |
|---|---|
| Synthetic egocentric video generation | No NVIDIA GPU, no model checkpoints |
| Hand, object, depth and pose extraction | No video to extract from; no vision libraries |
| Human-to-robot retargeting | Depends on the two rows above |
| LIBERO or RoboCasa policy training | Simulator and ML libraries not installed; needs a training GPU |
| Human egocentric arm (R100 to S100) | No human ego dataset has been aligned to a benchmark action space. This is a methodological blocker; robot or planner data must not stand in for it |
| Physical robot trials | No hardware |

The toy study's "expert" is a shortest-path planner. It is not human data.

## Next experiment that would test the report's thesis

1. Choose 2 LIBERO tasks and a small Diffusion Policy baseline.
2. Capture or license human ego clips of the same tasks. Recording people needs consent, and possibly ethics review through Vanderbilt: ask before recording.
3. Generate matched synthetic ego clips from the same scene keyframes.
4. Convert both with one identical action-extraction pipeline; log every rejection.
5. **Gate:** replay the extracted actions in simulation. If real-footage actions cannot complete the task, stop: the pipeline cannot test the thesis.
6. Only then run R100, R75, R50, R25, S100 and anchor-only, with a shared robot anchor disclosed.

Steps 3 to 6 need rented or borrowed GPUs. No money has been spent, and none will be without an estimate and your approval.
