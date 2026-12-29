"""EXPLORATORY, written after the preregistered results were seen. Compares the controller-data policy at 200k steps
with the human-data policy at the step where its mean curve peaks (picked on test states, so optimistic for human data).
Also splits the change in gap into each side's change, and checks outliers in the held-out losses. Writes results_posthoc.json."""
import json, statistics
from pathlib import Path
import analyze as a

runs = a.load()
res = json.loads((a.HERE / "results_phase3.json").read_text())
out = {}
for t in a.TASKS:
    cur = {arm: {int(s): v for s, v in res["curves"][t][arm].items()} for arm in ["h100", "h0"]}
    best = {arm: max(a.STEPS, key=lambda s: statistics.mean(cur[arm][s])) for arm in cur}
    d = [x - y for x, y in zip(cur["h0"][200_000], cur["h100"][best["h100"]])]
    nll = {s: [runs[t, "h0", c, seed][s]["nll_held_controller"] for c in "abc" for seed in a.SEEDS] for s in a.STEPS}
    out[t] = {"best_step": best, "best_mean": {arm: statistics.mean(cur[arm][best[arm]]) for arm in cur},
              "h0_200k_minus_h100_best": a.summary(d),
              "h0_held_nll_median": {s: statistics.median(v) for s, v in nll.items()}}
    r = out[t]["h0_200k_minus_h100_best"]
    print(t, best, {k: round(v, 1) for k, v in out[t]["best_mean"].items()}, f"{r['diff']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}]")
    print(" median held nll", {s: round(v, 1) for s, v in out[t]["h0_held_nll_median"].items()})
# Added after the internal review (also exploratory).
def val(t, arm, c, seed, step):
    return 100 * runs[t, arm, c, seed][step]["success"]

mixed = {s: "abc"[s % 3] for s in a.SEEDS}
for t in a.TASKS:
    cur = {arm: res["curves"][t][arm] for arm in ["h100", "h0", "h50"]}
    r = out[t]
    r["mix_minus_controllers"] = {s: a.summary([x - y for x, y in zip(cur["h50"][str(s)], cur["h0"][str(s)])]) for s in a.STEPS}
    r["program_pairs"] = {s: {p + "-" + q: a.summary([val(t, "h0", p, n, s) - val(t, "h0", q, n, s) for n in a.SEEDS])
                              for p, q in ["ab", "ac", "bc"]} for s in [60_000, 200_000]}
    best = r["best_step"]["h100"]
    r["program_200k_minus_h100_best"] = {c: a.summary([val(t, "h0", c, n, 200_000) - val(t, "h100", "-", n, best) for n in a.SEEDS])
                                         for c in "abc"}
    r["each_run_at_its_best"] = a.summary([statistics.mean(max(val(t, "h0", c, n, s) for s in a.STEPS) for c in "abc")
                                           - max(val(t, "h100", "-", n, s) for s in a.STEPS) for n in a.SEEDS])
    f = lambda x: f"{x['diff']:+.1f} [{x['lo']:+.1f}, {x['hi']:+.1f}]"
    print(t, "mix-ctrl", {s: f(v) for s, v in r["mix_minus_controllers"].items()})
    print(t, "pairs", {s: {k: f(v) for k, v in d.items()} for s, d in r["program_pairs"].items()})
    print(t, "program vs best", {k: f(v) for k, v in r["program_200k_minus_h100_best"].items()})
    print(t, "each best", f(r["each_run_at_its_best"]))
(a.HERE / "results_posthoc.json").write_text(json.dumps(out, indent=1))
