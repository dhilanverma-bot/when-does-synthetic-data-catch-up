"""Study 7 (PREREGISTRATION7.md)."""
import json
import random
import statistics
from multiprocessing import Pool
from pathlib import Path

import basketball as bk
import feedback
import nav
import openworld as ow

SEEDS = range(400, 410)
TV = []
_ball, _world = bk.scenario, ow.draw_cell


def ranked(arm, cells, stats):
    """Selection probabilities: rank-weighted, 10% uniform floor. Records distance from uniform."""
    p = [(stats[c][0] + 1) / (stats[c][1] + 2) for c in cells]
    score = [1 - q if arm == "failure" else q * (1 - q) for q in p]
    order = sorted(range(len(cells)), key=lambda i: -score[i])
    w = [0.0] * len(cells)
    for r, i in enumerate(order, 1):
        w[i] = r ** -2
    total, u = sum(w), 1 / len(cells)
    probs = [0.9 * x / total + 0.1 * u for x in w]
    TV.append(sum(abs(x - u) for x in probs) / 2)
    return probs


def sharp_ball(arm, rnd, stats, rng):
    if arm not in ("failure", "difficulty"):
        return _ball(arm, rnd, stats, rng)
    cells = list(stats)
    i, j = rng.choices(cells, ranked(arm, cells, stats))[0]
    return bk.sample(rng, [(2 + i, 3 + i), (-3 + 1.5 * j, -1.5 + 1.5 * j)] + bk.RANGES[2:])


def sharp_world(arm, rnd, stats, rng):
    if arm not in ("failure", "difficulty"):
        return _world(arm, rnd, stats, rng)
    return rng.choices(ow.CELLS, ranked(arm, ow.CELLS, stats))[0]


def relabel(task, traj, ok):
    """The attempt as a successful path to wherever it first ended up."""
    if ok:
        return nav.prune(traj)
    n, walls, start, _ = task
    pos, _, a = traj[-1]
    q = (pos[0] + nav.MOVES[a][0], pos[1] + nav.MOVES[a][1])
    end = q if nav.inside(q, n) and q not in walls else pos
    if end == start:
        return []
    goal_task, out, last = (n, walls, start, end), [], 4
    for p, _, act in traj:
        if p == end:
            break
        out.append((p, nav.features(goal_task, p, last), act))
        last = act
    return nav.prune(out)


def navigate(arm, seed):
    tests = {}
    for k, (n, d) in nav.SETTINGS.items():
        r = random.Random(f"test-{k}")
        tests[k] = [nav.make_task(r, n, d) for _ in range(nav.N_EVAL)]
    held = frozenset(t for ts in tests.values() for t in ts)
    tasks_rng, rng, pick = random.Random(f"tasks-{seed}"), random.Random(f"fu-{seed}"), random.Random(f"fupick-{seed}")
    policy = nav.Policy(random.Random(f"init-{seed}"))
    data = [(on, a) for _ in range(nav.SEED_DEMOS) for _, on, a in nav.demo(nav.make_task(tasks_rng, exclude=held))]
    for r in range(nav.ROUNDS + 1):
        if r:
            for t in [nav.make_task(tasks_rng, exclude=held) for _ in range(nav.TASKS_PER_ROUND)]:
                if arm == "planner":
                    path = nav.demo(t)
                else:
                    ok, traj = nav.rollout(policy, t, rng)
                    path = relabel(t, traj, ok) if arm == "hindsight" else nav.prune(traj) if ok else []
                data += [(on, a) for _, on, a in path]
        for _ in range(nav.STEPS_PER_ROUND):
            policy.step(*data[int(pick.random() * len(data))])
    return {"final": {k: nav.evaluate(policy, v, f"final-{seed}") for k, v in tests.items()}, "transitions": len(data)}


def run(job):
    part, arm, seed = job
    TV.clear()
    bk.scenario, ow.draw_cell = sharp_ball, sharp_world
    if part == "nav":
        row = navigate(arm, seed)
    else:
        row = bk.run((arm, seed)) if part == "ball" else ow.run(("fresh_random" if arm == "random" else arm, seed))
    return {**row, "part": part, "arm": arm, "seed": seed, "tv": statistics.mean(TV) if TV else 0.0}


def main():
    jobs = [("nav", a, s) for a in ("verified", "hindsight", "planner") for s in SEEDS]
    jobs += [(p, a, s) for p in ("ball", "world") for a in ("random", "failure", "difficulty") for s in SEEDS]
    with Pool() as pool:
        rows = pool.map(run, jobs, chunksize=1)
    Path(__file__).with_name("results_followup.json").write_text(json.dumps(rows, indent=1))
    feedback.SEEDS = SEEDS
    for part in ("nav", "ball", "world"):
        g = [r for r in rows if r["part"] == part]
        arms = list(dict.fromkeys(r["arm"] for r in g))
        for a in arms:
            h = [r for r in g if r["arm"] == a]
            print(part, a, *(f"{k} {100 * statistics.mean(r['final'][k] for r in h):.1f}" for k in h[0]["final"]),
                  f"tv {statistics.mean(r['tv'] for r in h):.2f}")
        pairs = [("hindsight", "verified"), ("hindsight", "planner")] if part == "nav" else [("failure", "random"), ("difficulty", "random")]
        for k in g[0]["final"]:
            for a, b in pairs:
                print(part, k, a, "-", b, feedback.paired(g, a, b, lambda r: r["final"][k]))


if __name__ == "__main__":
    main()
