"""Open-world navigation with moving agents and noisy sensing (PREREGISTRATION3.md, B)."""
import json
import random
import statistics
from collections import deque
from multiprocessing import Pool
from pathlib import Path

import nav

SEEDS = range(200, 210)
ROUNDS, ATTEMPTS, STEPS, POOL_SIZE, SEED_DEMOS = 10, 300, 12000, 60, 30
ARMS = ["seed_only", "static_random", "static_llm", "fresh_random", "curriculum",
        "failure", "difficulty", "planner", "hybrid"]
DENSITY, STYLE, MOVERS, NOISE = [0.1, 0.15, 0.2, 0.25, 0.3], ["scatter", "rooms"], [0, 2, 4, 8], [0.0, 0.05]
CELLS = [(d, s, m, z) for d in DENSITY for s in STYLE for m in MOVERS for z in NOISE]
W = len(nav.WINDOW)
N_IN = 2 * W + 19


def walls_for(rng, n, density, style):
    if style == "scatter":
        return frozenset((x, y) for x in range(n) for y in range(n) if rng.random() < density)
    walls = set()
    while len(walls) < density * n * n:  # straight segments make corridors and rooms
        x, y, across = rng.randrange(n), rng.randrange(n), rng.random() < 0.5
        for i in range(rng.randint(3, 6)):
            p = (x + i, y) if across else (x, y + i)
            if nav.inside(p, n):
                walls.add(p)
    return frozenset(walls)


def place(rng, n, walls):
    """Start and goal at least n/2 apart and connected, or None."""
    free = [(x, y) for x in range(n) for y in range(n) if (x, y) not in walls]
    for _ in range(20):
        start, goal = rng.sample(free, 2)
        if abs(start[0] - goal[0]) + abs(start[1] - goal[1]) >= n // 2 and nav.bfs((n, walls, start, goal)):
            return start, goal
    return None


def make_scene(rng, cell, n=12, walls=None):
    density, style, movers, noise = cell
    while True:
        w = walls if walls is not None else walls_for(rng, n, density, style)
        ends = place(rng, n, w)
        if ends:
            break
    open_cells = [(x, y) for x in range(n) for y in range(n)
                  if (x, y) not in w and abs(x - ends[0][0]) + abs(y - ends[0][1]) > 2 and (x, y) != ends[1]]
    agents = rng.sample(open_cells, min(movers, len(open_cells)))
    # "seed" fixes the movers' motion and the sensor noise, so a scene can be replayed.
    return {"n": n, "walls": w, "start": ends[0], "goal": ends[1], "agents": agents,
            "noise": noise, "cell": cell, "seed": rng.randrange(10 ** 9)}


def features(scene, pos, agents, last, rng):
    n, walls, goal = scene["n"], scene["walls"], scene["goal"]
    on = []
    for i, (dx, dy) in enumerate(nav.WINDOW):
        q = (pos[0] + dx, pos[1] + dy)
        wall, agent = not nav.inside(q, n) or q in walls, q in agents
        if scene["noise"] and rng.random() < scene["noise"]:
            wall = not wall
        if wall:
            on.append(i)
        if agent:
            on.append(W + i)
    base = 2 * W
    dx, dy = goal[0] - pos[0], goal[1] - pos[1]
    bucket = lambda v: 0 if v <= 1 else 1 if v <= 3 else 2 if v <= 6 else 3
    on += [base + (dx > 0) - (dx < 0) + 1, base + 3 + (dy > 0) - (dy < 0) + 1,
           base + 6 + bucket(abs(dx)), base + 10 + bucket(abs(dy)), base + 14 + last]
    return on


def planner_action(scene, pos, agents):
    """Shortest path treating agents as walls where they stand now."""
    n, walls, goal = scene["n"], scene["walls"], scene["goal"]
    path = nav.bfs((n, walls | set(agents) - {goal}, pos, goal)) or nav.bfs((n, walls, pos, goal))
    return path[0]


def episode(scene, policy, rng, planner=False):
    """Returns (success, [(position, inputs, action)]). Touching an agent ends in failure."""
    world = random.Random(scene["seed"])
    n, walls, pos, agents, last, traj = scene["n"], scene["walls"], scene["start"], list(scene["agents"]), 4, []
    for _ in range(4 * n):
        on = features(scene, pos, agents, last, world)
        if planner:
            a = planner_action(scene, pos, agents)
        else:
            a = rng.choices(range(4), policy.forward(on, nav.TEMP)[1])[0]
        traj.append((pos, on, a))
        q = (pos[0] + nav.MOVES[a][0], pos[1] + nav.MOVES[a][1])
        if nav.inside(q, n) and q not in walls:
            pos = q
        last = a
        if pos in agents:
            return False, traj
        if pos == scene["goal"]:
            return True, traj
        for i, p in enumerate(agents):
            if world.random() < 0.5:
                dx, dy = nav.MOVES[world.randrange(4)]
                q = (p[0] + dx, p[1] + dy)
                if nav.inside(q, n) and q not in walls and q != scene["goal"] and q not in agents:
                    agents[i] = q
        if pos in agents:
            return False, traj
    return False, traj


def llm_pool():
    maps = json.loads(Path(__file__).with_name("llm_maps.json").read_text())["maps"]
    return [frozenset((x, y) for y, row in enumerate(m) for x, c in enumerate(row) if c == "#") for m in maps]


def test_sets():
    rng = random.Random("world-tests")
    return {"held_out": [make_scene(rng, CELLS[i % len(CELLS)]) for i in range(800)],
            "larger_busier": [make_scene(rng, (rng.choice(DENSITY), rng.choice(STYLE), 12, 0.05), n=18)
                              for _ in range(400)]}


def draw_cell(arm, rnd, stats, rng):
    if arm == "curriculum":  # sparse and empty first, dense and busy later
        level = min(1.0, 0.3 + rnd / (0.7 * ROUNDS))
        return (rng.choice(DENSITY[:max(1, round(level * 5))]), rng.choice(STYLE),
                rng.choice(MOVERS[:max(1, round(level * 4))]), rng.choice(NOISE))
    if arm in ("failure", "difficulty") and rng.random() > 0.25:
        p = [(stats[c][0] + 1) / (stats[c][1] + 2) for c in CELLS]
        return rng.choices(CELLS, [1 - q if arm == "failure" else q * (1 - q) for q in p])[0]
    return rng.choice(CELLS)


def run(job):
    arm, seed = job
    nav.N_IN = N_IN
    tests = test_sets()
    held = {s["walls"] for ts in tests.values() for s in ts}
    rng, act = random.Random(f"world-{seed}"), random.Random(f"worldact-{seed}")
    pick = random.Random(f"worldpick-{seed}")
    policy = nav.Policy(random.Random(f"worldinit-{seed}"))
    data, got = [], 0
    while got < SEED_DEMOS:
        ok, traj = episode(make_scene(rng, rng.choice(CELLS)), None, act, planner=True)
        if ok:
            got += 1
            data += [(on, a) for _, on, a in nav.prune(traj)]
    pool = None
    if arm == "static_random":
        pool = [walls_for(rng, 12, rng.choice(DENSITY), rng.choice(STYLE)) for _ in range(POOL_SIZE)]
        pool = [w if place(rng, 12, w) else frozenset() for w in pool]
    elif arm == "static_llm":
        pool = [w for w in llm_pool() if place(rng, 12, w)]
    stats = {c: [0, 0] for c in CELLS}
    curve = []
    for rnd in range(ROUNDS + 1):
        if rnd and arm != "seed_only":
            for i in range(ATTEMPTS):
                cell = draw_cell(arm, rnd, stats, rng)
                scene = make_scene(rng, cell, walls=rng.choice(pool) if pool else None)
                if scene["walls"] in held and not pool:
                    continue
                by_planner = arm == "planner" or (arm == "hybrid" and i % 2)
                ok, traj = episode(scene, policy, act, planner=by_planner)
                if not by_planner:
                    stats[cell][0] += ok
                    stats[cell][1] += 1
                if ok:
                    data += [(on, a) for _, on, a in nav.prune(traj)]
        for _ in range(STEPS):
            policy.step(*data[int(pick.random() * len(data))])
        ev = random.Random(f"worldeval-{seed}")
        curve.append(sum(episode(s, policy, ev)[0] for s in tests["held_out"][:400]) / 400)
    ev = random.Random(f"worldfinal-{seed}")
    final = {k: sum(episode(s, policy, ev)[0] for s in v) / len(v) for k, v in tests.items()}
    return {"arm": arm, "seed": seed, "curve": curve, "final": final, "transitions": len(data)}


def main():
    with Pool() as pool:
        rows = pool.map(run, [(a, s) for a in ARMS for s in SEEDS], chunksize=1)
    Path(__file__).with_name("results_world.json").write_text(json.dumps(rows, indent=1))
    for a in ARMS:
        g = [r for r in rows if r["arm"] == a]
        print(f"{a:14s}", *(f"{100 * statistics.mean(r['final'][k] for r in g):5.1f}" for k in g[0]["final"]),
              "transitions", round(statistics.mean(r["transitions"] for r in g)))


if __name__ == "__main__":
    main()
