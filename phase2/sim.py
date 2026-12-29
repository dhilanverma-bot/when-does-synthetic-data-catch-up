"""Robosuite environments matching the robomimic v1.5 proficient-human datasets (low-dimensional state)."""
import json, logging
from pathlib import Path
import h5py
import numpy as np
import robosuite

logging.getLogger("robosuite_logs").setLevel(logging.ERROR)
DATA = Path(__file__).resolve().parent.parent / "data/v1.5"
KEYS = ["object", "robot0_eef_pos", "robot0_eef_quat", "robot0_gripper_qpos"]  # robomimic low_dim observation set
HORIZON = {"lift": 400, "can": 400, "square": 400}


def dataset(task):
    return h5py.File(DATA / task / "ph/low_dim_v15.hdf5", "r")


def make(task):
    with dataset(task) as f:
        meta = json.loads(f["data"].attrs["env_args"])
    kw = dict(meta["env_kwargs"])
    kw.update(has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True)
    kw.pop("env_name", None)
    return robosuite.make(meta["env_name"], **kw)


def observe(o):
    return np.concatenate([o["object-state" if k == "object" else k] for k in KEYS]).astype(np.float32)


def replay(env, demo):
    env.reset()
    env.sim.set_state_from_flattened(demo["states"][0])
    env.sim.forward()
    o = env._get_observations(force_update=True)
    err = np.abs(observe(o) - np.concatenate([demo["obs"][k][0] for k in KEYS])).max()
    ok = False
    for a in demo["actions"][:]:
        o = env.step(a)[0]
        ok = ok or bool(env._check_success())
    return ok, float(err)


OBJECT = {"lift": "cube", "can": "Can", "square": "SquareNut"}


def relative(obj_pos, obj_quat, eef_pos, eef_quat):
    from robosuite.utils import transform_utils as T
    inv = T.pose_inv(T.pose2mat((eef_pos, eef_quat)))
    return T.mat2pose(T.pose_in_A_to_pose_in_B(T.pose2mat((obj_pos, obj_quat)), inv))


class Observer:
    """Policy observation computed from the current step, not from whatever order the sensors ran in.

    mode "lagged" reproduces the public datasets (object-to-gripper pose uses the previous step's object pose);
    mode "fixed" uses the current object pose. Lift has no lag in either mode.
    """

    def __init__(self, env, task, mode):
        self.env, self.task, self.mode, self.prev = env, task, mode, None

    def pose(self):
        from robosuite.utils import transform_utils as T
        name = OBJECT[self.task]
        sim_ = self.env.sim
        body = sim_.model.body_name2id(name + "_main")
        return (np.array(sim_.data.body_xpos[body]), T.convert_quat(np.array(sim_.data.body_xquat[body]), to="xyzw"))

    def __call__(self, o):
        pos, quat = self.pose()
        eef_pos, eef_quat = o["robot0_eef_pos"], o["robot0_eef_quat"]
        if self.task == "lift":
            obj = o["object-state"]
        else:
            use = (pos, quat) if self.mode == "fixed" or self.prev is None else self.prev
            rp, rq = relative(use[0], use[1], eef_pos, eef_quat)
            obj = np.concatenate([rp, rq, pos, quat])
        self.prev = (pos, quat)
        return np.concatenate([obj, eef_pos, eef_quat, o["robot0_gripper_qpos"]]).astype(np.float32)


def set_state(env, state):
    env.reset()
    env.sim.set_state_from_flattened(state)
    env.sim.forward()
    for _ in range(2):  # one forced update leaves the object-relative sensors stale
        o = env._get_observations(force_update=True)
    return o


def initial_states(task, n, seed):
    env = make(task)
    np.random.seed(seed)
    env.rng = np.random.default_rng(seed)
    if getattr(env, "placement_initializer", None) is not None:
        for s in [env.placement_initializer] + list(getattr(env.placement_initializer, "samplers", {}).values()):
            s.rng = env.rng
    states = []
    for _ in range(n):
        env.reset()
        states.append(np.array(env.sim.get_state().flatten()))
    return states


def human_demos(task, mode):
    """[(observations, actions)] from the public proficient-human file. "fixed" recomputes the lagged field."""
    out = []
    with dataset(task) as f:
        for i in range(len(f["data"])):
            d = f[f"data/demo_{i}"]
            o = {k: d["obs"][k][:] for k in KEYS}
            obj = o["object"].copy()
            if mode == "fixed" and task != "lift":
                for t in range(len(obj)):
                    rp, rq = relative(obj[t, 7:10], obj[t, 10:14], o["robot0_eef_pos"][t], o["robot0_eef_quat"][t])
                    obj[t, 0:3], obj[t, 3:7] = rp, rq
            x = np.concatenate([obj] + [o[k] for k in KEYS[1:]], axis=1).astype(np.float32)
            out.append((x, d["actions"][:].astype(np.float32)))
    return out
