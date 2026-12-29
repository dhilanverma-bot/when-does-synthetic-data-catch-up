"""Post-hoc descriptive statistics of actions and length, human vs controller demonstrations (exploratory).
near-zero: all six motion components below 0.05 in magnitude; saturated: any motion component at the limit (>=0.999)."""
import json
from pathlib import Path
import numpy as np
import run, sim

out = {}
for t in ["can", "square"]:
    for who, demos in [("human", sim.human_demos(t, "lagged")), ("controller", run.controller_demos(t))]:
        a = np.concatenate([a for _, a in demos])[:, :6]
        out[f"{t}_{who}"] = {"demos": len(demos), "frames": len(a), "mean_length": float(len(a) / len(demos)),
                             "near_zero_pct": float(100 * (np.abs(a).max(1) < 0.05).mean()),
                             "saturated_pct": float(100 * (np.abs(a).max(1) >= 0.999).mean())}
(Path(__file__).parent / "results_action_stats.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
