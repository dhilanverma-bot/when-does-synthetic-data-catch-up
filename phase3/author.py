"""Further independent controllers, same model, prompt and revision rule as phase2/author.py.
usage: author.py TASK REPLICATE     (subscription sign-in; a fresh model context each call)"""
import json, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK, REP, MODEL = sys.argv[1], sys.argv[2], "claude-opus-5-6"
sys.argv = ["author", TASK, MODEL]
sys.path.insert(0, str(HERE.parent / "phase2"))
import author as A

A.DIR = HERE / "controllers" / f"{TASK}_{REP}"


def ask(prompt):
    t0 = time.time()
    r = subprocess.run(["claude", "-p", "--model", MODEL, "--system-prompt", "You are an expert robotics programmer.",
                        "--tools", "", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
                        "--no-session-persistence", "--output-format", "json", "--effort", "medium"],
                       input=prompt, capture_output=True, text=True, timeout=900, cwd="/")
    d = json.loads(r.stdout)
    assert not d.get("is_error"), d.get("result")
    code = re.findall(r"```(?:python)?\n(.*?)```", d["result"], re.S)[-1]
    return code, {"seconds": round(time.time() - t0, 1), "usage": d.get("usage"), "reported_cost_usd": d.get("total_cost_usd")}


A.DIR.mkdir(parents=True, exist_ok=True)
spec = A.COMMON.replace("{extra}", A.EXTRA[TASK]).replace("{horizon}", str(A.HORIZON[TASK])) + "\n" + A.TASKS[TASK]
history, code = [], None
for v in range(1, 7):
    prompt = spec
    if code:
        res = history[-1]["result"]
        fails = [a for a in res["log"] if not a["success"]][:6]
        prompt += (f"\n\nYour previous controller succeeded in {res['successes']} of {res['attempts']} attempts.\n"
                   f"```python\n{code}```\nFinal state of some failed attempts:\n{json.dumps(fails)}\n"
                   "Diagnose the failure and return the complete improved file.")
    path = A.DIR / f"v{v}.py"
    assert not path.exists(), "this replicate was already started"
    code, meta = ask(prompt)
    path.write_text(code)
    bad = re.findall(r"^\s*(?:from|import)\s+(\w+)", code, re.M)
    assert set(bad) <= {"numpy", "math"} and not re.search(r"\b(open|exec|eval|__import__)\s*\(", code), f"refusing to run {path}"
    t0 = time.time()
    res = A.sandboxed(path, 20, 5000, A.DIR / f"dev_v{v}.npz")
    history.append({"version": v, "model_call": meta, "dev_seconds": round(time.time() - t0, 1), "result": res})
    print(TASK, REP, "version", v, res["successes"], "/", res["attempts"], flush=True)
    (A.DIR / "history.json").write_text(json.dumps(history, indent=1))
    if res["successes"] >= 14:
        break

# collect demonstrations from the best version (chosen on development states only)
best = max(history, key=lambda h: h["result"]["successes"])
t0 = time.time()
res = A.sandboxed(A.DIR / f"v{best['version']}.py", 300, 6000, A.DIR / "demos.npz")
summary = {"task": TASK, "replicate": REP, "version": best["version"], "dev_successes": best["result"]["successes"],
           "attempts": res["attempts"], "successes": res["successes"], "seconds": round(time.time() - t0),
           "frames": sum(a["steps"] for a in res["log"] if a["success"])}
(A.DIR / "collection.json").write_text(json.dumps(summary))
print(summary)
