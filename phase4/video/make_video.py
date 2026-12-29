"""Explainer video: the demonstrations and example policy attempts. Illustration only, not part of the analysis.
Episodes are picked by a fixed rule (first four), policies are training seed 20, and the example starting states use
seed 9500, which is used nowhere in training, selection or testing. usage: make_video.py (from anywhere)"""
import subprocess, sys
from pathlib import Path
import numpy as np
import torch, mujoco
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "phase2"))
import bc, sim

W, H, FPS, T = 1280, 720, 30, 300
BG, INK, DIM, BLUE, ORANGE = (16, 20, 28), (240, 240, 244), (150, 158, 170), (86, 180, 233), (230, 159, 0)
GREEN, RED = (60, 190, 110), (220, 80, 70)
NAME = {"can": "Can: move the can into its bin", "square": "Square: put the square nut on the peg"}


def font(size, mono=False):
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc" if mono else "/System/Library/Fonts/Helvetica.ttc", size)


out = HERE / "phase4_tests.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                       "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)


def emit(img, seconds=1 / FPS):
    for _ in range(max(1, round(seconds * FPS))):
        ff.stdin.write(img.tobytes())


def page(title, sub=""):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((40, 22), title, font=font(34), fill=INK)
    d.text((40, 68), sub, font=font(21), fill=DIM)
    return img, d


def card(title, lines, seconds, sub=""):
    img, d = page(title, sub)
    for i, (text, color) in enumerate(lines):
        d.text((60, 140 + 46 * i), text, font=font(27), fill=color)
    emit(img, seconds)


class Camera:
    def __init__(self, env):
        self.env, self.r = env, mujoco.Renderer(env.sim.model._model, T, T)
        self.opt = mujoco.MjvOption()
        self.opt.geomgroup[0] = 0  # hide collision shapes

    def shot(self):
        self.r.update_scene(self.env.sim.data._data, camera="agentview", scene_option=self.opt)
        return Image.fromarray(self.r.render())

    def close(self):
        self.r.close()


def human_episode(env, task, i):
    with sim.dataset(task) as f:
        states = f[f"data/demo_{i}/states"][:]
    sim.set_state(env, states[0])
    cam, frames = Camera(env), []
    for s in states:
        env.sim.set_state_from_flattened(s)
        env.sim.forward()
        frames.append(cam.shot())
    cam.close()
    return frames, True


def program_episodes(env, task):
    """States from record_states.py, run in a sandbox with no network and write access only to this folder."""
    path = HERE / f"states_{task}.npz"
    profile = f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{HERE}") (literal "/dev/null"))'
    subprocess.run(["sandbox-exec", "-p", profile, sys.executable, "-B", str(HERE / "record_states.py"), task, str(path)],
                   check=True, env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "NUMBA_CACHE_DIR": str(HERE / "numba")})
    z, out = np.load(path), []
    for i in range(4):
        states = z[f"states_{i}"]
        sim.set_state(env, states[0])
        cam, frames = Camera(env), []
        for s in states:
            env.sim.set_state_from_flattened(s)
            env.sim.forward()
            frames.append(cam.shot())
        cam.close()
        out.append((frames, True))
    path.unlink()
    return out


def policy_episode(env, task, net, state):
    o = sim.set_state(env, state)
    see = sim.Observer(env, task, "fixed")
    cam, ok = Camera(env), False
    frames = [cam.shot()]
    with torch.no_grad():
        for _ in range(sim.HORIZON[task]):
            o = env.step(net.act(torch.from_numpy(see(o))[None])[0].numpy())[0]
            frames.append(cam.shot())
            if env._check_success():
                ok = True
                break
    cam.close()
    return frames, ok


def grid(title, sub, rows, show_result):
    """rows: [(label, color, [(frames, ok), ...4])], all played together."""
    n = max(len(f) for _, _, eps in rows for f, _ in eps)
    for t in list(range(n)) + [n - 1] * (2 * FPS):
        img, d = page(title, sub)
        for r, (label, color, eps) in enumerate(rows):
            y = 106 + r * 306
            d.text((40, y), label, font=font(22), fill=color)
            for c, (frames, ok) in enumerate(eps):
                x = 40 + c * 302
                img.paste(frames[min(t, len(frames) - 1)].resize((274, 274)), (x, y + 28))
                if show_result and t >= len(frames) - 1:
                    d.rectangle([x, y + 272, x + 274, y + 302], fill=GREEN if ok else RED)
                    d.text((x + 10, y + 276), "success" if ok else "failed", font=font(21), fill=INK)
        emit(img)


def program_file(task, i):
    z = np.load(ROOT / "phase2/controllers" / f"{task}_claude-opus-5-6" / "demos.npz")
    return z[f"fixed_{i}"], z[f"actions_{i}"]


def paths(task):
    """Top view of where the gripper went in 40 demonstrations from each source."""
    img, d = page("Where the gripper goes, seen from above", NAME[task] + "  -  40 demonstrations each")
    human = [x[:, 14:16] for x, _ in sim.human_demos(task, "fixed")[:40]]
    ai = [program_file(task, i)[0][:, 14:16] for i in range(40)]
    every = np.concatenate(human + ai)
    lo, hi = every.min(0), every.max(0)
    scale = 500 / (hi - lo).max()
    for x0, label, color, demos in [(70, "Human", BLUE, human), (690, "AI-written program", ORANGE, ai)]:
        d.text((x0, 112), label, font=font(27), fill=color)
        d.rectangle([x0, 150, x0 + 520, 670], outline=(60, 68, 82))
        for p in demos:
            q = (p - lo) * scale
            d.line([(x0 + 10 + float(b), 160 + float(a)) for a, b in q], fill=color, width=1)
    emit(img, 7)


torch.set_num_threads(1)
card("Can AI-written data teach a robot?", [
    ("Simulated robot arm, two tasks, two sources of example movements:", INK),
    ("Human: a person teleoperating the arm (public robomimic data)", BLUE),
    ("AI: a program written by a language model, run thousands of steps", ORANGE),
    ("Same amount of data from each. Same training. Then both are tested.", INK),
    ("Everything here is simulation. No physical robot or camera input.", DIM)], 9)

code = (ROOT / "phase2/controllers/can_claude-opus-5-6/v1.py").read_text().splitlines()
start = next(i for i, l in enumerate(code) if l.startswith("class "))
img, d = page("Behind the scenes: the AI wrote this program", "controller for Can, excerpt, no human edits")
for i, line in enumerate(code[start:start + 24]):
    d.text((50, 108 + 25 * i), line[:92], font=font(19, mono=True), fill=INK)
emit(img, 9)

card("The pipeline", [
    ("1. A model writes a controller program", ORANGE),
    ("2. It runs in a sandbox; failures are reported back and it revises", INK),
    ("3. The working program records 300 demonstrations", INK),
    ("4. A small neural network learns to copy human OR program data", INK),
    ("5. Checkpoints are chosen on validation positions", INK),
    ("6. Scored on new starting positions it never saw", INK),
    ("The program reads exact object positions; the network does too.", DIM)], 9)

for task in ["can", "square"]:
    env = sim.make(task)
    humans = [human_episode(env, task, i) for i in range(4)]
    ais = program_episodes(env, task)
    grid("The training data: demonstrations", NAME[task] + "  -  first four of each (AI programs re-run from the same starts), 1.5x speed",
         [("Human demonstrations", BLUE, humans), ("AI program demonstrations", ORANGE, ais)], False)
    paths(task)
    tests = sim.initial_states(task, 4, 9500)
    for step, label in [(60_000, "after 60,000 training steps"), (200_000, "after 200,000 training steps")]:
        rows = []
        for arm, c, who, color in [("human", "-", "Network trained on HUMAN data", BLUE),
                                   ("ctrl", "a", "Network trained on AI PROGRAM data", ORANGE)]:
            net = bc.Policy(23)
            net.load_state_dict(torch.load(ROOT / "phase4/runs/ckpt" / f"mlp_{task}_{arm}_{c}_20_{step}.pt", weights_only=True))
            net.eval()
            torch.manual_seed(10_020)
            eps = [policy_episode(env, task, net, s) for s in tests]
            print(task, step, arm, [ok for _, ok in eps], flush=True)
            rows.append((who, color, eps))
        grid(f"Testing {label}", NAME[task] + "  -  same four new starting positions, 1.5x speed", rows, True)

card("What the finished study found (Phase 3, 10 training runs per group)", [
    ("AI data minus human data, success rate, percentage points", DIM),
    ("Can:      -43 at 60,000 steps        +4 at 200,000 steps", INK),
    ("Square:   -49 at 60,000 steps        -5 at 200,000 steps", INK),
    ("The gap mostly closes with longer training.", INK),
    ("But the human data's best checkpoint still did better,", INK),
    ("and part of the narrowing came from human-data policies getting worse.", INK),
    ("The four attempts shown here are examples, not results.", DIM),
    ("The stricter follow-up study (Phase 4) is still running.", DIM)], 12)
ff.stdin.close()
assert ff.wait() == 0
print(out)
