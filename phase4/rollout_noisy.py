"""Like phase2/rollout.py, but Gaussian noise is added to the six motion commands that are executed, while the
controller's intended action is recorded as the label. usage: rollout_noisy.py TASK CONTROLLER.py ATTEMPTS SEED OUT.npz SIGMA
Run under sandbox-exec: the controller is model-written code."""
import importlib.util, json, sys, traceback
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "phase2"))
import sim

task, path, attempts, seed, out, sigma = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], float(sys.argv[6])
spec = importlib.util.spec_from_file_location("controller", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
env = sim.make(task)


def view(o):
    pos, quat = sim.Observer(env, task, "fixed").pose()
    d, m = env.sim.data, env.sim.model
    v = {"eef_pos": np.array(o["robot0_eef_pos"]), "eef_quat": np.array(o["robot0_eef_quat"]),
         "gripper_qpos": np.array(o["robot0_gripper_qpos"]), "object_pos": pos, "object_quat": quat}
    if task == "can":
        v["target_pos"] = np.array(env.target_bin_placements[env.object_id])
    if task == "square":
        v["handle_pos"] = np.array(d.site_xpos[m.site_name2id("SquareNut_handle_site")])
        v["peg_pos"] = np.array(d.body_xpos[env.peg1_body_id])
    return v


rng = np.random.default_rng(seed + 1)
demos, done = [], 0
for state in sim.initial_states(task, attempts, seed):
    o = sim.set_state(env, state)
    see = sim.Observer(env, task, "fixed")
    xs, acts, ok = [], [], False
    try:
        ctl = mod.Controller()
        for t in range(sim.HORIZON[task]):
            xs.append(see(o))
            a = np.clip(np.asarray(ctl.act(view(o)), dtype=float), -1, 1)
            assert a.shape == (7,)
            acts.append(a.astype(np.float32))
            e = a.copy()
            e[:6] = np.clip(e[:6] + rng.normal(0, sigma, 6), -1, 1)
            o = env.step(e)[0]
            if env._check_success():
                ok = True
                break
    except Exception:
        print(traceback.format_exc(limit=2)[-600:], file=sys.stderr)
    done += 1
    if ok:
        demos.append((np.array(xs), np.array(acts)))
np.savez_compressed(out, **{f"fixed_{i}": x for i, (x, _) in enumerate(demos)},
                    **{f"actions_{i}": a for i, (_, a) in enumerate(demos)})
print(json.dumps({"attempts": done, "successes": len(demos), "frames": sum(len(x) for x, _ in demos)}))
