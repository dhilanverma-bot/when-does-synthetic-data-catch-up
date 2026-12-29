"""DESCRIPTIVE (no test rollouts, no policy training): how the training data of each source differ.
Equal frame budgets as in p4.py, seed 20..24 draws. Writes results_mech.json.
Measures, in observation space standardised by the pooled human statistics:
  coverage   median distance from a held-out human frame to its nearest training frame (same for every source)
  spread     median distance from a training frame to its nearest frame in ANOTHER demonstration (redundancy)
  action_r2  R^2 of the 6 motion commands predicted from the 5 nearest frames of other demonstrations
  action_var variance of those neighbours' motion commands (local inconsistency or multimodality)
  near_zero, saturated, mean length, number of demonstrations
"""
import json, statistics
import numpy as np
import torch
import p4, sim

out = {}
for task in ["can", "square"]:
    raw = sim.human_demos(task, p4.MODE)
    allx = np.concatenate([x for x, _ in raw])
    mu, sd = allx.mean(0), allx.std(0) + 1e-6
    order = np.random.default_rng(p4.SPLIT_SEED).permutation(len(raw))
    held = torch.from_numpy((np.concatenate([raw[i][0] for i in order[:p4.HELD]]) - mu) / sd)
    for arm, c in [("human", "-"), ("ctrl", "a"), ("ctrl", "b"), ("ctrl", "c")]:
        rows = []
        for seed in range(20, 25):
            demos, _ = p4.data(task, arm, c, seed)
            x = torch.from_numpy((np.concatenate([o for o, _ in demos]) - mu) / sd)
            a = torch.from_numpy(np.concatenate([a for _, a in demos]))[:, :6]
            owner = torch.from_numpy(np.concatenate([np.full(len(o), i) for i, (o, _) in enumerate(demos)]))
            pick = torch.randperm(len(x), generator=torch.Generator().manual_seed(seed))[:3000]
            d = torch.cdist(x[pick], x)
            d[owner[pick][:, None] == owner[None]] = float("inf")
            dist, nn_ = d.topk(5, largest=False)
            pred = a[nn_].mean(1)
            r2 = 1 - ((pred - a[pick]) ** 2).sum(0) / ((a[pick] - a[pick].mean(0)) ** 2).sum(0)
            rows.append({"coverage": float(torch.cdist(held, x).min(1).values.median()),
                         "spread": float(dist[:, 0].median()), "action_r2": float(r2.median()),
                         "action_var": float(a[nn_].var(1).mean()),
                         "near_zero": float((a.abs().max(1).values < 0.05).float().mean()),
                         "saturated": float((a.abs().max(1).values > 0.99).float().mean()),
                         "length": float(np.mean([len(o) for o, _ in demos])), "demos": len(demos)})
        out[f"{task}_{arm}_{c}"] = {k: statistics.mean(r[k] for r in rows) for k in rows[0]}
        print(task, arm, c, {k: round(v, 3) for k, v in out[f"{task}_{arm}_{c}"].items()}, flush=True)
(p4.HERE / "results_mech.json").write_text(json.dumps(out, indent=1))
