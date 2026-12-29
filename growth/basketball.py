"""Basketball shooting in an original 2D simulator (PREREGISTRATION3.md, A). Standard library only."""
import json
import math
import random
import statistics
from multiprocessing import Pool
from pathlib import Path

SEEDS = range(200, 210)
ANGLE, RELEASE, DT, RIM = math.radians(52), 2.0, 0.02, 0.2
SEED_SHOTS, ROUNDS, SHOTS, STEPS, EXPLORE, HIDDEN = 20, 10, 200, 8000, 0.5, 24
ARMS = ["seed_only", "static", "random", "curriculum", "failure", "difficulty", "made_only", "oracle", "hybrid"]
# A scenario is (hoop distance m, wind m/s, drag coefficient, hoop height m).
RANGES = [(2, 8), (-3, 3), (0.01, 0.05), (2.7, 3.3)]


def sample(rng, ranges=RANGES):
    return tuple(rng.uniform(*r) for r in ranges)


def landing(v, ctx):
    """Distance at which the ball falls through hoop height, or None. This is the verifier."""
    _, wind, drag, height = ctx
    x, y, vx, vy = 0.0, RELEASE, v * math.cos(ANGLE), v * math.sin(ANGLE)
    for _ in range(600):
        rx = vx - wind
        speed = math.hypot(rx, vy)
        vx -= drag * speed * rx * DT
        vy -= (9.81 + drag * speed * vy) * DT
        nx, ny = x + vx * DT, y + vy * DT
        if vy < 0 and y >= height > ny:
            return x + (nx - x) * (y - height) / (y - ny)
        x, y = nx, ny
        if y < 0:
            return None
    return None


def made(v, ctx):
    land = landing(v, ctx)
    return land is not None and abs(land - ctx[0]) <= RIM


def solve(ctx):
    """Oracle launch speed by bisection; landing distance rises with speed."""
    lo, hi = 3.0, 30.0
    for _ in range(30):
        mid = (lo + hi) / 2
        land = landing(mid, ctx)
        if land is None or land < ctx[0]:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


class Net:
    def __init__(self, rng):
        self.w = [[rng.gauss(0, 0.5) for _ in range(5)] for _ in range(HIDDEN)]
        self.o = [rng.gauss(0, 0.1) for _ in range(HIDDEN + 1)]

    @staticmethod
    def x(ctx):
        d, w, k, h = ctx
        return ((d - 5) / 3, w / 3, (k - 0.03) / 0.02, (h - 3) / 0.3, 1.0)

    def forward(self, x):
        h = [math.tanh(sum(a * b for a, b in zip(row, x))) for row in self.w]
        return h, self.o[-1] + sum(a * b for a, b in zip(self.o, h))

    def speed(self, ctx):
        return 10 + 3 * self.forward(self.x(ctx))[1]

    def step(self, x, target, lr=0.01):
        h, y = self.forward(x)
        err = max(-1.0, min(1.0, y - target))
        for j, hj in enumerate(h):
            g = lr * err * self.o[j] * (1 - hj * hj)
            self.w[j] = [a - g * b for a, b in zip(self.w[j], x)]
            self.o[j] -= lr * err * hj
        self.o[-1] -= lr * err


def train(net, data, rng):
    for _ in range(STEPS):
        net.step(*data[int(rng.random() * len(data))])


def example(ctx, v):
    return Net.x(ctx), (v - 10) / 3


def cell(ctx):
    return min(5, int(ctx[0] - 2)), min(3, int((ctx[1] + 3) / 1.5))


def scenario(arm, rnd, stats, rng):
    if arm == "curriculum":  # near shots first, then the full range
        top = 2 + 6 * min(1.0, 0.25 + 0.75 * rnd / (0.7 * ROUNDS))
        return sample(rng, [(2, top)] + RANGES[1:])
    if arm in ("failure", "difficulty") and rng.random() > 0.25:  # 25% stays random
        cells = [(i, j) for i in range(6) for j in range(4)]
        p = [(stats[c][0] + 1) / (stats[c][1] + 2) for c in cells]  # success estimate
        weight = [1 - q for q in p] if arm == "failure" else [q * (1 - q) for q in p]
        i, j = rng.choices(cells, weight)[0]
        return sample(rng, [(2 + i, 3 + i), (-3 + 1.5 * j, -1.5 + 1.5 * j)] + RANGES[2:])
    return sample(rng)


def evaluate(net, tests):
    return sum(made(net.speed(c), c) for c in tests) / len(tests)


def run(job):
    arm, seed = job
    t = random.Random("ball-tests")
    tests = {"in_range": [sample(t) for _ in range(1000)],
             "farther": [sample(t, [(8, 9.5)] + RANGES[1:]) for _ in range(1000)],
             "windier": [(c[0], math.copysign(t.uniform(3, 4.5), c[1]), c[2], c[3])
                         for c in (sample(t) for _ in range(1000))]}
    rng, pick = random.Random(f"ball-{seed}"), random.Random(f"ballpick-{seed}")
    net = Net(random.Random(f"ballinit-{seed}"))
    data = [example(c, solve(c)) for c in (sample(rng) for _ in range(SEED_SHOTS))]
    train(net, data, pick)
    stats = {(i, j): [0, 0] for i in range(6) for j in range(4)}
    curve, kept = [evaluate(net, tests["in_range"])], 0
    for rnd in range(ROUNDS):
        if arm != "seed_only":
            count = SHOTS * ROUNDS if arm == "static" and rnd == 0 else 0 if arm == "static" else SHOTS
            for i in range(count):
                ctx = scenario(arm, rnd, stats, rng)
                if arm == "oracle" or (arm == "hybrid" and i % 2):
                    data.append(example(ctx, solve(ctx)))
                    kept += 1
                    continue
                v = net.speed(ctx) + rng.gauss(0, EXPLORE)
                land = landing(v, ctx)
                hit = land is not None and abs(land - ctx[0]) <= RIM
                s = stats[cell(ctx)]
                s[0] += hit
                s[1] += 1
                if arm == "made_only":
                    if hit:
                        data.append(example(ctx, v))
                        kept += 1
                elif land is not None and 0.5 < land < 12:  # relabel with where it really went
                    data.append(example((land,) + ctx[1:], v))
                    kept += 1
        train(net, data, pick)
        curve.append(evaluate(net, tests["in_range"]))
    return {"arm": arm, "seed": seed, "curve": curve, "kept": kept,
            "final": {k: evaluate(net, v) for k, v in tests.items()}}


def main():
    with Pool() as pool:
        rows = pool.map(run, [(a, s) for a in ARMS for s in SEEDS], chunksize=1)
    Path(__file__).with_name("results_ball.json").write_text(json.dumps(rows, indent=1))
    for a in ARMS:
        g = [r for r in rows if r["arm"] == a]
        print(f"{a:11s}", *(f"{100 * statistics.mean(r['final'][k] for r in g):5.1f}" for k in g[0]["final"]),
              "kept", round(statistics.mean(r["kept"] for r in g)))


if __name__ == "__main__":
    main()
