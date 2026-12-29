"""Which object-to-gripper pose do the public v1.5 datasets store: the current object pose or a stale one?

robosuite issue 841 (ARISE-Initiative/robosuite) reports the sensor-order bug; this measures it in the data.
For each frame: rel = inverse(gripper pose at t) applied to the object pose at t (correct) or t-1 (lagged).
"""
import json
import numpy as np
from robosuite.utils import transform_utils as T
import sim


def rel(obj_pos, obj_quat, eef_pos, eef_quat):
    m = T.pose_inv(T.pose2mat((eef_pos, eef_quat)))
    p, q = T.mat2pose(T.pose_in_A_to_pose_in_B(T.pose2mat((obj_pos, obj_quat)), m))
    return p, q


def analyze(task):
    errs = {"current": [], "previous": []}
    first, moving = [], []
    with sim.dataset(task) as f:
        for name in f["data"]:
            o = f[f"data/{name}/obs"]
            obj, ep, eq = o["object"][:], o["robot0_eef_pos"][:], o["robot0_eef_quat"][:]
            # object layout: rel pos (0:3), rel quat (3:7), object pos (7:10), object quat (10:14)
            op, oq, stored = obj[:, 7:10], obj[:, 10:14], obj[:, 0:3]
            for t in range(len(obj)):
                cur = np.abs(rel(op[t], oq[t], ep[t], eq[t])[0] - stored[t]).max()
                if t == 0:
                    first.append(cur)
                    continue
                prev = np.abs(rel(op[t - 1], oq[t - 1], ep[t], eq[t])[0] - stored[t]).max()
                errs["current"].append(cur)
                errs["previous"].append(prev)
                if np.abs(op[t] - op[t - 1]).max() > 1e-3:
                    moving.append((cur, prev))
    m = np.array(moving)
    return {"frames_after_first": len(errs["current"]), "frames_object_moving": len(m),
            "moving_mean_error_vs_current_m": float(m[:, 0].mean()), "moving_mean_error_vs_previous_m": float(m[:, 1].mean()),
            "moving_max_error_vs_current_m": float(m[:, 0].max()),
            "first_frame_mean_error_m": float(np.mean(first)), "first_frames_wrong_over_1cm": int(sum(x > 0.01 for x in first)),
            "demos": len(first)}


if __name__ == "__main__":
    out = {t: analyze(t) for t in ["can", "square"]}
    print(json.dumps(out, indent=1))
    json.dump(out, open("results_audit_data.json", "w"), indent=1)
