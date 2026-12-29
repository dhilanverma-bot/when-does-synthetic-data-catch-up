"""Side-by-side video of all 20 test moves: recorded human hand, the two retargeted replays, the AI-written program.
Illustration only; the results are the preregistered runs in test_*.json. usage: video.py"""
import json, subprocess, sys, importlib
from pathlib import Path
import numpy as np
import mujoco
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene, retarget, run

W, H, PW, PH, FPS = 1280, 720, 640, 320, 30
BG, INK, DIM, BLUE, ORANGE, PINK = (16, 20, 28), (240, 240, 244), (150, 158, 170), (86, 180, 233), (230, 159, 0), (204, 121, 167)
GREEN, RED = (60, 190, 110), (220, 80, 70)
ARMS = [("hand", "Robot copying the hand", PINK), ("hand_assisted", "Copy + correction using object position", PINK),
        ("ai", "Program written by AI", ORANGE)]
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (0, 9), (9, 10), (10, 11), (11, 12),
         (0, 13), (13, 14), (14, 15), (15, 16), (0, 17), (17, 18), (18, 19), (19, 20)]


def font(size):
    return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)


class Panel:
    def __init__(self, s, robot=True):
        self.s = s
        self.model, self.data = s.env.sim.model._model, s.env.sim.data._data
        if not robot:
            for g in range(self.model.ngeom):
                name = s.env.sim.model.geom_id2name(g) or ""
                if name.startswith(("robot0", "gripper0", "fixed_mount", "mount0")):
                    self.model.geom_rgba[g, 3] = 0
                    self.model.geom_matid[g] = -1
        self.r = mujoco.Renderer(self.model, PH, PW)
        self.opt = mujoco.MjvOption()
        self.opt.geomgroup[0] = 0
        self.opt.sitegroup[:] = 0
        self.cam = mujoco.MjvCamera()
        self.cam.lookat[:] = (0, 0, 0.93)
        self.cam.distance, self.cam.azimuth, self.cam.elevation = 0.95, 140, -25

    def geom(self, kind, size, pos, rgba):
        sc = self.r.scene
        g = sc.geoms[sc.ngeom]
        mujoco.mjv_initGeom(g, kind, np.array(size, float), np.array(pos, float), np.eye(3).ravel(), np.array(rgba, np.float32))
        sc.ngeom += 1
        return g

    def shot(self, qpos, hand=None):
        self.data.qpos[:] = qpos
        mujoco.mj_forward(self.model, self.data)
        self.r.update_scene(self.data, camera=self.cam, scene_option=self.opt)
        self.geom(mujoco.mjtGeom.mjGEOM_CYLINDER, (0.03, 0.001, 0), (self.s.goal[0], self.s.goal[1], scene.TABLE + 0.001),
                  (0.2, 0.9, 0.3, 0.8))
        if hand is not None and not np.isnan(hand).any():
            for a, b in BONES:
                g = self.geom(mujoco.mjtGeom.mjGEOM_CAPSULE, (0, 0, 0), (0, 0, 0), (0.93, 0.72, 0.58, 1))
                mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, 0.008, hand[a], hand[b])
            for k in (4, 8):
                self.geom(mujoco.mjtGeom.mjGEOM_SPHERE, (0.012, 0, 0), hand[k], (0.3, 0.7, 0.95, 1))
        return Image.fromarray(self.r.render())


def record(arm, m, program):
    """Same calls as run.one, keeping joint positions. Returns frames' qpos, success, scene."""
    states = []
    original = scene.Scene.step

    def step(self, a):
        original(self, a)
        states.append(np.array(self.env.sim.data.qpos))

    scene.Scene.step = step
    try:
        s, r = run.one(arm, m, retarget.PARAMS, program)
    finally:
        scene.Scene.step = original
    return states, r["success"], s


def main():
    moves = [m for m in scene.moves() if not m["dev"]]
    official = {a: {r["move"]: r["success"] for r in json.loads((HERE / f"test_{a}.json").read_text())["rows"]} for a, _, _ in ARMS}
    raw = np.load(scene.H / "moves.npz", allow_pickle=False)
    program = importlib.import_module("program")
    out = HERE / "human_hand_vs_ai.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)

    def emit(img, seconds=1 / FPS):
        for _ in range(max(1, round(seconds * FPS))):
            ff.stdin.write(img.tobytes())

    def card(title, lines, seconds):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.text((60, 60), title, font=font(40), fill=INK)
        for i, (t, c) in enumerate(lines):
            d.text((60, 160 + 50 * i), t, font=font(27), fill=c)
        emit(img, seconds)

    card("A person's hand against a program written by AI", [
        ("Same 20 tasks: move a box from its start to the green disc.", INK),
        ("Human hand: 3-D joint positions recorded from people (HO-Cap, CC BY 4.0).", BLUE),
        ("It is drawn as a skeleton. This is not camera footage.", DIM),
        ("Robot copying the hand: thumb and index paths turned into gripper moves.", PINK),
        ("AI program: watches the box in the simulator and reacts.", ORANGE),
        ("All 20 test moves follow, in order. Everything on the robot side is simulation.", INK)], 9)

    mismatches = []
    for n, m in enumerate(moves, 1):
        quat = raw[m["key"] + "_obj"][::3, :4]
        runs = {a: record(a, m, program) for a, _, _ in ARMS}
        # human panel: a fresh scene, robot hidden, box placed from the recorded object poses
        hs = scene.Scene(m)
        human = Panel(hs, robot=False)
        base = np.array(hs.env.sim.data.qpos)
        adr = hs.env.sim.model.get_joint_qpos_addr("cube_joint0")[0]
        yaw = np.array([[np.cos(m["yaw"]), -np.sin(m["yaw"]), 0], [np.sin(m["yaw"]), np.cos(m["yaw"]), 0], [0, 0, 1]])
        first = scene.qmat(quat[m["onset"]])
        panels = {a: Panel(runs[a][2]) for a, _, _ in ARMS}
        seconds = len(m["hand"]) / 10
        total = int(round(seconds * FPS))
        for t in list(range(total)) + ["end"] * (2 * FPS):
            end = t == "end"
            u = 1.0 if end else t / max(total - 1, 1)
            k = min(int(u * (len(m["hand"]) - 1) + 0.5), len(m["hand"]) - 1)
            q = base.copy()
            rot = scene.qmat(quat[k]) @ first.T @ yaw
            xyzw = scene.TU.mat2quat(rot)
            q[adr:adr + 7] = np.r_[m["centre"][k], xyzw[3], xyzw[:3]]
            img = Image.new("RGB", (W, H), BG)
            d = ImageDraw.Draw(img)
            d.text((24, 12), f"Task {n} of {len(moves)}   object {m['object']}   person {m['subject'].split('_')[1]}", font=font(30), fill=INK)
            d.text((24, 50), "Green disc = goal. Blue dots = thumb and index tips, the only hand points the robot copies.", font=font(19), fill=DIM)
            cells = [(0, 80), (PW, 80), (0, 80 + PH), (PW, 80 + PH)]
            img.paste(human.shot(q, m["hand"][k]), cells[0])
            labels = [("Recorded human hand (real speed)", BLUE, None)]
            for (x, y), (a, title, colour) in zip(cells[1:], ARMS):
                states, ok, _ = runs[a]
                if a == "ai":  # real speed, then holds
                    i = len(states) - 1 if end else min(int(t / FPS * 20), len(states) - 1)
                    done = i == len(states) - 1
                    note = "real speed"
                else:  # whole replay squeezed into the length of the human clip
                    i = int(u * (len(states) - 1))
                    done = end
                    note = f"{len(states) / 20 / seconds:.0f}x speed"
                img.paste(panels[a].shot(states[i]), (x, y))
                labels.append((f"{title} ({note})", colour, ok if done else None))
            for (x, y), (text, colour, ok) in zip(cells, labels):
                d.rectangle([x, y, x + PW - 1, y + 30], fill=BG)
                d.text((x + 12, y + 4), text, font=font(21), fill=colour)
                if ok is not None:
                    d.rectangle([x + PW - 128, y + PH - 40, x + PW - 6, y + PH - 6], fill=GREEN if ok else RED)
                    d.text((x + PW - 112, y + PH - 34), "success" if ok else "failed", font=font(22), fill=INK)
            d.line([(PW, 80), (PW, H)], fill=BG, width=4)
            d.line([(0, 80 + PH), (W, 80 + PH)], fill=BG, width=4)
            emit(img)
        for a, _, _ in ARMS:
            if runs[a][1] != official[a][m["key"]]:
                mismatches.append((m["key"], a, runs[a][1], official[a][m["key"]]))
        human.r.close()
        for p in panels.values():
            p.r.close()
        print(n, m["key"], {a: runs[a][1] for a in runs}, flush=True)

    totals = {a: sum(official[a].values()) for a in official}
    card("Results of the preregistered run", [
        (f"AI-written program:                         {totals['ai']} of 20", ORANGE),
        (f"Robot copying the human hand:       {totals['hand']} of 20", PINK),
        (f"Copy with object-position correction:  {totals['hand_assisted']} of 20", PINK),
        ("", INK),
        ("This does not show that human data is worse.", INK),
        ("The program reacts to the box; a copied path cannot.", DIM),
        ("The gripper was held vertical, so side grasps could not be copied.", DIM),
        ("The converter also lost 14 of 40 good robot-teleoperation demonstrations.", DIM),
        ("No robot policy was trained from either source.", DIM)], 11)
    ff.stdin.close()
    assert ff.wait() == 0
    print("replays that differ from the recorded result:", mismatches)
    print(out)


if __name__ == "__main__":
    main()
