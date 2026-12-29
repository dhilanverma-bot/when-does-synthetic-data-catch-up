"""Regenerates demos.npz for a Phase 3 controller from its saved program. usage: collect.py TASK REPLICATE"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
task, rep = sys.argv[1], sys.argv[2]
sys.argv = ["author", task, "claude-opus-5-6"]
sys.path.insert(0, str(HERE.parent / "phase2"))
import author as A

d = HERE / "controllers" / f"{task}_{rep}"
A.DIR = d
col = json.loads((d / "collection.json").read_text())
res = A.sandboxed(d / f"v{col['version']}.py", col["attempts"], 6000, d / "demos.npz")
frames = sum(a["steps"] for a in res["log"] if a["success"])
print(res["successes"], "/", res["attempts"], frames, "frames; recorded", col["successes"], col["frames"])
