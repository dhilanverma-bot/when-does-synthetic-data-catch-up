"""One Phase 3 training run, evaluated at several training lengths.

usage: train.py TASK ARM CONTROLLER SEED [--pilot]
ARM: h100, h50, h0 (matched in frames), t0 (controller only, matched in trajectories), h100raw (first frame as published).
CONTROLLER: a (the Phase 2 program), b, c, or - for the all-human arms.
"""
import json, sys, time
from pathlib import Path
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
P2 = HERE.parent / "phase2"
sys.path.insert(0, str(P2))
import bc, sim
from run import draw

CHECKPOINTS = [20_000, 40_000, 60_000, 100_000, 150_000, 200_000]
TEST_SEED, EPISODES, HELD, SPLIT_SEED = 8000, 100, 20, 12345


def first_frame_fixed(demos):
    """Published human demonstrations store a wrong object-to-gripper pose on frame 0. Controller data and rollouts
    use the current pose there, so recompute it the same way."""
    out = []
    for x, a in demos:
        x = x.copy()
        x[0, 0:3], x[0, 3:7] = sim.relative(x[0, 7:10], x[0, 10:14], x[0, 14:17], x[0, 17:21])
        out.append((x, a))
    return out


def controller_demos(task, c):
    d = P2 / "controllers" / f"{task}_claude-opus-5-6" if c == "a" else HERE / "controllers" / f"{task}_{c}"
    z = np.load(d / "demos.npz")
    n = len([k for k in z.files if k.startswith("actions_")])
    demos = [(z[f"lagged_{i}"], z[f"actions_{i}"]) for i in range(n)]
    return demos[:-HELD], demos[-HELD:]


def data(task, arm, c, seed):
    """(training demonstrations, held-out human, held-out controller, frame budget)"""
    raw = sim.human_demos(task, "lagged")
    order = np.random.default_rng(SPLIT_SEED).permutation(len(raw))
    human = raw if arm == "h100raw" else first_frame_fixed(raw)
    held_h = [first_frame_fixed(raw)[i] for i in order[:HELD]]
    pool = [human[i] for i in order[HELD:]]
    budget = sum(len(x) for x, _ in pool)
    ctrl, held_c = controller_demos(task, "a" if c == "-" else c)
    rng = np.random.default_rng(seed)
    if arm == "t0":
        assert len(ctrl) >= len(pool), "not enough controller demonstrations"
        demos = [ctrl[i] for i in rng.permutation(len(ctrl))[:len(pool)]]
    else:
        share = {"h100": 1.0, "h100raw": 1.0, "h50": 0.5, "h0": 0.0}[arm]
        n_h = round(budget * share)
        demos = draw(pool, n_h, rng)
        if n_h < budget:
            demos += draw(ctrl, budget - n_h, rng)
    return demos, held_h, held_c, budget


def stack(demos):
    return tuple(torch.from_numpy(np.concatenate([d[i] for d in demos])) for i in (0, 1))


def nll(net, xa):
    with torch.no_grad():
        return float(net.loss(*xa))


if __name__ == "__main__":
    torch.set_num_threads(1)
    task, arm, c, seed = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    pilot = "--pilot" in sys.argv
    checkpoints = [1000, 2000] if pilot else CHECKPOINTS
    states_seed, episodes = (999, 5) if pilot else (TEST_SEED, EPISODES)
    out_dir = HERE / ("pilot" if pilot else "runs")
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"{task}_{arm}_{c}_{seed}.json"
    if path.exists() and len(json.loads(path.read_text())["checkpoints"]) == len(checkpoints):
        sys.exit()

    demos, held_h, held_c, budget = data(task, arm, c, seed)
    torch.manual_seed(seed)
    x, a = stack(demos)
    net = bc.Policy(x.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=1e-4)
    g = torch.Generator().manual_seed(seed)
    sample = torch.randperm(len(x), generator=torch.Generator().manual_seed(1))[:4000]
    held_h, held_c = stack(held_h), stack(held_c)
    env = sim.make(task)
    states = sim.initial_states(task, episodes, states_seed)
    out = {"task": task, "arm": arm, "controller": c, "seed": seed, "frames": len(x), "frame_budget": budget,
           "demos": len(demos), "test_state_seed": states_seed, "checkpoints": []}
    train_cpu, step = 0.0, 0
    for target in checkpoints:
        t0 = time.process_time()
        while step < target:
            i = torch.randint(len(x), (100,), generator=g)
            opt.zero_grad()
            net.loss(x[i], a[i]).backward()
            opt.step()
            step += 1
        train_cpu += time.process_time() - t0
        t1 = time.time()
        success = bc.evaluate(net, env, task, states, "lagged", seed)  # reseeds only the global generator
        out["checkpoints"].append({"step": step, "success": success, "nll_train": nll(net, (x[sample], a[sample])),
                                   "nll_held_human": nll(net, held_h), "nll_held_controller": nll(net, held_c),
                                   "train_cpu_seconds": round(train_cpu, 1), "eval_seconds": round(time.time() - t1, 1)})
        path.write_text(json.dumps(out))
    print(task, arm, c, seed, [round(100 * k["success"]) for k in out["checkpoints"]], flush=True)
