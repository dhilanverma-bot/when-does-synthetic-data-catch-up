import math
import numpy as np


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ])


def quat_to_rotvec(q):
    q = q / (np.linalg.norm(q) + 1e-12)
    if q[3] < 0:
        q = -q
    s = np.linalg.norm(q[:3])
    if s < 1e-8:
        return np.zeros(3)
    return q[:3] / s * (2.0 * math.atan2(s, q[3]))


class Controller:
    HOVER_Z = 1.05
    TRAVEL_Z = 1.13
    OPEN = -1.0
    CLOSE = 1.0

    def __init__(self):
        self.phase = "hover"
        self.count = 0
        self.yaw = 0.0
        self.hold = None
        self.prev_width = None
        self.stable = 0

    # ---------- helpers ----------
    def _go(self, phase):
        self.phase = phase
        self.count = 0
        self.stable = 0
        self.prev_width = None

    def _command(self, eef, quat, goal, grip, max_xy=1.0, max_z=1.0):
        a = np.zeros(7)
        d = (np.asarray(goal, dtype=float) - eef) / 0.05 * 1.5
        n = np.linalg.norm(d[:2])
        if n > max_xy:
            d[:2] *= max_xy / n
        d[2] = np.clip(d[2], -max_z, max_z)
        a[:3] = d
        a[3:6] = np.clip(self._rot_err(quat) / 0.5, -0.3, 0.3)
        a[6] = grip
        return [float(v) for v in np.clip(a, -1.0, 1.0)]

    def _rot_err(self, quat):
        qz = np.array([0.0, 0.0, math.sin(self.yaw / 2), math.cos(self.yaw / 2)])
        want = quat_mul(qz, np.array([1.0, 0.0, 0.0, 0.0]))
        conj = np.array([-quat[0], -quat[1], -quat[2], quat[3]])
        return quat_to_rotvec(quat_mul(want, conj))

    @staticmethod
    def _can_axis(q):
        x, y, z, w = q / (np.linalg.norm(q) + 1e-12)
        return np.array([2 * (x * z + w * y),
                         2 * (y * z - w * x),
                         1 - 2 * (x * x + y * y)])

    def _update_yaw(self, obj_quat):
        """Upright can: yaw 0. Fallen can: close across its axis."""
        ax = self._can_axis(obj_quat)
        if abs(ax[2]) > 0.7:
            self.yaw = 0.0
            return
        yaw = math.atan2(ax[1], ax[0])
        while yaw > math.pi / 2:
            yaw -= math.pi
        while yaw <= -math.pi / 2:
            yaw += math.pi
        # avoid flipping between the two equivalent grasps near +-90 deg
        if abs(yaw - self.yaw) > math.pi / 2:
            alt = yaw - math.pi if yaw > 0 else yaw + math.pi
            if abs(alt) < 1.8:
                yaw = alt
        self.yaw = yaw

    # ---------- main ----------
    def act(self, obs):
        eef = np.asarray(obs["eef_pos"], dtype=float)
        quat = np.asarray(obs["eef_quat"], dtype=float)
        grip_q = np.asarray(obs["gripper_qpos"], dtype=float)
        obj = np.asarray(obs["object_pos"], dtype=float)
        obj_quat = np.asarray(obs["object_quat"], dtype=float)
        target = np.asarray(obs["target_pos"], dtype=float)

        width = abs(grip_q[0] - grip_q[1])
        self.count += 1
        xy_err = np.linalg.norm(obj[:2] - eef[:2])
        lost = np.linalg.norm(obj - eef) > 0.07

        # Rise with an open gripper before trying again
        if self.phase == "reset":
            if self.hold is None:
                self.hold = eef.copy()
            if eef[2] > self.HOVER_Z - 0.03 or self.count > 50:
                self._go("hover")
            else:
                goal = [self.hold[0], self.hold[1], self.HOVER_Z + 0.02]
                return self._command(eef, quat, goal, self.OPEN)

        if self.phase == "hover":
            self._update_yaw(obj_quat)
            rot = np.linalg.norm(self._rot_err(quat))
            if (xy_err < 0.01 and rot < 0.12 and width > 0.07) or \
                    (self.count > 90 and xy_err < 0.015):
                self._go("descend")
            else:
                goal = [obj[0], obj[1], self.HOVER_Z]
                return self._command(eef, quat, goal, self.OPEN)

        if self.phase == "descend":
            grasp_z = max(obj[2] + 0.005, 0.82)
            z_err = abs(eef[2] - grasp_z)
            if (z_err < 0.008 and xy_err < 0.01) or \
                    (self.count > 40 and z_err < 0.025 and xy_err < 0.02):
                self.hold = np.array([obj[0], obj[1], eef[2]])
                self._go("close")
            elif self.count > 70:
                self.hold = eef.copy()
                self._go("reset")
                return self._command(eef, quat, eef, self.OPEN)
            else:
                # pause the descent if not centred over the can
                z = grasp_z if xy_err < 0.015 else max(eef[2], grasp_z)
                return self._command(eef, quat, [obj[0], obj[1], z],
                                     self.OPEN, max_xy=0.5, max_z=0.8)

        if self.phase == "close":
            if self.prev_width is not None and \
                    abs(width - self.prev_width) < 0.0008:
                self.stable += 1
            else:
                self.stable = 0
            self.prev_width = width
            if (self.count >= 8 and self.stable >= 3) or self.count > 25:
                if width < 0.015 or lost:
                    self.hold = eef.copy()
                    self._go("reset")
                    return self._command(eef, quat, eef, self.OPEN)
                self.hold = eef.copy()
                self._go("lift")
            else:
                return self._command(eef, quat, self.hold, self.CLOSE,
                                     max_xy=0.3, max_z=0.3)

        # Can slipped out while being carried
        if self.phase in ("lift", "carry", "lower") and lost:
            self.hold = eef.copy()
            self._go("reset")
            return self._command(eef, quat, eef, self.OPEN)

        if self.phase == "lift":
            if eef[2] > self.TRAVEL_Z - 0.03:
                self._go("carry")
            else:
                goal = [self.hold[0], self.hold[1], self.TRAVEL_Z]
                return self._command(eef, quat, goal, self.CLOSE, max_z=0.8)

        # Place the can itself, not the gripper, at the target
        offset = eef[:2] - obj[:2]
        place_xy = target[:2] + offset
        place_err = np.linalg.norm(obj[:2] - target[:2])

        if self.phase == "carry":
            if place_err < 0.015 or (self.count > 100 and place_err < 0.04):
                self._go("lower")
            else:
                goal = [place_xy[0], place_xy[1], self.TRAVEL_Z]
                return self._command(eef, quat, goal, self.CLOSE)

        if self.phase == "lower":
            upright = abs(self._can_axis(obj_quat)[2]) > 0.7
            rest_z = target[2] + (0.06 if upright else 0.035)
            if obj[2] < rest_z + 0.012 or self.count > 60:
                self.hold = eef.copy()
                self._go("release")
            else:
                goal_z = eef[2] + (rest_z + 0.004 - obj[2])
                goal = [place_xy[0], place_xy[1], goal_z]
                return self._command(eef, quat, goal, self.CLOSE,
                                     max_xy=0.4, max_z=0.7)

        if self.phase == "release":
            if (self.count >= 5 and width > 0.072) or self.count > 15:
                self._go("retreat")
            else:
                return self._command(eef, quat, self.hold, self.OPEN,
                                     max_xy=0.2, max_z=0.2)

        # retreat: go straight up, then verify the placement
        if eef[2] > self.TRAVEL_Z - 0.04 and self.count > 10:
            d = np.abs(obj[:2] - target[:2])
            if d[0] > 0.09 or d[1] > 0.115:
                self._go("hover")
        goal = [self.hold[0], self.hold[1], self.TRAVEL_Z]
        return self._command(eef, quat, goal, self.OPEN)
