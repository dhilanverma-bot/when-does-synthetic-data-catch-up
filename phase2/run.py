"""One training run and its test rollouts. usage: run.py TASK ARM SEED
ARM: h100 h75 h50 h25 h0 (human share, lagged observations), o75 o50 o25 (that human share alone) or fixed (all human, current-pose observations)."""
import json, sys, time
from pathlib import Path
import numpy as np
import torch
import bc, sim

HERE = Path(__file__).resolve().parent
TEST_SEED, EPISODES, STEPS = 7000, 100, 60_000


def controller_demos(task):
    z = np.load(HERE / "controllers" / f"{task}_claude-opus-5-6" / "demos.npz")
    n = len([k for k in z.files if k.startswith("actions_")])
    return [(z[f"lagged_{i}"], z[f"actions_{i}"]) for i in range(n)]


def draw(demos, frames, rng):
    """Random demonstrations until the frame count is reached; the last one is cut to hit it exactly."""
    out, have = [], 0
    for i in rng.permutation(len(demos)):
        if have >= frames:
            break
        x, a = demos[i]
        k = min(len(x), frames - have)
        out.append((x[:k], a[:k]))
        have += k
    assert have == frames, f"not enough demonstrations: {have} < {frames}"
    return out


if __name__ == "__main__":
    torch.set_num_threads(1)
    task, arm, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    t0 = time.time()
    rng = np.random.default_rng(seed)
    human = sim.human_demos(task, "fixed" if arm == "fixed" else "lagged")
    budget = sum(len(x) for x, _ in human)
    share = 1.0 if arm == "fixed" else int(arm[1:]) / 100
    n_h = round(budget * share)
    demos = draw(human, n_h, rng)
    if n_h < budget and arm[0] != "o":  # "o" arms: the human part alone (exploratory control)
        demos += draw(controller_demos(task), budget - n_h, rng)
    net = bc.train(demos, STEPS, seed)
    (HERE / "runs").mkdir(exist_ok=True)
    torch.save(net.state_dict(), HERE / "runs" / f"{task}_{arm}_{seed}.pt")
    env = sim.make(task)
    states = sim.initial_states(task, EPISODES, TEST_SEED)
    modes = {"h100": ["lagged", "fixed"], "fixed": ["fixed", "lagged"]}.get(arm, ["lagged"])
    out = {"task": task, "arm": arm, "seed": seed, "frames": budget, "human_frames": n_h, "demos": len(demos),
           "test": {m: bc.evaluate(net, env, task, states, m, seed) for m in modes}}
    out["seconds"] = round(time.time() - t0)
    (HERE / "runs" / f"{task}_{arm}_{seed}.json").write_text(json.dumps(out))
    print(out, flush=True)
