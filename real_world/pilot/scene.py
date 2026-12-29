"""Tabletop pick-and-place scenes rebuilt from HO-Cap moves: a box of the object's size, its start and its goal."""
import json, logging, sys
from pathlib import Path
import numpy as np
import robosuite
from robosuite.environments.manipulation import lift as liftmod
from robosuite.utils import transform_utils as TU

logging.getLogger("robosuite_logs").setLevel(logging.ERROR)
ROOT = Path(__file__).resolve().parents[2]
H = ROOT / "data/hocap"
DEV_SUBJECTS = {"subject_1", "subject_2", "subject_3"}
TABLE, HORIZON, MAX_WIDTH = 0.8, 400, 0.07


def qmat(q):
    return TU.quat2mat(np.asarray(q, float) / np.linalg.norm(q))


class Box(liftmod.Lift):
    half = (0.02, 0.02, 0.02)

    def _load_model(self):
        orig = liftmod.BoxObject
        liftmod.BoxObject = lambda **kw: orig(**{**kw, "size_min": self.half, "size_max": self.half, "density": 400})
        try:
            super()._load_model()
        finally:
            liftmod.BoxObject = orig


def moves():
    """Usable moves in scene coordinates. The table centre is midway between start and goal; z is from the box bottom."""
    info = [m for m in json.loads((H / "moves.json").read_text()) if m["width"] <= MAX_WIDTH]
    z = np.load(H / "moves.npz", allow_pickle=False)
    out = []
    for m in info:
        obj, hand = z[m["key"] + "_obj"], z[m["key"] + "_hand"]  # (30 frames a second, qxyzw+xyz), (frames, 21, 3)
        first = obj[m["onset"]]
        local = qmat(first[:4]).T @ np.array(m["centre_offset"])
        centre = np.array([p[4:] + qmat(p[:4]) @ local for p in obj])
        c0, c1 = centre[m["onset"]], centre[m["end"]]
        shift = np.array([(c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2, c0[2] - (TABLE + m["height"] / 2)])
        yaw = m["yaw"]
        out.append({"key": m["key"], "subject": m["subject"], "object": m["object"], "dev": m["subject"] in DEV_SUBJECTS,
                    "half": (m["width"] / 2, m["length"] / 2, m["height"] / 2), "yaw": yaw,
                    "start": c0 - shift, "goal": c1 - shift, "centre": (centre - shift)[::3], "hand": (hand - shift)[::3],  # 30 -> 10 Hz
                    "onset": m["onset"] // 3, "end": m["end"] // 3})
    return out


def make(half):
    Box.half = tuple(float(v) for v in half)
    return Box(robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False,
               ignore_done=True, initialization_noise=None, hard_reset=True)


class Scene:
    def __init__(self, m):
        self.m, self.env = m, make(m["half"])
        self.env.reset()
        sim = self.env.sim
        yaw = m["yaw"]
        pos = np.array([m["start"][0], m["start"][1], TABLE + m["half"][2] + 0.001])
        sim.data.set_joint_qpos("cube_joint0", np.r_[pos, np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)])
        sim.data.set_joint_qvel("cube_joint0", np.zeros(6))
        sim.forward()
        self.goal = np.array([m["goal"][0], m["goal"][1], TABLE + m["half"][2]])
        self.site = sim.model.site_name2id(self.env.robots[0].gripper["right"].important_sites["grip_site"])
        self.body = sim.model.body_name2id("cube_main")
        self.o = self.env._get_observations(force_update=True)
        self.top, self.steps, self.log = 0.0, 0, []

    def eef(self):
        d = self.env.sim.data
        return np.array(d.site_xpos[self.site]), np.array(d.site_xmat[self.site]).reshape(3, 3)

    def box(self):
        d = self.env.sim.data
        return np.array(d.body_xpos[self.body]), TU.convert_quat(np.array(d.body_xquat[self.body]), to="xyzw")

    def view(self):
        """Everything a controller or policy may read."""
        pos, mat = self.eef()
        bp, bq = self.box()
        return {"eef_pos": pos, "eef_quat": TU.mat2quat(mat), "gripper_qpos": np.array(self.o["robot0_gripper_qpos"]),
                "object_pos": bp, "object_quat": bq, "object_half_size": np.array(self.m["half"]), "goal_pos": self.goal.copy()}

    def step(self, action):
        action = np.clip(np.asarray(action, float), -1, 1)
        assert action.shape == (7,)
        v = self.view()
        self.log.append((np.r_[v["object_pos"] - v["eef_pos"], v["goal_pos"] - v["object_pos"], v["eef_pos"], v["eef_quat"],
                               v["object_quat"], v["gripper_qpos"], v["object_half_size"]].astype(np.float32),
                         action.astype(np.float32)))
        self.o = self.env.step(action)[0]
        self.steps += 1
        self.top = max(self.top, self.box()[0][2] - (TABLE + self.m["half"][2]))

    def success(self):
        """Lifted at least 4 cm, then resting within 3 cm of the goal with the gripper off it."""
        p = self.box()[0]
        touching = self.env.check_contact(self.env.robots[0].gripper["right"], self.env.cube)
        return bool(self.top >= 0.04 and np.linalg.norm(p[:2] - self.goal[:2]) <= 0.03 and abs(p[2] - self.goal[2]) <= 0.02
                    and not touching)

    def pads(self):
        """Closing axis of the gripper, in the grip site's frame."""
        d, m = self.env.sim.data, self.env.sim.model
        a, b = (np.array(d.geom_xpos[m.geom_name2id(f"gripper0_right_finger{i}_pad_collision")]) for i in (1, 2))
        return self.eef()[1].T @ (a - b)
