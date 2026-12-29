import math
import numpy as np


class Controller:
    HOVER_Z = 1.08      # height for approaching / retreating
    CARRY_Z = 1.14      # gripper height while carrying (can bottom stays above walls)
    CAN_REST_Z = 0.86   # can center height when standing on the bin floor
    GRASP_DZ = 0.01     # grasp slightly above the can center

    def __init__(self):
        self.phase = "hover"
        self.count = 0
        self.hold = None
        self.prev_width = None

    # ---------- helpers ----------
    def _go(self, phase):
        self.phase = phase
        self.count = 0
        self.prev_width = None

    @staticmethod
    def _rot_action(q):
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
        return np.clip(ev / s * angle / 0.5, -0.3, 0.3)

    def _command(self, obs, goal, grip, limit=1.0, gain=1.5):
        err = np.asarray(goal, dtype=float) - np.asarray(obs["eef_pos"], dtype=float)
        a = gain * err / 0.05
        m = float(np.max(np.abs(a)))
        if m > limit:
            a = a * (limit / m)   # keep the direction of motion
        out = np.concatenate([a, self._rot_action(obs["eef_quat"]), [grip]])
        out = np.nan_to_num(out)
        return [float(v) for v in np.clip(out, -1.0, 1.0)]

    # ---------- main ----------
    def act(self, obs):
        eef = np.array(obs["eef_pos"], dtype=float)
        obj = np.array(obs["object_pos"], dtype=float)
        tgt = np.array(obs["target_pos"], dtype=float)
        g = np.asarray(obs["gripper_qpos"], dtype=float)
        width = float(abs(g[0]) + abs(g[1]))
        self.count += 1

        # Lost the can while holding it: start again
        if self.phase in ("lift", "carry", "lower"):
            if np.linalg.norm(obj - eef) > 0.065:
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
            goal = np.array([tgt[0] - off[0], tgt[1] - off[1], self.CARRY_Z])
            if np.linalg.norm(obj[:2] - tgt[:2]) < 0.015:
                self._go("lower")
            return self._command(obs, goal, 1.0, limit=0.9)

        if self.phase == "lower":
            off = obj - eef
            goal = np.array([tgt[0] - off[0],
                             tgt[1] - off[1],
                             self.CAN_REST_Z + 0.003 - off[2]])
            if obj[2] < self.CAN_REST_Z + 0.012 or self.count > 60:
                self.hold = eef.copy()
                self._go("release")
                return self._command(obs, self.hold, -1.0)
            return self._command(obs, goal, 1.0, limit=0.7)

        if self.phase == "release":
            if (self.count >= 4 and width > 0.07) or self.count >= 12:
                self._go("retreat")
            return self._command(obs, self.hold, -1.0)

        # retreat: go straight up, then stay clear of the can
        goal = np.array([self.hold[0], self.hold[1], self.HOVER_Z + 0.04])
        if self.count > 15 and eef[2] > self.HOVER_Z - 0.03:
            outside = (abs(obj[0] - tgt[0]) > 0.09
                       or abs(obj[1] - tgt[1]) > 0.115)
            if outside:
                self._go("hover")
        return self._command(obs, goal, -1.0)
