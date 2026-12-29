import math
import numpy as np


class Controller:
    HOVER_Z = 1.08      # height for approaching
    CARRY_Z = 1.10      # gripper height while carrying
    CAN_REST_Z = 0.86   # can center height when standing on the bin floor
    GRASP_DZ = 0.01     # grasp slightly above the can center

    # Aim nearer to the robot than the compartment center (reach limit)
    AIM_OFFSET = np.array([-0.035, -0.045])
    # Can center within these distances of the center: safely inside
    SAFE_X = 0.055
    SAFE_Y = 0.080

    def __init__(self):
        self.phase = "hover"
        self.count = 0
        self.hold = None
        self.prev_width = None
        self.history = []

    # ---------- helpers ----------
    def _go(self, phase):
        self.phase = phase
        self.count = 0
        self.prev_width = None
        self.history = []

    def _stalled(self, pos, window=10, tol=0.004):
        """True if pos moved less than tol over the last window steps."""
        self.history.append(np.array(pos, dtype=float))
        if len(self.history) <= window:
            return False
        moved = np.linalg.norm(self.history[-1] - self.history[-1 - window])
        return bool(moved < tol)

    def _inside(self, obj, tgt):
        return bool(abs(obj[0] - tgt[0]) < self.SAFE_X
                    and abs(obj[1] - tgt[1]) < self.SAFE_Y)

    @staticmethod
    def _rot_action(q, limit):
        """World-frame axis-angle action that restores the straight-down pose."""
        x, y, z, w = [float(v) for v in q]
        n = math.sqrt(x * x + y * y + z * z + w * w)
        if n < 1e-6:
            return np.zeros(3)
        x, y, z, w = x / n, y / n, z / n, w / n
        # q_err = q_des * conj(q), with q_des = [1, 0, 0, 0] (xyzw)
        ev = np.array([w, z, -y])
        ew = x
        if ew < 0:
            ev, ew = -ev, -ew
        s = float(np.linalg.norm(ev))
        if s < 1e-6:
            return np.zeros(3)
        angle = 2.0 * math.atan2(s, ew)
        return np.clip(ev / s * angle / 0.5, -limit, limit)

    def _command(self, obs, goal, grip, limit=1.0, gain=1.5, rot_limit=0.3):
        err = np.asarray(goal, dtype=float) - np.asarray(obs["eef_pos"], dtype=float)
        a = gain * err / 0.05
        m = float(np.max(np.abs(a)))
        if m > limit:
            a = a * (limit / m)   # keep the direction of motion
        rot = self._rot_action(obs["eef_quat"], rot_limit)
        out = np.nan_to_num(np.concatenate([a, rot, [grip]]))
        return [float(v) for v in np.clip(out, -1.0, 1.0)]

    # ---------- main ----------
    def act(self, obs):
        eef = np.array(obs["eef_pos"], dtype=float)
        obj = np.array(obs["object_pos"], dtype=float)
        tgt = np.array(obs["target_pos"], dtype=float)
        aim = tgt[:2] + self.AIM_OFFSET
        g = np.asarray(obs["gripper_qpos"], dtype=float)
        width = float(abs(g[0]) + abs(g[1]))
        self.count += 1

        # Lost the can while holding it
        if self.phase in ("lift", "carry", "lower"):
            if np.linalg.norm(obj - eef) > 0.065:
                in_box = (abs(obj[0] - tgt[0]) < 0.09
                          and abs(obj[1] - tgt[1]) < 0.115)
                if in_box:
                    self.hold = eef.copy()   # it fell into the right place
                    self._go("retreat")
                else:
                    self._go("hover")

        if self.phase == "hover":
            d = float(np.linalg.norm(obj[:2] - eef[:2]))
            if d > 0.03 and eef[2] < 0.98:
                goal = np.array([eef[0], eef[1], self.HOVER_Z])  # rise first
            else:
                goal = np.array([obj[0], obj[1], self.HOVER_Z])
                if d < 0.012 and width > 0.065:
                    self._go("descend")
            return self._command(obs, goal, -1.0)

        if self.phase == "descend":
            d = float(np.linalg.norm(obj[:2] - eef[:2]))
            gz = obj[2] + self.GRASP_DZ
            goal = np.array([obj[0], obj[1], gz])
            if d > 0.02 and eef[2] > obj[2] + 0.07:
                goal[2] = eef[2]   # align before going around the can
            if d < 0.012 and abs(eef[2] - gz) < 0.01:
                self.hold = goal.copy()
                self._go("close")
                return self._command(obs, self.hold, 1.0)
            if self.count > 70:
                if d < 0.025 and abs(eef[2] - gz) < 0.035:
                    self.hold = eef.copy()
                    self._go("close")
                    return self._command(obs, self.hold, 1.0)
                self._go("hover")
            return self._command(obs, goal, -1.0, limit=0.8)

        if self.phase == "close":
            stable = (self.prev_width is not None
                      and abs(width - self.prev_width) < 0.0008)
            self.prev_width = width
            if (self.count >= 8 and stable) or self.count >= 20:
                if width < 0.02:       # closed on nothing
                    self._go("hover")
                    return self._command(obs, eef, -1.0)
                self._go("lift")
            return self._command(obs, self.hold, 1.0)

        if self.phase == "lift":
            goal = np.array([self.hold[0], self.hold[1], self.CARRY_Z])
            if eef[2] > self.CARRY_Z - 0.03:
                self._go("carry")
            return self._command(obs, goal, 1.0, limit=0.8)

        if self.phase == "carry":
            off = obj[:2] - eef[:2]
            goal = np.array([aim[0] - off[0], aim[1] - off[1], self.CARRY_Z])
            stalled = self._stalled(eef)
            close_enough = np.linalg.norm(obj[:2] - aim) < 0.02
            if close_enough or (stalled and self._inside(obj, tgt)):
                self._go("lower")
            return self._command(obs, goal, 1.0, limit=0.9, rot_limit=0.15)

        if self.phase == "lower":
            off = obj - eef
            goal = np.array([aim[0] - off[0],
                             aim[1] - off[1],
                             self.CAN_REST_Z + 0.003 - off[2]])
            inside = self._inside(obj, tgt)
            if not inside:
                goal[2] = eef[2]       # stop descending until back inside
            stalled = self._stalled(eef)
            landed = obj[2] < self.CAN_REST_Z + 0.015
            if landed or (stalled and inside) or self.count > 80:
                self.hold = eef.copy()
                self._go("release")
                return self._command(obs, self.hold, -1.0, rot_limit=0.0)
            return self._command(obs, goal, 1.0, limit=0.6, rot_limit=0.15)

        if self.phase == "release":
            if (self.count >= 4 and width > 0.07) or self.count >= 12:
                self._go("retreat")
            return self._command(obs, self.hold, -1.0, rot_limit=0.0)

        # retreat: straight up first, then back towards the robot
        if eef[2] < 1.03 and self.count < 40:
            goal = np.array([self.hold[0], self.hold[1], self.HOVER_Z + 0.02])
        else:
            goal = np.array([tgt[0] - 0.12, tgt[1] - 0.20, self.HOVER_Z + 0.02])
        if self.count > 25 and eef[2] > 1.03:
            outside = (abs(obj[0] - tgt[0]) > 0.095
                       or abs(obj[1] - tgt[1]) > 0.12)
            if outside:
                self._go("hover")
        return self._command(obs, goal, -1.0, rot_limit=0.15)
