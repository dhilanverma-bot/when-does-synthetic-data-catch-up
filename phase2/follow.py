"""Follow-ups after internal review. usage: follow.py VARIANT TASK ARM SEED   (ARM: h100 or h0)
chunk: the policy predicts and executes 8 actions at a time, 60,000 steps.  long: the original policy, 200,000 steps.
Data, seeds and test states are those of run.py."""
import json, sys, time
from pathlib import Path
import numpy as np
import torch
from torch import nn
import bc, run, sim

K = 8
HERE = Path(__file__).resolve().parent


class Chunked(bc.Policy):
    def __init__(self, obs_dim):
        super().__init__(obs_dim)
        self.head = nn.Linear(1024, bc.MODES * (2 * K * bc.ADIM + 1))

    def forward(self, x):
        h = self.head(self.body(x))
        n = bc.MODES * K * bc.ADIM
        mean, std, logit = h.split([n, n, bc.MODES], -1)
        shape = (*x.shape[:-1], bc.MODES, K * bc.ADIM)
        return torch.tanh(mean).reshape(shape), nn.functional.softplus(std).reshape(shape) + 1e-4, logit


def chunks(a):
    """Actions t..t+K-1 for every t, repeating the last action past the end."""
    i = np.minimum(np.arange(len(a))[:, None] + np.arange(K), len(a) - 1)
    return a[i].reshape(len(a), -1)


def train(demos, steps, seed):
    torch.manual_seed(seed)
    x = torch.from_numpy(np.concatenate([o for o, _ in demos]))
    a = torch.from_numpy(np.concatenate([chunks(a) for _, a in demos]))
    net = Chunked(x.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=1e-4)
    g = torch.Generator().manual_seed(seed)
    for _ in range(steps):
        i = torch.randint(len(x), (100,), generator=g)
        opt.zero_grad()
        net.loss(x[i], a[i]).backward()
        opt.step()
    return net.eval()


def evaluate(net, env, task, states, mode, seed):
    torch.manual_seed(10_000 + seed)
    wins = 0
    for state in states:
        o = sim.set_state(env, state)
        see = sim.Observer(env, task, mode)
        plan = []
        for _ in range(sim.HORIZON[task]):
            x = see(o)  # every step, so the lagged field stays one step old
            if not plan:
                plan = list(net.act(torch.from_numpy(x)[None])[0].numpy().reshape(K, bc.ADIM))
            o = env.step(plan.pop(0))[0]
            if env._check_success():
                wins += 1
                break
    return wins / len(states)


if __name__ == "__main__":
    torch.set_num_threads(1)
    variant, task, arm, seed = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    assert arm in ("h100", "h0") and variant in ("chunk", "long")
    t0 = time.time()
    rng = np.random.default_rng(seed)
    human = sim.human_demos(task, "lagged")
    budget = sum(len(x) for x, _ in human)
    demos = run.draw(human, budget if arm == "h100" else 0, rng)
    if arm == "h0":
        demos += run.draw(run.controller_demos(task), budget, rng)
    env = sim.make(task)
    states = sim.initial_states(task, run.EPISODES, run.TEST_SEED)
    if variant == "chunk":
        steps = run.STEPS
        score = evaluate(train(demos, steps, seed), env, task, states, "lagged", seed)
    else:
        steps = 200_000
        score = bc.evaluate(bc.train(demos, steps, seed), env, task, states, "lagged", seed)
    out = {"variant": variant, "task": task, "arm": arm, "seed": seed, "steps": steps, "frames": budget, "demos": len(demos),
           "test": {"lagged": score}, "seconds": round(time.time() - t0)}
    (HERE / "runs_follow").mkdir(exist_ok=True)
    (HERE / "runs_follow" / f"{variant}_{task}_{arm}_{seed}.json").write_text(json.dumps(out))
    print(out, flush=True)
