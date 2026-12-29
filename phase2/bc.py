"""Behaviour cloning with robomimic's low-dimensional BC defaults (reimplemented): 1024x1024 MLP, 5-mode
Gaussian-mixture head, Adam 1e-4, batch 100. Evaluated by rollouts from fixed initial states."""
import numpy as np
import torch
from torch import nn
import sim

MODES, ADIM = 5, 7


class Policy(nn.Module):
    def __init__(self, obs_dim):
        super().__init__()
        self.body = nn.Sequential(nn.Linear(obs_dim, 1024), nn.ReLU(), nn.Linear(1024, 1024), nn.ReLU())
        self.head = nn.Linear(1024, MODES * (2 * ADIM + 1))

    def forward(self, x):
        h = self.head(self.body(x))
        mean, std, logit = h.split([MODES * ADIM, MODES * ADIM, MODES], -1)
        shape = (*x.shape[:-1], MODES, ADIM)
        return torch.tanh(mean).reshape(shape), nn.functional.softplus(std).reshape(shape) + 1e-4, logit

    def loss(self, x, a):
        mean, std, logit = self(x)
        comp = torch.distributions.Normal(mean, std).log_prob(a.unsqueeze(-2)).sum(-1)
        return -torch.logsumexp(comp + torch.log_softmax(logit, -1), -1).mean()

    @torch.no_grad()
    def act(self, x):
        mean, _, logit = self(x)
        k = torch.distributions.Categorical(logits=logit).sample()
        return mean[torch.arange(len(x)), k]


def train(demos, steps, seed):
    torch.manual_seed(seed)
    x = torch.from_numpy(np.concatenate([o for o, _ in demos]))
    a = torch.from_numpy(np.concatenate([a for _, a in demos]))
    net = Policy(x.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=1e-4)
    g = torch.Generator().manual_seed(seed)
    for _ in range(steps):
        i = torch.randint(len(x), (100,), generator=g)
        opt.zero_grad()
        net.loss(x[i], a[i]).backward()
        opt.step()
    return net.eval()


def evaluate(net, env, task, states, mode, seed):
    """Fraction of initial states from which the policy succeeds within the horizon."""
    torch.manual_seed(10_000 + seed)
    wins = 0
    for state in states:
        o = sim.set_state(env, state)
        see = sim.Observer(env, task, mode)
        for _ in range(sim.HORIZON[task]):
            a = net.act(torch.from_numpy(see(o))[None])[0].numpy()
            o = env.step(a)[0]
            if env._check_success():
                wins += 1
                break
    return wins / len(states)
