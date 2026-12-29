"""EXPLORATORY, added after seeing study 4: is 'direction' feedback poor only because of its step size?"""
import json
import statistics
from multiprocessing import Pool
from pathlib import Path

import feedback

NUDGES = [0.1, 0.25, 0.5, 1.0]


def run(job):
    feedback.NUDGE, seed = job
    return {"nudge": job[0], **feedback.run(("direction", seed))}


if __name__ == "__main__":
    with Pool() as pool:
        rows = pool.map(run, [(n, s) for n in NUDGES for s in feedback.SEEDS], chunksize=1)
    Path(__file__).with_name("results_nudge.json").write_text(json.dumps(rows, indent=1))
    for n in NUDGES:
        print(n, *(f"{100 * statistics.mean(r['final'][k] for r in rows if r['nudge'] == n):5.1f}"
                   for k in ("in_range", "farther", "windier")))
