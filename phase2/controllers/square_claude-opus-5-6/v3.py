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
    RELEASE_Z = 0.900     # ring is well around the peg: let it drop
    DONE_Z = 0.868
    # Handle points back toward the robot base, so the gripper stays in reach
    PLACE_YAW = math.pi

    def __init__(self):
        self.insert_tries = 0
        self.home = None
        self.lift_speed = 0.45
        self.press_next = True
        self.regrasped_on_peg = False
        # continuous (unwrapped) gripper yaw and its usable range
        self.yaw = None
        self.yaw_lo = -1.9
        self.yaw_hi = 3.4
        self.grip_goal = 0.0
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
        self.droop_n = 0
        self.down = False

    def mirror_yaw_range(self):
        self.yaw_lo, self.yaw_hi = -self.yaw_hi, -self.yaw_lo

    def range_violation(self, y):
        return max(0.0, self.yaw_lo - y, y - self.yaw_hi)

    def final_grip_yaw(self, grip, nut):
        """Continuous gripper yaw that puts the nut at PLACE_YAW."""
        base = grip + wrap(self.PLACE_YAW - nut)
        best, best_cost = base, 1e9
        for k in (-1, 0, 1):
            g = base + 2 * math.pi * k
            cost = abs(g - grip) + 100.0 * self.range_violation(g)
            if cost < best_cost:
                best, best_cost = g, cost
        return best

    def choose_grasp_yaw(self, nut):
        """Pick the grasp (handle is symmetric under pi) with least turning."""
        best, best_cost = self.yaw, 1e9
        for k in range(-3, 4):
            g = nut + math.pi * k
            f = self.final_grip_yaw(g, nut)
            cost = (abs(g - self.yaw) + abs(f - g)
                    + 100.0 * (self.range_violation(g)
                               + self.range_violation(f)))
            if cost < best_cost:
                best, best_cost = g, cost
        return best

    def nut_yaw_error(self, nut):
        """Remaining nut rotation, in the direction the wrist can turn."""
        e = wrap(self.nut_yaw_goal - nut)
        want = self.grip_goal - self.yaw
        return e + 2 * math.pi * round((want - e) / (2 * math.pi))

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

    def track_stall(self, z, eps):
        if z < self.best_z - eps:
            self.best_z = z
            self.stall = 0
        else:
            self.stall += 1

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
        raw_yaw = math.atan2(R[1, 0], R[0, 0])
        if self.yaw is None:
            self.yaw = raw_yaw
        else:
            self.yaw += wrap(raw_yaw - self.yaw)
        d = handle - obj
        nut_yaw = math.atan2(d[1], d[0])
        # rotation that brings the gripper back to pointing straight down
        grip_tilt = np.cross(R[:, 2], -up)
        # rotation that brings the nut back to horizontal
        nz = Ro[:, 2] if Ro[2, 2] >= 0 else -Ro[:, 2]
        nut_tilt = np.cross(nz, up)
        tilt = np.linalg.norm(nut_tilt[:2])
        # how far the nut has pivoted inside the grip
        droop = np.linalg.norm(np.cross(nz, -R[:, 2]))

        self.t += 1
        peg_dist = np.linalg.norm(obj[:2] - peg[:2])
        around_peg = peg_dist < 0.015 and obj[2] < self.PEG_TOP - 0.01

        # ---------- grasping ----------
        if self.phase in ("hover", "descend", "close"):
            if self.grasp_yaw is None:
                self.grasp_yaw = self.choose_grasp_yaw(nut_yaw)
            # follow the handle axis, staying on the chosen branch
            m = round((self.grasp_yaw - nut_yaw) / math.pi)
            self.grasp_yaw = nut_yaw + m * math.pi
            # Not wrapped on purpose: keeps the wrist in its safe range
            yaw_err = self.grasp_yaw - self.yaw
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
                    if self.t > 90 and abs(yaw_err) > 0.2:
                        # wrist is at a joint limit: turn the other way
                        self.mirror_yaw_range()
                        self.restart()
                        return self.command(np.zeros(3), np.zeros(3),
                                            self.OPEN)
                    rot = 1.3 * grip_tilt + up * self.pi_yaw(yaw_err)
                    dp = np.append(self.pi_xy(e_xy), 1.4 * ez)
                    return self.command(dp, rot, self.OPEN)

            if self.phase == "descend":
                ez = grasp_z - eef[2]
                self.track_stall(eef[2], 0.0007)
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
            self.ok = self.ok + 1 if (settled and self.t > 6) else 0
            if self.ok >= 4 or self.t > 25:
                if width < 0.002:
                    self.restart()
                    return self.command([0, 0, 0.04], np.zeros(3), self.OPEN)
                if around_peg:
                    # already threaded: only square it up, do not turn it
                    quarter = math.pi / 2
                    self.nut_yaw_goal = round(nut_yaw / quarter) * quarter
                    self.grip_goal = self.yaw + wrap(self.nut_yaw_goal
                                                     - nut_yaw)
                    self.regrasped_on_peg = True
                    self.go("insert")
                else:
                    self.nut_yaw_goal = self.PLACE_YAW
                    self.grip_goal = self.final_grip_yaw(self.yaw, nut_yaw)
                    self.regrasped_on_peg = False
                    if np.linalg.norm(eef[:2] - peg[:2]) > 0.13:
                        self.home = eef[:2].copy()
                    self.go("lift")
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

            # Never pull or drag a nut that is already threaded on the peg
            if around_peg and self.phase != "insert":
                self.go("insert")

            # Nut swung down in the grip: lay it on the table and regrasp
            self.droop_n = self.droop_n + 1 if droop > 0.5 else 0
            too_long = ((self.phase == "lift" and self.t > 70)
                        or (self.phase == "carry" and self.t > 120))
            if not around_peg and (self.droop_n >= 3 or too_long):
                if (self.phase == "carry" and too_long
                        and abs(self.nut_yaw_error(nut_yaw)) > 0.2):
                    # wrist could not finish the turn: use the other way
                    self.mirror_yaw_range()
                self.lift_speed = max(0.25, 0.7 * self.lift_speed)
                self.go("putdown")

        if self.phase in ("lift", "carry", "align", "insert"):
            yaw_err = self.nut_yaw_error(nut_yaw)
            # level the nut, unless that would tilt the gripper too far
            if np.linalg.norm(grip_tilt) < 0.45:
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
                    # ramp up so the ring does not swing in the grip
                    vz = min(self.lift_speed, 0.12 + 0.05 * self.t)
                    return self.command([0, 0, 1.4 * ez], 0.5 * grip_tilt,
                                        self.CLOSE, vzmax=vz)

            if self.phase == "carry":
                if np.linalg.norm(nut_err) < 0.015 and abs(yaw_err) < 0.15:
                    self.go("align")
                else:
                    ez = self.CARRY_Z - obj[2]
                    rot = level + up * self.pi_yaw(yaw_err)
                    dp = np.append(self.pi_xy(e_xy), 1.2 * ez)
                    vm = min(0.65, 0.15 + 0.07 * self.t)
                    rm = min(0.45, 0.15 + 0.04 * self.t)
                    return self.command(dp, rot, self.CLOSE,
                                        vmax=vm, vzmax=0.5, rmax=rm)

            if self.phase == "align":
                ez = self.ALIGN_Z - obj[2]
                slack = 1.0 if self.t < 40 else 1.8
                good = (np.linalg.norm(nut_err) < 0.0015 * slack
                        and abs(yaw_err) < 0.02 * slack
                        and tilt < 0.05 * slack * slack
                        and abs(ez) < 0.01)
                self.ok = self.ok + 1 if good else 0
                if self.ok >= 3 or self.t > 70:
                    keep_xy, keep_yaw = self.i_xy, self.i_yaw
                    self.go("insert")
                    self.i_xy, self.i_yaw = keep_xy, keep_yaw
                else:
                    rot = level + up * self.pi_yaw(yaw_err)
                    dp = np.append(self.pi_xy(e_xy), 1.2 * ez)
                    return self.command(dp, rot, self.CLOSE,
                                        vmax=0.4, vzmax=0.4, rmax=0.3)

            # insert
            self.track_stall(obj[2], 0.0005)

            if around_peg:
                stall_limit = 16 if self.regrasped_on_peg else 7
                time_limit = 60
                level_enough = tilt < 0.15
                if ((obj[2] < self.RELEASE_Z and level_enough
                     and not self.regrasped_on_peg)
                        or obj[2] < self.DONE_Z
                        or self.stall > stall_limit
                        or self.t > time_limit):
                    self.go("release")
                    return self.command(np.zeros(3), np.zeros(3), self.OPEN)
            elif self.stall > 12:
                # resting on top of the peg: back up and realign
                self.insert_tries += 1
                self.go("align")
                return self.command([0, 0, 0.03], np.zeros(3), self.CLOSE)

            # Bounded push: pushing harder only slips the fingers and wedges
            dz = -min(0.012 + 0.001 * max(0, self.stall - 3), 0.018)
            above = obj[2] > self.PEG_TOP + 0.012
            if above and (np.linalg.norm(nut_err) > 0.003
                          or abs(yaw_err) > 0.04):
                dz = 0.0
            rot = level + up * self.pi_yaw(yaw_err)
            dp = np.append(self.pi_xy(e_xy), dz)
            return self.command(dp, rot, self.CLOSE,
                                vmax=0.3, vzmax=0.8, rmax=0.25)

        # ---------- lay a drooping nut back on the table ----------
        if self.phase == "putdown":
            if np.linalg.norm(handle - eef) > 0.06 or width < 0.002:
                self.restart()
                return self.command([0, 0, 0.03], np.zeros(3), self.OPEN)
            home = self.home
            if home is None:
                away = eef[:2] - peg[:2]
                n = np.linalg.norm(away)
                away = away / n if n > 1e-6 else np.array([-1.0, 0.0])
                home = peg[:2] + 0.18 * away
            e = home - eef[:2]
            dist = np.linalg.norm(e)
            if not self.down and (dist < 0.025 or self.t > 80):
                self.down = True
                self.best_z = 1e9
                self.stall = 0
            if not self.down:
                ez = 1.06 - eef[2]
                # clear the peg before travelling
                v = 0.7 if ez < 0.03 or self.t > 25 else 0.0
                return self.command(np.append(1.2 * e * (v > 0), 1.2 * ez),
                                    0.5 * grip_tilt, self.CLOSE,
                                    vmax=0.7, vzmax=0.5)
            self.track_stall(eef[2], 0.0007)
            if eef[2] < 0.835 or self.stall > 10:
                self.go("release")
                return self.command(np.zeros(3), np.zeros(3), self.OPEN)
            ez = min(0.830 - eef[2], -0.008)
            return self.command(np.append(0.5 * e, ez), 0.8 * grip_tilt,
                                self.CLOSE, vmax=0.3, vzmax=0.4)

        # ---------- push down a nut that hangs on the peg ----------
        if self.phase == "press":
            if obj[2] < self.DONE_Z or peg_dist > 0.03 or self.t > 70:
                self.go("retreat")
                return self.command([0, 0, 0.04], np.zeros(3), self.CLOSE)
            u = d[:2] / (np.linalg.norm(d[:2]) + 1e-9)
            if d[2] > 0.005:
                target = handle[:2]            # handle side is high
            else:
                target = obj[:2] + 0.036 * u   # push close to the peg
            e = target - eef[:2]
            top = max(handle[2], obj[2])
            if not self.down:
                ez = top + 0.045 - eef[2]
                if (np.linalg.norm(e) < 0.005 and abs(ez) < 0.02
                        and width < 0.015):
                    self.down = True
                    self.best_z = 1e9
                    self.stall = 0
                else:
                    # rise first, then move sideways
                    if ez > 0.025:
                        e = np.zeros(2)
                    return self.command(np.append(self.pi_xy(e), 1.3 * ez),
                                        1.0 * grip_tilt, self.CLOSE,
                                        vmax=0.5, vzmax=0.6)
            self.track_stall(min(eef[2], obj[2]), 0.0005)
            if self.stall > 18 or eef[2] < 0.855:
                self.go("retreat")
                return self.command([0, 0, 0.04], np.zeros(3), self.CLOSE)
            dz = -min(0.015 + 0.002 * self.stall, 0.045)
            return self.command(np.append(self.pi_xy(e), dz),
                                1.0 * grip_tilt, self.CLOSE,
                                vmax=0.3, vzmax=0.9)

        # ---------- release and retreat ----------
        if self.phase == "release":
            if (width > 0.07 and self.t > 4) or self.t > 15:
                self.go("retreat")
            return self.command(np.zeros(3), np.zeros(3), self.OPEN)

        # retreat: straight up, then verify
        ez = 1.05 - eef[2]
        done = peg_dist < 0.025 and obj[2] < 0.87
        clear = eef[2] > handle[2] + 0.04 or ez < 0.03
        if not done and ((self.t > 8 and clear) or self.t > 40):
            self.insert_tries = 0
            hanging = peg_dist < 0.02 and obj[2] < self.PEG_TOP
            if hanging and self.press_next:
                self.press_next = False
                self.go("press")
            else:
                self.press_next = True
                self.restart()
        return self.command([0, 0, 1.2 * ez], 0.5 * grip_tilt,
                            self.OPEN, vzmax=0.6)
