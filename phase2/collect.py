"""Run each final controller on fresh initial states (seed 6000) and keep the successful runs as demonstrations."""
import json, sys
from pathlib import Path

task, attempts = sys.argv[1], int(sys.argv[2])
sys.argv = ["author", task, "claude-opus-5-6"]
import author

history = json.loads((author.DIR / "history.json").read_text())
best = max(history, key=lambda h: h["result"]["successes"])["version"]  # chosen on development states only
res = author.sandboxed(author.DIR / f"v{best}.py", attempts, 6000, author.DIR / "demos.npz")
summary = {"task": task, "version": best, "attempts": res["attempts"], "successes": res["successes"],
           "frames": sum(a["steps"] for a in res["log"] if a["success"])}
(author.DIR / "collection.json").write_text(json.dumps(summary))
print(summary)
