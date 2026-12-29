"""Where do v0 failures go wrong? Prints the demo and replay timelines. usage: trace.py DEMO..."""
import sys, time
import numpy as np
import harness, v1, sim

env = sim.make("Can"); env.reset()
site = env.sim.model.site_name2id(env.robots[0].gripper["right"].important_sites["grip_site"])
body = env.sim.model.body_name2id("Can_main")
eef = lambda: np.array(env.sim.data.site_xpos[site])
read = lambda: (eef(), np.array(env.sim.data.site_xmat[site]).reshape(3, 3))
can = lambda: np.array(env.sim.data.body_xpos[body])
with sim.dataset("Can") as f:
    for i in map(int, sys.argv[1:]):
        states, acts = f[f"data/demo_{i}"]["states"][:], f[f"data/demo_{i}"]["actions"][:]
        assert i < 100
        thumb, index, obj, grip = [], [], [], []
        for k, s in enumerate(states[::2]):
            env.sim.set_state_from_flattened(s); env.sim.forward()
            p, m = read(); thumb.append(p - .025 * m[:, 0]); index.append(p + .025 * m[:, 0]); obj.append(can()); grip.append(acts[2 * k, -1])
        sp = np.r_[0, np.linalg.norm(np.diff(obj, axis=0), axis=1)] * 10
        mv = np.flatnonzero(sp > .03); on, off = int(mv[0]), int(mv[-1])
        closes = np.flatnonzero(np.diff(np.array(grip) > 0)) + 1
        print(f"demo {i}: samples {len(obj)} move {on}-{off} grip switches at {closes.tolist()} start-grip {grip[0]:+.0f}")
        sim.set_state(env, states[0])
        n, rows = [0], []
        def step(a):
            env.step(a); n[0] += 1
            rows.append((a[6], eef().copy(), can()))
        v1.replay(read, step, thumb, index, on, off, {**v1.PARAMS, "release": "far", "grasp": "low"})
        g = np.array([r[0] for r in rows])
        for t in np.r_[0, np.flatnonzero(np.diff(g)) + 1, len(g) - 1]:
            print(f"  step {t:4d} grip {g[t]:+.0f} eef {rows[t][1].round(2)} can {rows[t][2].round(2)}")
        held = [t for t in range(len(rows)) if rows[t][2][2] > obj[0][2] + .02]
        for t in held[::max(len(held)//8, 1)]:
            print(f"    held {t:4d} eef {rows[t][1].round(2)} can {rows[t][2].round(2)} gap {np.linalg.norm(rows[t][1]-rows[t][2]):.3f}")
        print("  lifted steps", (held[0], held[-1]) if held else None, "| demo can at on", obj[on].round(2), "end", obj[-1].round(2),
              "| demo pinch at on", ((thumb[on] + index[on]) / 2).round(2))
