import math
import numpy as np


def quat_to_mat(q):
    x, y, z, w = np.asarray(q, dtype=float) / (np.linalg.norm(q) + 1e-12)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def mat_to_rotvec(R):
    c = max(-1.0, min(1.0, (np.trace(R) - 1.0) / 2.0))
    ang = math.acos(c)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if ang < 1e-5:
        return 0.5 * v
    s = math.sin(ang)
    if abs(s) < 1e-4:  # close to pi: take the axis from the diagonal
        i = int(np.argmax(np.diag(R)))
        axis = (R + np.eye(3))[:, i]
        return ang * axis / (np.linalg.norm(axis) + 1e-12)
    return ang * v / (2.0 * s)


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def clip_norm(v, m):
    n = float(np.linalg.norm(v))
    return v * (m / n) if n > m else v


DOWN = np.diag([1.0, -1.0, -1.0])
TABLE_Z = 0.82
EZ = np.array([0.0, 0.0, 1.0])


class Controller:
    POS_SCALE = 0.05
    ROT_SCALE = 0.5
    CARRY_Z = 0.99      # nut center height when moving over the peg
    ON_TOP_Z = 0.95     # above this the nut is not yet around the peg
    DONE_Z = 0.862
    # Usable gripper yaw range (joint 7 allows roughly -2.1 .. 3.7)
    YAW_MIN = -1.5
    YAW_MAX = 3.2
    OFFSETS = [(0.0, 0.0), (0.0015, 0.0), (-0.0015, 0.0),
               (0.0, 0.0015), (0.0, -0.0015)]

    def __init__(self):
        self.tries = 0
        self.nut_yaw_target = math.pi   # handle points back to the robot
        self.g_yaw = None               # gripper yaw for the grasp
        self.final_yaw = 0.0            # gripper yaw at the peg
        self.hold_pos = None
        self.hold_R = None
        self._go("approach")

    def _go(self, phase):
        self.phase = phase
        self.n = 0
        self.good = 0
        self.zhist = []
        self.i_pos = np.zeros(3)
        self.i_rot = np.zeros(3)
        if phase == "approach":
            self.g_yaw = None           # choose the grasp again

    # ---------- low level ----------
    def _command(self, perr, rerr, grip, pmax=1.0, rmax=1.0,
                 integrate=True, gain=1.6):
        if integrate:
            if np.linalg.norm(perr) < 0.02:
                self.i_pos = np.clip(self.i_pos + 0.1 * perr, -0.008, 0.008)
            if np.linalg.norm(rerr) < 0.2:
                self.i_rot = np.clip(self.i_rot + 0.08 * rerr, -0.08, 0.08)
        p = clip_norm((gain * perr + self.i_pos) / self.POS_SCALE, pmax)
        r = clip_norm((1.3 * rerr + self.i_rot) / self.ROT_SCALE, rmax)
        a = np.concatenate([p, r, [grip]])
        a = np.nan_to_num(a)
        return [float(x) for x in np.clip(a, -1.0, 1.0)]

    def _stalled(self, z, window, tol):
        self.zhist.append(float(z))
        if len(self.zhist) <= window:
            return False
        return abs(self.zhist[-1] - self.zhist[-1 - window]) < tol

    # ---------- geometry ----------
    @staticmethod
    def _gripper_yaw(R_eef):
        """Gripper yaw, continuous over the range joint 7 can reach."""
        yaw = math.atan2(R_eef[1, 0], R_eef[0, 0])
        if yaw < -2.2:
            yaw += 2.0 * math.pi
        return yaw

    def _choose_grasp(self, cur, hyaw):
        """Pick the grasp whose start and final yaw are both reachable.

        Final gripper yaw 0 or pi both leave the handle pointing at -x.
        """
        best = None
        for final, base in ((0.0, hyaw - math.pi), (math.pi, hyaw)):
            for m in (-1, 0, 1):
                g = base + 2.0 * math.pi * m
                if g < self.YAW_MIN or g > self.YAW_MAX:
                    continue
                cost = abs(g - cur) + abs(final - g) + 0.1 * final
                if best is None or cost < best[0]:
                    best = (cost, g, final)
        if best is None:    # cannot happen with the range above
            best = (0.0, wrap(hyaw - math.pi), 0.0)
        self.g_yaw, self.final_yaw = best[1], best[2]

    def _grasp_error(self, R_eef, hyaw):
        """Rotation error to the chosen grasp, never the long way round."""
        cur = self._gripper_yaw(R_eef)
        if self.g_yaw is None:
            self._choose_grasp(cur, hyaw)
        else:
            # follow small handle motions without switching grasps
            d = hyaw - self.g_yaw
            d -= math.pi * round(d / math.pi)
            self.g_yaw += d
        tilt = np.cross(R_eef[:, 2], -EZ)
        return np.array([tilt[0], tilt[1], self.g_yaw - cur])

    def _nut_rot_error(self, R_eef, R_obj, handle_yaw):
        """World rotation that levels the nut and gives it the target yaw."""
        yaw_err = wrap(self.nut_yaw_target - handle_yaw)
        # choose the turning direction that respects the wrist limits
        want = self.final_yaw - self._gripper_yaw(R_eef)
        yaw_err += 2.0 * math.pi * round((want - yaw_err) / (2.0 * math.pi))
        up = R_obj[:, 2] * (1.0 if R_obj[2, 2] >= 0 else -1.0)
        tilt = np.cross(up, EZ)
        approach = R_eef[:, 2]
        if approach[2] > -math.cos(0.35):
            # gripper itself is tilted too far: bring it back to vertical
            tilt = np.cross(approach, -EZ)
        tilt = np.array([tilt[0], tilt[1], 0.0])
        return tilt + EZ * yaw_err, abs(yaw_err), float(np.linalg.norm(tilt))

    # ---------- main ----------
    def act(self, obs):
        eef = np.asarray(obs["eef_pos"], dtype=float)
        R_eef = quat_to_mat(obs["eef_quat"])
        obj = np.asarray(obs["object_pos"], dtype=float)
        R_obj = quat_to_mat(obs["object_quat"])
        handle = np.asarray(obs["handle_pos"], dtype=float)
        peg = np.asarray(obs["peg_pos"], dtype=float)
        fingers = np.asarray(obs["gripper_qpos"], dtype=float)
        width = abs(float(fingers[0] - fingers[1]))

        hvec = handle - obj
        hyaw = math.atan2(hvec[1], hvec[0])
        peg_dist = float(np.linalg.norm(obj[:2] - peg[:2]))
        self.n += 1

        # Dropped the nut while carrying it?
        if self.phase in ("carry", "insert"):
            if np.linalg.norm(eef - handle) > 0.035:
                if peg_dist < 0.02 and obj[2] < 0.87:
                    self.hold_pos = eef.copy()
                    self.hold_R = R_eef.copy()
                    self._go("release")
                else:
                    self._go("approach")

        if self.phase == "approach":
            rerr = self._grasp_error(R_eef, hyaw)
            dxy = float(np.linalg.norm(handle[:2] - eef[:2]))
            target = handle.copy()
            if dxy > 0.03:
                target[2] = max(handle[2] + 0.10, 1.0)
                if eef[2] < target[2] - 0.04:
                    target[:2] = eef[:2]    # rise before moving sideways
            else:
                target[2] = handle[2] + 0.07
            ready = (dxy < 0.005 and np.linalg.norm(rerr) < 0.06
                     and eef[2] < handle[2] + 0.12)
            self.good = self.good + 1 if ready else 0
            if self.good >= 2 and width > 0.06:
                self._go("descend")
            return self._command(target - eef, rerr, -1.0)

        if self.phase == "descend":
            rerr = self._grasp_error(R_eef, hyaw)
            target = handle.copy()
            target[2] = max(handle[2], TABLE_Z + 0.008)
            perr = target - eef
            dxy = float(np.linalg.norm(perr[:2]))
            if dxy > 0.012:
                perr[2] = max(perr[2], 0.0)
            stalled = self._stalled(eef[2], 8, 0.001)
            if dxy < 0.006 and (abs(perr[2]) < 0.003 or
                                (stalled and abs(perr[2]) < 0.013)):
                self.hold_pos = target.copy()
                self.hold_pos[2] = max(target[2], eef[2] - 0.002)
                self.hold_R = rotz(self.g_yaw).dot(DOWN)
                self._go("close")
            elif self.n > 60:
                self._go("approach")
            return self._command(perr, rerr, -1.0, pmax=0.8)

        if self.phase == "close":
            rerr = mat_to_rotvec(self.hold_R.dot(R_eef.T))
            settled = self._stalled(width, 3, 0.0006)
            if (self.n >= 9 and settled) or self.n >= 22:
                if width < 0.004:
                    self._go("approach")    # closed on nothing
                    return self._command(EZ * 0.03, rerr, -1.0)
                if peg_dist < 0.02 and obj[2] < self.ON_TOP_Z:
                    # re-grasped a jammed nut: keep its current orientation
                    self.nut_yaw_target = (round(hyaw / (math.pi / 2))
                                           * (math.pi / 2))
                    self.final_yaw = (self._gripper_yaw(R_eef)
                                      + wrap(self.nut_yaw_target - hyaw))
                    self._go("insert")
                else:
                    # handle toward the robot: the only orientation that
                    # keeps the hand comfortably within reach at the peg
                    self.nut_yaw_target = math.pi
                    self._go("carry")
            return self._command(self.hold_pos - eef, rerr, 1.0,
                                 pmax=0.4, integrate=False, gain=1.0)

        off = np.array(self.OFFSETS[self.tries % len(self.OFFSETS)])
        goal_xy = peg[:2] + off

        if self.phase == "carry":
            rerr, yaw_err, tilt = self._nut_rot_error(R_eef, R_obj, hyaw)
            perr = np.zeros(3)
            perr[:2] = goal_xy - obj[:2]
            perr[2] = self.CARRY_Z - obj[2]
            dxy = float(np.linalg.norm(perr[:2]))
            if yaw_err > 0.4:
                # large turn first, with the hand at a reachable point
                # short of the peg
                perr[0] = peg[0] - 0.13 - eef[0]
                perr[1] = peg[1] - eef[1]
            if obj[2] < 0.87:
                rerr = mat_to_rotvec(self.hold_R.dot(R_eef.T))
            need_z = 0.90 if dxy > 0.14 else 0.972
            if obj[2] < need_z:
                if dxy < 0.14 and peg_dist > 0.02:
                    perr[:2] = 0.0
                elif obj[2] < 0.90:
                    perr[:2] = 0.0
            relaxed = self.n > 130
            xy_tol = 0.003 if relaxed else 0.0012
            yaw_tol = 0.04 if relaxed else 0.02
            tilt_tol = 0.12 if relaxed else 0.04
            ok = (dxy < xy_tol and yaw_err < yaw_tol and tilt < tilt_tol
                  and abs(self.CARRY_Z - obj[2]) < 0.015)
            self.good = self.good + 1 if ok else 0
            if self.good >= 3:
                ip, ir = self.i_pos.copy(), self.i_rot.copy()
                self._go("insert")
                self.i_pos, self.i_rot = ip, ir     # keep the learned bias
                self.i_pos[2] = 0.0
            return self._command(perr, rerr, 1.0, pmax=0.8, rmax=0.5)

        if self.phase == "insert":
            rerr, yaw_err, tilt = self._nut_rot_error(R_eef, R_obj, hyaw)
            perr = np.zeros(3)
            perr[:2] = goal_xy - obj[:2]
            dxy = float(np.linalg.norm(perr[:2]))
            above = obj[2] > 0.963
            inside = obj[2] < self.ON_TOP_Z
            if above and (dxy > 0.003 or yaw_err > 0.04):
                perr[2] = 0.0               # re-align before touching the peg
            elif inside:
                perr[2] = -0.009
            else:
                perr[2] = -0.005
            stalled = self._stalled(obj[2], 16, 0.0012)
            if obj[2] < self.DONE_Z or (stalled and inside):
                self.hold_pos = eef.copy()
                self.hold_R = R_eef.copy()
                self._go("release")
            elif stalled and (not above or self.n > 40):
                self.tries += 1             # sitting on the peg top: retry
                self._go("carry")
            # integrate only x, y and rotation, and only before engagement
            if not inside:
                if dxy < 0.02:
                    self.i_pos[:2] = np.clip(
                        self.i_pos[:2] + 0.1 * perr[:2], -0.008, 0.008)
                self.i_rot = np.clip(self.i_rot + 0.05 * rerr, -0.08, 0.08)
            return self._command(perr, rerr, 1.0, pmax=0.5, rmax=0.3,
                                 integrate=False)

        if self.phase == "release":
            rerr = mat_to_rotvec(self.hold_R.dot(R_eef.T))
            if self.n >= 8 and width > 0.06:
                if peg_dist < 0.03 and obj[2] < 0.87:
                    self._go("retreat")
                elif self.n >= 16:
                    self._go("approach")    # jammed: re-grasp, push down
            elif self.n > 30:
                self._go("retreat")
            return self._command(self.hold_pos - eef, rerr, -1.0,
                                 pmax=0.3, integrate=False, gain=1.0)

        # retreat: straight up with the gripper open, then stay there
        target = np.array([self.hold_pos[0], self.hold_pos[1], 1.08])
        rerr = mat_to_rotvec(self.hold_R.dot(R_eef.T))
        if self.n > 25 and not (peg_dist < 0.03 and obj[2] < 0.87):
            self._go("approach")
        return self._command(target - eef, rerr, -1.0,
                             pmax=0.6, integrate=False)
