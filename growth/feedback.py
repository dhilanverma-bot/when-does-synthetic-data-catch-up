"""Study 4 (PREREGISTRATION4.md): same basketball task, different feedback per shot. Standard library only."""
import json
import random
import statistics
from multiprocessing import Pool
from pathlib import Path

from basketball import (EXPLORE, RANGES, RIM, ROUNDS, SEED_SHOTS, SHOTS, Net, evaluate, example,
                        landing, sample, solve, train)

SEEDS = range(300, 310)
NUDGE = 0.5
ARMS = ["landing_0", "landing_0.1", "landing_0.3", "landing_1", "direction", "passfail", "oracle"]


def label(arm, ctx, v, land, noise):
    """The training example this feedback level yields from one shot, or None."""
    hit = land is not None and abs(land - ctx[0]) <= RIM
    if arm == "passfail":
        return example(ctx, v) if hit else None
    if arm == "direction":
        if hit:
            return example(ctx, v)
        short = land is None or land < ctx[0]
        return example(ctx, v + NUDGE if short else v - NUDGE)
    if land is None:
        return None
    seen = land + noise.gauss(0, float(arm.split("_")[1]))
    return example((seen,) + ctx[1:], v) if 0.5 < seen < 12 else None


def run(job):
    arm, seed = job
    t = random.Random("ball-tests")
    tests = {"in_range": [sample(t) for _ in range(1000)],
             "farther": [sample(t, [(8, 9.5)] + RANGES[1:]) for _ in range(1000)],
             "windier": [(c[0], (1 if c[1] >= 0 else -1) * t.uniform(3, 4.5), c[2], c[3])
                         for c in (sample(t) for _ in range(1000))]}
    rng, pick = random.Random(f"fb-{seed}"), random.Random(f"fbpick-{seed}")
    noise = random.Random(f"fbnoise-{seed}")
    net = Net(random.Random(f"fbinit-{seed}"))
    data = [example(c, solve(c)) for c in (sample(rng) for _ in range(SEED_SHOTS))]
    train(net, data, pick)
    curve = [evaluate(net, tests["in_range"])]
    for _ in range(ROUNDS):
        for _ in range(SHOTS):
            ctx = sample(rng)
            explore = rng.gauss(0, EXPLORE)
            if arm == "oracle":
                data.append(example(ctx, solve(ctx)))
                continue
            v = net.speed(ctx) + explore
            item = label(arm, ctx, v, landing(v, ctx), noise)
            if item:
                data.append(item)
        train(net, data, pick)
        curve.append(evaluate(net, tests["in_range"]))
    return {"arm": arm, "seed": seed, "curve": curve, "kept": len(data) - SEED_SHOTS,
            "final": {k: evaluate(net, v) for k, v in tests.items()}}


def paired(rows, a, b, value):
    g = {(r["arm"], r["seed"]): value(r) for r in rows}
    d = [100 * (g[a, s] - g[b, s]) for s in SEEDS]
    m, h = statistics.mean(d), 2.262 * statistics.stdev(d) / len(d) ** 0.5
    return f"{m:+.1f} [{m - h:+.1f}, {m + h:+.1f}]"


def main():
    with Pool() as pool:
        rows = pool.map(run, [(a, s) for a in ARMS for s in SEEDS], chunksize=1)
    Path(__file__).with_name("results_feedback.json").write_text(json.dumps(rows, indent=1))
    for a in ARMS:
        g = [r for r in rows if r["arm"] == a]
        to90 = [next((i * SHOTS for i, x in enumerate(r["curve"]) if x >= 0.9), None) for r in g]
        print(f"{a:12s}", *(f"{100 * statistics.mean(r['final'][k] for r in g):5.1f}" for k in g[0]["final"]),
              "kept", round(statistics.mean(r["kept"] for r in g)), "to90", to90)
    end = lambda r: r["final"]["in_range"]
    print("F1 landing-passfail", paired(rows, "landing_0", "passfail", end))
    print("F2 landing-direction", paired(rows, "landing_0", "direction", end))
    print("F2 direction-passfail", paired(rows, "direction", "passfail", end))
    at400 = lambda r: r["curve"][2]
    print("F3 landing-passfail at 400", paired(rows, "landing_0", "passfail", at400))
    print("F4 landing_0.3-passfail", paired(rows, "landing_0.3", "passfail", end))


if __name__ == "__main__":
    main()
