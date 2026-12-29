import math
import numpy as np


def quat_to_mat(q):
    x, y, z, w = np.asarray(q, dtype=float) / (np.linalg.norm(q) + 1e-12)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def mat_to_rotvec(R):
    c = max(-1.0, min(1.0, (np.trace(R) - 1.0) / 2.0))
    ang = math.acos(c)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if ang < 1e-5:
        return 0.5 * v
    s = math.sin(ang)
    if abs(s) < 1e-4:
        # close to pi: recover the axis from the diagonal
        i = int(np.argmax(np.diag(R)))
        axis = (R[:, i] + np.eye(3)[:, i])
        axis = axis / (np.linalg.norm(axis) + 1e-12)
        return axis * ang
    return v * ang / (2.0 * s)


def rotvec_to_mat(r):
    a = np.linalg.norm(r)
    if a < 1e-9:
        return np.eye(3)
    k = r / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * (K @ K)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


DOWN = np.diag([1.0, -1.0, -1.0])


class Controller:
    HOVER = 0.09        # height above handle before descending
    CARRY_Z = 1.00      # nut centre height while travelling
    GATE_Z = 0.98       # wait here until aligned
    INSIDE_Z = 0.945    # below this the ring is around the peg
    RELEASE_Z = 0.853
    YAW_MIN = -1.8      # usable continuous hand yaw (last wrist joint)
    YAW_MAX = 3.3
    COARSE_YAW = 0.6    # above this remaining yaw, steer the hand itself

    def __init__(self):
        self.stage = "reach"
        self.t = 0
        self.yaw = 0.0            # continuous (unwrapped) hand yaw
        self.grasp_yaw = None     # continuous
        self.final_yaw = 0.0      # continuous hand yaw at the peg
        self.last_th = 0.0
        self.close_pos = None
        self.prev_grip = None
        self.R_nut_des = None
        self.hold_xy = None
        self.grasp_dist = 0.0
        self.handle_len = 0.05
        self.integ = np.zeros(2)
        self.good = 0
        self.z_hist = []
        self.retries = 0
        self.search = np.zeros(2)
        self.release_pos = None

    # ---------------------------------------------------------- helpers
    def go(self, stage):
        self.stage = stage
        self.t = 0
        self.good = 0
        self.z_hist = []

    def restart(self):
        self.go("reach")
        self.grasp_yaw = None
        self.integ[:] = 0.0

    @staticmethod
    def pack(dpos, drot, grip, pmax=1.0, rmax=1.0):
        p = np.asarray(dpos, dtype=float) / 0.05
        r = np.asarray(drot, dtype=float) / 0.5
        n = np.linalg.norm(p)
        if n > pmax:
            p = p * pmax / n
        n = np.linalg.norm(r)
        if n > rmax:
            r = r * rmax / n
        a = np.concatenate([p, r, [grip]])
        a = np.nan_to_num(a)
        return [float(v) for v in np.clip(a, -1.0, 1.0)]

    def hand_rot_error(self, yaw_target, R_eef):
        """Rotation toward a level hand at a continuous yaw target.

        The yaw part is limited so that the motion always follows the
        unwrapped direction, never the short way through a joint limit.
        """
        rem = yaw_target - self.yaw
        step = max(-1.0, min(1.0, rem))
        R_des = rotz(self.yaw + step) @ DOWN
        return mat_to_rotvec(R_des @ R_eef.T), abs(rem)

    def update_grasp_yaw(self, obj, handle):
        """Pick grasp yaw and final yaw so the handle ends up toward -x."""
        d = handle - obj
        th = math.atan2(d[1], d[0])
        if self.grasp_yaw is None:
            phi = wrap(th - math.pi)
            # (grasp yaw, final yaw) pairs; each turns the handle to -x
            options = [
                (phi, 0.0),
                (phi + math.pi, math.pi),
                (phi - math.pi, math.pi),
            ]
            best, best_cost = None, None
            for psi, fin in options:
                if psi < self.YAW_MIN or psi > self.YAW_MAX:
                    continue
                cost = 0.5 * abs(psi - self.yaw) + abs(fin - psi)
                if best is None or cost < best_cost:
                    best, best_cost = (psi, fin), cost
            if best is None:
                best = (phi, 0.0)
            self.grasp_yaw, self.final_yaw = best
        else:
            self.grasp_yaw += wrap(th - self.last_th)
        self.last_th = th

    def plan_nut_rotation(self, obj, handle, R_nut):
        """Level nut orientation with the handle pointing toward -x."""
        v = R_nut[:, 2].copy()
        if v[2] < 0:
            v = -v
        axis = np.cross(v, np.array([0.0, 0.0, 1.0]))
        s = np.linalg.norm(axis)
        if s > 1e-8:
            A = rotvec_to_mat(axis / s * math.atan2(s, v[2]))
        else:
            A = np.eye(3)
        h = A @ (handle - obj)
        th = math.atan2(h[1], h[0])
        self.handle_len = float(np.linalg.norm(h[:2]))
        self.R_nut_des = rotz(math.pi - th) @ A @ R_nut

    def nut_rot_error(self, R_nut, R_eef):
        e = mat_to_rotvec(self.R_nut_des @ R_nut.T)
        cmd = e.copy()
        # Limit how far the hand may tilt to level the nut.
        approach = R_eef[:, 2]
        tilt = math.acos(max(-1.0, min(1.0, -approach[2])))
        if tilt > 0.3:
            level = np.cross(approach, np.array([0.0, 0.0, -1.0]))
            cmd[:2] = level[:2]
        return e, cmd

    # ------------------------------------------------------------- main
    def act(self, obs):
        eef = np.asarray(obs["eef_pos"], dtype=float)
        R_eef = quat_to_mat(obs["eef_quat"])
        grip = np.asarray(obs["gripper_qpos"], dtype=float)
        gap = abs(grip[0] - grip[1])
        obj = np.asarray(obs["object_pos"], dtype=float)
        R_nut = quat_to_mat(obs["object_quat"])
        handle = np.asarray(obs["handle_pos"], dtype=float)
        peg = np.asarray(obs["peg_pos"], dtype=float)
        self.t += 1

        raw_yaw = math.atan2(R_eef[1, 0], R_eef[0, 0])
        self.yaw += wrap(raw_yaw - self.yaw)

        # Dropped the nut?
        if self.stage in ("lift", "transit", "insert"):
            if np.linalg.norm(handle - eef) > self.grasp_dist + 0.03:
                on_peg = (np.linalg.norm(obj[:2] - peg[:2]) < 0.02
                          and obj[2] < 0.87)
                if on_peg:
                    self.release_pos = eef.copy()
                    self.go("release")
                else:
                    self.restart()

        # ---------------------------------------------- approach
        if self.stage in ("reach", "descend"):
            self.update_grasp_yaw(obj, handle)
            rerr, yaw_rem = self.hand_rot_error(self.grasp_yaw, R_eef)
            rn = max(np.linalg.norm(rerr), yaw_rem)
            target = handle.copy()
            target[2] = max(handle[2], 0.826)

            if self.stage == "reach":
                target[2] += self.HOVER
                err = target - eef
                if (np.linalg.norm(err[:2]) < 0.006 and abs(err[2]) < 0.03
                        and rn < 0.06):
                    self.go("descend")
                return self.pack(1.4 * err, rerr, -1.0, rmax=0.7)

            err = target - eef
            xy = np.linalg.norm(err[:2])
            if (xy < 0.006 and abs(err[2]) < 0.005) or \
               (self.t > 25 and xy < 0.012 and abs(err[2]) < 0.015):
                self.close_pos = eef.copy()
                self.close_pos[2] = target[2]
                self.prev_grip = gap
                self.go("close")
            elif self.t > 60:
                self.restart()
            cmd = 1.4 * err
            if xy > 0.015:
                cmd[2] = max(cmd[2], 0.0)
            return self.pack(cmd, rerr, -1.0, pmax=0.7)

        # ---------------------------------------------- close gripper
        if self.stage == "close":
            still = abs(gap - self.prev_grip) < 0.0006
            self.prev_grip = gap
            self.good = self.good + 1 if (still and self.t > 4) else 0
            rerr, _ = self.hand_rot_error(self.grasp_yaw, R_eef)
            if self.good >= 3 or self.t > 20:
                if gap < 0.002:
                    self.restart()
                    return self.pack(np.zeros(3), np.zeros(3), -1.0)
                self.plan_nut_rotation(obj, handle, R_nut)
                self.hold_xy = eef[:2].copy()
                self.grasp_dist = float(np.linalg.norm(handle - eef))
                self.go("lift")
            return self.pack(self.close_pos - eef, rerr, 1.0, pmax=0.4)

        # ---------------------------------------------- lift straight up
        if self.stage == "lift":
            err = np.array([self.hold_xy[0] - eef[0],
                            self.hold_xy[1] - eef[1],
                            self.CARRY_Z - obj[2]])
            rerr, _ = self.hand_rot_error(self.grasp_yaw, R_eef)
            if err[2] < 0.015:
                self.integ[:] = 0.0
                self.go("transit")
            elif self.t > 70:
                self.restart()
            return self.pack(1.4 * err, rerr, 1.0, pmax=0.6, rmax=0.3)

        # ---------------------------------------------- carry / insert
        if self.stage in ("transit", "insert"):
            # Large turn still to do: steer the hand to its final place and
            # follow the unwrapped yaw direction.
            if self.stage == "transit":
                rem = self.final_yaw - self.yaw
                if abs(rem) > self.COARSE_YAW:
                    rcmd, _ = self.hand_rot_error(self.final_yaw, R_eef)
                    self.integ[:] = 0.0
                    self.good = 0
                    goal = peg[:2] + np.array([-self.handle_len, 0.0])
                    d = 1.4 * (goal - eef[:2])
                    cz = 1.4 * (self.CARRY_Z - obj[2])
                    return self.pack([d[0], d[1], cz], rcmd, 1.0,
                                     pmax=0.65, rmax=0.35)

            e_rot, rcmd = self.nut_rot_error(R_nut, R_eef)
            rn = np.linalg.norm(e_rot)
            yaw_e = abs(e_rot[2])
            exy = peg[:2] + self.search - obj[:2]
            xy = np.linalg.norm(exy)
            if xy < 0.02:
                self.integ = np.clip(self.integ + 0.1 * exy, -0.006, 0.006)
            else:
                self.integ[:] = 0.0
            cxy = 1.4 * exy + self.integ

            if self.stage == "transit":
                cz = 1.4 * (self.CARRY_Z - obj[2])
                ok = xy < 0.0025 and yaw_e < 0.025 and rn < 0.06
                loose = (self.t > 80 and xy < 0.004 and yaw_e < 0.05)
                self.good = self.good + 1 if (ok or loose) else 0
                if self.good >= 3:
                    self.go("insert")
                return self.pack([cxy[0], cxy[1], cz], rcmd, 1.0,
                                 pmax=0.65, rmax=0.3)

            # insert
            z = obj[2]
            self.z_hist.append(z)
            stuck = (len(self.z_hist) > 10
                     and self.z_hist[-10] - z < 0.0015)

            if z < self.RELEASE_Z or (stuck and z < 0.866):
                self.release_pos = eef.copy()
                self.go("release")
                return self.pack(np.zeros(3), np.zeros(3), -1.0)

            if z > self.INSIDE_Z:
                aligned = xy < 0.0035 and yaw_e < 0.04
                if z > 0.967 and not aligned:
                    cz = min(1.4 * (self.GATE_Z - z), 0.02)
                    self.z_hist = []
                    if self.t > 60:
                        self.go("transit")
                else:
                    cz = -0.016
                    if stuck:
                        # Resting on the peg top: back off, shift slightly.
                        self.retries += 1
                        a = self.retries * 2.4
                        r = min(0.001 * (1 + 0.3 * self.retries), 0.003)
                        self.search = r * np.array([math.cos(a), math.sin(a)])
                        self.go("transit")
                        cz = 0.03
            else:
                cz = -0.022
                if stuck:
                    # Jammed part way: push harder with a small wiggle.
                    cz = -0.05
                    cxy = cxy + 0.006 * np.array([math.cos(1.3 * self.t),
                                                  math.sin(1.3 * self.t)])
                    rcmd = rcmd + np.array(
                        [0.0, 0.0, 0.04 * math.sin(0.9 * self.t)])
                    if len(self.z_hist) > 70:
                        self.release_pos = eef.copy()
                        self.go("release")
                        return self.pack(np.zeros(3), np.zeros(3), -1.0)
            return self.pack([cxy[0], cxy[1], cz], rcmd, 1.0,
                             pmax=1.0, rmax=0.3)

        # ---------------------------------------------- release
        if self.stage == "release":
            if (gap > 0.07 and self.t > 3) or self.t > 12:
                self.go("retreat")
            return self.pack(self.release_pos - eef, np.zeros(3), -1.0,
                             pmax=0.3)

        # ---------------------------------------------- retreat / verify
        target = self.release_pos + np.array([0.0, 0.0, 0.12])
        if self.t > 25:
            placed = (np.linalg.norm(obj[:2] - peg[:2]) < 0.025
                      and obj[2] < 0.87)
            if not placed:
                self.search = np.zeros(2)
                self.restart()
        return self.pack(target - eef, np.zeros(3), -1.0, pmax=0.5)
