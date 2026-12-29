"""Verified self-generated data in a toy robot navigation world. Standard library only.

python3 nav.py            # all arms, 5 seeds -> results.json
"""
import json
import math
import random
import statistics
from collections import deque
from multiprocessing import Pool
from pathlib import Path

MOVES = [(0, -1), (0, 1), (-1, 0), (1, 0)]
WINDOW = [(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3) if (dx, dy) != (0, 0)]
N_IN = len(WINDOW) + 3 + 3 + 4 + 4 + 5
HIDDEN = 32
SEED_DEMOS, ROUNDS, TASKS_PER_ROUND, STEPS_PER_ROUND, N_EVAL = 30, 12, 300, 15000, 500
SIZE, DENSITY, LR, TEMP = 12, 0.2, 0.03, 0.5
SETTINGS = {"held_out": (12, 0.2), "larger_map": (18, 0.2), "more_obstacles": (12, 0.3)}
ARMS = ["seed_only", "self_unfiltered", "self_verified", "self_pruned", "expert_matched"]


def inside(p, n):
    return 0 <= p[0] < n and 0 <= p[1] < n


def bfs(task):
    """Shortest action sequence, or None. Used for seed demos, the expert arm, and solvability."""
    n, walls, start, goal = task
    prev, queue = {start: None}, deque([start])
    while queue:
        p = queue.popleft()
        if p == goal:
            path = []
            while prev[p]:
                p, a = prev[p]
                path.append(a)
            return path[::-1]
        for a, (dx, dy) in enumerate(MOVES):
            q = (p[0] + dx, p[1] + dy)
            if inside(q, n) and q not in walls and q not in prev:
                prev[q] = (p, a)
                queue.append(q)
    return None


def make_task(rng, n=SIZE, density=DENSITY, exclude=frozenset()):
    while True:
        cells = [(x, y) for x in range(n) for y in range(n)]
        walls = frozenset(c for c in cells if rng.random() < density)
        free = [c for c in cells if c not in walls]
        start, goal = rng.sample(free, 2)
        task = (n, walls, start, goal)
        if abs(start[0] - goal[0]) + abs(start[1] - goal[1]) >= n // 2 and task not in exclude and bfs(task):
            return task


def features(task, pos, last):
    """Indices of the active binary inputs. The robot sees 5x5 around it and where the goal lies."""
    n, walls, _, goal = task
    on = []
    for i, (dx, dy) in enumerate(WINDOW):
        q = (pos[0] + dx, pos[1] + dy)
        if not inside(q, n) or q in walls:
            on.append(i)
    base = len(WINDOW)
    dx, dy = goal[0] - pos[0], goal[1] - pos[1]
    on.append(base + (dx > 0) - (dx < 0) + 1)
    on.append(base + 3 + (dy > 0) - (dy < 0) + 1)
    bucket = lambda v: 0 if v <= 1 else 1 if v <= 3 else 2 if v <= 6 else 3
    on.append(base + 6 + bucket(abs(dx)))
    on.append(base + 10 + bucket(abs(dy)))
    on.append(base + 14 + last)  # 4 means no previous action
    return on


class Policy:
    def __init__(self, rng):
        self.w1 = [[rng.gauss(0, 0.1) for _ in range(HIDDEN)] for _ in range(N_IN)]
        self.b1 = [0.0] * HIDDEN
        self.w2 = [[rng.gauss(0, 0.1) for _ in range(HIDDEN)] for _ in range(4)]
        self.b2 = [0.0] * 4

    def forward(self, on, temp=1.0):
        h = [max(0.0, sum(vals)) for vals in zip(self.b1, *[self.w1[i] for i in on])]
        z = [(self.b2[a] + sum(w * v for w, v in zip(self.w2[a], h))) / temp for a in range(4)]
        top = max(z)
        e = [math.exp(v - top) for v in z]
        total = sum(e)
        return h, [v / total for v in e]

    def step(self, on, action, lr=LR):
        h, p = self.forward(on)
        g = [p[a] - (a == action) for a in range(4)]
        w20, w21, w22, w23 = self.w2
        gh = [(g[0] * a + g[1] * b + g[2] * c + g[3] * d) if v > 0 else 0.0
              for v, a, b, c, d in zip(h, w20, w21, w22, w23)]
        for a in range(4):
            k = lr * g[a]
            self.w2[a] = [w - k * v for w, v in zip(self.w2[a], h)]
            self.b2[a] -= k
        delta = [lr * v for v in gh]
        for i in on:
            self.w1[i] = [w - d for w, d in zip(self.w1[i], delta)]
        self.b1 = [b - d for b, d in zip(self.b1, delta)]


def rollout(policy, task, rng):
    """Simulator, not the model, decides success."""
    n, walls, pos, goal = task
    last, traj = 4, []
    for _ in range(4 * n):
        on = features(task, pos, last)
        _, p = policy.forward(on, TEMP)
        a = rng.choices(range(4), p)[0]
        traj.append((pos, on, a))
        q = (pos[0] + MOVES[a][0], pos[1] + MOVES[a][1])
        if inside(q, n) and q not in walls:
            pos = q
        last = a
        if pos == goal:
            return True, traj
    return False, traj


def prune(traj):
    """Drop detours: when a position repeats, cut everything between the visits."""
    out, at = [], {}
    for pos, on, a in traj:
        if pos in at:
            k = at[pos]
            for old in out[k:]:
                del at[old[0]]
            del out[k:]
        at[pos] = len(out)
        out.append((pos, on, a))
    return out


def demo(task):
    pos, last, traj = task[2], 4, []
    for a in bfs(task):
        traj.append((pos, features(task, pos, last), a))
        pos, last = (pos[0] + MOVES[a][0], pos[1] + MOVES[a][1]), a
    return traj


def evaluate(policy, tasks, seed):
    rng = random.Random(seed)
    return sum(rollout(policy, t, rng)[0] for t in tasks) / len(tasks)


def run(job):
    arm, seed, expert_counts = job
    tests = {k: [] for k in SETTINGS}
    for k, (n, d) in SETTINGS.items():
        r = random.Random(f"test-{k}")  # same test tasks for every arm and seed
        tests[k] = [make_task(r, n, d) for _ in range(N_EVAL)]
    held = frozenset(t for ts in tests.values() for t in ts)
    task_rng = random.Random(f"tasks-{seed}")  # same seed demos and task stream across arms
    rng = random.Random(f"{arm}-{seed}")
    policy = Policy(random.Random(f"init-{seed}"))
    data = [(on, a) for _ in range(SEED_DEMOS) for _, on, a in demo(make_task(task_rng, exclude=held))]
    curve, added, successes = [], [], []
    for r in range(ROUNDS + 1):
        if r:
            tasks = [make_task(task_rng, exclude=held) for _ in range(TASKS_PER_ROUND)]
            new, kept = [], 0
            if arm == "expert_matched":
                for t in tasks[:expert_counts[r - 1]]:
                    new += demo(t)
                    kept += 1
            elif arm != "seed_only":
                for t in tasks:
                    ok, traj = rollout(policy, t, rng)
                    if arm == "self_unfiltered" or ok:
                        new += prune(traj) if arm == "self_pruned" else traj
                        kept += 1
            data += [(on, a) for _, on, a in new]
            added.append(kept)
        for _ in range(STEPS_PER_ROUND):
            policy.step(*data[int(rng.random() * len(data))])
        curve.append(evaluate(policy, tests["held_out"], f"eval-{seed}"))
    final = {k: evaluate(policy, v, f"final-{seed}") for k, v in tests.items()}
    print(arm, seed, round(curve[-1], 3), flush=True)
    return {"arm": arm, "seed": seed, "curve": curve, "added": added,
            "transitions": len(data), "final": final}


def main():
    seeds = range(5)
    with Pool() as pool:
        first = pool.map(run, [(a, s, None) for a in ARMS if a != "expert_matched" for s in seeds])
        counts = {r["seed"]: r["added"] for r in first if r["arm"] == "self_pruned"}
        rows = first + pool.map(run, [("expert_matched", s, counts[s]) for s in seeds])
    config = dict(seed_demos=SEED_DEMOS, rounds=ROUNDS, tasks_per_round=TASKS_PER_ROUND,
                  steps_per_round=STEPS_PER_ROUND, eval_tasks=N_EVAL, size=SIZE, density=DENSITY,
                  hidden=HIDDEN, lr=LR, temperature=TEMP, inputs=N_IN)
    summary = {}
    for a in ARMS:
        g = [r for r in rows if r["arm"] == a]
        summary[a] = {k: [statistics.mean(r["final"][k] for r in g), statistics.stdev(r["final"][k] for r in g)]
                      for k in SETTINGS}
        summary[a]["curve"] = [statistics.mean(r["curve"][i] for r in g) for i in range(ROUNDS + 1)]
        summary[a]["transitions"] = statistics.mean(r["transitions"] for r in g)
    Path(__file__).with_name("results.json").write_text(
        json.dumps({"config": config, "summary": summary, "runs": rows}, indent=1))
    for a in ARMS:
        print(a, {k: (round(summary[a][k][0], 3), round(summary[a][k][1], 3)) for k in SETTINGS},
              int(summary[a]["transitions"]))


if __name__ == "__main__":
    main()
