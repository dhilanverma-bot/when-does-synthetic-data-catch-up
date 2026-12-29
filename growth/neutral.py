"""Study 10 (PREREGISTRATION10.md): study 9 rerun, scored also on neutral test sets."""
import json
import random
import statistics
from multiprocessing import Pool
from pathlib import Path

import factorial as fx
import nav
import openworld as ow


def dfs_maze(rng, n=12):
    walls = {(x, y) for x in range(n) for y in range(n) if x % 2 or y % 2}
    seen, stack = {(0, 0)}, [(0, 0)]
    while stack:
        x, y = stack[-1]
        nxt = [(dx, dy) for dx, dy in nav.MOVES if nav.inside((x + 2 * dx, y + 2 * dy), n) and (x + 2 * dx, y + 2 * dy) not in seen]
        if not nxt:
            stack.pop()
            continue
        dx, dy = rng.choice(nxt)
        walls.discard((x + dx, y + dy))
        seen.add((x + 2 * dx, y + 2 * dy))
        stack.append((x + 2 * dx, y + 2 * dy))
    return frozenset(c for c in sorted(walls) if rng.random() > 0.3)


def neutral(kind):
    rng, out = random.Random(f"neutral-{kind}"), []
    while len(out) < 500:
        walls = ow.walls_for(rng, 12, 0.25, "rooms") if kind == "rooms" else dfs_maze(rng)
        ends = ow.place(rng, 12, walls)
        if ends:
            out.append((12, walls, *ends))
    return out


def run(job):
    seen = {}
    evaluate = nav.evaluate
    sets = {"rooms": neutral("rooms"), "mazes": neutral("mazes")}

    def both(policy, tasks, seed):  # score neutral sets once, with the trained policy
        if not seen:
            seen.update({k: evaluate(policy, v, f"{seed}-{k}") for k, v in sets.items()})
        return evaluate(policy, tasks, seed)

    nav.evaluate = both
    try:
        row = fx.run(job)
    finally:
        nav.evaluate = evaluate
    return {**row, "neutral": seen}


def main():
    old = json.loads(Path(__file__).with_name("results_factorial.json").read_text())
    quotas = {(r["source"], r["seed"]): r["added"] for r in old if r["rule"] == "verified"}
    jobs = [(r["rule"], r["source"], r["seed"], quotas[r["source"], r["seed"]] if r["rule"] == "relabel" else None) for r in old]
    with Pool() as pool:
        rows = pool.map(run, jobs, chunksize=1)
    same = all(a["final"] == b["final"] for a, b in zip(rows, old))
    print("original scores reproduced exactly:", same)
    Path(__file__).with_name("results_neutral.json").write_text(json.dumps(rows, indent=1))
    g = {(r["rule"], r["source"], r["seed"]): r["neutral"] for r in rows}
    for k in ("rooms", "mazes"):
        for s in fx.SOURCES:
            print(k, s, *(round(100 * statistics.mean(g[rule, s, i][k] for i in fx.SEEDS), 1) for rule in ("verified", "relabel")))
            if s != "random":
                for rule in ("verified", "relabel"):
                    print(k, s, rule, "- random", fx.ci([100 * (g[rule, s, i][k] - g[rule, "random", i][k]) for i in fx.SEEDS]))
                print(k, s, "interaction", fx.ci([100 * (g["relabel", s, i][k] - g["verified", s, i][k] - g["relabel", "random", i][k] + g["verified", "random", i][k]) for i in fx.SEEDS]))
        print(k, "relabel - verified", fx.ci([100 * statistics.mean(g["relabel", s, i][k] - g["verified", s, i][k] for s in fx.SOURCES) for i in fx.SEEDS]))


if __name__ == "__main__":
    main()
