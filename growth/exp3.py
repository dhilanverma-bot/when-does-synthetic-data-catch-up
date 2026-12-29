"""Post-hoc control added after audit: targeted maps with the wall count held fixed."""
import json
from multiprocessing import Pool
from pathlib import Path

import exp2
import nav


def swap(task, rng, held, moves=2):
    """Move a few walls to empty cells: same density, same start and goal, still solvable."""
    n, walls, start, goal = task
    free = [(x, y) for x in range(n) for y in range(n) if (x, y) not in walls and (x, y) not in (start, goal)]
    for _ in range(50):
        off = rng.sample(sorted(walls), min(moves, len(walls)))
        t = (n, frozenset(walls - set(off)) | frozenset(rng.sample(free, len(off))), start, goal)
        if t not in held and nav.bfs(t):
            return t
    return None


def run(seed):
    exp2.mutate = swap
    return dict(exp2.run(("targeted", seed)), arm="targeted_fixed")


if __name__ == "__main__":
    with Pool() as pool:
        rows = pool.map(run, exp2.SEEDS)
    Path(__file__).with_name("results3.json").write_text(json.dumps(rows, indent=1))
    import statistics as s
    base = {r["seed"]: r for r in json.loads(Path(__file__).with_name("results2.json").read_text()) if r["arm"] == "fp_0.0"}
    for k in nav.SETTINGS:
        d = [100 * (r["final"][k] - base[r["seed"]]["final"][k]) for r in rows]
        m, h = s.mean(d), 2.262 * s.stdev(d) / 10 ** 0.5
        print(k, f"{m:+.1f} [{m - h:+.1f},{m + h:+.1f}]")
