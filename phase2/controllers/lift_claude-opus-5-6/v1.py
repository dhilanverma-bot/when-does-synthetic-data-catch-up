import math
import numpy as np


def quat_to_mat(q):
    q = np.asarray(q, dtype=float)
    n = np.linalg.norm(q)
    if n < 1e-9:
        return np.eye(3)
    x, y, z, w = q / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def rot_error(R_des, R_cur):
    """World-frame axis-angle vector that rotates R_cur onto R_des."""
    E = R_des @ R_cur.T
    v = 0.5 * np.array([E[2, 1] - E[1, 2],
                        E[0, 2] - E[2, 0],
                        E[1, 0] - E[0, 1]])
    s = np.linalg.norm(v)
    c = 0.5 * (np.trace(E) - 1.0)
    if s < 1e-8:
        return np.zeros(3)
    return v / s * math.atan2(s, c)


class Controller:
    TABLE_Z = 0.80
    HOVER = 0.10
    LIFT = 0.16

    def __init__(self):
        self.finger_dir = None      # desired horizontal finger axis
        self.hold = None            # position held while closing / releasing
        self.grasp_obj_z = None
        self.prev_width = None
        self.still = 0
        self._go("hover")

    def _go(self, phase):
        self.phase = phase
        self.t = 0

    def _update_finger_dir(self, R_obj, R_eef):
        """Pick the horizontal cube face normal closest to the reference."""
        ref = self.finger_dir
        if ref is None:
            ref = np.array([R_eef[0, 1], R_eef[1, 1], 0.0])
            n = np.linalg.norm(ref)
            ref = ref / n if n > 1e-6 else np.array([0.0, -1.0, 0.0])
        up = int(np.argmax(np.abs(R_obj[2, :])))
        best, best_dot = ref, -2.0
        for i in range(3):
            if i == up:
                continue
            a = np.array([R_obj[0, i], R_obj[1, i], 0.0])
            n = np.linalg.norm(a)
            if n < 1e-6:
                continue
            a /= n
            for s in (1.0, -1.0):
                d = float(np.dot(s * a, ref))
                if d > best_dot:
                    best, best_dot = s * a, d
        self.finger_dir = best

    def act(self, obs):
        eef = np.array(obs["eef_pos"], dtype=float)
        obj = np.array(obs["object_pos"], dtype=float)
        R = quat_to_mat(obs["eef_quat"])
        R_obj = quat_to_mat(obs["object_quat"])
        g = np.asarray(obs["gripper_qpos"], dtype=float)
        width = abs(float(g[0] - g[1]))

        if self.phase in ("hover", "descend") or self.finger_dir is None:
            self._update_finger_dir(R_obj, R)

        # Desired orientation: tool z straight down, tool y on the finger axis
        z_ax = np.array([0.0, 0.0, -1.0])
        y_ax = self.finger_dir
        x_ax = np.cross(y_ax, z_ax)
        R_des = np.column_stack([x_ax, y_ax, z_ax])
        rerr = rot_error(R_des, R)
        ang = float(np.linalg.norm(rerr))

        self.t += 1
        xy_err = float(np.linalg.norm(obj[:2] - eef[:2]))
        grasp_z = max(obj[2] - 0.002, self.TABLE_Z + 0.012)

        # ---- phase transitions ----
        if self.phase == "hover":
            above = eef[2] > obj[2] + 0.05
            aligned = xy_err < 0.008 and ang < 0.06
            roughly = self.t > 80 and xy_err < 0.015 and ang < 0.15
            if above and width > 0.06 and (aligned or roughly):
                self._go("descend")

        elif self.phase == "descend":
            zerr = abs(eef[2] - grasp_z)
            ready = zerr < 0.006 and xy_err < 0.008 and ang < 0.10
            late = self.t > 50 and zerr < 0.015 and xy_err < 0.015
            if ready or late:
                self.hold = np.array([obj[0], obj[1], grasp_z])
                self.grasp_obj_z = obj[2]
                self.prev_width = width
                self.still = 0
                self._go("close")
            elif self.t > 90:
                self._go("hover")

        elif self.phase == "close":
            if abs(width - self.prev_width) < 0.0008:
                self.still += 1
            else:
                self.still = 0
            self.prev_width = width
            if (self.t >= 8 and self.still >= 3 and width < 0.07) or self.t > 25:
                if width < 0.015:           # closed on nothing
                    self.hold = eef.copy()
                    self._go("release")
                else:
                    self._go("lift")

        elif self.phase == "lift":
            dist = float(np.linalg.norm(obj - eef))
            if self.t > 5 and (width < 0.015 or dist > 0.045):
                self.hold = eef.copy()      # dropped or slipped
                self._go("release")

        elif self.phase == "release":
            if (self.t >= 5 and width > 0.07) or self.t > 15:
                self.finger_dir = None
                self._update_finger_dir(R_obj, R)
                self._go("hover")

        # ---- targets ----
        grip = -1.0
        max_xy, max_z = 1.0, 1.0

        if self.phase == "hover":
            target = np.array([obj[0], obj[1], obj[2] + self.HOVER])
            # If low and off to the side, rise before moving sideways
            if eef[2] < obj[2] + 0.05 and xy_err > 0.01:
                target[:2] = eef[:2]

        elif self.phase == "descend":
            target = np.array([obj[0], obj[1], grasp_z])
            max_z = 0.6
            # Stop going down if misaligned while still above the cube
            if eef[2] > obj[2] + 0.035 and (xy_err > 0.015 or ang > 0.2):
                target[2] = eef[2]

        elif self.phase == "close":
            target = self.hold
            max_xy = max_z = 0.3
            grip = 1.0

        elif self.phase == "lift":
            target = np.array([self.hold[0], self.hold[1],
                               self.grasp_obj_z + self.LIFT])
            max_xy, max_z = 0.3, 0.5
            grip = 1.0

        else:  # release
            target = self.hold

        # ---- proportional control ----
        dp = 1.2 * (target - eef) / 0.05
        dp[:2] = np.clip(dp[:2], -max_xy, max_xy)
        dp[2] = np.clip(dp[2], -max_z, max_z)
        dr = np.clip(rerr / 0.5, -0.5, 0.5)

        a = np.concatenate([dp, dr, [grip]])
        a = np.clip(np.nan_to_num(a), -1.0, 1.0)
        return [float(v) for v in a]
