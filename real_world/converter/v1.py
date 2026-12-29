"""v0 (the pilot converter) with switchable options. Same inputs: fingertip paths, onset/end, own end-effector pose.
With the defaults below it issues the same actions as v0."""
import numpy as np
from v0 import PARAMS as P0, action, down, fill

PARAMS = {**P0, "tilt": False, "settle_tol": 0.0, "settle_max": 40, "gain": 1.0, "z_offset": 0.0, "lift": 0.0, "release": "end", "grasp": "onset"}


def frame(gap, yaw, tilt, ref):
    """Goal gripper frame. With tilt, the closing axis keeps the recorded 3-D direction of the fingertip line."""
    if not tilt:
        return down(yaw, ref)
    x = gap / np.linalg.norm(gap)
    if x @ ref < 0:
        x = -x
    z = np.array([0.0, 0.0, -1.0]) - x * -x[2]
    z /= np.linalg.norm(z)
    return np.column_stack([x, np.cross(z, x), z])


def replay(read_eef, step, thumb, index, on, off, params=PARAMS):
    p = params
    thumb, index = fill(thumb), fill(index)
    pinch, gap = (thumb + index) / 2, index - thumb
    off = min(off, len(pinch) - 1)
    far = lambda: np.linalg.norm(pinch[:, :2] - pinch[on, :2], axis=1)  # horizontal distance from the pick-up
    if p["release"] == "far":
        # the object keeps settling after it is let go: release at the low point of the far end of the carry
        d = far()[on:off + 1]
        c = on + np.flatnonzero(d >= d.max() - 0.02)
        off = int(c[np.argmin(pinch[c, 2])])
    if p["grasp"] == "low":
        # an early bump can look like the pick-up: grasp at the low point of the path before it leaves the start
        k0 = max(on - 5, 0)
        leave = np.flatnonzero(far()[k0:off + 1] > 0.10)
        k1 = k0 + int(leave[0]) if len(leave) else off
        if k1 > k0:
            on = k0 + int(np.argmin(pinch[k0:k1, 2]))
    on = max(on - p["lead"], 0)
    yaws = np.unwrap(np.arctan2(gap[:, 1], gap[:, 0]), period=np.pi)
    yaw_at = lambda k: float(np.interp(k, np.arange(len(yaws)), yaws)) if p["yaw"] else np.pi / 2
    vec = lambda a, k: np.array([np.interp(k, np.arange(len(a)), a[:, c]) for c in range(3)])
    at = lambda k: vec(pinch, k) + [0, 0, p["z_offset"]]
    goal = lambda k, ref: frame(vec(gap, k), yaw_at(k), p["tilt"], ref)
    counts, errors = {"added": 0, "recorded": 0, "dwell": 0}, []

    def send(target, k, grip, kind):
        pos, mat = read_eef()
        step(action(pos, mat, pos + (target - pos) * p["gain"], goal(k, mat[:, 0]), grip))
        counts[kind] += 1

    def go(k, grip, kind, up=0.0):
        target = at(k) + [0, 0, up]
        send(target, k, grip, kind)
        if kind == "recorded":
            errors.append(float(np.linalg.norm(read_eef()[0] - target)))

    def settle(k, grip):
        """Closed loop on proprioception: wait at a pose until the arm is actually there."""
        for _ in range(p["settle_max"] if p["settle_tol"] > 0 else 0):
            if np.linalg.norm(read_eef()[0] - at(k)) <= p["settle_tol"]:
                break
            send(at(k), k, grip, "dwell")

    home = read_eef()[0]
    for i in range(1, p["approach_steps"] + 1):
        send(home + (at(0) - home) * i / p["approach_steps"], 0, -1, "added")
    stride = 0.5 * p["speed"]
    for k in np.arange(0, on, stride):
        go(k, -1, "recorded")
    grasp = on + p["lead"]
    settle(grasp, -1)
    for _ in range(p["close_steps"]):
        go(grasp, 1, "dwell")
    for k in np.arange(grasp, off, stride):
        # optional extra clearance during the carry, zero at both ends
        go(k, 1, "recorded", p["lift"] * float(np.sin(np.pi * (k - grasp) / max(off - grasp, 1e-9))))
    settle(off, 1)
    for _ in range(p["open_steps"]):
        go(off, -1, "dwell")
    for k in np.arange(off, len(pinch) - 1 + 1e-9, stride):
        go(k, -1, "recorded")
    for _ in range(10):
        go(len(pinch) - 1, -1, "dwell")
    return counts, float(np.mean(errors)) if errors else None
