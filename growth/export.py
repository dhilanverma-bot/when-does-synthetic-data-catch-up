"""Regrow seed 0 of the verified-and-cleaned arm and save every training example."""
import gzip
import json
from pathlib import Path

import nav

seen = []

if __name__ == "__main__":
    # Every transition in the data passes through demo() or prune(); record what they return.
    demo, prune = nav.demo, nav.prune
    nav.demo = lambda t: (lambda out: (seen.extend(("seed", on, a) for _, on, a in out), out)[1])(demo(t))
    nav.prune = lambda tr: (lambda out: (seen.extend(("grown", on, a) for _, on, a in out), out)[1])(prune(tr))
    result = nav.run(("self_pruned", 0, None))
    saved = json.loads(Path("results.json").read_text())
    expected = next(r for r in saved["runs"] if r["arm"] == "self_pruned" and r["seed"] == 0)
    assert result["curve"] == expected["curve"] and len(seen) == expected["transitions"], "does not match paper run"
    with gzip.open("grown_dataset_seed0.jsonl.gz", "wt") as f:
        for source, on, a in seen:
            f.write(json.dumps({"source": source, "active_features": on, "action": a}) + "\n")
    print(len(seen), "examples;", sum(s == "seed" for s, _, _ in seen), "from seed demonstrations")
