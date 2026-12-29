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


def rot_error(q_des, q_cur):
    """World-frame axis-angle vector rotating q_cur onto q_des (xyzw)."""
    conj = np.array([-q_cur[0], -q_cur[1], -q_cur[2], q_cur[3]])
    q = quat_mul(q_des, conj)
    q = q / (np.linalg.norm(q) + 1e-12)
    if q[3] < 0:
        q = -q
    s = np.linalg.norm(q[:3])
    if s < 1e-8:
        return np.zeros(3)
    return q[:3] / s * (2.0 * math.atan2(s, q[3]))


class Controller:
    TRAVEL_Z = 1.10      # gripper height when moving between bins
    SAFE_Z = 1.07        # minimum height before moving sideways with the can
    POS_GAIN = 1.4
    OPEN, CLOSE = -1.0, 1.0

    # The compartment center is at the edge of the arm's reach, so drop the
    # can short of it, on the robot's side of the compartment.
    DROP_OFFSET = np.array([-0.04, -0.05])
    # Can center within this distance of the compartment center: safe to drop
    SAFE_HALF = np.array([0.06, 0.085])
    RELEASE_H = 0.085    # can center above the floor at release (rests at 0.06)

    def __init__(self):
        self.yaw = 0.0
        self.hold_xy = None
        self._go("approach")

    def _go(self, state):
        self.state = state
        self.t = 0
        self.still = 0
        self.last_width = None
        self.last_eef = None

    def _command(self, eef, quat, goal, grip, max_speed=1.0):
        d = (np.asarray(goal, dtype=float) - eef) / 0.05 * self.POS_GAIN
        m = np.max(np.abs(d))
        if m > max_speed:
            d = d * (max_speed / m)
        # Pointing down, turned by self.yaw about world z
        qz = np.array([0.0, 0.0, math.sin(self.yaw / 2), math.cos(self.yaw / 2)])
        q_des = quat_mul(qz, np.array([1.0, 0.0, 0.0, 0.0]))
        r = np.clip(rot_error(q_des, quat) / 0.5, -0.5, 0.5)
        a = np.concatenate([d, r, [grip]])
        return [float(v) for v in np.clip(a, -1.0, 1.0)]

    def _update_yaw(self, oq):
        """Upright can: any yaw works. Tipped can: close across its axis."""
        x, y, z, w = oq
        axis = np.array([2 * (x * z + w * y),
                         2 * (y * z - w * x),
                         1 - 2 * (x * x + y * y)])
        if abs(axis[2]) < 0.7:
            yaw = math.atan2(axis[1], axis[0])
            if yaw > math.pi / 2:
                yaw -= math.pi
            elif yaw < -math.pi / 2:
                yaw += math.pi
            self.yaw = yaw
            return True
        self.yaw = 0.0
        return False

    def _stalled(self, eef, min_t=10, count=6, tol=0.0015):
        """True once the gripper has barely moved for several steps."""
        if self.last_eef is not None and np.linalg.norm(eef - self.last_eef) < tol:
            self.still += 1
        else:
            self.still = 0
        self.last_eef = eef.copy()
        return self.t > min_t and self.still >= count

    def act(self, obs):
        eef = np.array(obs["eef_pos"], dtype=float)
        quat = np.array(obs["eef_quat"], dtype=float)
        obj = np.array(obs["object_pos"], dtype=float)
        oquat = np.array(obs["object_quat"], dtype=float)
        target = np.array(obs["target_pos"], dtype=float)
        gq = np.array(obs["gripper_qpos"], dtype=float)
        width = abs(gq[0] - gq[1])
        drop_xy = target[:2] + self.DROP_OFFSET
        over_safe = bool(np.all(np.abs(obj[:2] - target[:2]) < self.SAFE_HALF))
        self.t += 1

        # Can lost while carrying it: start again
        if self.state in ("lift", "transit", "lower"):
            if np.linalg.norm(obj - eef) > 0.08 or width < 0.01:
                self._go("approach")

        if self.state == "approach":
            tipped = self._update_yaw(oquat)
            err = np.linalg.norm(obj[:2] - eef[:2])
            if err > 0.03:
                z = self.TRAVEL_Z
                # Rise first if low and far from the can
                xy = obj[:2] if eef[2] > 1.03 else eef[:2]
            else:
                z = 1.0
                xy = obj[:2]
            rot_ok = True
            if tipped:
                qz = np.array([0.0, 0.0, math.sin(self.yaw / 2),
                               math.cos(self.yaw / 2)])
                qd = quat_mul(qz, np.array([1.0, 0.0, 0.0, 0.0]))
                rot_ok = np.linalg.norm(rot_error(qd, quat)) < 0.12
            if err < 0.008 and width > 0.07 and rot_ok:
                self._go("descend")
            return self._command(eef, quat, [xy[0], xy[1], z], self.OPEN)

        if self.state == "descend":
            tipped = self._update_yaw(oquat)
            gz = max(obj[2] + (0.0 if tipped else 0.008), 0.825)
            err_xy = np.linalg.norm(obj[:2] - eef[:2])
            goal = [obj[0], obj[1], gz]
            if err_xy > 0.02 and eef[2] > 0.94:
                goal[2] = eef[2]          # realign before going around the can
            if err_xy < 0.01 and abs(eef[2] - gz) < 0.008:
                self.hold_xy = eef.copy()
                self._go("grasp")
            elif self.t > 60:
                if err_xy < 0.015 and abs(eef[2] - gz) < 0.03:
                    self.hold_xy = eef.copy()
                    self._go("grasp")
                else:
                    self._go("reset")
            return self._command(eef, quat, goal, self.OPEN, 0.8)

        if self.state == "reset":
            if eef[2] > 1.03 or self.t > 40:
                self._go("approach")
            return self._command(eef, quat, [eef[0], eef[1], self.TRAVEL_Z],
                                 self.OPEN)

        if self.state == "grasp":
            if self.last_width is not None and abs(width - self.last_width) < 0.0006:
                self.still += 1
            else:
                self.still = 0
            self.last_width = width
            if (self.t >= 6 and self.still >= 3 and width < 0.076) or self.t > 20:
                if width < 0.01:
                    self._go("reset")     # closed on nothing
                else:
                    self.hold_xy = eef.copy()
                    self._go("lift")
            return self._command(eef, quat, self.hold_xy, self.CLOSE)

        if self.state == "lift":
            if eef[2] > self.SAFE_Z:
                self._go("transit")
            return self._command(
                eef, quat, [self.hold_xy[0], self.hold_xy[1], self.TRAVEL_Z],
                self.CLOSE, 0.9)

        if self.state == "transit":
            # Steer the can itself, not the gripper, to the drop point
            d = drop_xy - obj[:2]
            stalled = self._stalled(eef)
            if np.linalg.norm(d) < 0.015 or (stalled and over_safe):
                self._go("lower")
            goal = [eef[0] + d[0], eef[1] + d[1], self.TRAVEL_Z]
            return self._command(eef, quat, goal, self.CLOSE)

        if self.state == "lower":
            d = drop_xy - obj[:2]
            release_z = target[2] + self.RELEASE_H
            # Limit the downward step so sideways corrections keep full strength
            dz = float(np.clip(release_z - 0.01 - obj[2], -0.025, 0.025))
            stalled = self._stalled(eef)
            low = obj[2] < release_z
            if ((low or stalled) and over_safe) or self.t > 80:
                self.hold_xy = eef.copy()
                self._go("release")
                return self._command(eef, quat, self.hold_xy, self.OPEN)
            return self._command(
                eef, quat, [eef[0] + d[0], eef[1] + d[1], eef[2] + dz],
                self.CLOSE, 0.8)

        if self.state == "release":
            if (width > 0.074 and self.t >= 3) or self.t > 15:
                self._go("retreat")
            return self._command(eef, quat, self.hold_xy, self.OPEN)

        if self.state == "retreat":
            if self.t > 25 and (eef[2] > 1.03 or self.t > 60):
                inside = (abs(obj[0] - target[0]) < 0.09 and
                          abs(obj[1] - target[1]) < 0.115 and
                          obj[2] < target[2] + 0.1)
                if not inside:
                    self._go("approach")
            goal = [self.hold_xy[0], self.hold_xy[1], self.TRAVEL_Z]
            if eef[2] > 1.03:
                # Clear of the walls: back off towards the robot
                goal[0] -= 0.10
                goal[1] -= 0.10
            return self._command(eef, quat, goal, self.OPEN)

        return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, self.OPEN]
