"""The recomputed first frame must equal what a rollout observes on its first step."""
import numpy as np
import train, sim

for task in ["can", "square"]:
    env = sim.make(task)
    raw = sim.human_demos(task, "lagged")
    fixed = train.first_frame_fixed(raw)
    err_raw, err_new = [], []
    with sim.dataset(task) as f:
        for i in range(20):
            o = sim.set_state(env, f[f"data/demo_{i}/states"][0])
            seen = sim.Observer(env, task, "lagged")(o)
            err_raw.append(np.abs(raw[i][0][0][:7] - seen[:7]).max())
            err_new.append(np.abs(fixed[i][0][0][:7] - seen[:7]).max())
    print(task, "published max error", float(max(err_raw)), "recomputed max error", float(max(err_new)))
    assert max(err_new) < 1e-2
