import math
import numpy as np


def quat_to_mat(q):
    x, y, z, w = np.asarray(q, dtype=float) / (np.linalg.norm(q) + 1e-12)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Controller:
    POS_SCALE = 0.05
    ROT_SCALE = 0.5
    OPEN, CLOSE = -1.0, 1.0

    HOVER_ABOVE_HANDLE = 0.08
    CARRY_Z = 1.01        # nut height while travelling
    ALIGN_Z = 0.985       # nut height while aligning above the peg
    PEG_TOP = 0.95
    RELEASE_Z = 0.850

    def __init__(self):
        self.insert_tries = 0
        self.restart()

    # ---------- helpers ----------
    def restart(self):
        self.go("hover")
        self.grasp_yaw = None
        self.nut_yaw_goal = None

    def go(self, phase):
        self.phase = phase
        self.t = 0
        self.ok = 0
        self.stall = 0
        self.best_z = 1e9
        self.last_width = None
        self.i_xy = np.zeros(2)
        self.i_yaw = 0.0

    def command(self, dpos, drot, grip, vmax=1.0, vzmax=1.0, rmax=0.6):
        a = np.zeros(7)
        p = np.asarray(dpos, dtype=float) / self.POS_SCALE
        n = np.linalg.norm(p[:2])
        if n > vmax:
            p[:2] *= vmax / n
        p[2] = np.clip(p[2], -vzmax, vzmax)
        r = np.asarray(drot, dtype=float) / self.ROT_SCALE
        n = np.linalg.norm(r)
        if n > rmax:
            r *= rmax / n
        a[:3] = p
        a[3:6] = r
        a[6] = grip
        a = np.nan_to_num(a)
        return [float(v) for v in np.clip(a, -1.0, 1.0)]

    def pi_xy(self, e, k=1.4, ki=0.06):
        if np.linalg.norm(e) < 0.015:
            self.i_xy = np.clip(self.i_xy + ki * e, -0.006, 0.006)
        else:
            self.i_xy = self.i_xy * 0.8
        return k * e + self.i_xy

    def pi_yaw(self, e, k=1.3, ki=0.06):
        if abs(e) < 0.15:
            self.i_yaw = float(np.clip(self.i_yaw + ki * e, -0.06, 0.06))
        else:
            self.i_yaw *= 0.8
        return k * e + self.i_yaw

    # ---------- main ----------
    def act(self, obs):
        eef = np.array(obs["eef_pos"], dtype=float)
        R = quat_to_mat(obs["eef_quat"])
        q = np.array(obs["gripper_qpos"], dtype=float)
        width = abs(q[0] - q[1])
        obj = np.array(obs["object_pos"], dtype=float)
        Ro = quat_to_mat(obs["object_quat"])
        handle = np.array(obs["handle_pos"], dtype=float)
        peg = np.array(obs["peg_pos"], dtype=float)

        up = np.array([0.0, 0.0, 1.0])
        grip_yaw = math.atan2(R[1, 0], R[0, 0])
        d = handle - obj
        nut_yaw = math.atan2(d[1], d[0])
        # rotation that brings the gripper back to pointing straight down
        grip_tilt = np.cross(R[:, 2], -up)
        # rotation that brings the nut back to horizontal
        nz = Ro[:, 2] if Ro[2, 2] >= 0 else -Ro[:, 2]
        nut_tilt = np.cross(nz, up)

        self.t += 1
        peg_dist = np.linalg.norm(obj[:2] - peg[:2])
        around_peg = peg_dist < 0.015 and obj[2] < self.PEG_TOP - 0.01

        # ---------- grasping ----------
        if self.phase in ("hover", "descend", "close"):
            if self.grasp_yaw is None:
                y = wrap(nut_yaw)
                if y > math.pi / 2:
                    y -= math.pi
                elif y < -math.pi / 2:
                    y += math.pi
                self.grasp_yaw = y
            # refine using the handle axis (it is symmetric under pi)
            y = nut_yaw
            while y - self.grasp_yaw > math.pi / 2:
                y -= math.pi
            while y - self.grasp_yaw < -math.pi / 2:
                y += math.pi
            # Not wrapped on purpose: keeps the wrist in its safe range
            yaw_err = y - grip_yaw
            if abs(yaw_err) > 1.25 * math.pi:
                yaw_err = wrap(yaw_err)
            e_xy = handle[:2] - eef[:2]
            exy = np.linalg.norm(e_xy)
            grasp_z = max(handle[2] - 0.002, 0.823)

            if self.phase == "hover":
                z_goal = handle[2] + self.HOVER_ABOVE_HANDLE
                ez = z_goal - eef[2]
                slack = 2.0 if self.t > 80 else 1.0
                good = (exy < 0.005 * slack and abs(yaw_err) < 0.05 * slack
                        and np.linalg.norm(grip_tilt) < 0.06 * slack
                        and abs(ez) < 0.03)
                self.ok = self.ok + 1 if good else 0
                if self.ok >= 2:
                    self.go("descend")
                else:
                    rot = 1.3 * grip_tilt + up * self.pi_yaw(yaw_err)
                    dp = np.append(self.pi_xy(e_xy), 1.4 * ez)
                    return self.command(dp, rot, self.OPEN)

            if self.phase == "descend":
                ez = grasp_z - eef[2]
                if eef[2] < self.best_z - 0.0007:
                    self.best_z = eef[2]
                    self.stall = 0
                else:
                    self.stall += 1
                if abs(ez) < 0.004 or (self.stall > 10 and abs(ez) < 0.015):
                    self.go("close")
                elif self.stall > 25:
                    self.restart()
                    return self.command([0, 0, 0.05], np.zeros(3), self.OPEN)
                else:
                    if exy > 0.012 and ez < -0.03:
                        ez = 0.0
                    rot = 1.3 * grip_tilt + up * self.pi_yaw(yaw_err)
                    dp = np.append(self.pi_xy(e_xy), 1.4 * ez)
                    return self.command(dp, rot, self.OPEN, vzmax=0.6)

            # close
            settled = (self.last_width is not None
                       and abs(width - self.last_width) < 0.0004)
            self.last_width = width
            self.ok = self.ok + 1 if (settled and self.t > 5) else 0
            if self.ok >= 3 or self.t > 25:
                if width < 0.002:
                    self.restart()
                    return self.command([0, 0, 0.04], np.zeros(3), self.OPEN)
                # Nearest quarter turn for the gripper, and matching nut yaw
                quarter = math.pi / 2
                g_goal = round(grip_yaw / quarter) * quarter
                n_goal = nut_yaw + (g_goal - grip_yaw)
                self.nut_yaw_goal = round(n_goal / quarter) * quarter
                self.go("insert" if around_peg else "lift")
            return self.command([0, 0, 0.5 * (grasp_z - eef[2])],
                                0.5 * grip_tilt, self.CLOSE)

        # ---------- holding the nut ----------
        if self.phase in ("lift", "carry", "align", "insert"):
            if np.linalg.norm(handle - eef) > 0.045 or width < 0.002:
                if around_peg:
                    self.go("release")
                else:
                    self.restart()
                return self.command([0, 0, 0.02], np.zeros(3), self.OPEN)

            yaw_err = wrap(self.nut_yaw_goal - nut_yaw)
            tilt = np.linalg.norm(nut_tilt[:2])
            # level the nut, unless that would tilt the gripper too far
            if np.linalg.norm(grip_tilt) < 0.35:
                level = 0.8 * nut_tilt
            else:
                level = 0.5 * grip_tilt
            level = np.array([level[0], level[1], 0.0])

            goal_xy = peg[:2].copy()
            if self.insert_tries > 0 and obj[2] > self.PEG_TOP - 0.01:
                ang = 2.4 * self.insert_tries
                rad = 0.001 * min(self.insert_tries, 3)
                goal_xy += rad * np.array([math.cos(ang), math.sin(ang)])
            nut_err = goal_xy - obj[:2]
            # eef displacement that puts the nut on the goal after rotating
            c, s = math.cos(yaw_err), math.sin(yaw_err)
            off = obj[:2] - eef[:2]
            off_rot = np.array([c * off[0] - s * off[1],
                                s * off[0] + c * off[1]])
            e_xy = goal_xy - off_rot - eef[:2]

            if self.phase == "lift":
                ez = self.CARRY_Z - obj[2]
                if ez < 0.02:
                    self.go("carry")
                else:
                    return self.command([0, 0, 1.4 * ez], 0.5 * grip_tilt,
                                        self.CLOSE, vzmax=0.6)

            if self.phase == "carry":
                if np.linalg.norm(nut_err) < 0.015 and abs(yaw_err) < 0.15:
                    self.go("align")
                else:
                    ez = self.CARRY_Z - obj[2]
                    rot = level + up * self.pi_yaw(yaw_err)
                    dp = np.append(self.pi_xy(e_xy), 1.2 * ez)
                    return self.command(dp, rot, self.CLOSE,
                                        vmax=0.75, rmax=0.4)

            if self.phase == "align":
                ez = self.ALIGN_Z - obj[2]
                slack = 1.0 if self.t < 40 else 1.8
                good = (np.linalg.norm(nut_err) < 0.0015 * slack
                        and abs(yaw_err) < 0.02 * slack
                        and tilt < 0.05 * slack * slack
                        and abs(ez) < 0.01)
                self.ok = self.ok + 1 if good else 0
                if self.ok >= 3 or self.t > 90:
                    keep_xy, keep_yaw = self.i_xy, self.i_yaw
                    self.go("insert")
                    self.i_xy, self.i_yaw = keep_xy, keep_yaw
                else:
                    rot = level + up * self.pi_yaw(yaw_err)
                    dp = np.append(self.pi_xy(e_xy), 1.2 * ez)
                    return self.command(dp, rot, self.CLOSE,
                                        vmax=0.4, vzmax=0.4, rmax=0.3)

            # insert
            if obj[2] < self.best_z - 0.0005:
                self.best_z = obj[2]
                self.stall = 0
            else:
                self.stall += 1

            if obj[2] < self.RELEASE_Z:
                self.go("release")
                return self.command(np.zeros(3), np.zeros(3), self.OPEN)

            if self.stall > 14:
                if obj[2] > self.PEG_TOP - 0.01 or peg_dist > 0.015:
                    # resting on top of the peg: back up and realign
                    self.insert_tries += 1
                    self.go("align")
                    return self.command([0, 0, 0.03], np.zeros(3), self.CLOSE)
                if self.stall > 30:
                    self.go("release")
                    return self.command(np.zeros(3), np.zeros(3), self.OPEN)

            dz = -0.012 - 0.0015 * max(0, self.stall - 3)
            above = obj[2] > self.PEG_TOP + 0.012
            if above and (np.linalg.norm(nut_err) > 0.003
                          or abs(yaw_err) > 0.04):
                dz = 0.0
            rot = level + up * self.pi_yaw(yaw_err)
            dp = np.append(self.pi_xy(e_xy), dz)
            return self.command(dp, rot, self.CLOSE,
                                vmax=0.3, vzmax=0.8, rmax=0.25)

        # ---------- release and retreat ----------
        if self.phase == "release":
            if (width > 0.07 and self.t > 4) or self.t > 15:
                self.go("retreat")
            return self.command(np.zeros(3), np.zeros(3), self.OPEN)

        # retreat: straight up, then verify
        ez = 1.05 - eef[2]
        done = peg_dist < 0.02 and obj[2] < 0.87
        if not done and self.t > 15 and ez < 0.03:
            self.insert_tries = 0
            self.restart()
        return self.command([0, 0, 1.2 * ez], 0.5 * grip_tilt,
                            self.OPEN, vzmax=0.6)
