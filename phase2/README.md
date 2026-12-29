# Phase 2: AI-written controllers vs human demonstrations (robomimic Can and Square)

## Set up (free software only)
From the repository root, with Python 3.12:

    python3.12 -m venv .venv
    .venv/bin/pip install numpy==2.5.5 torch==2.16.0 h5py==3.16.0 mujoco==3.3.2 robosuite==1.5.2 matplotlib pymupdf

Download the proficient-human low-dimensional files (MIT licence) from huggingface.co/datasets/robomimic/robomimic_datasets into `data/v1.5/{lift,can,square}/ph/low_dim_v15.hdf5`. LaTeX: tectonic.

## Run (from phase2/)
    ../.venv/bin/python check_observer.py       # observation function reproduces the public data
    ../.venv/bin/python audit_data.py           # which pose the files store
    ./run_all.sh                                # 60 preregistered runs (about 25 process-hours on an M4)
    for t in can square; do for a in o75 o50 o25; do for s in 0 1 2 3 4; do ../.venv/bin/python run.py $t $a $s; done; done; done
    ../.venv/bin/python analyze.py
    ../.venv/bin/python action_stats.py
    ../.venv/bin/python knn_check.py
    ./run_follow.sh                             # 40 follow-up runs (chunking, 200k steps)
    ../.venv/bin/python analyze_follow.py
    cd paper && ../../.venv/bin/python make.py  # tables, figures, STATISTICS.md, PDFs

Controllers are saved in `controllers/`; `author.py` reuses saved versions and calls no model unless one is missing. Model calls are not deterministic, so the saved programs are the record. `controllers/*/demos.npz` is not in git; `collect.py can 300` and `collect.py square 300` regenerate it (macOS sandbox-exec is required).

Training is seeded but not guaranteed bit-identical across machines.

## Files
| File | What |
|---|---|
| PREREGISTRATION.md | tests fixed before test rollouts, plus two labelled addenda |
| sim.py, bc.py, run.py | environment and observations, policy, one run |
| author.py, rollout.py, collect.py | controller writing and data collection |
| follow.py, analyze_follow.py | the two follow-ups |
| runs/*.json, runs_follow/*.json | per-run results (90 + 40) |
| results_*.json, STATISTICS.md | analysis outputs |
| paper/ | workshop, anonymous, report, supplement, poster |
| NOVELTY.md, VENUES.md, LITERATURE.md, AI_USE.md, ERRATA.md, BRIEFING.md, READINESS.md, REVIEWS.md | supporting documents |
| web/index.html | project page, not published |
