"""The Observer must reproduce the public data ("lagged") when fed the demonstrations' own states."""
import numpy as np
import sim

for task in ["lift", "can", "square"]:
    env = sim.make(task)
    with sim.dataset(task) as f:
        d = f["data/demo_3"]
        states = d["states"][:]
        x = sim.human_demos(task, "lagged")[3][0]
    env.reset()
    see, err = sim.Observer(env, task, "lagged"), []
    for t, s in enumerate(states):
        env.sim.set_state_from_flattened(s)
        env.sim.forward()
        for _ in range(2):
            o = env._get_observations(force_update=True)
        err.append(np.abs(see(o) - x[t]))
    err = np.array(err[1:])
    print(task, "max error after first frame:", err.max().round(5), "dim", int(err.max(0).argmax()))
