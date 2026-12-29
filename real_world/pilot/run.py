"""Runs one source of demonstrations on the development or test moves.
usage: run.py {hand|hand_assisted|ai} {dev|test} [--out FILE] [--save DIR] [--params JSON]"""
import json, sys, importlib
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import scene, retarget


def hand_arm(s, m, params, assisted):
    h = m["hand"]
    thumb, index = h[:, 4].copy(), h[:, 8].copy()
    if assisted:  # uses the object's annotated pose to move the grasp to the box centre and turn it across the narrow side
        k = m["onset"]
        shift = m["centre"][k] - (retarget.fill(thumb)[k] + retarget.fill(index)[k]) / 2
        axis = 0.025 * np.array([np.cos(m["yaw"]), np.sin(m["yaw"]), 0])
        mid = retarget.fill((thumb + index) / 2) + shift
        low = m["start"][2] + m["half"][2] - 0.02  # not deeper than 2 cm below the box top (object size again)
        mid[:, 2] += max(low - mid[k, 2], 0)
        thumb, index = mid - axis, mid + axis
    return retarget.replay(s.eef, s.step, thumb, index, m["onset"], m["end"], params)


def one(arm, m, params, program=None):
    s = scene.Scene(m)
    if arm == "ai":
        program.reset()
        while s.steps < scene.HORIZON:
            s.step(program.act(s.view()))
            if s.success():
                break
        counts, err = {"added": s.steps, "recorded": 0, "dwell": 0}, None
    else:
        counts, err = hand_arm(s, m, params, arm == "hand_assisted")
    return s, {"arm": arm, "move": m["key"], "subject": m["subject"], "object": m["object"], "success": s.success(),
               "lifted": bool(s.top >= 0.04), "goal_error_m": float(np.linalg.norm(s.box()[0][:2] - s.goal[:2])),
               "travel_m": float(np.linalg.norm(m["goal"][:2] - m["start"][:2])), "steps": s.steps,
               "tracking_error_m": err, **counts}


def main(arm, split, out=None, save=None, params=None):
    params = {**retarget.PARAMS, **(params or {})}
    program = importlib.import_module("program") if arm == "ai" else None
    rows = []
    for m in scene.moves():
        if m["dev"] != (split == "dev"):
            continue
        s, r = one(arm, m, params, program)
        rows.append(r)
        if save:
            Path(save).mkdir(parents=True, exist_ok=True)
            np.savez_compressed(Path(save) / f"{arm}_{m['key']}.npz", obs=np.array([o for o, _ in s.log]),
                                actions=np.array([a for _, a in s.log]), success=r["success"])
    if out:
        Path(out).write_text(json.dumps({"params": params, "rows": rows}, indent=1))
    print(arm, split, "success", sum(r["success"] for r in rows), "of", len(rows), "| lifted", sum(r["lifted"] for r in rows),
          "| median goal error", round(float(np.median([r["goal_error_m"] for r in rows])), 3))
    return rows


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {k[2:]: a[a.index(k) + 1] for k in ["--out", "--save", "--params"] if k in a}
    if "params" in opt:
        opt["params"] = json.loads(opt["params"])
    main(a[0], a[1], **opt)
