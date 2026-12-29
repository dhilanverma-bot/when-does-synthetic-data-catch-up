"""Preregistered Phase 3 analysis of runs/*.json (see PREREGISTRATION.md). Writes results_phase3.json."""
import json, math, statistics, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "phase2"))
import importlib.util
spec = importlib.util.spec_from_file_location("p2analyze", HERE.parent / "phase2" / "analyze.py")
p2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p2)

TASKS, SEEDS, STEPS = ["can", "square"], range(10, 20), [20_000, 40_000, 60_000, 100_000, 150_000, 200_000]
T975, T95, MARGIN = 2.262157, 1.833113, 10.0  # 9 degrees of freedom


def summary(d, crit=T975):
    n = len(d)
    assert n in (5, 10)
    crit = crit if n == 10 else 2.776445
    m, se = statistics.mean(d), statistics.stdev(d) / math.sqrt(n)
    t = m / se if se else math.copysign(math.inf, m) if m else 0.0
    return {"diff": m, "lo": m - crit * se, "hi": m + crit * se, "p": 2 * p2.t_sf(abs(t), n - 1), "n": n, "differences": d}


def holm(rows, key="p"):
    worst = 0.0
    for rank, r in enumerate(sorted(rows, key=lambda r: r[key])):
        worst = max(worst, min(1.0, (len(rows) - rank) * r[key]))
        r["holm_p"] = worst


def load():
    runs = {}
    for f in (HERE / "runs").glob("*.json"):
        r = json.loads(f.read_text())
        assert [k["step"] for k in r["checkpoints"]] == STEPS, f"incomplete: {f.name}"
        runs[r["task"], r["arm"], r["controller"], r["seed"]] = {k["step"]: k for k in r["checkpoints"]}
    assert len(runs) == 130, f"{len(runs)} of 130 runs"
    return runs


def main():
    runs = load()
    mixed = {s: "abc"[s % 3] for s in SEEDS}

    def val(task, arm, c, seed, step, key="success"):
        v = runs[task, arm, c, seed][step][key]
        return 100 * v if key == "success" else v

    def series(task, arm, step, key="success", seeds=SEEDS):
        if arm == "h100" or arm == "h100raw":
            return [val(task, arm, "-", s, step, key) for s in seeds]
        if arm == "h0":
            return [statistics.mean(val(task, arm, c, s, step, key) for c in "abc") for s in seeds]
        return [val(task, arm, mixed[s], s, step, key) for s in seeds]

    def diff(a, b):
        return [x - y for x, y in zip(a, b)]

    out = {"curves": {}, "primary": [], "noninferiority": [], "secondary": [], "per_controller": [], "losses": {}, "cpu_seconds": {}}
    for t in TASKS:
        out["curves"][t] = {a: {s: series(t, a, s) for s in STEPS} for a in ["h100", "h0", "h50", "t0"]}
        out["losses"][t] = {a: {k: {s: statistics.mean(series(t, a, s, k)) for s in STEPS}
                                for k in ["nll_train", "nll_held_human", "nll_held_controller"]} for a in ["h100", "h0", "h50"]}
        out["cpu_seconds"][t] = {s: statistics.median(r[s]["train_cpu_seconds"] for k, r in runs.items() if k[0] == t) for s in STEPS}
        gap = {s: diff(series(t, "h0", s), series(t, "h100", s)) for s in STEPS}
        out["primary"].append({"task": t, **summary(diff(gap[200_000], gap[60_000]))})
        d = gap[200_000]
        m, se = statistics.mean(d), statistics.stdev(d) / math.sqrt(len(d))
        out["noninferiority"].append({"task": t, "gap": m, "lower_95_one_sided": m - T95 * se,
                                      "p": p2.t_sf((m + MARGIN) / se, len(d) - 1), "established": m - T95 * se > -MARGIN})
        for step in STEPS:
            out["secondary"].append({"task": t, "name": "gap", "step": step, **summary(gap[step])})
            out["secondary"].append({"task": t, "name": "h50 minus h100", "step": step,
                                     **summary(diff(series(t, "h50", step), series(t, "h100", step)))})
        for a in ["h100", "h0"]:
            out["secondary"].append({"task": t, "name": f"{a}: 200k minus 60k", "step": 200_000,
                                     **summary(diff(series(t, a, 200_000), series(t, a, 60_000)))})
        for step in [60_000, 200_000]:
            for c in "abc":
                h0 = [val(t, "h0", c, s, step) for s in SEEDS]
                out["per_controller"].append({"task": t, "controller": c, "step": step, "mean": statistics.mean(h0),
                                              **summary(diff(h0, series(t, "h100", step)))})
            out["secondary"].append({"task": t, "name": "t0 minus h0 same controller", "step": step,
                                     **summary(diff(series(t, "t0", step), [val(t, "h0", mixed[s], s, step) for s in SEEDS]))})
            out["secondary"].append({"task": t, "name": "published first frame minus recomputed", "step": step,
                                     **summary(diff(series(t, "h100raw", step, seeds=range(10, 15)),
                                                    series(t, "h100", step, seeds=range(10, 15))))})
    holm(out["primary"])
    holm(out["noninferiority"])
    (HERE / "results_phase3.json").write_text(json.dumps(out, indent=1))
    for r in out["primary"]:
        print(f"PRIMARY {r['task']}: change in gap 60k->200k {r['diff']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}] p={r['p']:.4f} holm={r['holm_p']:.4f}")
    for r in out["noninferiority"]:
        print(f"NONINF  {r['task']}: gap at 200k {r['gap']:+.1f}, lower bound {r['lower_95_one_sided']:+.1f}, holm={r['holm_p']:.4f}")
    for t in TASKS:
        for a, v in out["curves"][t].items():
            print(t, a, [round(statistics.mean(x), 1) for x in v.values()])


if __name__ == "__main__":
    main()
