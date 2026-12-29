"""Turns thumb-tip and index-tip paths into Panda end-effector actions. Used unchanged for human hands and for the
teleoperation positive control. Inputs are 10 Hz samples; `on`/`off` are the samples where the object starts and stops moving."""
import numpy as np
from robosuite.utils import transform_utils as TU

PARAMS = {"speed": 0.15, "lead": 1, "close_steps": 12, "open_steps": 10, "approach_steps": 30, "yaw": True}


def down(yaw, axis_sign_ref):
    """Top-down gripper whose closing axis (site x) has heading yaw, picking the sign nearest the current one."""
    x = np.array([np.cos(yaw), np.sin(yaw), 0.0])
    if x @ axis_sign_ref < 0:
        x = -x
    z = np.array([0.0, 0.0, -1.0])
    return np.column_stack([x, np.cross(z, x), z])


def action(pos, mat, target, goal_mat, grip):
    rot = TU.quat2axisangle(TU.mat2quat(goal_mat @ mat.T))
    return np.r_[np.clip((target - pos) / 0.05, -1, 1), np.clip(rot / 0.5, -1, 1), grip]


def fill(a):
    a = np.array(a, float)
    t = np.arange(len(a))
    for c in range(a.shape[1]):
        ok = ~np.isnan(a[:, c])
        a[:, c] = np.interp(t, t[ok], a[ok, c])
    return a


def replay(read_eef, step, thumb, index, on, off, params=PARAMS):
    """read_eef() -> (pos, mat); step(action). Returns counts of steps by origin and the mean tracking error."""
    thumb, index = fill(thumb), fill(index)
    pinch, gap = (thumb + index) / 2, index - thumb
    on, off = max(on - params["lead"], 0), min(off, len(pinch) - 1)
    yaws = np.unwrap(np.arctan2(gap[:, 1], gap[:, 0]), period=np.pi)
    yaw_at = lambda k: float(np.interp(k, np.arange(len(yaws)), yaws)) if params["yaw"] else np.pi / 2
    at = lambda k: np.array([np.interp(k, np.arange(len(pinch)), pinch[:, c]) for c in range(3)])
    counts, errors = {"added": 0, "recorded": 0, "dwell": 0}, []

    def go(k, grip, kind):
        pos, mat = read_eef()
        target = at(k)
        step(action(pos, mat, target, down(yaw_at(k), mat[:, 0]), grip))
        counts[kind] += 1
        if kind == "recorded":
            errors.append(float(np.linalg.norm(read_eef()[0] - target)))

    # reach the first recorded sample from the robot's home pose (these steps are not from the recording)
    home = read_eef()[0]
    for i in range(1, params["approach_steps"] + 1):
        pos, mat = read_eef()
        step(action(pos, mat, home + (at(0) - home) * i / params["approach_steps"], down(yaw_at(0), mat[:, 0]), -1))
        counts["added"] += 1
    stride = 0.5 * params["speed"]  # samples per 20 Hz control step
    for k in np.arange(0, on, stride):
        go(k, -1, "recorded")
    for _ in range(params["close_steps"]):
        go(on + params["lead"], 1, "dwell")
    for k in np.arange(on + params["lead"], off, stride):
        go(k, 1, "recorded")
    for _ in range(params["open_steps"]):
        go(off, -1, "dwell")
    for k in np.arange(off, len(pinch) - 1 + 1e-9, stride):
        go(k, -1, "recorded")
    for _ in range(10):
        go(len(pinch) - 1, -1, "dwell")
    return counts, float(np.mean(errors)) if errors else None
