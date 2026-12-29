"""Follow-ups under the second preregistration addendum: controller minus human, per task and variant.
Writes results_follow.json."""
import json, statistics
from pathlib import Path
from analyze import TASKS, SEEDS, MARGIN, interval, t_sf

HERE = Path(__file__).resolve().parent


def main():
    runs = {(r["variant"], r["task"], r["arm"], r["seed"]): r
            for r in (json.loads(p.read_text()) for p in (HERE / "runs_follow").glob("*.json"))}
    assert len(runs) == 40, len(runs)
    out = []
    for v in ["chunk", "long"]:
        for t in TASKS:
            h, c = ([100 * runs[v, t, a, s]["test"]["lagged"] for s in SEEDS] for a in ("h100", "h0"))
            d = [y - x for x, y in zip(h, c)]
            m, lo, hi, se = interval(d)
            verdict = ("failure persists" if hi < -MARGIN else "noninferior" if lo > -MARGIN else "inconclusive")
            out.append({"variant": v, "task": t, "human": h, "controller": c, "human_mean": statistics.mean(h),
                        "controller_mean": statistics.mean(c), "diff": m, "lo": lo, "hi": hi,
                        "p_unadjusted": 2 * t_sf(abs(m / se)), "differences": d, "verdict": verdict})
    base = json.loads((HERE / "results_phase2.json").read_text())["arms"]
    for r in out:  # exploratory: change from the 60,000-step runs, paired by seed
        b = base[r["task"]]
        for key, now, then in [("gap_change", r["differences"], [c - h for c, h in zip(b["h0"]["seeds"], b["h100"]["seeds"])]),
                               ("human_change", r["human"], b["h100"]["seeds"]), ("controller_change", r["controller"], b["h0"]["seeds"])]:
            m, lo, hi, _ = interval([x - y for x, y in zip(now, then)])
            r[key] = {"diff": m, "lo": lo, "hi": hi}
    (HERE / "results_follow.json").write_text(json.dumps(out, indent=1))
    for r in out:
        print(f"{r['variant']:6}{r['task']:7} human {r['human_mean']:.1f} {r['human']}  ctrl {r['controller_mean']:.1f} {r['controller']}\n"
              f"        {r['diff']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}] p={r['p_unadjusted']:.4f} {r['verdict']}")


if __name__ == "__main__":
    main()
