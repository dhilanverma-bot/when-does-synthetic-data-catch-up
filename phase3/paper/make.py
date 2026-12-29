"""Builds figures, tables and STATISTICS.md from the result files, then compiles the PDFs with tectonic.

usage: ../../.venv/bin/python make.py   (run from phase3/paper, after ../analyze.py, ../assets.py, ../posthoc.py)
"""
import json, shutil, statistics, subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bib

HERE = Path(__file__).resolve().parent
P3 = HERE.parent
P2 = P3.parent / "phase2"
GEN, FIGS = HERE / "gen", HERE / "figs"
TASKS, NAME, SEEDS = ["can", "square"], {"can": "Can", "square": "Square"}, range(5)
BLUE, ORANGE = "#0072B2", "#D55E00"


def load(name):
    return json.loads((P2 / name).read_text())


R = load("results_phase2.json")
RUNS = {(r["task"], r["arm"], r["seed"]): r for r in (json.loads(p.read_text()) for p in (P2 / "runs").glob("*.json"))}
assert len(RUNS) == 90, len(RUNS)


def vals(task, arm, mode="lagged"):
    return [100 * RUNS[task, arm, s]["test"][mode] for s in SEEDS]


def mean(x):
    return statistics.mean(x)


def pm(x):
    return f"{mean(x):.1f} $\\pm$ {statistics.stdev(x):.1f}"


def ci(r):
    return f"{r['diff']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}]"


def pval(p):
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def table(name, spec, head, rows):
    lines = [f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(head) + r" \\", "\\midrule"]
    lines += [" & ".join(r) + r" \\" for r in rows]
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    (GEN / f"{name}.tex").write_text("\n".join(lines))


def tables():
    GEN.mkdir(exist_ok=True)
    rows = []
    for h in [100, 75, 50, 25, 0]:
        row = [f"{h}\\%"]
        for t in TASKS:
            row.append(pm(vals(t, f"h{h}")))
            row.append(pm(vals(t, "h100" if h == 100 else f"o{h}")) if h else "--")
        rows.append(row)
    table("arms", "rcccc", ["Human share", "Can: mixed", "Can: human only", "Square: mixed", "Square: human only"], rows)

    label = {"P1": "P1: train and test current vs.\\ train and test lagged", "P2": "P2: lagged-trained, current test vs.\\ lagged test",
             "S1": "S1: 0\\% vs.\\ 100\\% human (noninferiority)", "S2": "S2: 50\\% vs.\\ 100\\% human"}
    table("tests", "llrrr", ["Task", "Preregistered test", "Difference [95\\% CI]", "$p$", "Holm $p$"],
          [[NAME[r["task"]], label[r["test"][:2]], ci(r), pval(r["p"]), pval(r["holm_p"])] for r in R["tests"]])

    table("controls", "lrrrrr", ["Task", "Human share", "Mixed", "Human only", "Mixed $-$ only [95\\% CI]", "$p$ (unadj.)"],
          [[NAME[r["task"]], f"{r['human_share']}\\%", f"{r['mixed_mean']:.1f}", f"{r['human_only_mean']:.1f}", ci(r),
            pval(r["p_unadjusted"])] for r in R["controls_exploratory"]])

    table("timing", "llcc", ["Task", "Training observations", "Tested: lagged", "Tested: current"],
          [[NAME[t], "lagged (as published)", pm(vals(t, "h100")), pm(vals(t, "h100", "fixed"))] if m == "l" else
           ["", "current (recomputed)", pm(vals(t, "fixed", "lagged")), pm(vals(t, "fixed", "fixed"))]
           for t in TASKS for m in "lc"])

    comp = []
    for t in TASKS:
        for a in ["h100", "h75", "h50", "h25", "h0", "o75", "o50", "o25"]:
            r = [RUNS[t, a, s] for s in SEEDS]
            comp.append([NAME[t], a, f"{r[0]['human_frames' if a[0] == 'o' else 'frames']:,}", f"{r[0]['human_frames']:,}",
                         "--".join(dict.fromkeys([str(min(x['demos'] for x in r)), str(max(x['demos'] for x in r))]))])
    table("composition", "llrrr", ["Task", "Arm", "Training frames", "Human frames", "Demonstrations"], comp)

    seeds = []
    for t in TASKS:
        for a, m in [("h100", "lagged"), ("h100", "fixed"), ("h75", "lagged"), ("h50", "lagged"), ("h25", "lagged"), ("h0", "lagged"),
                     ("o75", "lagged"), ("o50", "lagged"), ("o25", "lagged"), ("fixed", "fixed"), ("fixed", "lagged")]:
            v = vals(t, a, m)
            seeds.append([NAME[t], a, "current" if m == "fixed" else "lagged"] + [f"{x:.0f}" for x in v] + [f"{mean(v):.1f}"])
    table("followseeds", "llrrrrr", ["Task", "Learner and data", "0", "1", "2", "3", "4"],
          [[NAME[r["task"]], f"{'chunked' if r['variant'] == 'chunk' else '200k steps'}, {w}"] + [f"{x:.0f}" for x in r[w]]
           for r in load("results_follow.json") for w in ["human", "controller"]])
    table("seeds", "lllrrrrrr", ["Task", "Arm", "Test obs.", "0", "1", "2", "3", "4", "Mean"], seeds)

    a = load("results_audit_data.json")
    table("audit", "lrrrr", ["Task", "Frames with object moving", "Error vs.\\ previous pose", "Error vs.\\ current pose (mean / max)",
                             "First frames off $>$1 cm"],
          [[NAME[t], f"{a[t]['frames_object_moving']:,}", f"{100*a[t]['moving_mean_error_vs_previous_m']:.2f} cm",
            f"{100*a[t]['moving_mean_error_vs_current_m']:.2f} / {100*a[t]['moving_max_error_vs_current_m']:.1f} cm",
            f"{a[t]['first_frames_wrong_over_1cm']} of {a[t]['demos']}"] for t in TASKS])

    s = load("results_action_stats.json")
    table("actions", "llrrr", ["Task", "Source", "Mean length (steps)", "Near-zero motion", "Saturated motion"],
          [[NAME[t], w, f"{s[f'{t}_{w}']['mean_length']:.0f}", f"{s[f'{t}_{w}']['near_zero_pct']:.1f}\\%",
            f"{s[f'{t}_{w}']['saturated_pct']:.1f}\\%"] for t in TASKS for w in ["human", "controller"]])


def extra_tables():
    k = load("results_knn.json")
    table("knn", "llrrr", ["Task", "Source", "Motion $R^2$ (median of 6)", "Gripper error", "Nearest distance"],
          [[NAME[t], w, f"{k[f'{t}_{w}']['motion_r2_median']:.2f}", f"{k[f'{t}_{w}']['gripper_sign_error_pct']:.1f}\\%",
            f"{k[f'{t}_{w}']['median_nearest_distance']:.2f}"] for t in TASKS for w in ["human", "controller"]])


F = {(r["variant"], r["task"]): r for r in load("results_follow.json")}


def follow_table():
    rows = []
    for t in TASKS:
        o = next(r for r in R["tests"] if r["task"] == t and r["test"].startswith("S1"))
        rows.append([NAME[t], "original, 60k steps", f"{mean(vals(t, 'h100')):.1f}", f"{mean(vals(t, 'h0')):.1f}", ci(o)])
        for v, lab in [("chunk", "8-action chunks, 60k"), ("long", "original, 200k steps")]:
            r = F[v, t]
            rows.append(["", lab, f"{r['human_mean']:.1f}", f"{r['controller_mean']:.1f}", ci(r)])
    table("follow", "llrrr", ["Task", "Learner", "Human", "Controller", "Controller $-$ human [95\\% CI]"], rows)


def phase3_tables():
    R3, X = (json.loads((P3 / f"results_{n}.json").read_text()) for n in ["phase3", "posthoc"])
    for f in ["primary", "noninf", "percontroller", "secondary", "controllers"]:
        shutil.copy(P3 / "out" / f"{f}.tex", GEN / f"p3_{f}.tex")
    for f in ["curves.pdf", "losses.pdf", "curves.png", "losses.png"]:
        shutil.copy(P3 / "out" / f, FIGS / f)
    text = (GEN / "p3_primary.tex").read_text().replace("& 0.000 \\\\", "& $<$0.001 \\\\")
    (GEN / "p3_primary.tex").write_text(text)
    arms = [("h100", "human"), ("h0", "controllers"), ("h50", "50/50 mix"), ("t0", "controllers, 180 trajectories")]
    table("p3_success", "llrrrrrr", ["Task", "Training data", "20k", "40k", "60k", "100k", "150k", "200k"],
          [[NAME[t] if a == "h100" else "", lab] + [f"{mean(v):.1f}" for v in R3["curves"][t][a].values()]
           for t in TASKS for a, lab in arms])
    table("p3_posthoc", "lrrr", ["Task", "Human, best step", "Controllers, 200k", "Controllers $-$ human [95\\% CI]"],
          [[NAME[t], f"{X[t]['best_mean']['h100']:.1f} ({X[t]['best_step']['h100'] // 1000}k)", f"{X[t]['best_mean']['h0']:.1f}",
            ci(X[t]["h0_200k_minus_h100_best"])] for t in TASKS])


def phase3_statistics():
    R3, X = (json.loads((P3 / f"results_{n}.json").read_text()) for n in ["phase3", "posthoc"])
    out = ["# Statistical analysis report", "", "Generated by `paper/make.py`. Unit: training seed, paired. Differences in percentage points.", "",
           "## Phase 3 (130 runs, 10 seeds, 9 degrees of freedom; preregistered before any run)", "",
           "Primary: change in (controller - human) gap from 60k to 200k steps, Holm over 2.", "",
           "| Task | Change [95% CI] | p | Holm p |", "|---|---|---|---|"]
    out += [f"| {NAME[r['task']]} | {ci(r)} | {r['p']:.2g} | {r['holm_p']:.2g} |" for r in R3["primary"]]
    out += ["", "Noninferiority at 200k, margin -10, one-sided, Holm over 2.", "", "| Task | Gap | Lower 95% bound | p | Holm p |", "|---|---|---|---|---|"]
    out += [f"| {NAME[r['task']]} | {r['gap']:+.1f} | {r['lower_95_one_sided']:+.1f} | {r['p']:.4f} | {r['holm_p']:.4f} |" for r in R3["noninferiority"]]
    out += ["", "Secondary and descriptive (no multiplicity correction)", "", "| Task | Comparison | Steps | Difference [95% CI] |", "|---|---|---|---|"]
    out += [f"| {NAME[r['task']]} | {r['name']} | {r['step']} | {ci(r)} |" for r in R3["secondary"]]
    out += ["", "## Exploratory (chosen after seeing Phase 3 results)", "",
            "Controllers at 200k minus human data at the step where its mean curve peaks (chosen on test states).", "",
            "| Task | Human best step | Difference [95% CI] |", "|---|---|---|"]
    out += [f"| {NAME[t]} | {X[t]['best_step']['h100']} | {ci(X[t]['h0_200k_minus_h100_best'])} |" for t in TASKS]
    out += ["", "Added after internal review.", "", "| Task | Comparison | Difference [95% CI] |", "|---|---|---|"]
    for t in TASKS:
        out += [f"| {NAME[t]} | 50/50 mix minus controllers, {int(s) // 1000}k | {ci(v)} |" for s, v in X[t]["mix_minus_controllers"].items()]
        out += [f"| {NAME[t]} | program {k}, {int(s) // 1000}k | {ci(v)} |" for s, d in X[t]["program_pairs"].items() for k, v in d.items()]
        out += [f"| {NAME[t]} | program {k} at 200k minus human best step | {ci(v)} |" for k, v in X[t]["program_200k_minus_h100_best"].items()]
        out += [f"| {NAME[t]} | every run at its own best checkpoint | {ci(X[t]['each_run_at_its_best'])} |"]
    return out


def figures():
    FIGS.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "font.family": "serif", "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.5), sharey=True)
    for ax, t in zip(axes, TASKS):
        for arms, color, marker, style, lab, dx in [
                (["h0", "h25", "h50", "h75", "h100"], BLUE, "o", "-", "human + controller (fixed total frames)", -1.2),
                (["o25", "o50", "o75", "h100"], ORANGE, "s", "--", "human part alone", 1.2)]:
            x = [100 if a == "h100" else int(a[1:]) for a in arms]
            ax.plot(x, [mean(vals(t, a)) for a in arms], style, color=color, marker=marker, ms=4, label=lab)
            for xi, a in zip(x, arms):
                ax.plot([xi + dx] * 5, vals(t, a), ".", color=color, alpha=0.35, ms=4)
        ax.set_title(NAME[t])
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xlabel("human frames (% of budget)")
        ax.set_ylim(0, 100)
    axes[0].set_ylabel("task success (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(FIGS / "ratio.pdf")
    fig.savefig(FIGS / "ratio.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.3), sharey=True)
    for ax, t in zip(axes, TASKS):
        for k, (test, color, hatch) in enumerate([("lagged", BLUE, ""), ("fixed", ORANGE, "//")]):
            v = [vals(t, "h100", test), vals(t, "fixed", test)]
            pos = [i + (k - 0.5) * 0.36 for i in range(2)]
            ax.bar(pos, [mean(x) for x in v], 0.34, color=color, hatch=hatch, edgecolor="white",
                   label=f"tested on {'current' if test == 'fixed' else 'lagged'} observations")
            for p, x in zip(pos, v):
                ax.plot([p] * 5, x, "k.", ms=3)
        ax.set_title(NAME[t])
        ax.set_xticks([0, 1], ["trained lagged", "trained current"])
        ax.set_ylim(0, 100)
    axes[0].set_ylabel("task success (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    fig.savefig(FIGS / "timing.pdf")
    fig.savefig(FIGS / "timing.png", dpi=200)
    plt.close(fig)


def statistics_report():
    out = ["# Phase 2 statistical analysis report", "",
           "Generated by `paper/make.py` from `results_phase2.json` and `runs/`. Unit: training seed (n = 5), paired by seed.",
           "Intervals: 95% t, 4 degrees of freedom. Success rates are percentages over 100 fixed test states.", "",
           "## Preregistered tests (Holm over 8)", "", "| Task | Test | Difference [95% CI] | p | Holm p |", "|---|---|---|---|---|"]
    out += [f"| {NAME[r['task']]} | {r['test']} | {ci(r)} | {r['p']:.4f} | {r['holm_p']:.4f} |" for r in R["tests"]]
    out += ["", "S1 is one-sided noninferiority with a 10-point margin: its p value is large because the observed gap is far beyond it.",
            "P1 (Square) is below 0.05 before correction and not after. An inconclusive test is not evidence of equivalence.", "",
            "## Exploratory: mixed minus human-only (added after the preregistered results were seen)", "",
            "| Task | Human share | Mixed | Human only | Difference [95% CI] | p (unadjusted) |", "|---|---|---|---|---|---|"]
    out += [f"| {NAME[r['task']]} | {r['human_share']}% | {r['mixed_mean']:.1f} | {r['human_only_mean']:.1f} | {ci(r)} | {r['p_unadjusted']:.4f} |"
            for r in R["controls_exploratory"]]
    ps = sorted(r["p_unadjusted"] for r in R["controls_exploratory"])
    adj, worst = [], 0.0
    for i, p in enumerate(ps):
        worst = max(worst, min(1.0, (len(ps) - i) * p))
        adj.append(worst)
    tail = ["", "## Follow-ups (second preregistration addendum, written before these 40 runs)", "",
            "Controller minus human, no multiplicity correction.", "",
            "| Variant | Task | Human | Controller | Difference [95% CI] | Reading | Change in gap from 60k, 200k/chunk (exploratory) |",
            "|---|---|---|---|---|---|---|"]
    tail += [f"| {r['variant']} | {NAME[r['task']]} | {r['human_mean']:.1f} | {r['controller_mean']:.1f} | {ci(r)} | {r['verdict']} | {ci(r['gap_change'])} |"
             for r in F.values()]
    out += ["", f"All six point estimates are negative. A Holm correction applied to these six alone leaves {sum(a < 0.05 for a in adj)} below 0.05.", "",
            "## Assumptions and limits", "",
            "- Five seeds give little power and no useful check of normality; intervals are wide.",
            "- Seeds vary training randomness and which demonstrations are drawn. They do not vary the controller: there is one per task.",
            "- The 100 test states are shared by all arms, so intervals do not describe variation across test sets or tasks.",
            "- No power analysis was done.", ""]
    out[out.index("## Assumptions and limits"):0] = tail[1:] + [""]
    (P3 / "STATISTICS.md").write_text("\n".join(phase3_statistics() + [""] + ["#" + x if x.startswith("#") else x for x in out]))


def compile_all():
    for f in ["neurips_2026.sty"]:
        shutil.copy(HERE / "neurips_style" / f, HERE / f) if (HERE / "neurips_style" / f).exists() else None
    for doc in ["workshop", "anonymous", "report", "supplement", "poster"]:
        if (HERE / f"{doc}.tex").exists():
            bib.write({"anonymous": "workshop"}.get(doc, doc), HERE)
            r = subprocess.run(["tectonic", "--keep-logs", f"{doc}.tex"], cwd=HERE, capture_output=True, text=True)
            print(doc, "ok" if r.returncode == 0 else "FAILED\n" + r.stderr[-2000:])
            log = (HERE / f"{doc}.log").read_text(errors="replace") if (HERE / f"{doc}.log").exists() else ""
            for line in log.splitlines():
                if "Output written" in line or "undefined" in line.lower() and "Warning" in line or line.startswith("Overfull \\hbox"):
                    print("   ", line[:150])


if __name__ == "__main__":
    tables()
    extra_tables()
    follow_table()
    figures()
    phase3_tables()
    statistics_report()
    compile_all()
