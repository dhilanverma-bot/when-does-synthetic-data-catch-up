"""Chooses the noise level per task on development states only, then collects the noisy demonstrations.
usage: collect_noisy.py TASK        Rule (fixed in advance): the largest of 0.05, 0.1, 0.2 at which every one of the
three programs succeeds on at least 16 of 20 development states. No policy is trained to make this choice."""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P2, P3 = HERE.parent / "phase2", HERE.parent / "phase3"
TASK, LEVELS = sys.argv[1], [0.2, 0.1, 0.05]
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)


def program(c):
    d = P2 / "controllers" / f"{TASK}_claude-opus-5-6" if c == "a" else P3 / "controllers" / f"{TASK}_{c}"
    return d / f"v{json.loads((d / 'collection.json').read_text())['version']}.py"


def sandboxed(c, attempts, seed, out, sigma):
    profile = f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{DATA}") (literal "/dev/null"))'
    r = subprocess.run(["sandbox-exec", "-p", profile, sys.executable, "-B", str(HERE / "rollout_noisy.py"), TASK,
                        str(program(c)), str(attempts), str(seed), str(out), str(sigma)], capture_output=True, text=True,
                       timeout=3600, cwd=HERE, env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "NUMBA_CACHE_DIR": str(DATA / "numba")})
    lines = [l for l in r.stdout.splitlines() if l.startswith('{"attempts"')]
    assert lines, "rollout harness failed:\n" + r.stderr[-1500:]
    return json.loads(lines[-1])


log = {"development": {}, "collection": {}}
for sigma in LEVELS:
    res = {c: sandboxed(c, 20, 5000, DATA / f"dev_{TASK}_{c}.npz", sigma)["successes"] for c in "abc"}
    log["development"][str(sigma)] = res
    print(TASK, sigma, res, flush=True)
    if min(res.values()) >= 16:
        break
assert min(res.values()) >= 16, "no preset noise level passes"
log["sigma"] = sigma
for c in "abc":
    log["collection"][c] = sandboxed(c, 300, 6000, DATA / f"{TASK}_{c}.npz", sigma)
    print(TASK, c, log["collection"][c], flush=True)
(HERE / f"noise_{TASK}.json").write_text(json.dumps(log, indent=1))
