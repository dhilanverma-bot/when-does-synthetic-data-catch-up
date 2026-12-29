"""Original HO-Cap camera footage beside the extracted annotations, the reconstructed hand and the three simulated robot
runs, on a shared clock. Illustration only; results are the preregistered runs in test_*.json. Needs match.py and the
frames in data/hocap/rgb/<move>/<camera>_<k>.jpg (every third source frame, so 10 per second). usage: video_real.py"""
import json, subprocess, sys, importlib
from pathlib import Path
import numpy as np
import yaml
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene, retarget, video

video.PW, video.PH = 640, 450
W, H, FPS, CW, CH, TOP = 1920, 1080, 30, 640, 480, 120
FIXED, EGO = "037522251142", "hololens_kv5h72"
REAL, NOTE, RECON, SIM = (60, 190, 110), (240, 220, 90), (86, 180, 233), (230, 159, 0)
BG, INK, DIM, font = video.BG, video.INK, video.DIM, video.font


def schedule(on, off, n):
    """Recorded sample that each control step of retarget.replay was following; -1 for the approach from home."""
    p = retarget.PARAMS
    on, off, stride = max(on - p["lead"], 0), min(off, n - 1), 0.5 * p["speed"]
    k = [-1.0] * p["approach_steps"] + list(np.arange(0, on, stride)) + [on + p["lead"]] * p["close_steps"]
    k += list(np.arange(on + p["lead"], off, stride)) + [off] * p["open_steps"]
    k += list(np.arange(off, n - 1 + 1e-9, stride)) + [n - 1] * 10
    return np.array(k)


def overlay(img, hand, c):
    d = ImageDraw.Draw(img)
    if not np.allclose(hand, -1):
        uv = np.c_[hand[:, 0] / hand[:, 2] * c["fx"] + c["ppx"], hand[:, 1] / hand[:, 2] * c["fy"] + c["ppy"]]
        for a, b in video.BONES:
            d.line([tuple(uv[a]), tuple(uv[b])], fill=(0, 255, 90), width=2)
        for i in range(21):
            r, col = (6, (0, 170, 255)) if i in (4, 8) else (3, (0, 255, 90))
            d.ellipse([uv[i, 0] - r, uv[i, 1] - r, uv[i, 0] + r, uv[i, 1] + r], fill=col)
    return img


def main():
    moves = [m for m in scene.moves() if not m["dev"]]
    src = json.loads((scene.H / "frames.json").read_text())
    official = {a: {r["move"]: r["success"] for r in json.loads((HERE / f"test_{a}.json").read_text())["rows"]}
                for a, _, _ in video.ARMS}
    raw = np.load(scene.H / "moves.npz", allow_pickle=False)
    K = yaml.safe_load((scene.H / f"x/calibration/calibration/intrinsics/{FIXED}.yaml").read_text())["color"]
    program = importlib.import_module("program")
    out = HERE / "real_footage_vs_robot.mp4"
    part = out.with_name("rendering_" + out.name)  # renamed when complete, so the final name is never half-written
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(part)], stdin=subprocess.PIPE)

    def emit(img, seconds=1 / FPS):
        for _ in range(max(1, round(seconds * FPS))):
            ff.stdin.write(img.tobytes())

    def card(title, lines, seconds):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.text((100, 110), title, font=font(56), fill=INK)
        for i, (t, c) in enumerate(lines):
            d.text((100, 260 + 72 * i), t, font=font(36), fill=c)
        emit(img, seconds)

    card("From real footage to simulated robot: all 20 test tasks", [
        ("ORIGINAL FOOTAGE: HO-Cap camera images of the exact frames the pilot used.", REAL),
        ("EXTRACTED NUMBERS: the dataset's 3-D hand joints drawn on that footage.", NOTE),
        ("RECONSTRUCTION: those numbers as a hand and a plain box in the simulator.", RECON),
        ("SIMULATED ROBOT: two copies of the hand paths, and an AI-written program.", SIM),
        ("The pilot used only the numbers. It never looked at the images.", INK),
        ("No real robot was used.", DIM)], 10)

    mismatches = []
    for n, m in enumerate(moves, 1):
        key, info = m["key"], src[m["key"]]
        quat = raw[key + "_obj"][::3, :4]
        N = len(m["hand"])
        lab = np.load(scene.H / "labels" / (info["recording"].replace("/", "_") + ".npz"), allow_pickle=False)
        assert str(lab["camera"]) == FIXED
        lab_frames, hands = list(lab["frames"]), lab["hand"]
        rows = [lab_frames.index(info["first"] + 3 * k) for k in range(N)]
        row = int(np.argmax([(~np.all(np.isclose(hands[rows, j], -1), axis=(1, 2))).sum() for j in (0, 1)]))
        logs = {}

        def keep(s):
            logs["a"] = np.array([a for _, a in s.log])

        runs = {}
        for a, _, _ in video.ARMS:
            runs[a] = video.record(a, m, program)
            if a == "ai":
                keep(runs[a][2])
        steps = schedule(m["onset"], m["end"], N)
        for a in ["hand", "hand_assisted"]:
            assert len(steps) == len(runs[a][0]), (key, len(steps), len(runs[a][0]))
        ai_states = runs["ai"][0]
        offset = m["onset"] / 10 - int(np.argmax(logs["a"][:, 6] > 0)) / 20  # pick-up moments coincide

        hs = scene.Scene(m)
        human = video.Panel(hs, robot=False)
        base = np.array(hs.env.sim.data.qpos)
        adr = hs.env.sim.model.get_joint_qpos_addr("cube_joint0")[0]
        yaw = np.array([[np.cos(m["yaw"]), -np.sin(m["yaw"]), 0], [np.sin(m["yaw"]), np.cos(m["yaw"]), 0], [0, 0, 1]])
        first = scene.qmat(quat[m["onset"]])
        panels = {a: video.Panel(runs[a][2]) for a, _, _ in video.ARMS}
        cache = {}

        def cached(name, i, make):
            if cache.get(name, (None, None))[0] != i:
                cache[name] = (i, make())
            return cache[name][1]

        def recon(k):
            q = base.copy()
            xyzw = scene.TU.mat2quat(scene.qmat(quat[k]) @ first.T @ yaw)
            q[adr:adr + 7] = np.r_[m["centre"][k], xyzw[3], xyzw[:3]]
            return human.shot(q, m["hand"][k])

        def photo(cam, k):
            return Image.open(scene.H / "rgb" / key / f"{cam}_{k:04d}.jpg").convert("RGB")

        start, stop = min(0.0, offset), max((N - 1) / 10, offset + len(ai_states) / 20)
        frames = int(round((stop - start) * FPS)) + 1
        for t in list(range(frames)) + [frames - 1] * (2 * FPS):
            tau = start + t / FPS
            k = int(np.clip(int(tau * 10), 0, N - 1))
            done = tau >= (N - 1) / 10
            i_hand = int(np.searchsorted(steps, np.clip(tau * 10, 0, N - 1) if not done else N - 1, side="right") - 1)
            i_ai = int(np.clip((tau - offset) * 20, 0, len(ai_states) - 1))
            img = Image.new("RGB", (W, H), BG)
            d = ImageDraw.Draw(img)
            d.text((24, 14), f"Task {n} of {len(moves)}    object {m['object']}    person {m['subject'].split('_')[1]}    "
                             f"recording {info['recording'].split('/')[1]}, frames {info['first']}-{info['first'] + info['n'] - 1}",
                   font=font(34), fill=INK)
            d.text((24, 66), f"Recording time {max(tau, 0):4.1f} s, played at real speed. All panels are aligned at the pick-up. "
                             "In simulation the green disc is the goal.", font=font(26), fill=DIM)
            cells = [(c * CW, TOP + r * CH) for r in (0, 1) for c in (0, 1, 2)]
            content = [
                cached("ego", k, lambda: photo(EGO, k).resize((640, 360))),
                cached("fix", k, lambda: overlay(photo(FIXED, k), hands[rows[k], row], K).resize((600, 450))),
                cached("rec", k, lambda: recon(k)),
                cached("hand", i_hand, lambda: panels["hand"].shot(runs["hand"][0][i_hand])),
                cached("hand_assisted", i_hand, lambda: panels["hand_assisted"].shot(runs["hand_assisted"][0][i_hand])),
                cached("ai", i_ai, lambda: panels["ai"].shot(ai_states[i_ai]))]
            titles = [("ORIGINAL FOOTAGE: head-worn camera (first person)", REAL, None),
                      ("ORIGINAL FOOTAGE + EXTRACTED HAND JOINTS", NOTE, None),
                      ("RECONSTRUCTION from the numbers (not footage)", RECON, None),
                      ("SIMULATED ROBOT: copies the hand", SIM, runs["hand"][1] if done else None),
                      ("SIMULATED ROBOT: copy + object correction", SIM, runs["hand_assisted"][1] if done else None),
                      ("SIMULATED ROBOT: AI-written program", SIM, runs["ai"][1] if i_ai == len(ai_states) - 1 else None)]
            for j, ((x, y), pic, (title, colour, ok)) in enumerate(zip(cells, content, titles)):
                img.paste(pic, (x + (20 if j == 1 else 0), y + 30 + (45 if j == 0 else 0)))
                d.text((x + 12, y + 3), title, font=font(23), fill=colour)
                if ok is not None:
                    d.rectangle([x + CW - 130, y + CH - 46, x + CW - 8, y + CH - 8], fill=video.GREEN if ok else video.RED)
                    d.text((x + CW - 112, y + CH - 40), "success" if ok else "failed", font=font(24), fill=INK)
            for x, y, note in [(12, TOP + 30 + 45 + 366, "Untouched camera image."),
                               (12, H - 34, "Recording clock: about 7x run speed"),
                               (2 * CW + 12, H - 34, "Its own movement, at simulated real speed")]:
                d.rectangle([x - 6, y - 4, x + d.textlength(note, font=font(21)) + 6, y + 28], fill=BG)
                d.text((x, y), note, font=font(21), fill=INK)
            for x in (CW, 2 * CW):
                d.line([(x, TOP), (x, H)], fill=BG, width=4)
            emit(img)
        for a, _, _ in video.ARMS:
            if runs[a][1] != official[a][key]:
                mismatches.append((key, a))
        human.r.close()
        for p in panels.values():
            p.r.close()
        print(n, key, info["recording"], {a: runs[a][1] for a in runs}, flush=True)

    totals = {a: sum(official[a].values()) for a in official}
    card("Results of the preregistered run", [
        (f"AI-written program: {totals['ai']} of 20", SIM),
        (f"Robot copying the human hand: {totals['hand']} of 20", SIM),
        (f"Copy with object-position correction: {totals['hand_assisted']} of 20", SIM),
        ("People completed all these moves. The failures are between their hands and our robot.", INK),
        ("Not evidence that human data is worse: unequal feedback, vertical gripper, conversion losses.", DIM),
        ("No robot policy was trained.", DIM),
        ("Footage and annotations: HO-Cap, J. Wang et al., CC BY 4.0. Cropping, resizing and overlays are ours.", DIM)], 12)
    ff.stdin.close()
    assert ff.wait() == 0
    part.replace(out)
    print("replays that differ from the recorded result:", mismatches)
    print(out)


if __name__ == "__main__":
    main()
