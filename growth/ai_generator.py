"""Study 6 (PREREGISTRATION6.md). `write` asks models for generator programs; read them; then `run`."""
import json
import random
import re
import statistics
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import nav
import openworld as ow

HERE = Path(__file__).parent
OUT = HERE / "ai_generators"
MODELS, TRIES, SEEDS, NEEDED = ["claude-sonnet-5-6", "claude-opus-5-6"], 5, range(320, 330), ow.ROUNDS * ow.ATTEMPTS
TASK = """We are training a small robot to navigate among moving people and obstacles, in a virtual 12x12 grid world.
Write one Python 3.9 program, standard library only, that generates diverse training scenarios that will help the robot
generalize to unfamiliar buildings and streets. Run as `python3 gen.py SEED COUNT`, it prints only a JSON list of COUNT
scenarios, each {"walls": [[x, y], ...], "start": [x, y], "goal": [x, y], "agents": [[x, y], ...], "noise": p}.
Coordinates are integers 0..11. The robot moves up, down, left or right. The goal must be reachable from the start,
and at least 6 steps away in Manhattan distance. agents (0 to 8 moving people) start on free cells more than 2 steps
from the start and not on the goal. noise is the chance the robot's wall sensor misreads a cell, between 0 and 0.05.
Reply with only the program in one ```python block."""


def check(s):
    try:
        walls = {tuple(w) for w in s["walls"]}
        start, goal, agents = tuple(s["start"]), tuple(s["goal"]), [tuple(a) for a in s["agents"]]
        cells = walls | {start, goal} | set(agents)
        return (all(len(c) == 2 and all(isinstance(v, int) for v in c) and nav.inside(c, 12) for c in cells)
                and not {start, goal} & walls and abs(start[0] - goal[0]) + abs(start[1] - goal[1]) >= 6
                and len(agents) <= 8 and len(set(agents)) == len(agents)
                and all(a not in walls and a != goal and abs(a[0] - start[0]) + abs(a[1] - start[1]) > 2 for a in agents)
                and 0 <= s["noise"] <= 0.05 and bool(nav.bfs((12, frozenset(walls), start, goal))))
    except (KeyError, TypeError, ValueError):
        return False


def write():
    OUT.mkdir(exist_ok=True)
    meta = []
    for model in MODELS:
        for i in range(TRIES):
            res = json.loads(subprocess.run(
                ["claude", "-p", "--model", model, "--system-prompt", "You write programs.", "--tools", "",
                 "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
                 "--output-format", "json", "--effort", "low"], input=TASK, capture_output=True, text=True,
                timeout=600, cwd=tempfile.mkdtemp()).stdout)
            code = re.search(r"```python\n(.*?)```", res.get("result", ""), re.S)
            name = f"{model}_{i}.py"
            (OUT / name).write_text(code.group(1) if code else "")
            meta.append({"file": name, "model": model, "cost_usd": res.get("total_cost_usd"),
                         "models_used": sorted(res.get("modelUsage", {}))})
            print(name, meta[-1]["cost_usd"], flush=True)
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1))


def scenarios(path, seed):
    """Run a generated program in a sandbox with no network and no file writes."""
    try:
        p = subprocess.run(["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)(deny file-write*)",
                            sys.executable, "-I", "-B", str(path), str(seed), str(NEEDED)],
                           capture_output=True, text=True, timeout=120, cwd=tempfile.mkdtemp(), env={})
        out = json.loads(p.stdout)
        return out if isinstance(out, list) else []
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return []


def train_on(job):
    """Study-3B loop, with scenarios from a list (or the hand-written generator if None)."""
    source, seed, scenes = job
    nav.N_IN = ow.N_IN
    tests = ow.test_sets()
    rng, act = random.Random(f"gen-{seed}"), random.Random(f"genact-{seed}")
    pick = random.Random(f"genpick-{seed}")
    policy = nav.Policy(random.Random(f"geninit-{seed}"))
    data, got = [], 0
    while got < ow.SEED_DEMOS:
        ok, traj = ow.episode(ow.make_scene(rng, rng.choice(ow.CELLS)), None, act, planner=True)
        if ok:
            got += 1
            data += [(on, a) for _, on, a in nav.prune(traj)]
    stream = iter(scenes or [])
    for rnd in range(ow.ROUNDS + 1):
        for _ in range(ow.ATTEMPTS if rnd else 0):
            if scenes is None:
                scene = ow.make_scene(rng, rng.choice(ow.CELLS))
            else:
                s = next(stream, None)
                if s is None:  # rejected scenarios leave fewer attempts
                    break
                scene = {"n": 12, "walls": frozenset(map(tuple, s["walls"])), "start": tuple(s["start"]),
                         "goal": tuple(s["goal"]), "agents": [tuple(a) for a in s["agents"]],
                         "noise": s["noise"], "seed": rng.randrange(10 ** 9)}
            ok, traj = ow.episode(scene, policy, act)
            if ok:
                data += [(on, a) for _, on, a in nav.prune(traj)]
        for _ in range(ow.STEPS):
            policy.step(*data[int(pick.random() * len(data))])
    ev = random.Random(f"genfinal-{seed}")
    return {"source": source, "seed": seed, "transitions": len(data),
            "final": {k: sum(ow.episode(s, policy, ev)[0] for s in v) / len(v) for k, v in tests.items()}}


def run():
    jobs, programs = [("hand_written", s, None) for s in SEEDS], []
    for m in json.loads((OUT / "meta.json").read_text()):
        made = {s: scenarios(OUT / m["file"], s) for s in SEEDS}
        valid = {s: [x for x in v if check(x)][:NEEDED] for s, v in made.items()}
        rate = sum(len(v) for v in valid.values()) / (NEEDED * len(SEEDS))
        unique = len({json.dumps(x, sort_keys=True) for x in valid[SEEDS[0]]})
        works = rate >= 0.95
        programs.append({**m, "valid_rate": rate, "unique_in_first_seed": unique, "works": works,
                         "lines": len((OUT / m["file"]).read_text().splitlines())})
        print(m["file"], round(rate, 3), unique, works, flush=True)
        if works:
            jobs += [(m["file"], s, valid[s]) for s in SEEDS]
    with Pool() as pool:
        rows = pool.map(train_on, jobs, chunksize=1)
    (HERE / "results_generator.json").write_text(json.dumps({"programs": programs, "runs": rows}, indent=1))
    print("K1: works first time", sum(p["works"] for p in programs), "of", len(programs))
    g = {(r["source"], r["seed"]): r["final"] for r in rows}
    for model in MODELS:
        files = [p["file"] for p in programs if p["model"] == model and p["works"]]
        if not files:
            continue
        for k in ("held_out", "larger_busier"):
            d = [100 * (statistics.mean(g[f, s][k] for f in files) - g["hand_written", s][k]) for s in SEEDS]
            m, h = statistics.mean(d), 2.262 * statistics.stdev(d) / len(d) ** 0.5
            print(f"K2 {model} {k}: {m:+.1f} [{m - h:+.1f}, {m + h:+.1f}]")


if __name__ == "__main__":
    {"write": write, "run": run}[sys.argv[1]]()
