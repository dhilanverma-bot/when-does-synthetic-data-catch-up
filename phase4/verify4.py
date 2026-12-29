"""Independent recomputation of the Phase 4 headline numbers from raw run files (shares no code with analyze4.py)."""
import json, glob, math, itertools
from collections import defaultdict
R = [json.load(open(f)) for f in glob.glob("runs/*.json")]
O = json.load(open("results_phase4.json"))
assert len(R) == 150 and all(r["done"] for r in R)
# selection used validation only, earliest step on ties
for r in R:
    for rule, cap in (("max", 10**9), ("200k", 200_000)):
        v = {int(k): x for k, x in r["val"].items() if int(k) <= cap}
        assert r["selected"][rule] == min(k for k in v if v[k] == max(v.values())), (r["task"], r["seed"])
assert all(len(x) == 100 for r in R for x in r["test"].values())
assert {r["val_state_seed"] for r in R} == {9000} and {r["test_state_seed"] for r in R} == {9100}

def seedvals(arch, task, arm, rule):
    d = defaultdict(list)
    for r in R:
        if (r["arch"], r["task"], r["arm"]) == (arch, task, arm):
            s = r["selected"][rule] if rule in r["selected"] else int(rule)
            d[r["seed"]].append(sum(r["test"][str(s)]))   # out of 100 = percentage points
    return {k: sum(v) / len(v) for k, v in d.items()}

def exact_sign_flip(d):
    """Exact two-sided paired permutation p-value; a distribution-free check on the t test."""
    m = abs(sum(d))
    return sum(abs(sum(s * x for s, x in zip(S, d))) >= m - 1e-9 for S in itertools.product((1, -1), repeat=len(d))) / 2 ** len(d)

worst = 0.0
for row in O["primary"] + O["secondary"]:
    a = seedvals(row["arch"], row["task"], row["a"], row["rule"]); b = seedvals(row["arch"], row["task"], row["b"], row["rule"])
    d = [a[s] - b[s] for s in sorted(set(a) & set(b))]
    worst = max(worst, abs(sum(d) / len(d) - row["diff"]))
    if row in O["primary"]:
        m = sum(d) / len(d); se = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1) / len(d))
        print(row["task"], round(m, 2), "t-interval", round(m - 2.262157 * se, 2), round(m + 2.262157 * se, 2),
              "exact sign-flip p", round(exact_sign_flip(d), 4), "differences", [round(x, 1) for x in d])
print("comparisons checked:", len(O["primary"]) + len(O["secondary"]), "largest mean discrepancy:", worst)
for arm in ("human", "ctrl", "noisy"):
    for t in ("can", "square"):
        x = [r for r in R if r["arch"] == "mlp" and r["task"] == t and r["arm"] == arm]
        print(arm, t, "runs", len(x), "frames", sorted({r["frames"] for r in x}), "demos", min(r["demos"] for r in x), max(r["demos"] for r in x),
              "selected-step median", sorted(r["selected"]["max"] for r in x)[len(x) // 2], "train cpu h", round(sum(max(r["train_cpu_seconds"].values()) for r in x) / 3600, 1))
print("total train cpu h", round(sum(max(r["train_cpu_seconds"].values()) for r in R) / 3600, 1))
