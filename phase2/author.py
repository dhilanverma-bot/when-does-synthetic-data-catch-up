"""A Claude model writes a controller from a text description, then revises it from its own failure log.

usage: author.py TASK MODEL    (uses the Claude Code subscription; no API key)
No person edits the programs. Stops at 70% success on 20 development attempts or after 6 versions.
"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK, MODEL = sys.argv[1], sys.argv[2]
DIR = HERE / "controllers" / f"{TASK}_{MODEL}"

COMMON = """You write a scripted controller for a simulated Franka Panda arm (robosuite / MuJoCo), 20 Hz control.
Return ONE Python file in a single code block, importing only numpy and math, defining:

class Controller:            # a new instance is made for every attempt
    def act(self, obs):      # returns 7 floats in [-1, 1]

Action: [dx, dy, dz, drx, dry, drz, gripper]. Position deltas are in the world frame, 1.0 = 0.05 m per step.
Rotation deltas are an axis-angle vector in the world frame, 1.0 = 0.5 rad per step. gripper -1 opens, +1 closes.
The gripper takes several steps to close. The controller tracks imperfectly, so use feedback, not fixed timings.
obs is a dict of numpy arrays: eef_pos (3, grasp point of the gripper), eef_quat (4, xyzw), gripper_qpos (2, about
[0.04,-0.04] when open), object_pos (3), object_quat (4, xyzw){extra}.
The gripper starts pointing straight down with eef_quat about [1, 0, 0, 0] and its fingers close along the world y axis.
You have at most {horizon} steps. Every attempt starts with a different object position and orientation.
"""
TASKS = {
    "lift": "Task: pick up a small cube (side about 4 cm) from a table whose surface is at z=0.80 and raise it at least 4 cm.",
    "can": "Task: pick up a soda can (upright cylinder, radius about 3 cm, center z=0.86) from one bin and put it into its "
           "compartment in the other bin. obs['target_pos'] is the compartment center (z=0.80 is its floor); the compartment "
           "is about 19 cm by 24 cm. Bin walls are about 10 cm high, so travel above z=1.05. Success: the can is inside the "
           "compartment, resting low, and the gripper has moved away.",
    "square": "Task: pick up a square nut (a flat square ring with a straight handle, lying on a table with surface z=0.82) "
              "and put the ring over a square peg, then release. obs['handle_pos'] is a point on the handle where it can be "
              "grasped; object_pos is the center of the ring; obs['peg_pos'] is the peg's body position, and the peg top is "
              "near z=0.95. The ring hole is only a few millimetres wider than the peg, and the square hole must be aligned "
              "in yaw with the peg, whose faces are parallel to the world x and y axes. The handle points from object_pos "
              "toward handle_pos; grasp across the handle. Success: the ring is around the peg and lowered below z=0.87.",
}
EXTRA = {"lift": "", "can": ", target_pos (3)", "square": ", handle_pos (3), peg_pos (3)"}
HORIZON = {"lift": 400, "can": 400, "square": 400}


def ask(prompt):
    r = subprocess.run(["claude", "-p", "--model", MODEL, "--system-prompt", "You are an expert robotics programmer.",
                        "--tools", "", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
                        "--no-session-persistence", "--output-format", "json", "--effort", "medium"],
                       input=prompt, capture_output=True, text=True, timeout=900, cwd="/")
    d = json.loads(r.stdout)
    assert not d.get("is_error"), d.get("result")
    code = re.findall(r"```(?:python)?\n(.*?)```", d["result"], re.S)[-1]
    return code, d.get("usage", {}).get("output_tokens")


def sandboxed(path, attempts, seed, out):
    profile = f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{DIR}") (literal "/dev/null"))'
    r = subprocess.run(["sandbox-exec", "-p", profile, sys.executable, "-B", str(HERE / "rollout.py"), TASK, str(path),
                        str(attempts), str(seed), str(out)], capture_output=True, text=True, timeout=1800, cwd=HERE,
                       env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "NUMBA_CACHE_DIR": str(DIR / "numba")})
    lines = [l for l in r.stdout.splitlines() if l.startswith('{"attempts"')]
    assert lines, "rollout harness failed:\n" + r.stderr[-1500:]
    return json.loads(lines[-1])


if __name__ == "__main__":
    DIR.mkdir(parents=True, exist_ok=True)
    spec = COMMON.replace("{extra}", EXTRA[TASK]).replace("{horizon}", str(HORIZON[TASK])) + "\n" + TASKS[TASK]
    history, code = [], None
    for v in range(1, 7):
        prompt = spec
        if code:
            res = history[-1]["result"]
            fails = [a for a in res["log"] if not a["success"]][:6]
            prompt += (f"\n\nYour previous controller succeeded in {res['successes']} of {res['attempts']} attempts.\n"
                       f"```python\n{code}```\nFinal state of some failed attempts:\n{json.dumps(fails)}\n"
                       "Diagnose the failure and return the complete improved file.")
        path = DIR / f"v{v}.py"
        if path.exists():  # already written by the model; do not pay for it twice
            code, tokens = path.read_text(), None
        else:
            code, tokens = ask(prompt)
            path.write_text(code)
        bad = re.findall(r"^\s*(?:from|import)\s+(\w+)", code, re.M)
        assert set(bad) <= {"numpy", "math"} and not re.search(r"\b(open|exec|eval|__import__)\s*\(", code), f"refusing to run {path}"
        res = sandboxed(path, 20, 5000, DIR / f"dev_v{v}.npz")  # development states, never used for data or testing
        history.append({"version": v, "output_tokens": tokens, "result": res})
        print(TASK, MODEL, "version", v, res["successes"], "/", res["attempts"], flush=True)
        (DIR / "history.json").write_text(json.dumps(history, indent=1))
        if res["successes"] >= 14:
            break
