"""Exploratory, suggested by internal review: how predictable is an action from the current observation
within each data source? 5-nearest neighbours on standardised observations, excluding the query's own demonstration,
with both sources at the human frame count (controller demonstrations drawn with seed 0)."""
import json
from pathlib import Path
import numpy as np
import torch
import run, sim

out = {}
for t in ["can", "square"]:
    human = sim.human_demos(t, "lagged")
    n = sum(len(x) for x, _ in human)
    for who, demos in [("human", human), ("controller", run.draw(run.controller_demos(t), n, np.random.default_rng(0)))]:
        x = torch.from_numpy(np.concatenate([o for o, _ in demos])).double()
        a = torch.from_numpy(np.concatenate([a for _, a in demos])).double()
        ids = torch.from_numpy(np.concatenate([np.full(len(o), i) for i, (o, _) in enumerate(demos)]))
        z = (x - x.mean(0)) / (x.std(0) + 1e-6)
        pred, dist = [], []
        for s in range(0, len(z), 2000):
            d = torch.cdist(z[s:s + 2000], z)
            d[ids[s:s + 2000, None] == ids[None, :]] = float("inf")
            v, j = d.topk(5, largest=False)
            pred.append(a[j].mean(1))
            dist.append(v[:, 0])
        p, d = torch.cat(pred), torch.cat(dist)
        r2 = 1 - ((p - a) ** 2).mean(0) / a.var(0).clamp_min(1e-12)
        out[f"{t}_{who}"] = {"motion_r2": [round(float(v), 3) for v in r2[:6]], "motion_r2_median": float(r2[:6].median()),
                             "gripper_sign_error_pct": float(100 * ((p[:, 6] >= 0) != (a[:, 6] >= 0)).double().mean()),
                             "median_nearest_distance": float(d.median())}
(Path(__file__).parent / "results_knn.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
