# Why our human-data baseline is below the published robomimic numbers (checked 2026-12-23, before Phase 4 runs)

Published proficient-human low-dimensional success (Mandlekar et al. 2021, Table 1): BC 95.3 (Can), 78.7 (Square);
BC-RNN 100.0 and 84.0. Sources: arXiv:2108.03298 and robomimic's bc_config.py and generate_paper_configs.py.

| Item | Published | Ours, Phases 2 and 3 |
|---|---|---|
| Network, head, optimiser, batch, steps | 1024x1024, 5-mode GMM, Adam 1e-4, 100, 200k | same |
| Reported number | best checkpoint over training, chosen on the evaluation rollouts (50), 3 seeds | last or each checkpoint; best-step comparison exploratory |
| Training demonstrations | 90% split (180) | 180 in Phase 3 |
| Simulator | robosuite offline_study branch (mujoco-py); version not stated | robosuite 1.5.2 with the v1.5 files |
| Observations | not documented for timing | published files store a one-step-old object pose |

The robomimic documentation says results on the released v1.5 files may not match the originals exactly.

**What is not explained:** how much of the difference is checkpoint selection, simulator version or observation timing.
We cannot rerun the original simulator branch here, so the published numbers are not a like-for-like target.

**Changes for Phase 4, applied to both data sources:**
1. Current-pose observations in training and testing (the documented defect removed; in Phase 2 this changed human
   success by +4.8 on Can and +13.8 on Square at 60k).
2. Checkpoint chosen on validation states, scored on separate test states.
3. BC-RNN, robomimic's strongest low-dimensional baseline, as a second architecture.
