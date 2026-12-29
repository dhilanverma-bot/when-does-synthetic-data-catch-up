"""Preregistered analysis of runs/*.json. Writes results_phase2.json and prints the tables."""
import json, math, statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS, SEEDS, T4, MARGIN = ["can", "square"], range(5), 2.776, 10.0


def t_sf(t, df=4):
    """P(T > t) for Student's t, by numerical integration."""
    c = math.gamma((df + 1) / 2) / math.sqrt(df * math.pi) / math.gamma(df / 2)
    x, total, h = abs(t), 0.0, abs(t) / 4000
    for i in range(4000):
        u = (i + 0.5) * h
        total += c * (1 + u * u / df) ** (-(df + 1) / 2) * h
    p = 0.5 - total
    return p if t >= 0 else 1 - p


def interval(d):
    m, se = statistics.mean(d), statistics.stdev(d) / math.sqrt(len(d))
    return m, m - T4 * se, m + T4 * se, se


def main():
    runs = {(r["task"], r["arm"], r["seed"]): r for r in (json.loads(p.read_text()) for p in (HERE / "runs").glob("*.json"))}
    assert sum(a[0] != "o" for _, a, _ in runs) == 60, "preregistered runs missing"
    assert sum(a[0] == "o" for _, a, _ in runs) == 30, "control runs missing"

    def score(task, arm, mode="lagged"):
        return [100 * runs[task, arm, s]["test"][mode] for s in SEEDS]

    out = {"arms": {}, "tests": []}
    for t in TASKS:
        cells = {a: score(t, a) for a in ["h100", "h75", "h50", "h25", "h0"]}
        cells["fixed_train_fixed_test"] = score(t, "fixed", "fixed")
        cells["fixed_train_lagged_test"] = score(t, "fixed", "lagged")
        cells["lagged_train_fixed_test"] = score(t, "h100", "fixed")
        out["arms"][t] = {k: {"mean": statistics.mean(v), "seeds": v} for k, v in cells.items()}
        for name, a, b, kind in [("P1 fixed/fixed minus lagged/lagged", "fixed_train_fixed_test", "h100", "two"),
                                 ("P2 lagged-trained: fixed test minus lagged test", "lagged_train_fixed_test", "h100", "less"),
                                 ("S1 0% human minus 100% human", "h0", "h100", "noninferior"),
                                 ("S2 50% human minus 100% human", "h50", "h100", "two")]:
            d = [x - y for x, y in zip(cells[a], cells[b])]
            m, lo, hi, se = interval(d)
            shifted = m + MARGIN if kind == "noninferior" else m
            stat = shifted / se if se else math.copysign(math.inf, shifted) if shifted else 0.0
            p = {"two": lambda: 2 * t_sf(abs(stat)), "less": lambda: t_sf(-stat), "noninferior": lambda: t_sf(stat)}[kind]()
            out["tests"].append({"task": t, "test": name, "diff": m, "lo": lo, "hi": hi, "p": p, "differences": d})
    order = sorted(range(len(out["tests"])), key=lambda i: out["tests"][i]["p"])
    worst = 0.0
    for rank, i in enumerate(order):
        worst = max(worst, min(1.0, (len(order) - rank) * out["tests"][i]["p"]))
        out["tests"][i]["holm_p"] = worst
    out["controls_exploratory"] = []
    for t in TASKS:
        for h in [75, 50, 25]:
            mix, only = score(t, f"h{h}"), score(t, f"o{h}")
            d = [x - y for x, y in zip(mix, only)]
            m, lo, hi, se = interval(d)
            out["controls_exploratory"].append({"task": t, "human_share": h, "mixed": mix, "human_only": only,
                "mixed_mean": statistics.mean(mix), "human_only_mean": statistics.mean(only),
                "diff": m, "lo": lo, "hi": hi, "p_unadjusted": 2 * t_sf(abs(m / se)), "differences": d})
    (HERE / "results_phase2.json").write_text(json.dumps(out, indent=1))
    for t in TASKS:
        print(t, {k: round(v["mean"], 1) for k, v in out["arms"][t].items()})
    for r in out["tests"]:
        print(f"{r['task']:7} {r['test']:50} {r['diff']:+6.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}]  p={r['p']:.4f} holm={r['holm_p']:.4f}")


    for r in out["controls_exploratory"]:
        print(f"{r['task']:7} h{r['human_share']}: mixed {r['mixed_mean']:.1f} vs human-only {r['human_only_mean']:.1f}  diff {r['diff']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}] p={r['p_unadjusted']:.4f}")


if __name__ == "__main__":
    main()
