"""AI-written pick-and-place program (author: Claude, this session). Reads only scene.Scene.view(); written from the
development moves. reset() then act(view) -> 7-D action."""
import numpy as np
from robosuite.utils import transform_utils as TU
import retarget

phase, count = 0, 0


def reset():
    global phase, count
    phase, count = 0, 0


def act(v):
    global phase, count
    pos, mat = v["eef_pos"], TU.quat2mat(v["eef_quat"])
    obj, goal, half = v["object_pos"], v["goal_pos"], v["object_half_size"]
    x = TU.quat2mat(v["object_quat"])[:, 0]  # the box's narrow side
    goal_mat = retarget.down(np.arctan2(x[1], x[0]), mat[:, 0])
    depth = max(half[2] - 0.02, 0.0)  # grip no lower than 2 cm below the top
    above = 0.8 + 2 * half[2] + 0.08
    grip = -1.0 if phase < 2 or phase >= 6 else 1.0
    if phase == 0:  # over the object
        target = np.array([obj[0], obj[1], above])
    elif phase == 1:  # down
        target = obj + [0, 0, depth]
    elif phase == 2:  # close
        target = obj + [0, 0, depth]
    elif phase == 3:  # lift
        target = np.array([pos[0], pos[1], above + 0.02])
    elif phase == 4:  # carry: keep the box, not the gripper, over the goal
        target = np.array([goal[0] + pos[0] - obj[0], goal[1] + pos[1] - obj[1], above + 0.02])
    elif phase == 5:  # set down
        target = np.array([goal[0] + pos[0] - obj[0], goal[1] + pos[1] - obj[1], pos[2] - (obj[2] - goal[2]) - 0.005])
    elif phase == 6:  # open
        target = pos.copy()
    else:  # retreat
        target = np.array([pos[0], pos[1], above])
    a = retarget.action(pos, mat, target, goal_mat, grip)
    d = np.linalg.norm(target - pos)
    count += 1
    done = {0: d < 0.015 and count > 5, 1: d < 0.01, 2: count >= 12, 3: obj[2] > goal[2] + 0.06 or d < 0.015,
            4: np.linalg.norm(goal[:2] - obj[:2]) < 0.01, 5: obj[2] - goal[2] < 0.006, 6: count >= 10, 7: False}[phase]
    if done or count > 80 and phase < 7:
        phase, count = phase + 1, 0
    return a
