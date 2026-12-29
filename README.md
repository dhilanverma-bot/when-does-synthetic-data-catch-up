# When Does Synthetic Data Catch Up?

**Can demonstrations written by AI replace human ones for teaching robots?** A research project by Dhilan Verma
(Vanderbilt University), December 2026: four phases, 410 robot policy training runs in simulation, and the code, data
and results behind them.

**[Paper](phase4/paper/workshop.pdf)** · **[Full report](phase4/paper/report.pdf)** · **[Poster](phase4/paper/poster.pdf)** ·
**[Supplement](phase4/paper/supplement.pdf)** · **[Video of the robot tests](phase4/video/phase4_tests.mp4)** ·
**[Summary](https://dhilanverma.com/research)**

![Success rate against training steps for human, AI-written and noise-augmented demonstrations](phase4/paper/figs/p4_curves.png)

## The answer so far
It depends on how long you train, which model you use and how the data was made. With a memoryless policy, AI-written
demonstrations trailed human ones by about 50 points after short training and came within about 5 points after long
training. With a recurrent policy they still trailed by 40 to 54 points at its training limit.

## The project, phase by phase
| Phase | Question | Runs | What came out |
|---|---|---|---|
| [1: small worlds](growth/) | Can AI-written worlds train an agent, and what makes the data useful? | 10 studies in 2D mazes and basketball | Relabeling failed attempts with what they did achieve helped, also at matched data volume. Several other ideas did not hold up |
| [2: robot arm](phase2/) | What happens when human demonstrations are mixed with or replaced by AI-written ones? | 90 + 40 follow-ups | AI-written data was far worse at 60,000 steps, but the gap was inconclusive at 200,000 |
| [3: training length](phase3/) | Does the gap change with training length? | 130, preregistered | It narrowed by 46 points (Can) and 44 (Square) between 60,000 and 200,000 steps |
| [4: the paper](phase4/) | Does that survive fair checkpoint selection, added noise and a second architecture? | 150, preregistered | The answer above |
| [Real-world pilot](real_world/) | Can recorded human hand movements be turned into robot demonstrations? | 20 test moves | 3 of 20 worked (9 with correction), against 20 of 20 for an AI-written program. Conversion was the bottleneck; no policy was trained |

A separate small pilot on how language models handle truncated data is in [`not_found_pilot/`](not_found_pilot/).

## Supporting work
- **Literature and novelty:** [`LITERATURE_REVIEW.md`](LITERATURE_REVIEW.md), [`NOVELTY_AUDIT.md`](NOVELTY_AUDIT.md),
  [`phase4/NOVELTY_MATRIX.md`](phase4/NOVELTY_MATRIX.md), [`post_phase4/LITERATURE.md`](post_phase4/LITERATURE.md)
- **Economics of robot data:** [`ECONOMICS.md`](ECONOMICS.md)
- **Statistics:** [`STATISTICAL_AUDIT.md`](STATISTICAL_AUDIT.md), [`phase2/STATISTICS.md`](phase2/STATISTICS.md), [`phase3/STATISTICS.md`](phase3/STATISTICS.md)
- **Plans fixed before the runs, and what changed:** `PREREGISTRATION*.md` in each folder, [`phase4/DEVIATIONS.md`](phase4/DEVIATIONS.md), [`phase2/ERRATA.md`](phase2/ERRATA.md)
- **What it does not show, and what could come next:** [`post_phase4/ASSESSMENT.md`](post_phase4/ASSESSMENT.md)

## Limits
Simulation only, two robot tasks, and programs from one AI model, three per task. The results do not show that AI-written
and human data are equal in general. The paper is a preprint in review; the reports are drafts and not peer reviewed.

## AI use
The author proposed the research question and directions. Claude designed the protocols, wrote and ran the code, analyzed
the results and drafted the text. No person has independently verified the code, numbers or citations yet.

## Check the paper's numbers
Needs Python, NumPy and Matplotlib; no simulator or dataset.

    cd phase4
    python analyze4.py    # preregistered analysis; writes results_phase4.json
    python verify4.py     # second script, shares no code with analyze4.py
    python assets4.py     # tables and figure

## Retrain Phase 4 (about 270 CPU-hours)
1. Python 3.12; `pip install -r requirements.txt` (MuJoCo 3.3.2; 4.x is incompatible with this robosuite release).
2. Obtain the robomimic v1.5 proficient-human low-dimensional files from the robomimic project (not redistributed here)
   and place them at `data/v1.5/{can,square}/ph/low_dim_v15.hdf5`.
3. Generate the controller demonstrations. Clean: `phase2/collect.py TASK ATTEMPTS` and `phase3/collect.py TASK b|c`
   (seed 6000; these replay the saved programs and call no model). Noise-augmented: `phase4/collect_noisy.py`.
4. `cd phase4 && ./run_all.sh`.

Test success is not bit-exact on rerun: robosuite re-randomizes the arm controller's rest posture at reset. Some scripts
use the macOS sandbox tool `sandbox-exec`; remove that wrapper on other systems. Phases 2 and 3 have their own READMEs.
Phase 1 uses only the Python standard library: run `python3 -B -m unittest` inside `growth/`.

## About this copy
This is a release copy. The original commit history, including the preregistration commit `c1cafc3` named in the paper,
and some internal working notes mentioned in a few documents are not included.
