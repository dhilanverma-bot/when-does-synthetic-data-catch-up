"""Study 8 (PREREGISTRATION8.md): relabeling with matched data volume."""
import json
import random
import statistics
from multiprocessing import Pool
from pathlib import Path

import feedback
import followup
import nav

SEEDS = range(500, 510)


def run(job):
    arm, seed, quota = job
    tests = {}
    for k, (n, d) in nav.SETTINGS.items():
        r = random.Random(f"test-{k}")
        tests[k] = [nav.make_task(r, n, d) for _ in range(nav.N_EVAL)]
    held = frozenset(t for ts in tests.values() for t in ts)
    tasks_rng, rng, pick = random.Random(f"tasks-{seed}"), random.Random(f"vol-{seed}"), random.Random(f"volpick-{seed}")
    sub = random.Random(f"volsub-{seed}")
    policy = nav.Policy(random.Random(f"init-{seed}"))
    data = [(on, a) for _ in range(nav.SEED_DEMOS) for _, on, a in nav.demo(nav.make_task(tasks_rng, exclude=held))]
    added = []
    for r in range(nav.ROUNDS + 1):
        if r:
            new = []
            for t in [nav.make_task(tasks_rng, exclude=held) for _ in range(nav.TASKS_PER_ROUND)]:
                if arm == "planner":
                    path = nav.demo(t)
                else:
                    ok, traj = nav.rollout(policy, t, rng)
                    path = followup.relabel(t, traj, ok) if arm == "hindsight" else nav.prune(traj) if ok else []
                new += [(on, a) for _, on, a in path]
            if quota:
                new = sub.sample(new, min(len(new), quota[r - 1]))
            added.append(len(new))
            data += new
        for _ in range(nav.STEPS_PER_ROUND):
            policy.step(*data[int(pick.random() * len(data))])
    return {"arm": arm, "seed": seed, "added": added,
            "final": {k: nav.evaluate(policy, v, f"final-{seed}") for k, v in tests.items()}}


def main():
    with Pool() as pool:
        rows = pool.map(run, [("verified", s, None) for s in SEEDS], chunksize=1)
        quotas = {r["seed"]: r["added"] for r in rows}
        rows += pool.map(run, [(a, s, quotas[s]) for a in ("hindsight", "planner") for s in SEEDS], chunksize=1)
    Path(__file__).with_name("results_volume.json").write_text(json.dumps(rows, indent=1))
    feedback.SEEDS = SEEDS
    for a in ("verified", "hindsight", "planner"):
        g = [r for r in rows if r["arm"] == a]
        print(a, *(f"{k} {100 * statistics.mean(r['final'][k] for r in g):.1f}" for k in nav.SETTINGS),
              "added", round(statistics.mean(sum(r["added"]) for r in g)))
    for k in nav.SETTINGS:
        for b in ("verified", "planner"):
            print(k, "hindsight -", b, feedback.paired(rows, "hindsight", b, lambda r: r["final"][k]))


if __name__ == "__main__":
    main()
