"""Study 9 (PREREGISTRATION9.md)."""
import json
import random
import statistics
from multiprocessing import Pool
from pathlib import Path

import ai_generator as gen
import followup
import nav

SEEDS = range(600, 610)
SOURCES = ["random", "maps", "sonnet_programs", "opus_programs"]
NEED = nav.ROUNDS * nav.TASKS_PER_ROUND
HERE = Path(__file__).parent


def stream(source, seed, rng, held):
    """NEED solvable training tasks from one source."""
    if source == "random":
        return [nav.make_task(rng, exclude=held) for _ in range(NEED)]
    out = []
    if source == "maps":
        pool = []
        for m in gen.MODELS:
            for grid in json.loads((HERE / f"maps_{m}.json").read_text())["maps"]:
                pool.append(frozenset((x, y) for y, r in enumerate(grid) for x, c in enumerate(r) if c == "#"))
        while len(out) < NEED:
            walls = rng.choice(pool)
            free = [(x, y) for x in range(12) for y in range(12) if (x, y) not in walls]
            start, goal = rng.sample(free, 2)
            task = (12, walls, start, goal)
            if abs(start[0] - goal[0]) + abs(start[1] - goal[1]) >= 6 and task not in held and nav.bfs(task):
                out.append(task)
        return out
    model = gen.MODELS[0 if source.startswith("sonnet") else 1]
    path, part = gen.OUT / f"{model}_{seed % 5}.py", 0
    while len(out) < NEED:  # the programs make 3,000 per call
        for s in gen.scenarios(path, seed + 1000 * part):
            task = (12, frozenset(map(tuple, s["walls"])), tuple(s["start"]), tuple(s["goal"]))
            if gen.check(s) and task not in held:
                out.append(task)
        part += 1
        assert part < 5, path
    return out[:NEED]


def run(job):
    rule, source, seed, quota = job
    tests = {}
    for k, (n, d) in nav.SETTINGS.items():
        r = random.Random(f"test-{k}")
        tests[k] = [nav.make_task(r, n, d) for _ in range(nav.N_EVAL)]
    held = frozenset(t for ts in tests.values() for t in ts)
    demo_rng, rng, pick = random.Random(f"tasks-{seed}"), random.Random(f"fx-{seed}"), random.Random(f"fxpick-{seed}")
    sub = random.Random(f"fxsub-{seed}")
    policy = nav.Policy(random.Random(f"init-{seed}"))
    data = [(on, a) for _ in range(nav.SEED_DEMOS) for _, on, a in nav.demo(nav.make_task(demo_rng, exclude=held))]
    tasks = [] if rule == "seed_only" else stream(source, seed, random.Random(f"src-{source}-{seed}"), held)
    added = []
    for r in range(nav.ROUNDS + 1):
        if r and tasks:
            new = []
            for t in tasks[(r - 1) * nav.TASKS_PER_ROUND:r * nav.TASKS_PER_ROUND]:
                ok, traj = nav.rollout(policy, t, rng)
                path = followup.relabel(t, traj, ok) if rule == "relabel" else nav.prune(traj) if ok else []
                new += [(on, a) for _, on, a in path]
            if quota:
                new = sub.sample(new, min(len(new), quota[r - 1]))
            added.append(len(new))
            data += new
        for _ in range(nav.STEPS_PER_ROUND):
            policy.step(*data[int(pick.random() * len(data))])
    return {"arm": f"{rule}:{source}", "rule": rule, "source": source, "seed": seed, "added": added,
            "final": {k: nav.evaluate(policy, v, f"final-{seed}") for k, v in tests.items()}}


def ci(d):
    m, h = statistics.mean(d), 2.262 * statistics.stdev(d) / len(d) ** 0.5
    return f"{m:+.1f} [{m - h:+.1f}, {m + h:+.1f}]"


def main():
    with Pool() as pool:
        rows = pool.map(run, [("verified", s, i, None) for s in SOURCES for i in SEEDS] +
                        [("seed_only", "random", i, None) for i in SEEDS], chunksize=1)
        quotas = {(r["source"], r["seed"]): r["added"] for r in rows if r["rule"] == "verified"}
        rows += pool.map(run, [("relabel", s, i, quotas[s, i]) for s in SOURCES for i in SEEDS], chunksize=1)
    (HERE / "results_factorial.json").write_text(json.dumps(rows, indent=1))
    g = {(r["rule"], r["source"], r["seed"]): r["final"] for r in rows}
    for k in nav.SETTINGS:
        print(k, "seed_only", round(100 * statistics.mean(g["seed_only", "random", i][k] for i in SEEDS), 1))
        for s in SOURCES:
            print(k, s, *(round(100 * statistics.mean(g[rule, s, i][k] for i in SEEDS), 1) for rule in ("verified", "relabel")))
        print(k, "X1 relabel - verified", ci([100 * statistics.mean(g["relabel", s, i][k] - g["verified", s, i][k] for s in SOURCES) for i in SEEDS]))
        for s in SOURCES[1:]:
            print(k, s, "- random", ci([50 * sum(g[r, s, i][k] - g[r, "random", i][k] for r in ("verified", "relabel")) for i in SEEDS]))


if __name__ == "__main__":
    main()
