"""Check that the simulator reproduces the human demonstrations: replay actions from each initial state."""
import json, sys, time
import sim

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
out = {}
for task in ["lift", "can", "square"]:
    env = sim.make(task)
    with sim.dataset(task) as f:
        res = [sim.replay(env, f[f"data/demo_{i}"]) for i in range(N)]
    out[task] = {"demos": N, "replayed_success": sum(r[0] for r in res), "max_initial_obs_error": max(r[1] for r in res)}
    print(task, out[task], flush=True)
json.dump(out, open("results_replay.json", "w"), indent=1)
