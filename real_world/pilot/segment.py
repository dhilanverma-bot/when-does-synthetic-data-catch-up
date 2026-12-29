"""Cuts HO-Cap pick-and-place recordings into single object moves and converts each to world coordinates.
Writes data/hocap/moves.npz (+ moves.json). usage: segment.py"""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / "data/hocap"
FPS = 30


def qmat(q):  # xyzw
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def verts(obj):
    path = H / "x/models/models" / obj / "cleaned_mesh_2000.obj"
    return np.array([l.split()[1:4] for l in path.read_text().splitlines() if l.startswith("v ")], float)


def main():
    metas = json.loads((H / "metas.json").read_text())
    moves, info, frame_err = {}, [], []
    for rec, meta in sorted(metas.items()):
        if meta["task_id"] != 1:
            continue
        world = np.load(H / "x/poses" / rec / "poses_o.npy", allow_pickle=False)  # (objects, T, qxyzw + xyz)
        lab = np.load(H / "labels" / (rec.replace("/", "_") + ".npz"), allow_pickle=False)
        frames = lab["frames"]
        # camera -> world from every object in a spread of frames: T_wc = T_wo * inv(T_co)
        Ts = []
        for k in range(0, len(frames), 50):
            for j in range(len(meta["object_ids"])):
                co = lab["obj"][k, j]
                if abs(np.linalg.det(co[:3, :3]) - 1) < 0.05:
                    wo = np.eye(4)
                    wo[:3, :3], wo[:3, 3] = qmat(world[j, frames[k], :4]), world[j, frames[k], 4:]
                    Ts.append(wo @ np.linalg.inv(co))
        Ts = np.array(Ts)
        T = np.median(Ts, axis=0)
        u, _, vt = np.linalg.svd(T[:3, :3])
        T[:3, :3] = u @ vt
        frame_err.append(float(np.median(np.linalg.norm(Ts[:, :3, 3] - T[:3, 3], axis=1))))
        side = 0 if meta["mano_sides"][0] == "right" else 1
        hands = lab["hand"]  # (frames, 2, 21, 3), camera frame; -1 when missing
        valid = ~np.all(np.isclose(hands, -1), axis=(2, 3))
        row = int(np.argmax(valid.sum(0)))
        hand = np.where(valid[:, row, None, None], hands[:, row] @ T[:3, :3].T + T[:3, 3], np.nan)
        for j, obj in enumerate(meta["object_ids"]):
            p = world[j, :, 4:]
            speed = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1)] * FPS
            moving = np.convolve(speed > 0.03, np.ones(15), "same") > 3
            edges = np.flatnonzero(np.diff(np.r_[0, moving.astype(int), 0]))
            for a, b in zip(edges[::2], edges[1::2]):
                a, b = max(a - 3, 0), min(b + 3, len(p) - 1)
                travel = float(np.linalg.norm(p[b, :2] - p[a, :2]))
                lift = float(p[a:b, 2].max() - p[a, 2])
                if lift < 0.05 or abs(p[b, 2] - p[a, 2]) > 0.03 or not 15 <= b - a <= 300:  # lifted and set down again
                    continue
                idx = np.flatnonzero((frames >= a - 45) & (frames <= b + 30))  # one second after the object stops, so the hand's retreat is recorded
                h = hand[idx]
                if np.isnan(h[:, 0, 0]).mean() > 0.3:
                    continue
                V = verts(obj)
                W = V @ qmat(world[j, a, :4]).T  # vertices about the object's origin, world orientation at the start
                xy = W[:, :2] - W[:, :2].mean(0)
                _, _, axes = np.linalg.svd(xy, full_matrices=False)
                ext = np.ptp(xy @ axes.T, axis=0)
                yaw = float(np.arctan2(axes[1, 1], axes[1, 0]))  # direction of the narrower side
                key = f"m{len(info)}"
                moves[key + "_obj"] = world[j, frames[idx]]
                moves[key + "_hand"] = h
                info.append({"key": key, "recording": rec, "subject": meta["subject_id"], "object": obj, "travel": travel,
                             "lift": lift, "length": float(ext.max()), "width": float(ext.min()),
                             "height": float(np.ptp(W[:, 2])), "yaw": yaw, "centre_offset": ((W.max(0) + W.min(0)) / 2).tolist(),
                             "start": p[a].tolist(), "goal": p[b].tolist(), "onset": int(np.sum(frames[idx] < a + 3)),
                             "end": int(np.sum(frames[idx] < b - 3))})
    np.savez_compressed(H / "moves.npz", **moves)
    (H / "moves.json").write_text(json.dumps(info, indent=1))
    print("camera-to-world translation spread (m), median over recordings:", round(float(np.median(frame_err)), 4))
    import collections
    ok = [m for m in info if m["width"] <= 0.07]
    print(len(info), "moves;", len(ok), "with width <= 7 cm; subjects", sorted(collections.Counter(m["subject"] for m in ok).items()))
    for k in ["travel", "lift", "width", "length", "height"]:
        print(k, np.round(np.percentile([m[k] for m in ok], [5, 50, 95]), 3))


if __name__ == "__main__":
    main()
