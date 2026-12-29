"""Second study (see PREREGISTRATION2.md): noisy verifiers, expert/self mixes, failure-driven maps."""
import json
import random
import statistics
from multiprocessing import Pool
from pathlib import Path

import nav

SEEDS = range(100, 110)
MIX_PER_ROUND = 100
BASE = dict(fp=0.0, fn=0.0, clean=True, expert_frac=None, targeted=False, grow=True)
ARMS = {"seed_only": dict(grow=False)}
ARMS.update({f"fp_{v}": dict(fp=v) for v in (0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 1.0)})
ARMS.update({f"fn_{v}": dict(fn=v) for v in (0.25, 0.5, 0.9)})
ARMS.update({f"raw_fp_{v}": dict(fp=v, clean=False) for v in (0.0, 0.1, 0.5, 1.0)})
ARMS.update({f"mix_{v}": dict(expert_frac=v) for v in (0.0, 0.25, 0.5, 0.75, 1.0)})
ARMS["targeted"] = dict(targeted=True)


def accept(success, fp, fn, rng):
    """The verifier's verdict, which may be wrong."""
    return rng.random() >= fn if success else rng.random() < fp


def mutate(task, rng, held, flips=3):
    """A nearby map: same start and goal, a few cells toggled, still solvable."""
    n, walls, start, goal = task
    for _ in range(50):
        new = set(walls)
        for _ in range(flips):
            c = (rng.randrange(n), rng.randrange(n))
            if c != start and c != goal:
                new ^= {c}
        t = (n, frozenset(new), start, goal)
        if t not in held and nav.bfs(t):
            return t
    return None


def test_sets():
    out = {}
    for k, (n, d) in nav.SETTINGS.items():
        r = random.Random(f"test-{k}")
        out[k] = [nav.make_task(r, n, d) for _ in range(nav.N_EVAL)]
    return out


def run(job):
    name, seed = job
    cfg = dict(BASE, **ARMS[name])
    tests = test_sets()
    held = frozenset(t for ts in tests.values() for t in ts)
    task_rng = random.Random(f"tasks-{seed}")
    act = random.Random(f"act-{seed}")      # shared across arms: paired comparisons
    noise = random.Random(f"noise-{seed}")
    policy = nav.Policy(random.Random(f"init-{seed}"))
    pick = random.Random(f"pick-{seed}")
    data = [(on, a) for _ in range(nav.SEED_DEMOS)
            for _, on, a in nav.demo(nav.make_task(task_rng, exclude=held))]
    failed, kept_total, kept_good, shortfall = [], 0, 0, 0
    for r in range(nav.ROUNDS + 1):
        if r and cfg["grow"]:
            tasks = []
            if cfg["targeted"] and failed:
                while len(tasks) < nav.TASKS_PER_ROUND // 2:
                    t = mutate(task_rng.choice(failed), task_rng, held)
                    if t:
                        tasks.append(t)
            tasks += [nav.make_task(task_rng, exclude=held) for _ in range(nav.TASKS_PER_ROUND - len(tasks))]
            new, failed, n_self = [], [], None
            if cfg["expert_frac"] is not None:
                n_expert = round(cfg["expert_frac"] * MIX_PER_ROUND)
                n_self = MIX_PER_ROUND - n_expert
                for _ in range(n_expert):
                    new += nav.demo(nav.make_task(task_rng, exclude=held))
            taken = 0
            for t in tasks:
                if n_self == 0:
                    break
                ok, traj = nav.rollout(policy, t, act)
                if not ok:
                    failed.append(t)
                if (n_self is None or taken < n_self) and accept(ok, cfg["fp"], cfg["fn"], noise):
                    new += nav.prune(traj) if cfg["clean"] else traj
                    taken += 1
                    kept_good += ok
            kept_total += taken
            shortfall += max(0, (n_self or 0) - taken)
            data += [(on, a) for _, on, a in new]
        for _ in range(nav.STEPS_PER_ROUND):
            policy.step(*data[int(pick.random() * len(data))])
    final = {k: nav.evaluate(policy, v, f"final-{seed}") for k, v in tests.items()}
    return {"arm": name, "seed": seed, "final": final, "transitions": len(data),
            "kept": kept_total, "precision": kept_good / kept_total if kept_total else None,
            "shortfall": shortfall}


def main():
    jobs = [(a, s) for a in ARMS for s in SEEDS]
    rows = []
    with Pool() as pool:
        for i, row in enumerate(pool.imap_unordered(run, jobs), 1):
            rows.append(row)
            if i % 20 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    rows.sort(key=lambda r: (r["arm"], r["seed"]))
    Path(__file__).with_name("results2.json").write_text(json.dumps(rows, indent=1))
    for a in ARMS:
        g = [r for r in rows if r["arm"] == a]
        prec = [r["precision"] for r in g if r["precision"] is not None]
        print(f"{a:12s}", " ".join(f"{100 * statistics.mean(r['final'][k] for r in g):5.1f}" for k in nav.SETTINGS),
              f"precision={statistics.mean(prec):.2f}" if prec else "",
              f"kept={statistics.mean(r['kept'] for r in g):.0f} shortfall={statistics.mean(r['shortfall'] for r in g):.0f}")


if __name__ == "__main__":
    main()
