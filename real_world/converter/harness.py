"""usage: harness.py CONVERTER_MODULE FIRST N OUT.json [--params JSON] [--noise METRES] [--validate]"""
import argparse, hashlib, importlib, json, os, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "phase2"), str(HERE.parent / "pilot"), str(HERE)]
import sim

BUDGET = 7200.0
LEDGER = HERE / "budget.log"


def used():
    return sum(float(l.split()[0]) for l in LEDGER.read_text().splitlines()) if LEDGER.exists() else 0.0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("module"); p.add_argument("first", type=int); p.add_argument("n", type=int); p.add_argument("out")
    p.add_argument("--params", default="{}"); p.add_argument("--noise", type=float, default=0.0)
    p.add_argument("--validate", action="store_true"); p.add_argument("--demos", default="")
    a = p.parse_args()
    if a.first + a.n > 100:
        assert a.validate and not a.demos, "demos 100-199 are held out"
        for line in (HERE / "FROZEN.sha256").read_text().splitlines():
            digest, name = line.split()
            assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name + " changed"
    demos = [int(d) for d in a.demos.split(",")] if a.demos else list(range(a.first, a.first + a.n))
    if not a.validate:
        assert max(demos) < 100, "demos 100-199 are held out"
    conv = importlib.import_module(a.module)
    params = {**conv.PARAMS, **json.loads(a.params)}
    before = used()
    env = sim.make("Can")
    env.reset()
    site = env.sim.model.site_name2id(env.robots[0].gripper["right"].important_sites["grip_site"])
    body = env.sim.model.body_name2id("Can_main")
    read = lambda: (np.array(env.sim.data.site_xpos[site]), np.array(env.sim.data.site_xmat[site]).reshape(3, 3))
    results = []
    with sim.dataset("Can") as f:
        for i in demos:
            if before + time.process_time() >= BUDGET:
                print("BUDGET EXHAUSTED"); break
            states = f[f"data/demo_{i}"]["states"][:]
            rng = np.random.default_rng(i)
            sim.set_state(env, states[0])
            thumb, index, obj = [], [], []
            for s in states[::2]:
                env.sim.set_state_from_flattened(s); env.sim.forward()
                pos, mat = read()
                thumb.append(pos - 0.025 * mat[:, 0] + a.noise * rng.standard_normal(3))
                index.append(pos + 0.025 * mat[:, 0] + a.noise * rng.standard_normal(3))
                obj.append(np.array(env.sim.data.body_xpos[body]))
            speed = np.r_[0, np.linalg.norm(np.diff(obj, axis=0), axis=1)] * 10
            m = np.flatnonzero(speed > 0.03)
            sim.set_state(env, states[0])
            flags = {"ok": False, "top": 0.0, "z0": float(obj[0][2])}

            def step(act):
                env.step(act)
                flags["ok"] = flags["ok"] or bool(env._check_success())
                flags["top"] = max(flags["top"], float(env.sim.data.body_xpos[body][2]) - flags["z0"])

            counts, err = conv.replay(read, step, thumb, index, int(m[0]), int(m[-1]), params)
            results.append({"demo": i, "success": flags["ok"], "max_lift_m": round(flags["top"], 3),
                            "tracking_error_m": err, **counts,
                            "final_error_m": (np.array(env.sim.data.body_xpos[body]) - obj[-1]).round(3).tolist()})
    cpu = time.process_time()
    with LEDGER.open("a") as f:
        f.write(f"{cpu:.1f} {a.module} {a.first} {a.n} noise={a.noise} {a.params} demos={len(results)} -> {a.out}\n")
    Path(a.out).write_text(json.dumps({"module": a.module, "params": params, "noise": a.noise, "results": results}, indent=1))
    k = sum(r["success"] for r in results)
    fails = [r for r in results if not r["success"]]
    print(f"{a.out}: {k}/{len(results)}; failures never lifted {sum(r['max_lift_m'] < 0.04 for r in fails)}, "
          f"lifted {sum(r['max_lift_m'] >= 0.04 for r in fails)}; cpu {cpu:.0f}s, total {used():.0f}/{BUDGET:.0f}")


if __name__ == "__main__":
    main()
