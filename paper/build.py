"""Builds every manuscript from ../growth/results*.json.  `python3 build.py` writes HTML/TeX and, with Chrome, PDFs."""
import html
import json
import math
import re
import statistics
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
GROWTH = HERE.parent / "growth"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def load(name):
    return json.loads((GROWTH / name).read_text())


# ---------- statistics ----------
def ci(x):
    m, h = statistics.mean(x), 2.262 * statistics.stdev(x) / len(x) ** 0.5  # t, 9 degrees of freedom
    assert len(x) == 10
    return m, m - h, m + h


class Study:
    def __init__(self, rows, key=lambda r: r["arm"]):
        self.g = {(key(r), r["seed"]): r for r in rows}
        self.seeds = sorted({r["seed"] for r in rows})

    def vals(self, arm, k="held_out"):
        return [100 * self.g[arm, s]["final"][k] for s in self.seeds]

    def m(self, arm, k="held_out"):
        return statistics.mean(self.vals(arm, k))

    def f(self, arm, k="held_out"):
        return f"{self.m(arm, k):.1f}"

    def pm(self, arm, k="held_out"):
        return f"{self.m(arm, k):.1f} ± {statistics.stdev(self.vals(arm, k)):.1f}"

    def dci(self, a, b, k="held_out"):
        return ci([p - q for p, q in zip(self.vals(a, k), self.vals(b, k))])

    def d(self, a, b, k="held_out"):
        m, lo, hi = self.dci(a, b, k)
        return f"{m:+.1f} [{lo:+.1f}, {hi:+.1f}]"


N = Study(load("results2.json") + load("results3.json"))
S = Study(load("results4.json"), key=lambda r: f"{r['kind']}_{r['rate']}")
B = Study(load("results_ball.json"))
W = Study(load("results_world.json"))
FOLLOW = load("results_followup.json")
FN, FB, FW = (Study([r for r in FOLLOW if r["part"] == p]) for p in ("nav", "ball", "world"))
FEED = load("results_feedback.json")
F = Study(FEED)
NUDGE = Study(load("results_nudge.json"), key=lambda r: r["nudge"])
M = Study(load("results_models.json"))
GEN = load("results_generator.json")
FIRST, LONG = load("results.json")["summary"], load("results_long.json")["summary"]
MODELS = ["claude-sonnet-5-6", "claude-opus-5-6"]
VOL = Study(load("results_volume.json"))
FAC_ROWS = load("results_factorial.json")
FAC = {(r["rule"], r["source"], r["seed"]): r for r in FAC_ROWS}
FSEEDS = range(600, 610)
SOURCES = {"random": "Random", "maps": "Model map layouts", "sonnet_programs": "Sonnet 5.6 programs", "opus_programs": "Opus 5.6 programs"}


def fac(rule, source, k="held_out"):
    return [100 * FAC[rule, source, s]["final"][k] for s in FSEEDS]


def fmt(c):
    return f"{c[0]:+.1f} [{c[1]:+.1f}, {c[2]:+.1f}]"


def minus(a, b):
    return [x - y for x, y in zip(a, b)]


def mean_of(lists):
    return [statistics.mean(v) for v in zip(*lists)]


X1 = minus(mean_of([fac("relabel", s) for s in SOURCES]), mean_of([fac("verified", s) for s in SOURCES]))
INTER = {s: minus(minus(fac("relabel", s), fac("relabel", "random")), minus(fac("verified", s), fac("verified", "random"))) for s in SOURCES if s != "random"}
WORST = mean_of([fac(r, "random") for r in ("verified", "relabel")])
WORST = minus(WORST, mean_of([fac(r, "sonnet_programs") for r in ("verified", "relabel")]))
X2 = minus(X1, WORST)


def t_tail(t, df=9):
    """One-sided upper tail of Student's t, by Simpson integration."""
    c = math.gamma((df + 1) / 2) / math.gamma(df / 2) / math.sqrt(df * math.pi)
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    n, a = 2000, abs(t)
    area = (f(0) + f(a) + sum((4 if i % 2 else 2) * f(a * i / n) for i in range(1, n))) * a / n / 3
    return max(0.0, 0.5 - area) if t >= 0 else min(1.0, 0.5 + area)


def stat(x):
    return statistics.mean(x) / (statistics.stdev(x) / len(x) ** 0.5)


def two(x):
    return 2 * t_tail(abs(stat(x)))


def noninferior(x, margin):
    return t_tail(stat([v + margin for v in x]))


def diff(study, a, b, k="held_out"):
    return minus(study.vals(a, k), study.vals(b, k))


def holm_table():
    hand = gen_by_seed
    tests = {
        "H2 self-generated noninferior to planner": noninferior(diff(N, "mix_0.0", "mix_1.0"), 5),
        "H3 verification and loop cutting help": two(diff(N, "fp_0.0", "raw_fp_0.0")),
        "H4 failure-targeted maps help (controlled)": two(diff(N, "targeted_fixed", "fp_0.0")),
        "H5 far-goal errors differ from random": two(diff(S, "far_0.25", "random_0.25")),
        "H6 rounds beat one static batch": two(diff(B, "random", "static", "in_range")),
        "H8 fresh beats fixed wall pool": two(diff(W, "fresh_random", "static_random")),
        "H9 Sonnet 5.5 maps beat random": two(diff(W, "static_llm", "static_random")),
        "H7b adaptive differs (ball)": min(1.0, 2 * min(two(diff(FB, a, "random", "in_range")) for a in ("failure", "difficulty"))),
        "H10b adaptive differs (open world)": min(1.0, 2 * min(two(diff(FW, a, "random")) for a in ("failure", "difficulty"))),
        "R1 relabeling beats successes only": two(diff(FN, "hindsight", "verified")),
        "R2 relabeling noninferior to planner": noninferior(diff(FN, "hindsight", "planner"), 5),
        "V1 same, matched data volume": two(diff(VOL, "hindsight", "verified")),
        "V2 noninferior to planner, matched": noninferior(diff(VOL, "hindsight", "planner"), 5),
        "X1 relabeling beats, over four sources": two(X1),
        "X2 labeling effect exceeds source gap": two(X2),
        "F1 landing beats pass/fail": two(diff(F, "landing_0", "passfail", "in_range")),
        "F2 landing > short/long > pass/fail": max(two(diff(F, "landing_0", "direction", "in_range")), two(diff(F, "direction", "passfail", "in_range"))),
        "F3 shortfall at 400 attempts": two([100 * (F.g["landing_0", s]["curve"][2] - F.g["passfail", s]["curve"][2]) for s in F.seeds]),
        "F4 noisy landing differs from pass/fail": two(diff(F, "landing_0.3", "passfail", "in_range")),
        "G1 Opus 5.6 maps beat random": two(diff(M, MODELS[1], "random")),
        "G2 Opus 5.6 maps beat Sonnet 5.5": two(diff(M, MODELS[1], "claude-sonnet-5-5")),
        "K2 Sonnet programs noninferior (2 points)": noninferior(minus(*hand(MODELS[0])), 2),
        "K2 Opus programs noninferior (2 points)": noninferior(minus(*hand(MODELS[1])), 2),
    }
    order = sorted(tests, key=tests.get)
    adjusted, running = {}, 0.0
    for i, name in enumerate(order):
        running = max(running, min(1.0, (len(tests) - i) * tests[name]))
        adjusted[name] = running
    return [(name, tests[name], adjusted[name]) for name in tests]


def holm(name):
    return next(a for n, _, a in holm_table() if n.startswith(name))


NEUTRAL = {(r["rule"], r["source"], r["seed"]): r["neutral"] for r in load("results_neutral.json")}
NSETS = {"rooms": "Room layouts", "mazes": "Carved mazes"}


def neu(rule, source, k):
    return [100 * NEUTRAL[rule, source, s][k] for s in FSEEDS]


def ngap(rule, source, k):
    return fmt(ci(minus(neu(rule, source, k), neu(rule, "random", k))))


def ninter(source, k):
    return fmt(ci(minus(minus(neu("relabel", source, k), neu("relabel", "random", k)), minus(neu("verified", source, k), neu("verified", "random", k)))))


PGAPS = [statistics.mean(minus(neu("relabel", s, k), neu("relabel", "random", k))) for k in NSETS for s in ("sonnet_programs", "opus_programs")]


def neutral_table():
    return table("Test mazes that no training source produced (success %; gap is source minus random; exploratory except the interaction).",
                 ["Test set, source", "Successes only", "With relabeling", "Gap, successes only", "Gap, relabeling", "Interaction"],
                 [[f"{kn}, {label}"] + [f"{statistics.mean(neu(r, s, k)):.1f}" for r in ("verified", "relabel")] +
                  ([ngap("verified", s, k), ngap("relabel", s, k), ninter(s, k)] if s != "random" else ["", "", ""])
                  for k, kn in NSETS.items() for s, label in SOURCES.items()])


def program_interaction(source):
    """Each program serves two seeds (i and i+5): average the pair, 4 degrees of freedom."""
    x = INTER[source]
    pairs = [(x[i] + x[i + 5]) / 2 for i in range(5)]
    m, h = statistics.mean(pairs), 2.776 * statistics.stdev(pairs) / 5 ** 0.5
    return f"{m:+.1f} [{m - h:+.1f}, {m + h:+.1f}]"


def factorial_table():
    return table("Maze, label rule by environment source: held-out success (%), matched data volume, 10 seeds.",
                 ["Source", "Successes only", "With relabeling", "Interaction vs random"],
                 [[label] + [f"{statistics.mean(fac(r, s)):.1f}" for r in ("verified", "relabel")] + [fmt(ci(INTER[s])) if s in INTER else "reference"]
                  for s, label in SOURCES.items()])
TV = statistics.mean(r["tv"] for r in FOLLOW if r["tv"])


def gen_by_seed(model, k="held_out"):
    """Mean over that model's programs, per seed."""
    files = [p["file"] for p in GEN["programs"] if p["model"] == model and p["works"]]
    g = {(r["source"], r["seed"]): 100 * r["final"][k] for r in GEN["runs"]}
    seeds = sorted({r["seed"] for r in GEN["runs"]})
    return [statistics.mean(g[f, s] for f in files) for s in seeds], [g["hand_written", s] for s in seeds]


def gen_dci(model, k="held_out"):
    a, b = gen_by_seed(model, k)
    return ci([p - q for p, q in zip(a, b)])


def gen_d(model, k="held_out"):
    m, lo, hi = gen_dci(model, k)
    return f"{m:+.1f} [{lo:+.1f}, {hi:+.1f}]"


def gen_cost(model):
    return statistics.mean(p["cost_usd"] for p in GEN["programs"] if p["model"] == model)


WORKING = sum(p["works"] for p in GEN["programs"])
MAPS = {m: load(f"maps_{m}.json") for m in MODELS}


def short(model):
    return {"claude-sonnet-5-5": "Sonnet 5.5", "claude-sonnet-5-6": "Sonnet 5.6", "claude-opus-5-6": "Opus 5.6"}[model]


# ---------- references ----------
A = "https://arxiv.org/abs/"
REFS = {
    "hays": ("Hays, Jacobs, Prince, Salas. Flight simulator training effectiveness: a meta-analysis. Military Psychology 4(2), 1992. (Citation confirmed by search; full text not read.)", "https://ntrs.nasa.gov/citations/19940007058"),
    "pfd": ("Richter, Vineet, Roth, Koltun. Playing for Data: Ground Truth from Computer Games. ECCV 2016.", A + "1608.02192"),
    "kinect": ("Shotton et al. Real-Time Human Pose Recognition in Parts from Single Depth Images. CVPR 2011.", "https://people.cs.pitt.edu/~chang/231/y17/PoseRecognition.pdf"),
    "flownet": ("Dosovitskiy et al. FlowNet: Learning Optical Flow With Convolutional Networks. ICCV 2015.", "https://openaccess.thecvf.com/content_iccv_2015/html/Dosovitskiy_FlowNet_Learning_Optical_ICCV_2015_paper.html"),
    "dr": ("Tobin et al. Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World. 2017.", A + "1703.06907"),
    "alpha": ("Silver et al. Mastering Chess and Shogi by Self-Play with a General Reinforcement Learning Algorithm. 2017.", A + "1712.01815"),
    "dactyl": ("OpenAI, Andrychowicz et al. Learning Dexterous In-Hand Manipulation. 2018.", A + "1808.00177"),
    "rubik": ("OpenAI et al. Solving Rubik's Cube with a Robot Hand. 2019.", A + "1910.07113"),
    "fake": ("Wood et al. Fake It Till You Make It: Face Analysis in the Wild Using Synthetic Data Alone. ICCV 2021.", A + "2109.15102"),
    "thor": ("Kolve et al. AI2-THOR: An Interactive 3D Environment for Visual AI. 2017.", A + "1712.05474"),
    "mimic": ("Mandlekar et al. MimicGen: A Data Generation System for Scalable Robot Learning using Human Demonstrations. CoRL 2023.", "https://proceedings.mlr.press/v229/mandlekar23a.html"),
    "casa": ("Nasiriany et al. RoboCasa: Large-Scale Simulation of Everyday Tasks for Generalist Robots. 2024.", A + "2406.02523"),
    "casa365": ("Nasiriany et al. RoboCasa365: A Large-Scale Simulation Framework for Training and Benchmarking Generalist Robots. ICLR 2026.", A + "2603.04356"),
    "isaac": ("Mittal et al. Isaac Lab: A GPU-Accelerated Simulation Framework for Multi-Modal Robot Learning. 2025.", A + "2511.04831"),
    "cosmos": ("NVIDIA. Cosmos World Foundation Model Platform for Physical AI. 2025.", A + "2501.03575"),
    "cpolicy": ("Cosmos Policy: fine-tuning video world models for control. 2026.", A + "2601.16163"),
    "dreamgen": ("Jang et al. DreamGen: Unlocking Generalization in Robot Learning through Video World Models. 2025.", A + "2505.12705"),
    "dreamitate": ("Liang et al. Dreamitate: Real-World Visuomotor Policy Learning via Video Generation. 2024.", A + "2406.16862"),
    "genie": ("Parker-Holder and Fruchter. Genie 3: A new frontier for world models. Google DeepMind, 2025.", "https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/"),
    "anthropic": ("Anthropic. Introducing Claude Opus 5.6 and Claude Sonnet 5.6. December 21, 2026.", "https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6"),
    "changelog": ("Anthropic. Claude changelog, entries of December 21, 2026.", "https://claude.com/changelog"),
    "openai": ("OpenAI. The next generation of game development. December 21, 2026.", "https://openai.com/index/next-generation-game-development/"),
    "libero": ("Liu et al. LIBERO: Benchmarking Knowledge Transfer for Lifelong Robot Learning. 2023.", A + "2306.03310"),
    "oxe": ("Open X-Embodiment Collaboration. Open X-Embodiment: Robotic Learning Datasets and RT-X Models. 2023.", A + "2310.08864"),
    "diffpol": ("Chi et al. Diffusion Policy: Visuomotor Policy Learning via Action Diffusion. 2023.", A + "2303.04137"),
    "umi": ("Chi et al. Universal Manipulation Interface. 2024.", A + "2402.10329"),
    "egomimic": ("Kareer et al. EgoMimic: Scaling Imitation Learning via Egocentric Video. 2024.", A + "2410.24221"),
    "gen2act": ("Bharadhwaj et al. Gen2Act: Human Video Generation in Novel Scenarios enables Generalizable Robot Manipulation. 2024.", A + "2409.16283"),
    "egoengine": ("Liu et al. EgoEngine: From Egocentric Human Videos to High-Fidelity Dexterous Robot Demonstrations. 2026.", A + "2606.12604"),
    "wh0": ("Chen et al. Wh0: Generative World Models as Scalable Sources of Egocentric Human Hand Manipulation Data. 2026.", A + "2606.22136"),
    "star": ("Zelikman et al. STaR: Bootstrapping Reasoning With Reasoning. 2022.", A + "2203.14465"),
    "rest": ("Gulcehre et al. Reinforced Self-Training (ReST) for Language Modeling. 2023.", A + "2308.08998"),
    "collapse": ("Shumailov et al. AI models collapse when trained on recursively generated data. Nature 631, 2024.", "https://www.nature.com/articles/s41586-024-07566-y"),
    "her": ("Andrychowicz et al. Hindsight Experience Replay. 2017.", A + "1707.01495"),
    "gcsl": ("Ghosh et al. Learning to Reach Goals via Iterated Supervised Learning. 2019.", A + "1912.06088"),
    "tossing": ("Zeng et al. TossingBot: Learning to Throw Arbitrary Objects with Residual Physics. 2019.", A + "1903.11239"),
    "paired": ("Dennis et al. Emergent Complexity and Zero-shot Transfer via Unsupervised Environment Design. 2020.", A + "2012.02096"),
    "plr": ("Jiang et al. Prioritized Level Replay. 2020.", A + "2010.03934"),
    "holodeck": ("Yang et al. Holodeck: Language Guided Generation of 3D Embodied AI Environments. CVPR 2024.", A + "2312.09067"),
    "eureka": ("Ma et al. Eureka: Human-Level Reward Design via Coding Large Language Models. ICLR 2024.", A + "2310.12931"),
    "robogen": ("Wang et al. RoboGen: Towards Unleashing Infinite Data for Automated Robot Learning via Generative Simulation. 2023.", A + "2311.01455"),
    "intervengen": ("Hoque et al. IntervenGen: Interventional Data Generation for Robust and Data-Efficient Robot Imitation Learning. 2024.", A + "2405.01472"),
    "f4r": ("Yu et al. F4R: Failure-Driven Recognition, Reconstruction, Refinement, and Redeployment for Continual Robot Self-Improvement. 2026.", A + "2609.35575"),
    "failgen": ("Santhosh, Sathe, Jhunjhunwala. FailureGen: Scalable Robot Failure Data Generation with World Models. 2026.", A + "2611.22367"),
    "curewm": ("Xu et al. World Models Dream of Success: Diagnosing and Repairing Failure Insensitivity in Robot World Models. 2026.", A + "2610.09134"),
    "neurobot": ("Xu et al. NeuRobot: Self-Discovery-Driven Policy Evolution for Robot Manipulation. 2026.", A + "2612.10197"),
    "critic": ("Luo et al. CriticHack: Evaluating Visual Rewards Under Robot Policy Optimization. 2026.", A + "2610.02527"),
    "loop": ("Jia et al. LoopEngine: Recursive Self-Improvement of Generalist Robot Policies from Deployment Rollouts. 2026.", A + "2612.06147"),
    "veritas": ("Zhang and Shah. Visual Verification Enables Inference-time Steering and Autonomous Policy Improvement. 2026.", A + "2606.18247"),
    "figure": ("Figure. Introducing Index. August 25, 2026 (company statement).", "https://figure.ai/news/introducing-index"),
    "mittr": ("MIT Technology Review. Humanoid robot training data and gig work. April 1, 2026.", "https://www.technologyreview.com/2026/04/01/1134863/humanoid-data-training-gig-economy-2026-breakthrough-technology/"),
    "hmd": ("Human Motion Data. Listed inventory and prices, November 2026 (seller's own page).", "https://humanmotiondata.com/"),
    "rcenter": ("Robotics Center. Marketplace listings, undated (seller's own page).", "https://www.roboticscenter.ai/marketplace"),
    "cosmoscard": ("NVIDIA. Cosmos-Predict2.5-2B model card.", "https://huggingface.co/nvidia/Cosmos-Predict2.5-2B"),
    "lambda": ("Lambda. GPU list prices, read December 21, 2026.", "https://lambda.com/pricing"),
    "eysenbach": ("Eysenbach et al. Imitating Past Successes can be Very Suboptimal. 2022.", A + "2206.03378"),
    "dagger": ("Ross, Gordon, Bagnell. A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning. 2010.", A + "1011.0686"),
    "lfh": ("Xu et al. Learning from Hindsight for VLA Reinforcement Learning. 2026.", A + "2607.09042"),
    "sera": ("Li et al. Old Experience, New Lessons: Relabeling Autonomous Robot Rollouts in Interactive Imitation Learning. 2026.", A + "2611.24273"),
    "reguide": ("Lin et al. ReGuide: From Test-Time Guidance to Self-Improving Diffusion Policies. 2026.", A + "2606.28939"),
    "tos": ("Take-Two Interactive. Terms of Service, last updated February 28, 2025.", "https://www.take2games.com/legal/en-US/"),
}

# ---------- content blocks ----------
P = lambda t: ("p", t)
H = lambda t: ("h", t)
H2 = lambda t: ("h2", t)
PRE = lambda t: ("pre", t)
FIG = lambda k: ("fig", k)


def table(caption, head, rows):
    return ("table", (caption, head, rows))


def arm_table(caption, study, arms, sets, names=str):
    return table(caption, ["Arm"] + list(sets.values()),
                 [[str(names(a)).replace("_", " ")] + [study.pm(a, k) for k in sets] for a in arms])


NAVSETS = {"held_out": "Held out", "larger_map": "Larger", "more_obstacles": "30% walls"}
BALLSETS = {"in_range": "In range", "farther": "Farther", "windier": "Windier"}
WORLDSETS = {"held_out": "Held out", "larger_busier": "Larger, busier"}

# ---------- figures ----------
C = ["#1f6fb2", "#e69500", "#c0392b", "#2e8b57", "#7b4fa3", "#555555"]


def forest_rows():
    hw = "vs hand-written random"
    rows = [("Label extraction", "Relabel vs successes only, matched data (maze)", VOL.dci("hindsight", "verified")),
            ("", "Relabel vs planner data, matched data (maze)", VOL.dci("hindsight", "planner")),
            ("", "Relabel vs successes only, four sources (maze)", ci(X1)),
            ("", "Landing label vs pass/fail (ball)", F.dci("landing_0", "passfail", "in_range")),
            ("", "Noisy landing (0.3 m) vs pass/fail (ball)", F.dci("landing_0.3", "passfail", "in_range")),
            ("AI-written environments", "Sonnet 5.6 maps vs random maps", M.dci("claude-sonnet-5-6", "random")),
            ("", "Opus 5.6 maps vs random maps", M.dci("claude-opus-5-6", "random")),
            ("", f"Sonnet 5.6 generators {hw}", gen_dci("claude-sonnet-5-6")),
            ("", f"Opus 5.6 generators {hw}", gen_dci("claude-opus-5-6")),
            ("Adaptive selection", "Failure-driven vs random (world)", FW.dci("failure", "random")),
            ("", "Difficulty-targeted vs random (world)", FW.dci("difficulty", "random")),
            ("", "Failure-driven vs random (ball)", FB.dci("failure", "random", "in_range")),
            ("", "Difficulty-targeted vs random (ball)", FB.dci("difficulty", "random", "in_range"))]
    return rows


def forest():
    rows = forest_rows()
    lo, hi = -10, 10
    X = lambda v: 270 + 330 * (v - lo) / (hi - lo)
    out = [f'<svg viewBox="0 0 620 {len(rows) * 19 + 45}" font-size="10" font-family="serif">']
    for t in range(lo, hi + 1, 2):
        out.append(f'<path d="M{X(t)} 8V{len(rows) * 19 + 8}" stroke="{"#000" if t == 0 else "#ddd"}"/><text x="{X(t) - 5}" y="{len(rows) * 19 + 21}">{t:+d}</text>')
    color = -1
    for i, (group, name, (m, a, b)) in enumerate(rows):
        color += bool(group)
        y = 17 + i * 19
        assert lo <= a and b <= hi, (name, a, b)
        out.append(f'<text x="2" y="{y + 3}" fill="{C[color]}">{name}</text>'
                   f'<path d="M{X(a)} {y}H{X(b)}" stroke="{C[color]}" stroke-width="2"/><circle cx="{X(m)}" cy="{y}" r="3.5" fill="{C[color]}"/>')
    out.append(f'<text x="300" y="{len(rows) * 19 + 38}">paired difference in success, points (95% interval)</text></svg>')
    return "".join(out)


def lines(series, xlabel, ylabel="success (%)"):
    top = max(x for _, pts in series for x, _ in pts)
    X = lambda v: 50 + 320 * v / top
    Y = lambda v: 190 - 1.8 * v
    out = ['<svg viewBox="0 0 620 228" font-size="10" font-family="serif">',
           f'<text x="12" y="140" transform="rotate(-90 12 140)">{ylabel}</text><text x="170" y="224">{xlabel}</text>']
    for t in range(0, 101, 20):
        out.append(f'<path d="M50 {Y(t)}H370" stroke="#ddd"/><text x="22" y="{Y(t) + 3}">{t}</text>')
    for i in range(5):
        out.append(f'<text x="{X(top * i / 4) - 6}" y="206">{top * i / 4:g}</text>')
    for n, (name, pts) in enumerate(series):
        col, dash = C[n % 6], ' stroke-dasharray="5 3"' if n >= 6 else ""
        out.append(f'<polyline fill="none" stroke="{col}" stroke-width="1.6"{dash} points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts) + '"/>')
        out.append(f'<path d="M385 {24 + 17 * n}h22" stroke="{col}" stroke-width="3"{dash}/><text x="413" y="{27 + 17 * n}">{name}</text>')
    return "".join(out) + "</svg>"


def curves(rows, arms, names=lambda a: a):
    out = []
    for a in arms:
        g = [r for r in rows if r["arm"] == a]
        out.append((names(a).replace("_", " "), [(i, 100 * statistics.mean(r["curve"][i] for r in g)) for i in range(len(g[0]["curve"]))]))
    return out


FP, MIX = [0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 1.0], [0.0, 0.25, 0.5, 0.75, 1.0]
BALL_ARMS = ["seed_only", "static", "random", "curriculum", "failure", "difficulty", "made_only", "oracle", "hybrid"]
WORLD_ARMS = ["seed_only", "static_random", "static_llm", "fresh_random", "curriculum", "failure", "difficulty", "planner", "hybrid"]
FEED_ARMS = ["landing_0", "landing_0.1", "landing_0.3", "landing_1", "direction", "passfail", "oracle"]

FIGS = {
    "forest": ("What moved success and what did not. Each row is a paired comparison within one testbed (10 seeds); rows from different testbeds are not on a common scale of difficulty.", forest),
    "noise": ("Held-out maze success against verifier error rate (study 2).",
              lambda: lines([("False accepts", [(v, N.m(f"fp_{v}")) for v in FP]),
                             ("False rejects", [(0.0, N.m("fp_0.0"))] + [(v, N.m(f"fn_{v}")) for v in (0.25, 0.5, 0.9)]),
                             ("False accepts, no loop cutting", [(v, N.m(f"raw_fp_{v}")) for v in (0.0, 0.1, 0.5, 1.0)])], "error rate")),
    "mix": ("Maze success against planner share of a fixed amount of added data (study 2).",
            lambda: lines([(n, [(v, N.m(f"mix_{v}", k)) for v in MIX]) for k, n in NAVSETS.items()], "planner share")),
    "feedback": ("Basketball in-range success by round under each feedback level (study 4).",
                 lambda: lines(curves(FEED, FEED_ARMS), "round (200 attempts each)")),
    "ball": ("Basketball in-range success by round, all arms (study 3A).",
             lambda: lines(curves(load("results_ball.json"), BALL_ARMS), "round")),
    "world": ("Open-world held-out success by round, all arms (study 3B).",
              lambda: lines(curves(load("results_world.json"), WORLD_ARMS), "round")),
}

# ---------- shared text ----------
HINDSIGHT = f"relabeling failed attempts raised held-out success by {FN.d('hindsight', 'verified')} points over keeping only successes, and by {FN.d('hindsight', 'planner')} over planner demonstrations"

ABSTRACT = (f"AI models can now write simulators and environments, which suggests training robots in worlds that no person recorded or engineered. In small 2D testbeds we ask what such worlds are worth, given how attempts are turned into training data. In a maze we crossed two labeling rules (keep successes; also relabel failures with where they ended) with four sources of training mazes. Relabeling added {fmt(ci(X1))} points averaged over sources, at data volume matched within each source. With successes only, policies trained in mazes from Claude-written programs trailed random-trained ones on random test mazes, but showed no clear difference on two test sets that no source produced. With relabeling they beat random-trained policies on those sets by {min(PGAPS):.1f} to {max(PGAPS):.1f} points. The interaction was not preregistered when first seen and its neutral-test check was partly supported. Relabeling is established; the tasks are toys; nothing involves video, people or robots.")

ALGORITHM = """Algorithm 1: generate, attempt, label, retrain
  data <- small set of seed demonstrations; train policy
  for round in 1..R:
      for scenario in SOURCE(round, outcomes so far):   # random | model-written | adaptive
          trajectory <- roll out policy in scenario
          (inputs, actions) <- LABEL(trajectory)         # pass/fail filter | relabel with achieved outcome
          data <- data + (inputs, actions)
      train policy on data
  evaluate on held-out scenarios"""

VERDICTS = [
    ("H1 verifier errors degrade gradually (study 2)", "Partly: false-reject prediction failed"),
    ("H2 self-generated noninferior to planner, successes only", "Not supported"),
    ("H3 verification and loop cutting help", "Supported (confounded with data volume)"),
    ("H4 failure-targeted maps help", "Not established after wall-count control"),
    ("H5 concentrated errors differ from random", "Inconclusive: arms added unequal bad data"),
    ("H6 rounds beat one static batch (ball)", "In range only; negligible size"),
    ("H7, H10 adaptive scenarios help (weak sampler)", "Inconclusive: sampler too close to random"),
    ("H8 fresh random beats fixed wall pool", "Not supported"),
    ("H9 Sonnet 5.5 maps beat random maps", "Not supported"),
    ("H7b, H10b adaptive help (sharp sampler)", "Not supported; worse in basketball"),
    ("R1 relabeling beats successes only (maze)", "Supported"),
    ("R2 relabeling noninferior to planner (maze)", "Supported held out and larger; not shown at 30% walls"),
    ("F1 landing labels beat pass/fail", "Supported (replication)"),
    ("F2 landing > short/long > pass/fail", "Not supported: short/long was worst"),
    ("F3 pass/fail shortfall larger at 400 attempts", "Supported unadjusted only"),
    ("F4 noisy landing (0.3 m) beats pass/fail", "Not supported: worse, unadjusted"),
    ("G1 Opus 5.6 maps beat random maps", "Not supported"),
    ("G2 Opus 5.6 maps beat Sonnet 5.5 maps", "Not supported"),
    ("K1 at least 8 of 10 generators work first time", f"Supported ({WORKING} of 10)"),
    ("K2 generators within 2 points of hand-written", "Not supported for either model"),
    ("V1, V2 relabeling result holds at matched data volume", "Supported"),
    ("X1 relabeling helps across four sources (maze)", "Supported"),
    ("X2 labeling effect exceeds largest source gap", "Not established"),
    ("X3 interaction survives neutral tests", "Partly: 3 of 4 intervals above zero"),
]
VERDICT_TABLE = table("Preregistered hypotheses and outcomes (local preregistration files).", ["Hypothesis", "Outcome"], [list(v) for v in VERDICTS])

DISCLOSURE = "The author proposed the thesis and research directions and supplied a draft report. An AI system (Claude, Anthropic, including Claude Sonnet 5.6) designed the experiments, wrote and ran the code, analyzed results, searched and summarized literature, drafted this text and simulated its peer review. Claude models also wrote the model-authored maps and generator programs that are objects of study. Anthropic therefore both makes the drafting system and makes two of the models evaluated. No person has yet verified the code, numbers or citations."

# ---------- workshop paper ----------
WORKSHOP = [
    H("Abstract"), P(ABSTRACT),
    H("1  Introduction"),
    P("Robot learning is increasingly data-hungry, and demonstrations require people, hardware and places [@egomimic] [@oxe]. Generated experience is an alternative, and new tools make it look close: on December 21, 2026, OpenAI showed a restricted model building editable, interactive 3D game worlds [@openai], and Anthropic reported stronger 3D and spatial ability in two new models [@anthropic]. Neither shows that such worlds train real robots. A pipeline from instruction to robot data has several links: build the world, choose scenarios, attempt the task, label the attempt and train. We ask which of these links matters in settings small enough to check exhaustively."),
    P("Contributions, all at toy scale: (1) a label-rule by environment-source factorial in one maze, with a check on neutral test sets, suggesting that model-written worlds gain more from relabeling than random ones; (2) a test of model-written scenario generators, counting first-run success, validity, cost and downstream value; (3) negative results for adaptive selection and newer-model maps; (4) open code, results and failures. We do not claim relabeling, self-training or generated environments as new."),
    H("2  Related work"),
    P("Relabeling an attempt with what it achieved is established [@her] [@gcsl], and landing-point labels have trained real throwing [@tossing]. Self-training on filtered samples is common [@star] [@rest], and unfiltered recursion can degrade models [@collapse]. Environments can be chosen adaptively [@paired] [@plr] or generated with language models, including scenes [@holodeck], rewards [@eureka] and whole task pipelines [@robogen]. MimicGen and RoboCasa expand human demonstrations in simulation [@mimic] [@casa365]. Video models generate robot or human demonstrations [@dreamgen] [@gen2act] [@wh0]. Failure-driven data generation exists [@intervengen] [@f4r] [@failgen], and verifier quality shapes outcomes [@neurobot] [@critic]. Outcome-conditioned imitation has known limits [@eysenbach], and expert relabeling of visited states is classic [@dagger]. Robot work has compared relabeling, correction and success filtering [@lfh] [@sera] [@reguide]."),
    H("3  Method"),
    PRE(ALGORITHM),
    P("Maze navigation. A policy (one hidden layer, 32 units) moves on a 12x12 grid with 20% walls, seeing a 5x5 window, goal direction and coarse distance, and its last action. It starts from 30 shortest-path demonstrations; 12 rounds of 300 attempts and 15,000 gradient steps. Loops are cut from kept trajectories. Relabeling sets the goal of a failed attempt to the cell where it ended and recomputes inputs."),
    P("Basketball. A 2D projectile with drag and wind, fixed release angle; a 24-unit network chooses launch speed. 20 oracle shots, then 10 rounds of 200 noisy attempts and 8,000 steps. A landing label pairs the achieved distance with the speed used."),
    P("Open world. 12x12 maps with up to eight randomly moving agents and sensor noise; 30 planner demonstrations, 10 rounds of 300 attempts, 12,000 steps. The planner sees the whole map without noise. The harder test uses 18x18, twelve agents."),
    P("Environment sources. Map pools are 60 wall layouts per model, or 60 random ones, with start, goal and agents redrawn each attempt (open world, about 55% success, so not comparable with maze numbers). Generator programs are complete scenario samplers written by a model from a plain-language task; we ran them in the open world, and, using only walls, start and goal, in the maze factorial. The sets named H, R, F, V, X, G and K in Table 2 are the hypotheses of successive studies; files are in the repository."),
    H("4  Experimental setup"),
    P(f"Arms are compared on test scenarios never used in training, by paired differences over 10 seeds with 95% t intervals. Hypotheses were written to local files before each confirmatory study; none was registered with a third party, and follow-ups motivated by earlier results say so. Holm correction is applied to the primary tests (Section 7); no power analysis. Model-written maps and programs were requested at low effort with one attempt each and no repair; {WORKING} programs ran in a sandbox without network or write access, after inspection."),
    H("5  Results"),
    FIG("forest"),
    H2("5.1  Labeling failed attempts, at matched data volume"),
    P(f"Relabeled data first beat successes only by {FN.d('hindsight', 'verified')}, with more training examples. Giving every arm the same number of new examples per round left {VOL.d('hindsight', 'verified')} over successes only and {VOL.d('hindsight', 'planner')} over planner data (at 30% walls {VOL.d('hindsight', 'planner', 'more_obstacles')}). The arms still differ in which states and goals they cover."),
    H2("5.2  Labeling rule by environment source"),
    factorial_table(),
    P(f"Averaged over sources, relabeling added {fmt(ci(X1))}. The labeling effect exceeded the largest source gap by {fmt(ci(X2))}, which includes zero. A seed-demonstration-only policy scored {statistics.mean(fac('seed_only', 'random')):.1f}%. Exploratory: relabeling helped program-written sources more than random (Table 1). Each program serves two seeds; treating programs as the unit, the interaction is {program_interaction('sonnet_programs')} for Sonnet 5.6 and {program_interaction('opus_programs')} for Opus 5.6, so only the former holds. Volume is matched within a source, not across sources, so source gaps also mix in data amount."),
    H2("5.3  Test mazes no source produced"),
    P("Random test mazes favor the random source. We reran the factorial with identical seeds (original scores reproduced exactly) and also scored two new sets: straight-segment room layouts and carved mazes. The preregistered check was a positive interaction for each program source on each set: all four estimates are positive and three intervals exclude zero."),
    neutral_table(),
    H2("5.4  What kind of feedback"),
    P(f"On the same basketball task and attempts, a landing label reached {F.f('landing_0', 'in_range')}%, made-or-missed {F.f('passfail', 'in_range')}%, and a short-or-long correction of fixed size only {F.f('direction', 'in_range')}%. Landing noise of 0.3 m gave {F.f('landing_0.3', 'in_range')}% and 1 m gave {F.f('landing_1', 'in_range')}%. So a richer signal helped only when it yielded accurate labels. An exploratory sweep of correction size (0.1 to 1.0 m/s) did not rescue short-or-long feedback (best {max(NUDGE.m(k, 'in_range') for k in (0.1, 0.25, 0.5, 1.0)):.1f}%)."),
    FIG("feedback"),
    H2("5.5  Model-written worlds with moving agents"),
    P(f"Map pools from three models and a random pool were within a few points (held out: random {M.f('random')}%, Sonnet 5.5 {M.f('claude-sonnet-5-5')}%, Sonnet 5.6 {M.f(MODELS[0])}%, Opus 5.6 {M.f(MODELS[1])}%). Sonnet 5.6 maps beat Sonnet 5.5 maps ({M.d(MODELS[0], 'claude-sonnet-5-5')}, exploratory) but not random maps. Asked in plain words for a whole scenario generator, {WORKING} of 10 programs ran first time and produced valid scenarios, at a reported mean cost of ${gen_cost(MODELS[0]):.2f} (Sonnet 5.6) and ${gen_cost(MODELS[1]):.2f} (Opus 5.6) per program. Their data was slightly worse than the hand-written generator's on its own test distribution: {gen_d(MODELS[0])} and {gen_d(MODELS[1])}; on the larger test {gen_d(MODELS[0], 'larger_busier')} and {gen_d(MODELS[1], 'larger_busier')}. The test favors the hand-written generator, which an earlier AI session wrote, so this is not AI against human engineering. Treating the five programs per model as random widens the Sonnet held-out interval to include zero; each map pool is a single generation session."),
    H2("5.6  Adaptive selection"),
    P(f"Our first failure- and difficulty-driven samplers differed from uniform in at most about a tenth of draws, so their nulls meant little. A rank-based sampler (total variation distance {TV:.2f}) did not help in the open world ({FW.d('failure', 'random')}, {FW.d('difficulty', 'random')}) and hurt in basketball ({FB.d('failure', 'random', 'in_range')}, {FB.d('difficulty', 'random', 'in_range')}). This is one aggressive design: ties are broken by cell order, so early draws concentrate on the first cells."),
    H("6  Ablations"),
    P(f"With a perfect verifier, loop cutting added {N.d('fp_0.0', 'raw_fp_0.0')} points, though uncut arms also get fewer passes per example. False accepts of 1% changed little ({N.d('fp_0.01', 'fp_0.0')}); at 25% success fell by {N.d('fp_0.25', 'fp_0.0')}; false rejects of 50% cost {N.d('fn_0.5', 'fp_0.0')} (Figure 3). Whether errors concentrated on particular failures are worse is unresolved, because our arms added unequal amounts of bad data."),
    FIG("noise"),
    H("7  Statistical analysis"), VERDICT_TABLE,
    P(f"Holm correction across the {len(holm_table())} primary tests (script in the repository; noninferiority one-sided) keeps H3, R1, V1 and X1, establishes noninferiority for R2 and V2, and keeps H7b in basketball in the direction opposite to the hypothesis. The family omits H1, the weak-sampler H7 and H10, K1 (a count) and study 10; H5 is represented by its far-goal test only. F3 (adjusted p = {holm('F3'):.2f}), F4 (p = {holm('F4'):.2f}), H6 and F2 do not survive, and neither does X2. Intervals describe seed-to-seed variation of one network design on fixed tests, not variation across tasks."),
    H("8  Discussion"),
    P("In the maze, what a training world was worth depended on how its attempts were labeled and on which worlds were tested. A practical question about a virtual world is therefore what labels it can return for every attempt, as well as what it looks like and who wrote it. Video alone lacks actions and outcomes; an interactive world can provide them, if its physics is right and the achieved outcome is a goal the robot could have been asked for. Many manipulation tasks do not satisfy that simply. The implication for a purchased-data moat is narrow: generation may reduce demonstrations where outcomes can be labeled accurately; nothing here shows it for video or for real hardware."),
    H("9  Limitations"),
    P("Toy 2D tasks, tiny networks, untuned settings; no video, vision, 3D physics, contact, retargeting, human data or robot. Planner and oracle are programs, not human demonstrators. The open-world runs were still improving when stopped, and loop cutting there can delete needed avoidance moves. Basketball is near its ceiling in range. The model studies cover only Claude models (one vendor), with one prompt per task and low effort. The neutral test sets were chosen by the same AI that ran the study, after seeing the first results."),
    H("10  Conclusion"),
    P("Model-written generators were cheap and ran first time. Their value looked negative on tests that resembled the baseline, and positive on new test sets once failures were relabeled. A real test should compare label extraction methods on a manipulation benchmark, with generated and human egocentric video matched in amount and passed through one pipeline."),
    H("Reproducibility checklist"),
    P("Code, seeds, preregistrations, raw per-run results, model outputs and this build script are in the repository; standard-library Python 3.9 on an Apple M4. Model calls are not deterministic, so their saved outputs are the artifacts of record."),
    H("AI-use disclosure"), P(DISCLOSURE),
]

# ---------- research report ----------
REPORT = [
    H("Summary"),
    P("The thesis: training experiences could become programmable computational resources rather than manually collected assets. This report sets out the case, the evidence and what our small experiments do and do not show. Verdict: the motivation is strengthening; the claim that generated data can replace human-collected robot data is not established, here or by the sources we read."),
    P(ABSTRACT),
    H("1  The question"),
    P("Under what conditions can automatically generated synthetic egocentric datasets substitute for human-collected data while maintaining or improving downstream robotic learning at lower total cost? We could not test the substitution itself: that needs aligned human egocentric data, a video generator, an action-extraction pipeline and GPUs. We did not substitute something else under that name."),
    H("2  What data collection costs"),
    P("Firms do pay for it. Figure says it is committed to spend over $1B in twelve months on data and compute, not split between them [@figure]. A vendor's chief executive, who sells such data, estimates robotics firms spend over $100M a year on real-world data [@mittr]. Asking prices for egocentric footage run from about $2.40 per hour for off-the-shelf sets [@hmd] to $90-270 [@rcenter]; no confirmed transaction price and no audited total was found, and no frontier lab's robot-data spend. Statements about \"billions\" paid to particular vendors for robot data are not established by anything we read."),
    H("3  Historical foundations"),
    P("Flight simulators are the oldest example; a 1992 meta-analysis of their training effectiveness is widely cited for positive transfer [@hays]. The Kinect body-part recognizer was trained on synthetic depth images with poses from motion capture and tested on real ones [@kinect]. FlowNet learned optical flow from synthetic image pairs [@flownet]. Playing for Data (2016) labelled 24,966 frames from Grand Theft Auto V in 49 hours and improved real street-scene segmentation [@pfd]; it is a vision study, not robot control. Domain randomization transferred object localization to reality [@dr]. AlphaZero learned from self-play under known rules [@alpha]. Dactyl moved a simulation-trained policy to a real hand, losing much of its simulated performance (43.4 to 18.8 mean consecutive successes with state input) [@dactyl]; a later system solved hard Rubik's Cube scrambles in 20% of trials [@rubik]. Synthetic faces approached real training data [@fake]."),
    P("Interactive and robotic environments followed: AI2-THOR [@thor], MimicGen's expansion of about 200 human demonstrations into over 50,000 [@mimic], RoboCasa [@casa] and RoboCasa365, which reports 61.8% real success from real data alone and 79.8% with simulation added [@casa365], Isaac Lab [@isaac], Cosmos world models [@cosmos] and policies built on them [@cpolicy], DreamGen and Dreamitate [@dreamgen] [@dreamitate], and interactive generated worlds [@genie]."),
    P("Our reading, not an established law: artificial experience worked where it preserved what the learner needed (labels or outcomes, relevant variation, physics that mattered for the task), not where it merely looked real; and it was checked against something real."),
    H("4  Frontier announcements of December 21, 2026"),
    P("OpenAI says GPT-Ada, available through its OpenAI Voyager program to select organizations, \"can create increasingly realistic, fully editable 3D worlds\", with geometry, materials, animation and game physics shown in two research-preview games [@openai]. The page reports anecdotal timings, no quality benchmark, and nothing about robotics or synthetic data."),
    P("Anthropic released Claude Opus 5.6 and Sonnet 5.6, reporting improved vision, spatial ability, simulation and 3D modelling, and a beta feature, Claude 3D Builds [@anthropic] [@changelog]. Its table lists a robotics simulation score (RoboDojo Sim, from the company's own runs) without describing a training method. It does not show that data made with these models trains robots."),
    P("We had no access to GPT-Ada. We did test the two Claude models on 2D map and program generation (Section 8); that says nothing about their 3D abilities."),
    H("5  Games as training infrastructure"),
    P("A basketball game in the style of NBA 2K suggests millions of shooting, passing, dribbling, rebounding and defensive scenarios, including falls and recoveries; an open world as rich as Grand Theft Auto VI suggests driving, pedestrian prediction, navigation and interaction. These are analogies. Neither title has been shown to do this, their internal state is not available to us, and Take-Two's terms forbid using its content to train generative AI tools [@tos]. The proposal is to generate purpose-built worlds, which would expose state, collisions, depth and outcomes that recorded video lacks. It applies in principle to factories, warehouses, homes, farms, logistics, collaborative and humanoid robots and vehicles. Each needs its own physics validation."),
    H("6  Three kinds of training data"),
    table("Conventional simulation against AI-native generation. \"Measured\" means measured in this project.", ["Criterion", "Human collection", "Engineered simulation", "AI-native generation", "Measured here"], [
        ["Visual fidelity", "Real", "Variable", "Potentially high", "No"],
        ["Physical consistency", "Real", "Engineered, checkable", "Unverified by default", "No (2D rules only)"],
        ["Human effort", "Recording", "Engineering", "Possibly prompting and checking", "No"],
        ["Cost", "Per hour recorded", "Fixed engineering", "Compute, rejects, checking", f"${gen_cost(MODELS[0]):.2f}-{gen_cost(MODELS[1]):.2f} per 2D generator"],
        ["Scenario diversity", "Limited by sites", "Limited by code", "Potentially broad", "3,000 distinct per program"],
        ["Scalability", "Linear in people", "Compute", "Compute and verification", "No"],
        ["Downstream learning", "Reference", "Demonstrated in places", "Early evidence elsewhere", "Not better than hand-written"]]),
    table("Which parts already run without people.", ["Component", "State in cited work", "Human input still needed"], [
        ["3D scenes", "Model-generated scenes (Holodeck)", "Specification, asset libraries"],
        ["Rewards and tasks", "Model-written (Eureka, RoboGen)", "Task goal, checks"],
        ["Robot demonstrations in simulation", "Automatic expansion (MimicGen)", "Source human demonstrations"],
        ["Generated video demonstrations", "DreamGen, Gen2Act, Wh0", "Real data for training or grounding"],
        ["Action extraction", "Pose and inverse-dynamics pipelines", "Calibration, filtering"],
        ["Physical verification", "Partial", "Much of it; world models can predict false success"],
        ["Failure-driven collection", "IntervenGen, F4R", "Setup and supervision"]]),
    P("Sources: [@holodeck] [@eureka] [@robogen] [@mimic] [@dreamgen] [@gen2act] [@wh0] [@curewm] [@intervengen] [@f4r]. These cells are our summary, not a systematic survey."),
    H("7  Proposed engine"),
    P("Scenario specification (task, environment, objects, materials, lighting, camera, initial state, embodiment, physics, difficulty, success and failure conditions); environment and video generation, keeping simulation, generated video and real recordings labelled apart; vision (hands, objects, pose, depth, segmentation, reconstruction, camera motion, actions, each with uncertainty, never called ground truth); action grounding (inverse kinematics or dynamics, retargeting, embodiment limits, replay in simulation); verification (semantics, temporal consistency, object preservation, physics, kinematics, action alignment, completion, contacts) with every rejection and its cost logged; then train, find failures, generate, verify, retrain."),
    PRE(ALGORITHM),
    P("Built here: scenario generators, attempt-and-label, outcome checks, simulated verifier errors, adaptive sampling and retraining, all in 2D. Not built: video, vision, reconstruction and retargeting. Vision models such as tracking and depth, policies such as Diffusion Policy [@diffpol], benchmarks such as LIBERO [@libero] and collection tools such as UMI [@umi] are the natural pieces for a real test."),
    H("8  Evidence from our experiments"),
    FIG("forest"),
    factorial_table(),
    P(f"Relabeling: {HINDSIGHT}; at matched data volume {VOL.d('hindsight', 'verified')} over successes only. On new test sets, relabeled policies from Claude-written programs beat random-trained ones. Relabeling added {fmt(ci(X1))} across four maze sources. Feedback: accurate landing labels helped; noisy ones and fixed-size corrections hurt. Environment authorship: model maps and model-written generators did not beat hand-written random generation. Selection: adaptive sampling did not help. Verifiers: small error rates were tolerable, large ones costly."),
    VERDICT_TABLE,
    table("The broad research hypotheses.", ["Hypothesis", "Status"], [
        ["Synthetic egocentric data substitutes for part of human data", "Not tested"],
        ["Hybrid human and synthetic data generalizes better", "Not tested (planner is not a human)"],
        ["Automated verification raises the value of synthetic data", "Supported in toy form only"],
        ["Failure-driven generation beats random", "Not supported in toy tests"],
        ["Synthetic data stays useful under verifier error", "Partly, in toy form"],
        ["Generated environments improve generalization", "Not supported in toy tests"],
        ["Synthetic data lowers total cost to a performance target", "Not tested"]]),
    H("9  Economics"),
    P("One public generator takes 228.8 s of H100 SXM time per five-second clip [@cosmoscard]; at a list price of $4.89 per GPU-hour [@lambda] that is about $224 per generated hour before rejected clips, pose extraction, verification, training and staff time, or about $448 if half are rejected (our arithmetic; the acceptance rate is assumed). That is not automatically below listed footage prices. A fair comparison is cost per unit of policy improvement, including fixed development and calibration. None of that was measured."),
    P("Speculative implications, not findings: if accurate labels can be had from generated worlds, value would move from owning recordings toward owning verifiers, calibrated simulators and real test sets. A venture built on that bet should first show one task where generated data passes a preregistered real-world threshold at lower total cost."),
    H("10  Discussion and limitations"),
    P("The question \"what happens when physical AI no longer needs people to record the world or engineers to simulate it?\" is a good research direction and an unproven premise. Our strongest reliable result is that relabeling failed attempts helped across four sources of training worlds; an exploratory one is that AI-written worlds then did better than random ones on new test mazes. Both are in toys where correct labels are easy. Full automation and reliable physical transfer remain hypotheses. All experiments are 2D and tiny; literature searches were not systematic; several sources were read through summarizing tools and need checking by a person."),
    H("Conclusion"),
    P("Treat today's model releases as evidence that building interactive worlds is becoming cheaper, and as a reason to run the decisive experiment, not as its result."),
    H("AI-use disclosure"), P(DISCLOSURE),
]


def supplement():
    blocks = [H("A  All arms (success %, mean ± standard deviation, 10 seeds)"),
              arm_table("Study 2: verifier errors (fp, fn), no loop cutting (raw), planner share (mix).", N,
                        ["seed_only"] + [f"fp_{v}" for v in FP] + [f"fn_{v}" for v in (0.25, 0.5, 0.9)] + [f"raw_fp_{v}" for v in (0.0, 0.1, 0.5, 1.0)] + [f"mix_{v}" for v in MIX] + ["targeted", "targeted_fixed"], NAVSETS),
              arm_table("Study 3S: kind and rate of false accepts.", S, ["random_0.0"] + [f"{k}_{r}" for k in ("random", "near", "far") for r in (0.1, 0.25, 0.5)], NAVSETS),
              arm_table("Study 3A: basketball.", B, BALL_ARMS, BALLSETS),
              arm_table("Study 3B: open world. static_llm: Sonnet 5.5 wall layouts.", W, WORLD_ARMS, WORLDSETS),
              arm_table("Study 4: feedback level.", F, FEED_ARMS, BALLSETS),
              arm_table("Study 5: wall-layout pools.", M, ["random", "claude-sonnet-5-5"] + MODELS, WORLDSETS),
              table("Study 6: generated programs.", ["Program", "Lines", "Valid share", "Reported cost ($)"],
                    [[p["file"], p["lines"], f"{p['valid_rate']:.3f}", f"{p['cost_usd']:.3f}"] for p in GEN["programs"]]),
              neutral_table(),
              arm_table("Study 8: matched data volume.", VOL, ["verified", "hindsight", "planner"], NAVSETS),
              table("Primary tests with Holm correction.", ["Test", "p", "Holm-adjusted p"], [[n, f"{a:.4f}", f"{b:.4f}"] for n, a, b in holm_table()]),
              arm_table("Study 7: relabeling.", FN, ["verified", "hindsight", "planner"], NAVSETS),
              arm_table("Study 7: sharp adaptive sampling, basketball.", FB, ["random", "failure", "difficulty"], BALLSETS),
              arm_table("Study 7: sharp adaptive sampling, open world.", FW, ["random", "failure", "difficulty"], WORLDSETS),
              H("B  Further figures"), FIG("mix"), FIG("ball"), FIG("world"),
              H("C  Earlier results and deviations"),
              P(f"Study 1 (5 seeds, not preregistered): training on all attempts {FIRST['self_unfiltered']['held_out'][0] * 100:.1f}%, seed data {FIRST['seed_only']['held_out'][0] * 100:.1f}%, verified and cut {FIRST['self_pruned']['held_out'][0] * 100:.1f}%, planner {FIRST['expert_matched']['held_out'][0] * 100:.1f}%; after 36 rounds {LONG['self_pruned']['final']['held_out'][0] * 100:.1f}% against {LONG['expert_matched']['final']['held_out'][0] * 100:.1f}%. It was rerun in full after a test found a loop-cutting bug. An abandoned first idea is kept in not_found_pilot/."),
              P(f"Known problems, kept in the record: study 2's targeted maps added walls (control added after); study 3's adaptive samplers were nearly uniform (rerun as study 7); study 3S arms added unequal bad data; the fixed pools fix wall layouts only, and the Sonnet 5.5 layouts are denser (24%) than random (about 20%); curriculum and Sonnet 5.5 layouts were worse than fresh random on the larger open-world test ({W.d('curriculum', 'fresh_random', 'larger_busier')}, {W.d('static_llm', 'fresh_random', 'larger_busier')}); in study 3B the hybrid replaces half the planner attempts and still beat planner only ({W.d('hybrid', 'planner')})."),
              H("D  Preregistration files (verbatim)")]
    for n in range(2, 11):
        blocks += [H2(f"PREREGISTRATION{n}.md"), PRE((GROWTH / f"PREREGISTRATION{n}.md").read_text())]
    blocks += [H("E  Computational needs of the substitution experiment"),
               P("LIBERO or RoboCasa, a first-person human dataset aligned to the simulator's action space, a video generator, a shared action-extraction pipeline with rejection logs, a replay gate showing extracted real actions can finish the task, and NVIDIA GPUs. As an illustration only: 100 hours of generated video at the list-price estimate above is about $22,000 before rejects. A pilot should first measure acceptance yield on a few hundred clips (order of $100). No money has been spent on cloud compute.")]
    return blocks


# ---------- rendering ----------
def number(blocks):
    order = []

    def sub(m):
        key = m.group(1)
        assert key in REFS, key
        if key not in order:
            order.append(key)
        return f"[{order.index(key) + 1}]"

    out = [(k, re.sub(r"\[@(\w+)\]", sub, c) if k == "p" else c) for k, c in blocks]
    return out, order


CSS = """@page{size:letter;margin:0.8in}body{font:10pt/1.3 'Times New Roman',serif}h1{font-size:15pt;text-align:center;margin:0 0 6px}
h2{font-size:11.5pt;margin:10px 0 3px;break-after:avoid}h3{font-size:10pt;margin:7px 0 2px;break-after:avoid}p{margin:3px 0;text-align:justify}
table{border-collapse:collapse;margin:6px auto;font-size:8.5pt;break-inside:avoid}td,th{padding:1px 6px;border-bottom:1px solid #ccc;text-align:left;vertical-align:top}
figure{margin:5px 0;break-inside:avoid}figcaption,caption{font-size:8.5pt}li{font-size:8.5pt;word-break:break-word}pre{font-size:7.8pt;background:#f4f4f4;padding:5px;white-space:pre-wrap}"""


def body_html(blocks):
    e = lambda s: html.escape(str(s), quote=False)
    out, nfig, ntab = [], 0, 0
    for kind, c in blocks:
        if kind in ("h", "h2"):
            tag = "h2" if kind == "h" else "h3"
            out.append(f"<{tag}>{e(c)}</{tag}>")
        elif kind in ("p", "pre"):
            out.append(f"<{kind}>{e(c)}</{kind}>")
        elif kind == "fig":
            nfig += 1
            caption, draw = FIGS[c]
            out.append(f"<figure>{draw()}<figcaption>Figure {nfig}. {e(caption)}</figcaption></figure>")
        else:
            ntab += 1
            caption, head, rows = c
            out.append(f"<table><caption>Table {ntab}. {e(caption)}</caption><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr>" +
                       "".join("<tr>" + "".join(f"<td>{e(v)}</td>" for v in r) + "</tr>" for r in rows) + "</table>")
    return "\n".join(out)


def document(name, title, author, blocks):
    blocks, order = number(blocks)
    refs = "<h2>References</h2><ol>" + "".join(f"<li>{html.escape(REFS[k][0])} <a href='{REFS[k][1]}'>{REFS[k][1]}</a></li>" for k in order) + "</ol>" if order else ""
    page = f"<!doctype html><meta charset='utf-8'><title>{html.escape(title)}</title><style>{CSS}</style><h1>{html.escape(title)}</h1><p style='text-align:center'>{html.escape(author)}</p>{body_html(blocks)}{refs}"
    (HERE / f"{name}.html").write_text(page)
    return blocks, order


def tex(name, title, author, blocks, order):
    def esc(s):
        s = re.sub(r"([%$&#_])", r"\\\1", str(s)).replace("±", r"$\pm$").replace("<-", r"$\leftarrow$")
        return re.sub(r"(\d+)x(\d+)", r"$\1\\times\2$", s).replace(">", r"$>$").replace("|", r"$|$")

    out = [r"% Not compiled here (no LaTeX installed). Move into the venue's official template before submission.",
           r"\documentclass[10pt]{article}", r"\usepackage[margin=1in]{geometry}", r"\usepackage[utf8]{inputenc}",
           r"\usepackage{pgfplots,url}", r"\pgfplotsset{compat=1.17}", r"\title{" + esc(title) + "}",
           r"\author{" + author + "}", r"\date{}", r"\begin{document}\maketitle"]
    for kind, c in blocks:
        if kind in ("h", "h2"):
            plain = re.sub(r"^[\d.]+\s+", "", c)
            out.append("\\" + ("section" if kind == "h" else "subsection") + ("" if plain != c else "*") + "{" + esc(plain) + "}")
        elif kind == "p":
            out.append(re.sub(r"\[(\d+)\]", lambda m: r"~\cite{" + order[int(m.group(1)) - 1] + "}" if int(m.group(1)) <= len(order) else m.group(0), esc(c)) + "\n")
        elif kind == "pre":
            out.append(r"\begin{verbatim}" + "\n" + c + "\n" + r"\end{verbatim}")
        elif kind == "fig" and c == "forest":
            rows = forest_rows()
            out.append(r"\begin{figure}[h]\centering\begin{tikzpicture}\begin{axis}[width=0.55\linewidth,height=7cm,y dir=reverse,xlabel={paired difference (points)},ytick={1,...," + str(len(rows)) + r"},yticklabels={" + ",".join("{" + esc(n) + "}" for _, n, _ in rows) + r"},yticklabel style={font=\tiny},extra x ticks={0},extra x tick style={grid=major}]")
            out.append(r"\addplot+[only marks,error bars/.cd,x dir=both,x explicit] coordinates {" + "".join(f"({m:.2f},{i}) += ({hi - m:.2f},0) -= ({m - lo:.2f},0)" for i, (_, _, (m, lo, hi)) in enumerate(rows, 1)) + r"};")
            out.append(r"\end{axis}\end{tikzpicture}\caption{" + esc(FIGS[c][0]) + r"}\end{figure}")
        elif kind == "fig":
            series = ([(n.replace("_", " "), pts) for n, pts in curves(FEED, FEED_ARMS)] if c == "feedback" else
                      [("False accepts", [(v, N.m(f"fp_{v}")) for v in FP]), ("False rejects", [(0.0, N.m("fp_0.0"))] + [(v, N.m(f"fn_{v}")) for v in (0.25, 0.5, 0.9)])])
            out.append(r"\begin{figure}[h]\centering\begin{tikzpicture}\begin{axis}[width=0.7\linewidth,height=5cm,ylabel=success (\%),ymin=0,ymax=100,legend pos=outer north east,legend style={font=\tiny}]")
            for label, pts in series:
                out.append(r"\addplot+[mark=none] coordinates {" + "".join(f"({a},{b:.1f})" for a, b in pts) + r"};\addlegendentry{" + esc(label) + "}")
            out.append(r"\end{axis}\end{tikzpicture}\caption{" + esc(FIGS[c][0]) + r"}\end{figure}")
        else:
            caption, head, rows = c
            out.append(r"\begin{table}[h]\centering\footnotesize\caption{" + esc(caption) + r"}\begin{tabular}{" + ("p{7cm}p{6cm}" if len(head) == 2 else "l" * len(head)) + r"}\hline")
            out.append(" & ".join(map(esc, head)) + r" \\ \hline")
            out += [" & ".join(map(esc, r)) + r" \\" for r in rows]
            out.append(r"\hline\end{tabular}\end{table}")
    out.append(r"\begin{thebibliography}{99}")
    out += [r"\bibitem{%s} %s \url{%s}" % (k, esc(REFS[k][0]), REFS[k][1]) for k in order]
    out.append(r"\end{thebibliography}\end{document}")
    (HERE / f"{name}.tex").write_text("\n".join(out) + "\n")


def poster(title, author):
    css = """@page{size:36in 24in;margin:0.6in}body{font:26pt/1.3 Helvetica,Arial,sans-serif;margin:0}h1{font-size:54pt;margin:0;text-align:center}
.a{text-align:center;font-size:26pt;margin:4px 0 16px}.c{column-count:3;column-gap:0.6in;height:20.6in;column-fill:auto}h2{font-size:34pt;border-bottom:3px solid #1f6fb2;margin:14px 0 6px;break-after:avoid}
p{margin:6px 0}figure{margin:6px 0;break-inside:avoid}svg{width:100%}figcaption{font-size:18pt}pre{font-size:15pt;background:#f4f4f4;padding:8px;white-space:pre-wrap}"""
    blocks = [H("Question"), P("AI can now write worlds and simulators. Which part of a generate, attempt, label, retrain loop actually moves policy success?"),
              PRE(ALGORITHM),
              H("Testbeds"), P("Maze navigation, basketball shooting and navigation among moving agents. All 2D, tiny networks, 10 seeds, local preregistration."),
              H("Main result"), P(f"Maze, matched data: relabeling added {fmt(ci(X1))} points across four maze sources. On test mazes no source produced, relabeled policies from Claude-written programs then beat random-trained ones (exploratory)."), neutral_table(), FIG("forest"),
              H("Feedback"), P("Accurate landing labels helped. Noisy labels and fixed short/long corrections were worse than made-or-missed."), FIG("feedback"),
              H("AI-written worlds"), P(f"{WORKING}/10 model-written generators ran first time. Their data: {gen_d(MODELS[0])} (Sonnet 5.6), {gen_d(MODELS[1])} (Opus 5.6) against hand-written."),
              H("Verifiers"), FIG("noise"),
              H("Limits"), P("No video, vision, 3D physics, human data or robot. Nothing here shows real-world transfer or that generated data replaces human collection."),
              H("AI use"), P("Experiments and text were produced by an AI system (Claude) directed by the author; not yet human-verified.")]
    (HERE / "RESEARCH_POSTER.html").write_text(f"<!doctype html><meta charset='utf-8'><style>{css}</style><h1>{html.escape(title)}</h1><div class='a'>{html.escape(author)}</div><div class='c'>{body_html(blocks)}</div>")


TITLE = "Relabel the Failures: Training Data from AI-Written Worlds in Small Simulations"
AUTHOR = "Dhilan Verma, Vanderbilt University"


def main():
    anonymous = [(k, c.replace("The author proposed the thesis and research directions and supplied a draft report.", "The human authors proposed the research directions and supplied a draft report.") if k == "p" else c) for k, c in WORKSHOP]
    blocks, order = document("WORKSHOP_SUBMISSION", TITLE, AUTHOR, WORKSHOP)
    tex("PAPER", TITLE, AUTHOR, blocks, order)
    document("WORKSHOP_SUBMISSION_ANONYMOUS", TITLE, "Anonymous authors", anonymous)
    document("FINAL_RESEARCH_REPORT", "The Data Moat Illusion in Physical AI", AUTHOR, REPORT)
    document("SUPPLEMENTARY_MATERIAL", "Supplementary material: " + TITLE, AUTHOR, supplement())
    poster(TITLE, AUTHOR)
    if Path(CHROME).exists():
        for name in ["WORKSHOP_SUBMISSION", "WORKSHOP_SUBMISSION_ANONYMOUS", "FINAL_RESEARCH_REPORT", "SUPPLEMENTARY_MATERIAL", "RESEARCH_POSTER"]:
            with tempfile.TemporaryDirectory() as profile:
                subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                                f"--print-to-pdf={HERE.resolve() / (name + '.pdf')}", (HERE.resolve() / (name + ".html")).as_uri()],
                               check=True, capture_output=True, timeout=180)
            pages = len(re.findall(rb"/Type\s*/Page[^s]", (HERE / f"{name}.pdf").read_bytes()))
            print(name, pages, "pages")


if __name__ == "__main__":
    main()
