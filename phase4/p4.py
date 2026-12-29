"""One Phase 4 run: train, validate at every checkpoint, then test only preset and validation-selected checkpoints.

usage: p4.py ARCH TASK ARM CONTROLLER SEED [--pilot]
ARCH: mlp (the Phase 3 policy) or rnn (robomimic's BC-RNN settings: 2-layer LSTM 400, sequence 10, same GMM head).
ARM:  human, ctrl (a controller's demonstrations), noisy (the same controller collected with execution noise).
All observations use the current object pose ("fixed"), in training and in rollouts, for every arm.
Restartable: training state is saved at every checkpoint.
"""
import json, os, sys, time
from pathlib import Path
import numpy as np
import torch
from torch import nn

HERE = Path(__file__).resolve().parent
P2, P3 = HERE.parent / "phase2", HERE.parent / "phase3"
sys.path.insert(0, str(P2))
import bc, sim
from run import draw

CHECKPOINTS = {"mlp": [20_000, 40_000, 60_000, 100_000, 150_000, 200_000, 300_000, 400_000, 500_000],
               "rnn": [20_000, 40_000, 60_000, 100_000, 150_000, 200_000]}
FIXED = [60_000, 200_000]            # fixed-compute comparisons, always tested
VAL_SEED, VAL_N, TEST_SEED, TEST_N = 9000, 50, 9100, 100
HELD, SPLIT_SEED, SEQ, MODE = 20, 12345, 10, "fixed"


class RNNPolicy(nn.Module):
    def __init__(self, obs_dim):
        super().__init__()
        self.lstm = nn.LSTM(obs_dim, 400, 2, batch_first=True)
        self.head = nn.Linear(400, bc.MODES * (2 * bc.ADIM + 1))

    def dist(self, h):
        h = self.head(h)
        mean, std, logit = h.split([bc.MODES * bc.ADIM, bc.MODES * bc.ADIM, bc.MODES], -1)
        shape = (*h.shape[:-1], bc.MODES, bc.ADIM)
        return torch.tanh(mean).reshape(shape), nn.functional.softplus(std).reshape(shape) + 1e-4, logit

    def loss(self, x, a):  # x, a: (batch, SEQ, dim)
        mean, std, logit = self.dist(self.lstm(x)[0])
        comp = torch.distributions.Normal(mean, std).log_prob(a.unsqueeze(-2)).sum(-1)
        return -torch.logsumexp(comp + torch.log_softmax(logit, -1), -1).mean()


def controller_demos(task, arm, c):
    if arm == "noisy":
        path = HERE / "data" / f"{task}_{c}.npz"
    elif c == "a":
        path = P2 / "controllers" / f"{task}_claude-opus-5-6" / "demos.npz"
    else:
        path = P3 / "controllers" / f"{task}_{c}" / "demos.npz"
    z = np.load(path)
    n = len([k for k in z.files if k.startswith("actions_")])
    return [(z[f"fixed_{i}"], z[f"actions_{i}"]) for i in range(n)][:-HELD]


def data(task, arm, c, seed):
    raw = sim.human_demos(task, MODE)
    order = np.random.default_rng(SPLIT_SEED).permutation(len(raw))
    pool = [raw[i] for i in order[HELD:]]
    budget = sum(len(x) for x, _ in pool)
    rng = np.random.default_rng(seed)
    return draw(pool if arm == "human" else controller_demos(task, arm, c), budget, rng), budget


def windows(demos):
    """All frames plus, for each start frame, the SEQ indices of its window (the end repeats the last frame)."""
    x = torch.from_numpy(np.concatenate([o for o, _ in demos]))
    a = torch.from_numpy(np.concatenate([a for _, a in demos]))
    idx, start = [], 0
    for o, _ in demos:
        t = np.arange(len(o))[:, None] + np.arange(SEQ)[None]
        idx.append(start + np.minimum(t, len(o) - 1))
        start += len(o)
    return x, a, torch.from_numpy(np.concatenate(idx))


@torch.no_grad()
def rollouts(net, arch, env, task, states, seed):
    """1 per state if the policy succeeds within the horizon, else 0."""
    torch.manual_seed(10_000 + seed)
    wins = []
    for state in states:
        o = sim.set_state(env, state)
        see = sim.Observer(env, task, MODE)
        won, hidden = 0, None
        for t in range(sim.HORIZON[task]):
            x = torch.from_numpy(see(o))[None]
            if arch == "mlp":
                a = net.act(x)[0]
            else:
                if t % SEQ == 0:
                    hidden = None
                h, hidden = net.lstm(x[None], hidden)
                mean, _, logit = net.dist(h[0])
                a = mean[0, torch.distributions.Categorical(logits=logit[0]).sample()]
            o = env.step(a.numpy())[0]
            if env._check_success():
                won = 1
                break
        wins.append(won)
    return wins


def select(val, steps, budget):
    """Highest validation success among checkpoints within the budget; ties go to the earlier one."""
    return max((s for s in steps if s <= budget), key=lambda s: (val[str(s)], -s))


def save(path, obj):
    torch.save(obj, str(path) + ".tmp")
    os.replace(str(path) + ".tmp", path)


if __name__ == "__main__":
    torch.set_num_threads(1)
    arch, task, arm, c, seed = sys.argv[1:5] + [int(sys.argv[5])]
    if arch == "rnn":  # the oneDNN backend fails on single-step LSTM calls on this machine
        torch.backends.mkldnn.enabled = False
    pilot = "--pilot" in sys.argv
    steps = [1000, 2000] if pilot else CHECKPOINTS[arch]
    fixed = [1000] if pilot else FIXED
    out_dir = HERE / ("pilot" if pilot else "runs")
    ck = out_dir / "ckpt"
    ck.mkdir(parents=True, exist_ok=True)
    name = f"{arch}_{task}_{arm}_{c}_{seed}"
    path = out_dir / f"{name}.json"
    out = json.loads(path.read_text()) if path.exists() else None
    if out and out.get("done"):
        sys.exit()

    demos, budget = data(task, arm, c, seed)
    torch.manual_seed(seed)
    x, a, idx = windows(demos)
    net = bc.Policy(x.shape[1]) if arch == "mlp" else RNNPolicy(x.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=1e-4)
    g = torch.Generator().manual_seed(seed)
    step, train_cpu = 0, 0.0
    if out is None:
        out = {"arch": arch, "task": task, "arm": arm, "controller": c, "seed": seed, "frames": len(x),
               "demos": len(demos), "val_state_seed": 999 if pilot else VAL_SEED,
               "test_state_seed": 998 if pilot else TEST_SEED, "val": {}, "train_cpu_seconds": {}, "test": {}}
    resume = ck / f"{name}_resume.pt"
    if resume.exists():
        r = torch.load(resume, weights_only=True)
        net.load_state_dict(r["net"]); opt.load_state_dict(r["opt"]); g.set_state(r["gen"])
        step, train_cpu = r["step"], r["cpu"]

    env = sim.make(task)
    val_states = sim.initial_states(task, 2 if pilot else VAL_N, out["val_state_seed"])
    for target in steps:
        if target <= step:
            continue
        t0 = time.process_time()
        net.train()
        while step < target:
            i = torch.randint(len(x), (100,), generator=g)
            if arch == "rnn":
                i = idx[i]
            opt.zero_grad()
            net.loss(x[i], a[i]).backward()
            opt.step()
            step += 1
        train_cpu += time.process_time() - t0
        net.eval()
        save(ck / f"{name}_{step}.pt", net.state_dict())
        t1 = time.time()
        out["val"][str(step)] = sum(rollouts(net, arch, env, task, val_states, seed)) / len(val_states)
        out["train_cpu_seconds"][str(step)] = round(train_cpu, 1)
        out.setdefault("val_seconds", {})[str(step)] = round(time.time() - t1, 1)
        path.write_text(json.dumps(out))
        save(resume, {"net": net.state_dict(), "opt": opt.state_dict(), "gen": g.get_state(), "step": step, "cpu": train_cpu})

    # test stage: only after all training and validation
    mid = 1000 if pilot else 200_000
    out["selected"] = {"max": select(out["val"], steps, steps[-1]), "200k": select(out["val"], steps, mid)}
    need = sorted(set(out["selected"].values()) | set(fixed) | {steps[-1]})
    test_states = sim.initial_states(task, 2 if pilot else TEST_N, out["test_state_seed"])
    for s in need:
        if str(s) in out["test"]:
            continue
        net.load_state_dict(torch.load(ck / f"{name}_{s}.pt", weights_only=True))
        net.eval()
        t1 = time.time()
        out["test"][str(s)] = rollouts(net, arch, env, task, test_states, seed)
        out.setdefault("test_seconds", {})[str(s)] = round(time.time() - t1, 1)
        path.write_text(json.dumps(out))
    for s in steps:  # keep only tested weights
        if s not in need:
            (ck / f"{name}_{s}.pt").unlink(missing_ok=True)
    resume.unlink(missing_ok=True)
    out["done"] = True
    path.write_text(json.dumps(out))
    print(name, {k: round(100 * v) for k, v in out["val"].items()}, out["selected"], flush=True)
