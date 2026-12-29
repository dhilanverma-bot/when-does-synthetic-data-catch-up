# Phase 3: does training length change the human-versus-generated demonstration gap?

Set up as in `../phase2/README.md` (same environment and data files).

    ../.venv/bin/python check_first_frame.py
    ../.venv/bin/python author.py can b        # also: can c, square b, square c (model calls; saved programs are reused as the record)
    ./run_all.sh                               # 130 preregistered runs; restartable; about 16 h on an M4, 7 at a time
    ../.venv/bin/python analyze.py
    ../.venv/bin/python assets.py
    ../.venv/bin/python posthoc.py             # exploratory
    cd paper && ../../.venv/bin/python make.py # tables, figures, STATISTICS.md, PDFs

`controllers/*/demos.npz` is not in git; `../.venv/bin/python collect.py can b` (etc.) regenerates it.

| File | What |
|---|---|
| PREREGISTRATION.md | design and tests, committed before the runs |
| train.py, run_queue.py, run_all.sh | one run; the queue |
| runs/*.json | 130 per-run results |
| results_phase3.json, results_posthoc.json, STATISTICS.md | analysis |
| paper/ | workshop, anonymous, report, supplement, poster |
| CONTEXT_NOTES.md, NOVELTY.md, READINESS.md, BRIEFING.md, AI_USE.md, REVIEWS.md | supporting documents |
| web/index.html | project page, not published |
