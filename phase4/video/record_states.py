"""Re-runs a controller program on its first four collection states, as in collection (not bit-exact: the robot's rest posture is re-randomized at each reset), and saves the simulator
states for rendering. Run under sandbox-exec (model-written code). usage: record_states.py TASK OUT.npz"""
import importlib.util, sys
from pathlib import Path
import numpy as np
P2 = Path(__file__).resolve().parents[2] / "phase2"
sys.path.insert(0, str(P2))
import json, sim

task, out = sys.argv[1], sys.argv[2]
folder = P2 / "controllers" / f"{task}_claude-opus-5-6"
version = json.loads((folder / "collection.json").read_text())["version"]
spec = importlib.util.spec_from_file_location("controller", folder / f"v{version}.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
env = sim.make(task)
src = (P2 / "rollout.py").read_text()
exec(src[src.index("def view(o):"):src.index("demos, log = [], []")])  # the same view of the world as in collection
saved = np.load(folder / "demos.npz")
result = {}
for i, state in enumerate(sim.initial_states(task, 4, 6000)):
    o = sim.set_state(env, state)
    see = sim.Observer(env, task, "fixed")
    ctl, states, xs, ok = mod.Controller(), [np.array(env.sim.get_state().flatten())], [], False
    for _ in range(sim.HORIZON[task]):
        xs.append(see(o))
        o = env.step(np.clip(np.asarray(ctl.act(view(o)), dtype=float), -1, 1))[0]
        states.append(np.array(env.sim.get_state().flatten()))
        if env._check_success():
            ok = True
            break
    xs, ref = np.array(xs), saved[f"fixed_{i}"]
    n = min(len(xs), len(ref))
    cols = np.r_[7:10, 14:17]  # object and gripper positions; quaternion signs can flip, so compare positions
    gap = float(np.abs(xs[:n, cols] - ref[:n, cols]).max())
    match = gap < 0.05
    print(task, "demo", i, "success", ok, "steps", len(xs), "recorded", len(ref), "max position gap m", round(gap, 6), flush=True)
    assert ok and match
    result[f"states_{i}"] = np.array(states)
np.savez_compressed(out, **result)
