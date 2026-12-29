# When Does Synthetic Data Catch Up?

Code and results for "When Does Synthetic Data Catch Up? Training Budgets and Policy Architecture in Robotic Imitation
Learning" by Dhilan Verma (preprint, December 2026). Summary and paper: https://dhilanverma.com/research

The study compares robot policies trained on human demonstrations with policies trained on demonstrations from
controller programs written by Claude Opus 5.6. It covers 150 preregistered training runs on two simulated robomimic
tasks, Can and Square.

## What is here
- `phase4/`: the study in the paper. Preregistration, deviations, training and analysis code, and one result file per run in `runs/`.
- `phase2/` and `phase3/`: the shared simulator and training code, and the controller programs with their revision history.

The generated demonstrations (about 100 MB) and the human demonstrations are not included; see "Retrain" below. This
repository is a copy made for release, so the original commit history, including the preregistration commit `c1cafc3`
named in the paper, is not here.

## AI use
The author proposed the research question and directions. Claude designed the protocols, wrote and ran the code, analyzed
the results and drafted the paper. No person has independently verified the code or numbers yet.

## Check the reported numbers (no simulator or dataset needed beyond Python, NumPy and Matplotlib)
    cd phase4
    python analyze4.py    # preregistered analysis; writes results_phase4.json
    python verify4.py     # second script, shares no code with analyze4.py
    python assets4.py     # tables and figure

## Retrain (about 270 CPU-hours)
1. Python 3.12; `pip install -r requirements.txt` (MuJoCo 3.3.2; 4.x is incompatible with this robosuite release).
2. Obtain the robomimic v1.5 proficient-human low-dimensional files from the robomimic project (not redistributed here)
   and place them at `data/v1.5/{can,square}/ph/low_dim_v15.hdf5`.
3. Generate the controller demonstrations. Clean: `phase2/collect.py TASK ATTEMPTS` and `phase3/collect.py TASK b|c`
   (seed 6000; these replay the saved programs and call no model). Noise-augmented: `phase4/collect_noisy.py`.
4. `cd phase4 && ./run_all.sh`.

Test success is not bit-exact on rerun: robosuite re-randomizes the arm controller's rest posture at reset.
`collect_noisy.py` uses the macOS sandbox tool `sandbox-exec`; remove that wrapper on other systems.
