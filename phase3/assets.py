"""Figures and LaTeX tables for Phase 3, from results_phase3.json and the controller records. Run after analyze.py."""
import json, statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = SRC = Path(__file__).resolve().parent
TASKS, NAME = ["can", "square"], {"can": "Can", "square": "Square"}
STEPS = ["20000", "40000", "60000", "100000", "150000", "200000"]
ARMS = [("h100", "human", "#0072B2", "o", "-"), ("h0", "AI controllers (mean of 3)", "#D55E00", "s", "-"),
        ("h50", "50/50 mix", "#009E73", "^", "--")]


def table(out, name, spec, head, rows):
    lines = [f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(head) + r" \\", "\\midrule"]
    lines += [" & ".join(r) + r" \\" for r in rows] + ["\\bottomrule", "\\end{tabular}", ""]
    (out / f"{name}.tex").write_text("\n".join(lines))


def ci(r):
    return f"{r['diff']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}]"


def median_loss(task, arm, step):
    key = "nll_held_human" if arm == "h100" else "nll_held_controller"
    runs = [json.loads(p.read_text()) for p in (SRC / "runs").glob(f"{task}_{arm}_*.json")]
    return statistics.median(c[key] for r in runs for c in r["checkpoints"] if c["step"] == step)


def main():
    R = json.loads((HERE / "results_phase3.json").read_text())
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "font.family": "serif", "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False})
    k = [int(s) / 1000 for s in STEPS]
    for name, ylab, get, arms in [
            ("curves", "task success (%)", lambda t, a, s: statistics.mean(R["curves"][t][a][s]), ARMS),
            ("losses", "median held-out loss (own source)", lambda t, a, s: median_loss(t, a, int(s)), ARMS[:2])]:
        fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.5), sharey=name == "curves")
        for ax, t in zip(axes, TASKS):
            for a, lab, color, marker, style in arms:
                ax.plot(k, [get(t, a, s) for s in STEPS], style, color=color, marker=marker, ms=4, label=lab)
                if name == "curves" and a != "h50":
                    n = len(R["curves"][t][a][STEPS[0]])
                    half = [2.262157 * statistics.stdev(R["curves"][t][a][s]) / n ** 0.5 for s in STEPS]
                    m = [get(t, a, s) for s in STEPS]
                    ax.fill_between(k, [x - h for x, h in zip(m, half)], [x + h for x, h in zip(m, half)], color=color, alpha=0.15, lw=0)
            ax.set_title(NAME[t])
            ax.set_xlabel("training steps (thousands)")
            ax.set_xticks([20, 60, 100, 150, 200])
            if name == "curves":
                ax.set_ylim(0, 100)
        axes[0].set_ylabel(ylab)
        fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=3, frameon=False)
        fig.tight_layout(rect=(0, 0, 1, 0.9))
        fig.savefig(out / f"{name}.pdf")
        fig.savefig(out / f"{name}.png", dpi=200)
        plt.close(fig)

    table(out, "primary", "lrr", ["Task", "Change in gap, 60k to 200k [95\\% CI]", "Holm $p$"],
          [[NAME[r["task"]], ci(r), f"{r['holm_p']:.3f}"] for r in R["primary"]])
    table(out, "noninf", "lrrl", ["Task", "Gap at 200k", "Lower 95\\% bound", "Noninferiority"],
          [[NAME[r["task"]], f"{r['gap']:+.1f}", f"{r['lower_95_one_sided']:+.1f}",
            "established" if r["established"] and r["holm_p"] < 0.05 else "not established"] for r in R["noninferiority"]])
    table(out, "percontroller", "llrrr", ["Task", "Controller", "Steps", "Success", "Minus human [95\\% CI]"],
          [[NAME[r["task"]], r["controller"], f"{r['step'] // 1000}k", f"{r['mean']:.1f}", ci(r)] for r in R["per_controller"]])
    table(out, "secondary", "llrr", ["Task", "Comparison", "Steps", "Difference [95\\% CI]"],
          [[NAME[r["task"]], r["name"].replace("h100raw", "published").replace("h100", "human").replace("h50", "mix").replace("h0", "AI"),
            f"{r['step'] // 1000}k", ci(r)] for r in R["secondary"]])

    rows = []
    for t in TASKS:
        for c, d in [("a", SRC.parent / "phase2/controllers" / f"{t}_claude-opus-5-6"), ("b", SRC / "controllers" / f"{t}_b"),
                     ("c", SRC / "controllers" / f"{t}_c")]:
            h, col = json.loads((d / "history.json").read_text()), json.loads((d / "collection.json").read_text())
            calls = [v.get("model_call") for v in h]
            sec = f"{sum(x['seconds'] for x in calls):.0f}" if all(calls) else "not recorded"
            tok = f"{sum(x['usage']['output_tokens'] for x in calls):,}" if all(calls) else "not recorded"
            rows.append([NAME[t], c, str(len(h)), sec, tok, f"{col['successes']}/{col['attempts']}", f"{col['frames'] / col['successes']:.0f}"])
    table(out, "controllers", "llrrrrr", ["Task", "Controller", "Versions", "Model seconds", "Output tokens", "Collection", "Steps per demo"], rows)
    print("written to", out)


if __name__ == "__main__":
    main()
