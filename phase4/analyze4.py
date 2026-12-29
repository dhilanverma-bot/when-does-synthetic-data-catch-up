"""Preregistered Phase 4 analysis (see PREREGISTRATION.md). Written before any Phase 4 test result existed.
usage: analyze4.py [--runs DIR]   writes results_phase4.json"""
import importlib.util, json, math, statistics, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("p2analyze", HERE.parent / "phase2" / "analyze.py")
p2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p2)

TASKS, MARGIN = ["can", "square"], 10.0
CRIT = {10: (2.262157, 1.833113), 5: (2.776445, 2.131847)}  # two-sided 95%, one-sided 95%


def summary(d):
    n, m = len(d), statistics.mean(d)
    se = statistics.stdev(d) / math.sqrt(n)
    two, one = CRIT[n]
    t = m / se if se else math.copysign(math.inf, m) if m else 0.0
    return {"diff": m, "lo": m - two * se, "hi": m + two * se, "p": 2 * p2.t_sf(abs(t), n - 1), "lower_one_sided": m - one * se,
            "p_noninferior": p2.t_sf((m + MARGIN) / se, n - 1) if se else float(m <= -MARGIN), "n": n, "differences": d}


def holm(rows, key):
    worst = 0.0
    for rank, r in enumerate(sorted(rows, key=lambda r: r[key])):
        worst = max(worst, min(1.0, (len(rows) - rank) * r[key]))
        r["holm_" + key] = worst


def load(folder):
    runs = {}
    for f in folder.glob("*.json"):
        r = json.loads(f.read_text())
        assert r.get("done"), f"incomplete: {f.name}"
        runs[r["arch"], r["task"], r["arm"], r["controller"], r["seed"]] = r
    return runs


def step_for(r, rule):
    return r["selected"][rule] if rule in r["selected"] else int(rule)


def wins(runs, arch, task, arm, seed, rule):
    """(programs x test states) array of 0/1 for one seed; one row for human data."""
    keys = [(arch, task, arm, c, seed) for c in (["-"] if arm == "human" else "abc")]
    return np.array([runs[k]["test"][str(step_for(runs[k], rule))] for k in keys], float)


def bootstrap(runs, arch, task, a, b, seeds, rule, reps=10_000):
    """Sensitivity analysis for dependence: resample seeds, programs and test states together."""
    A = np.stack([wins(runs, arch, task, a, s, rule) for s in seeds])
    B = np.stack([wins(runs, arch, task, b, s, rule) for s in seeds])
    rng = np.random.default_rng(0)
    out = []
    for _ in range(reps):
        s = rng.integers(0, len(seeds), len(seeds))
        t = rng.integers(0, A.shape[2], A.shape[2])
        pa, pb = (rng.integers(0, X.shape[1], X.shape[1]) for X in (A, B))
        out.append(100 * (A[s][:, pa][:, :, t].mean() - B[s][:, pb][:, :, t].mean()))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def compare(runs, arch, task, a, b, seeds, rule):
    va, vb = ([100 * wins(runs, arch, task, arm, s, rule).mean() for s in seeds] for arm in (a, b))
    return {"arch": arch, "task": task, "a": a, "b": b, "rule": rule, "mean_a": statistics.mean(va),
            "mean_b": statistics.mean(vb), **summary([x - y for x, y in zip(va, vb)]),
            "bootstrap_95": bootstrap(runs, arch, task, a, b, seeds, rule)}


def main():
    folder = HERE / (sys.argv[sys.argv.index("--runs") + 1] if "--runs" in sys.argv else "runs")
    runs = load(folder)
    seeds = {arch_arm: sorted({k[4] for k in runs if (k[0], k[2]) == arch_arm}) for arch_arm in {(k[0], k[2]) for k in runs}}
    out = {"n_runs": len(runs), "primary": [], "secondary": [], "selected_steps": {}, "validation_curves": {}}
    for t in TASKS:
        out["primary"].append(compare(runs, "mlp", t, "ctrl", "human", seeds["mlp", "human"], "max"))
        for rule in ["200k", "60000", "200000", "500000"]:
            out["secondary"].append(compare(runs, "mlp", t, "ctrl", "human", seeds["mlp", "human"], rule))
        if ("mlp", "noisy") in seeds:
            for rule in ["60000", "max", "200000"]:
                out["secondary"].append(compare(runs, "mlp", t, "noisy", "ctrl", seeds["mlp", "noisy"], rule))
            out["secondary"].append(compare(runs, "mlp", t, "noisy", "human", seeds["mlp", "noisy"], "max"))
        if ("rnn", "human") in seeds:
            for rule in ["max", "60000", "200000"]:
                out["secondary"].append(compare(runs, "rnn", t, "ctrl", "human", seeds["rnn", "human"], rule))
    for key in ["p", "p_noninferior"]:
        holm(out["primary"], key)
    for k, r in runs.items():
        name = f"{k[0]}_{k[1]}_{k[2]}"
        out["selected_steps"].setdefault(name, []).append(r["selected"]["max"])
        for s, v in r["val"].items():
            out["validation_curves"].setdefault(name, {}).setdefault(s, []).append(100 * v)
    out["validation_curves"] = {n: {s: statistics.mean(v) for s, v in c.items()} for n, c in out["validation_curves"].items()}
    (folder.parent / ("results_phase4.json" if folder.name == "runs" else f"results_{folder.name}.json")).write_text(json.dumps(out, indent=1))
    for r in out["primary"]:
        print(f"PRIMARY {r['task']}: ctrl-human {r['diff']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}] holm_p={r['holm_p']:.4f} "
              f"NI lower {r['lower_one_sided']:+.1f} holm={r['holm_p_noninferior']:.4f}")


if __name__ == "__main__":
    main()
