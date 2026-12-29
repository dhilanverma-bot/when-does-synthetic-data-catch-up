"""Extension run, added after seeing round-12 results: 36 rounds to look for a plateau."""
import json
import statistics
from multiprocessing import Pool
from pathlib import Path

import nav


def run(job):
    nav.ROUNDS = 36
    return nav.run(job)


if __name__ == "__main__":
    seeds = range(5)
    with Pool() as pool:
        own = pool.map(run, [("self_pruned", s, None) for s in seeds])
        counts = {r["seed"]: r["added"] for r in own}
        expert = pool.map(run, [("expert_matched", s, counts[s]) for s in seeds])
    out = {}
    for name, g in [("self_pruned", own), ("expert_matched", expert)]:
        out[name] = {"curve": [statistics.mean(r["curve"][i] for r in g) for i in range(37)],
                     "final": {k: [statistics.mean(r["final"][k] for r in g),
                                   statistics.stdev(r["final"][k] for r in g)] for k in nav.SETTINGS}}
        print(name, out[name]["final"], [round(v, 3) for v in out[name]["curve"][::4]])
    Path(__file__).with_name("results_long.json").write_text(json.dumps({"summary": out, "runs": own + expert}, indent=1))
