"""Systematic vs random false accepts, matched in count (PREREGISTRATION3.md, S)."""
import json
import random
from multiprocessing import Pool
from pathlib import Path

import exp2
import nav

SEEDS = range(200, 210)
ARMS = [(kind, rate) for kind in ("random", "near", "far") for rate in (0.1, 0.25, 0.5)] + [("random", 0.0)]


def choose(failures, k, kind, rng):
    """Which k failed attempts the flawed verifier lets through. failures: (final_distance, traj)."""
    if kind == "random":
        return rng.sample(failures, k)
    return sorted(failures, key=lambda f: f[0], reverse=kind == "far")[:k]


def run(job):
    kind, rate, seed = job
    tests = exp2.test_sets()
    held = frozenset(t for ts in tests.values() for t in ts)
    task_rng, act = random.Random(f"tasks-{seed}"), random.Random(f"act-{seed}")
    noise, pick = random.Random(f"noise-{seed}"), random.Random(f"pick-{seed}")
    policy = nav.Policy(random.Random(f"init-{seed}"))
    data = [(on, a) for _ in range(nav.SEED_DEMOS)
            for _, on, a in nav.demo(nav.make_task(task_rng, exclude=held))]
    good = bad = 0
    for r in range(nav.ROUNDS + 1):
        if r:
            kept, failures = [], []
            for _ in range(nav.TASKS_PER_ROUND):
                t = nav.make_task(task_rng, exclude=held)
                ok, traj = nav.rollout(policy, t, act)
                if ok:
                    kept.append(traj)
                else:
                    pos, _, a = traj[-1]
                    q = (pos[0] + nav.MOVES[a][0], pos[1] + nav.MOVES[a][1])
                    end = q if nav.inside(q, t[0]) and q not in t[1] else pos
                    failures.append((abs(end[0] - t[3][0]) + abs(end[1] - t[3][1]), traj))
            good += len(kept)
            false = choose(failures, round(rate * len(failures)), kind, noise)
            bad += len(false)
            for traj in kept + [f[1] for f in false]:
                data += [(on, a) for _, on, a in nav.prune(traj)]
        for _ in range(nav.STEPS_PER_ROUND):
            policy.step(*data[int(pick.random() * len(data))])
    return {"kind": kind, "rate": rate, "seed": seed, "precision": good / (good + bad),
            "final": {k: nav.evaluate(policy, v, f"final-{seed}") for k, v in tests.items()}}


if __name__ == "__main__":
    with Pool() as pool:
        rows = pool.map(run, [(k, r, s) for k, r in ARMS for s in SEEDS], chunksize=1)
    Path(__file__).with_name("results4.json").write_text(json.dumps(rows, indent=1))
    for k, r in ARMS:
        g = [x for x in rows if (x["kind"], x["rate"]) == (k, r)]
        print(k, r, *(round(100 * sum(x["final"][s] for x in g) / 10, 1) for s in nav.SETTINGS),
              "precision", round(sum(x["precision"] for x in g) / 10, 2))
