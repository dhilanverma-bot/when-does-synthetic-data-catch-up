"""Run one controller program in the simulator and record successful attempts as demonstrations.

usage: rollout.py TASK CONTROLLER.py ATTEMPTS SEED OUT.npz
Run under sandbox-exec: the controller is model-written code.
"""
import importlib.util, json, sys, traceback
import numpy as np
import sim

task, path, attempts, seed, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
spec = importlib.util.spec_from_file_location("controller", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
env = sim.make(task)


def view(o):
    """What the controller may read: the simulator state, by name."""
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


demos, log = [], []
for n, state in enumerate(sim.initial_states(task, attempts, seed)):
    o = sim.set_state(env, state)
    see = {mode: sim.Observer(env, task, mode) for mode in ("lagged", "fixed")}
    xs, acts, ok, err = {"lagged": [], "fixed": []}, [], False, None
    try:
        ctl = mod.Controller()
        for t in range(sim.HORIZON[task]):
            for mode in xs:
                xs[mode].append(see[mode](o))
            a = np.clip(np.asarray(ctl.act(view(o)), dtype=float), -1, 1)
            assert a.shape == (7,)
            acts.append(a.astype(np.float32))
            o = env.step(a)[0]
            if env._check_success():
                ok = True
                break
    except Exception:
        err = traceback.format_exc(limit=2)[-600:]
    last = view(o)
    log.append({"attempt": n, "success": ok, "steps": len(acts), "error": err,
                "end": {k: np.round(v, 3).tolist() for k, v in last.items()}})
    if ok:
        demos.append({"lagged": np.array(xs["lagged"]), "fixed": np.array(xs["fixed"]), "actions": np.array(acts)})
    if err:
        break
np.savez_compressed(out, **{f"{k}_{i}": v for i, d in enumerate(demos) for k, v in d.items()})
print(json.dumps({"attempts": len(log), "successes": len(demos), "log": log}))
