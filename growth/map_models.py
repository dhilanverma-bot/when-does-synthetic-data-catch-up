"""Study 5 (PREREGISTRATION5.md). `python3 map_models.py generate` calls the claude CLI; without it, runs the experiment."""
import json
import random
import re
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import openworld as ow
from feedback import paired
from llm_maps import PROMPT

HERE = Path(__file__).parent
NEW = ["claude-sonnet-5-6", "claude-opus-5-6"]
ARMS = ["random", "claude-sonnet-5-5"] + NEW
SEEDS = range(310, 320)


def generate(model):
    maps, calls, cost, blocks, used = [], 0, 0.0, 0, set()
    for theme in ["outdoor streets", "indoor rooms and corridors", "warehouses, factories and homes", "irregular clutter"] * 3:
        if len(maps) >= 60:
            break
        calls += 1
        try:
            res = json.loads(subprocess.run(
                ["claude", "-p", "--model", model, "--system-prompt", "You write test data.", "--tools", "",
                 "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
                 "--output-format", "json", "--effort", "low"], input=f"{PROMPT}\nEmphasis this time: {theme}.",
                capture_output=True, text=True, timeout=300, cwd=tempfile.mkdtemp()).stdout)
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
            print(model, theme, type(e).__name__, flush=True)
            continue
        cost += res.get("total_cost_usd", 0)
        used |= set(res.get("modelUsage", {}))
        if res.get("is_error"):
            print(model, "error:", res.get("result", "")[:200], flush=True)
            break
        for block in re.findall(r'\[\s*(?:"[.#]*"\s*,?\s*)+\]', res["result"]):
            m = re.findall(r'"([.#]*)"', block)
            blocks += 1
            if len(m) == 12 and all(len(r) == 12 for r in m) and m not in maps and sum(r.count("#") for r in m) <= 72:
                maps.append(m)
        print(model, theme, len(maps), round(cost, 3), flush=True)
    (HERE / f"maps_{model}.json").write_text(json.dumps(
        {"models": sorted(used), "calls": calls, "reported_cost_usd": cost, "blocks_seen": blocks, "maps": maps[:60]}, indent=1))


def run(job):
    arm, seed = job
    if arm != "random":
        name = "llm_maps.json" if arm == "claude-sonnet-5-5" else f"maps_{arm}.json"
        maps = json.loads((HERE / name).read_text())["maps"]
        ow.llm_pool = lambda: [frozenset((x, y) for y, r in enumerate(m) for x, c in enumerate(r) if c == "#") for m in maps]
    row = ow.run(("static_random" if arm == "random" else "static_llm", seed))
    return {**row, "arm": arm}


def main():
    have = [a for a in ARMS if a == "random" or a == "claude-sonnet-5-5" or
            len(json.loads((HERE / f"maps_{a}.json").read_text())["maps"]) >= 30]
    with Pool() as pool:
        rows = pool.map(run, [(a, s) for a in have for s in SEEDS], chunksize=1)
    (HERE / "results_models.json").write_text(json.dumps(rows, indent=1))
    import feedback
    feedback.SEEDS = SEEDS
    for a in have:
        g = [r for r in rows if r["arm"] == a]
        print(a, *(round(100 * sum(r["final"][k] for r in g) / len(g), 1) for k in ("held_out", "larger_busier")))
    for k in ("held_out", "larger_busier"):
        value = lambda r: r["final"][k]
        for a, b in [(a, "random") for a in have[1:]] + [(a, "claude-sonnet-5-5") for a in have[2:]]:
            print(k, a, "-", b, paired(rows, a, b, value))
    for a in have[1:]:
        name = "llm_maps.json" if a == "claude-sonnet-5-5" else f"maps_{a}.json"
        d = json.loads((HERE / name).read_text())
        rng = random.Random(0)
        solvable = sum(bool(ow.place(rng, 12, frozenset((x, y) for y, r in enumerate(m) for x, c in enumerate(r) if c == "#"))) for m in d["maps"])
        print(a, "maps", len(d["maps"]), "solvable", solvable,
              "density", round(sum(r.count("#") for m in d["maps"] for r in m) / 144 / len(d["maps"]), 3),
              "calls", d.get("calls"), "cost", d.get("reported_cost_usd"), "blocks", d.get("blocks_seen"))


if __name__ == "__main__":
    if sys.argv[1:] == ["generate"]:
        for model in NEW:
            generate(model)
    else:
        main()
