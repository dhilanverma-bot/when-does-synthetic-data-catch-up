"""Phase 4 figure and LaTeX tables, from results_phase4.json and the raw runs. Run after analyze4.py."""
import json, glob, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT, FIG = HERE / "paper/gen", HERE / "paper/figs"
R = json.loads((HERE / "results_phase4.json").read_text())
RUNS = [json.loads(Path(f).read_text()) for f in glob.glob(str(HERE / "runs/*.json"))]
NAME = {"can": "Can", "square": "Square"}
ROWS = R["primary"] + R["secondary"]


def row(arch, task, a, b, rule):
    return next(r for r in ROWS if (r["arch"], r["task"], r["a"], r["b"], r["rule"]) == (arch, task, a, b, rule))


def table(name, spec, head, rows):
    lines = [f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(head) + r" \\", "\\midrule"]
    lines += [r if isinstance(r, str) else " & ".join(r) + r" \\" for r in rows] + ["\\bottomrule", "\\end{tabular}", ""]
    (OUT / f"{name}.tex").write_text("\n".join(lines))


def cells(r):
    return [f"{r['mean_a']:.1f}", f"{r['mean_b']:.1f}", f"${r['diff']:+.1f}$ [${r['lo']:+.1f}$, ${r['hi']:+.1f}$]"]


HEAD = lambda a, b: ["Task", "Checkpoint", a, b, "Difference [95\\% CI]"]
gap = []
for t in NAME:
    for rule, label in [("max", "validation-selected, $\\le$500k (primary)"), ("200k", "validation-selected, $\\le$200k"),
                        ("60000", "fixed 60k"), ("200000", "fixed 200k"), ("500000", "fixed 500k")]:
        gap.append([NAME[t], label] + cells(row("mlp", t, "ctrl", "human", rule)))
    if t == "can":
        gap.append("\\midrule")
table("p4_gap", "llrrr", HEAD("Clean ctrl.", "Human"), gap)

noise = [[NAME[t], label] + cells(row("mlp", t, "noisy", "ctrl", rule)) for t in NAME
         for rule, label in [("60000", "fixed 60k"), ("max", "selected, $\\le$500k")]]
table("p4_noise", "llrrr", HEAD("Noise-aug.", "Clean"), noise)
nh = [[NAME[t], "selected, $\\le$500k"] + cells(row("mlp", t, "noisy", "human", "max")) for t in NAME]
table("p4_noisehuman", "llrrr", HEAD("Noise-aug.", "Human"), nh)
rnn = [[NAME[t], label] + cells(row("rnn", t, "ctrl", "human", rule)) for t in NAME
       for rule, label in [("60000", "fixed 60k"), ("200000", "fixed 200k"), ("max", "selected, $\\le$200k")]]
table("p4_rnn", "llrrr", HEAD("Clean ctrl.", "Human"), rnn)

stats = []
for r in R["primary"]:
    stats.append([NAME[r["task"]], f"${r['diff']:+.1f}$", f"{r['holm_p']:.3f}", f"${r['lower_one_sided']:+.1f}$",
                  f"{r['holm_p_noninferior']:.4f}", f"[${r['bootstrap_95'][0]:+.1f}$, ${r['bootstrap_95'][1]:+.1f}$]"])
table("p4_primary", "lrrrrr", ["Task", "Difference", "Holm $p$", "Lower bound", "Holm $p_{\\rm NI}$", "Bootstrap 95\\%"], stats)

per = []
for t in NAME:
    h = row("mlp", t, "ctrl", "human", "max")["mean_b"]
    for c in "abc":
        x = [sum(r["test"][str(r["selected"]["max"])]) for r in RUNS
             if (r["arch"], r["task"], r["arm"], r["controller"]) == ("mlp", t, "ctrl", c)]
        per.append([NAME[t], c, f"{st.mean(x):.1f}", f"${st.mean(x) - h:+.1f}$",
                    str(sum(r["selected"]["max"] == 500000 for r in RUNS
                            if (r["arch"], r["task"], r["arm"], r["controller"]) == ("mlp", t, "ctrl", c)))])
table("p4_percontroller", "llrrr", ["Task", "Program", "Success", "Minus human", "Seeds selecting 500k"], per)

plt.rcParams.update({"font.size": 8.5, "font.family": "serif", "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False})
fig, axes = plt.subplots(2, 2, figsize=(5.5, 3.7), sharey=True)
for i, arch in enumerate(["mlp", "rnn"]):
    for j, task in enumerate(NAME):
        ax = axes[i][j]
        for arm, label, color, mark, ls in [("human", "human", "#0072B2", "o", "-"), ("ctrl", "clean controller", "#D55E00", "s", "-"),
                                            ("noisy", "noise-augmented", "#009E73", "^", "--")]:
            seeds = {}
            for r in RUNS:
                if (r["arch"], r["task"], r["arm"]) == (arch, task, arm):
                    seeds.setdefault(r["seed"], []).append(r["val"])
            if not seeds:
                continue
            steps = sorted(next(iter(seeds.values()))[0], key=int)
            v = [[100 * st.mean(x[s] for x in runs) for runs in seeds.values()] for s in steps]
            m = [st.mean(x) for x in v]
            tcrit = {10: 2.262, 5: 2.776}[len(seeds)]
            h = [tcrit * st.stdev(x) / len(x) ** 0.5 for x in v]
            k = [int(s) / 1000 for s in steps]
            ax.plot(k, m, color=color, marker=mark, ms=3, ls=ls, label=label)
            ax.fill_between(k, [a - b for a, b in zip(m, h)], [a + b for a, b in zip(m, h)], color=color, alpha=.15, lw=0)
        ax.set_title(f"{NAME[task]}, {'memoryless' if arch == 'mlp' else 'recurrent'} policy")
        ax.set_xlim(0, 510)
        ax.set_ylim(0, 103)
axes[0][0].set_ylabel("validation success (%)"); axes[1][0].set_ylabel("validation success (%)")
for ax in axes[1]:
    ax.set_xlabel("optimization steps (thousands)")
axes[0][0].legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(FIG / "p4_curves.pdf"); fig.savefig(FIG / "p4_curves.png", dpi=170)

# Experimental design and measured training compute, from the runs themselves.
def med(x):
    return st.median(x) / 60


design = []
for arch, arm, label, seeds, progs in [("mlp", "human", "Human", 10, "--"), ("mlp", "ctrl", "Clean controller", 10, "a, b, c"),
                                       ("mlp", "noisy", "Noise-augmented", 5, "a, b, c"), ("rnn", "human", "Human", 5, "--"),
                                       ("rnn", "ctrl", "Clean controller", 5, "a, b, c")]:
    x = [r for r in RUNS if (r["arch"], r["arm"]) == (arch, arm)]
    full = st.median(max(r["train_cpu_seconds"].values()) for r in x) / 60
    sel = [med([r["train_cpu_seconds"][str(r["selected"]["max"])] for r in x if r["task"] == t]) for t in NAME]
    design.append(["Memoryless" if arch == "mlp" else "Recurrent", label, progs, str(seeds), str(len(x)),
                   "500k" if arch == "mlp" else "200k", f"{full:.0f}", f"{sel[0]:.0f} / {sel[1]:.0f}"])
assert sum(int(d[4]) for d in design) == 150
table("p4_design", "llcrrrrr", ["Policy", "Data", "Programs", "Seeds", "Runs", "Steps", "CPU min", "To selected"], design)

# Per-seed test success at the selected checkpoint, and a ledger with one row per run.
perseed = []
for arch in ["mlp", "rnn"]:
    for task in NAME:
        for arm, label in [("human", "human"), ("ctrl", "clean"), ("noisy", "noise-aug.")]:
            x = {}
            for r in RUNS:
                if (r["arch"], r["task"], r["arm"]) == (arch, task, arm):
                    x.setdefault(r["seed"], []).append(sum(r["test"][str(r["selected"]["max"])]))
            if x:
                v = [f"{st.mean(x[s]):.0f}" for s in sorted(x)]
                perseed.append([NAME[task], "memoryless" if arch == "mlp" else "recurrent", label] + v + ["--"] * (10 - len(v)))
table("p4_perseed", "lll" + "r" * 10, ["Task", "Policy", "Data"] + [str(s) for s in range(20, 30)], perseed)

with (HERE / "RUN_LEDGER.csv").open("w") as f:
    f.write("architecture,task,data,program,seed,frames,demonstrations,selected_step_500k,selected_step_200k,"
            "test_success_pct_selected,train_cpu_seconds_full\n")
    for r in sorted(RUNS, key=lambda r: (r["arch"], r["task"], r["arm"], r["controller"], r["seed"])):
        f.write(",".join(str(v) for v in [r["arch"], r["task"], r["arm"], r["controller"], r["seed"], r["frames"], r["demos"],
                r["selected"]["max"], r["selected"]["200k"], sum(r["test"][str(r["selected"]["max"])]),
                max(r["train_cpu_seconds"].values())]) + "\n")
