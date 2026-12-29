"""Positive control: robomimic Can teleoperation demos reduced to virtual thumb-tip and index-tip points and pushed
through retarget.replay from the same initial states. usage: control.py FIRST_DEMO N_DEMOS [--noise METRES]"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "phase2"), str(Path(__file__).parent)]
import sim, retarget


def moving_interval(p, fps=10):
    speed = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1)] * fps
    m = np.flatnonzero(speed > 0.03)
    return int(m[0]), int(m[-1])


def main(first, n, noise=0.0):
    env = sim.make("Can")
    env.reset()
    site = env.sim.model.site_name2id(env.robots[0].gripper["right"].important_sites["grip_site"])
    body = env.sim.model.body_name2id("Can_main")
    read = lambda: (np.array(env.sim.data.site_xpos[site]), np.array(env.sim.data.site_xmat[site]).reshape(3, 3))
    results = []
    with sim.dataset("Can") as f:
        for i in range(first, first + n):
            states = f[f"data/demo_{i}"]["states"][:]
            rng = np.random.default_rng(i)
            sim.set_state(env, states[0])
            thumb, index, obj = [], [], []
            for s in states[::2]:
                env.sim.set_state_from_flattened(s)
                env.sim.forward()
                pos, mat = read()
                thumb.append(pos - 0.025 * mat[:, 0] + noise * rng.standard_normal(3))
                index.append(pos + 0.025 * mat[:, 0] + noise * rng.standard_normal(3))
                obj.append(np.array(env.sim.data.body_xpos[body]))
            on, off = moving_interval(np.array(obj))
            sim.set_state(env, states[0])
            ok = [False]

            def step(a):
                env.step(a)
                ok[0] = ok[0] or bool(env._check_success())

            counts, err = retarget.replay(read, step, thumb, index, on, off)
            results.append({"demo": i, "success": ok[0], "tracking_error_m": err, **counts})
            print(results[-1], flush=True)
    print("success", sum(r["success"] for r in results), "of", len(results))
    return results


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[0]), int(a[1]), float(a[a.index("--noise") + 1]) if "--noise" in a else 0.0)
