"""Total CPU rate (cores) of the running Phase 4 workers over a window. usage: load.py SECONDS"""
import subprocess, sys, time


def snap():
    out = subprocess.run(["ps", "-Ao", "pid=,time=,command="], capture_output=True, text=True).stdout
    d = {}
    for line in out.splitlines():
        pid, t, cmd = line.split(None, 2)
        if " p4.py " in cmd and not cmd.startswith("sh ") and "xargs" not in cmd:
            s = 0.0
            for part in t.replace("-", ":").split(":"):
                s = s * 60 + float(part)
            d[pid] = s
    return d


a, t0 = snap(), time.time()
time.sleep(float(sys.argv[1]))
b, t1 = snap(), time.time()
both = [p for p in a if p in b]
print(f"{time.strftime('%H:%M')} workers={len(both)} cores={sum(b[p] - a[p] for p in both) / (t1 - t0):.2f}")
