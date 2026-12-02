# see-and-stack control: before carrying each stone, moves the arm out of view and estimates stones and tower with the top-down depth camera before moving (no simulator ground truth)
import numpy as np
from twist_env import H, quat2mat, wrap90
from expert import R_DOWN, Rz, mat2aa
from tower_env import TABLE_Z, RING_C, COLORS
from perception import observe, detect_ring, capture
from twist_env import wrap90 as _w90
TOL_XY, TOL_YAW, MAX_FIX = 0.0025, np.radians(2.0), 2      # re-placement tolerance (2.5 mm from the axis, 2°) and maximum re-placements per tier
VIEW_POS = np.array([-0.42, 0.0, TABLE_Z + 0.50])      # where the arm is put while observing (above, on the robot's base side)
# the offset that arises with each placement is not a hand-tuned constant but measured and learnt during operation (self.bias: mean difference between aimed and placed position)
NEUTRAL_POS = np.array([RING_C[0], RING_C[1], TABLE_Z + 0.30])   # neutral position to return to once after observing (resets the arm's pose)
class SeeingTowerExpert:
    def __init__(self, env, comp, kp=10.0, kr=2.0, max_phase=200):
        if not isinstance(comp[0], dict): comp = [dict(rel_deg=d, dx_mm=0, dy_mm=0) for d in comp]
        self.env, self.rel = env, [np.radians(l["rel_deg"]) for l in comp]
        self.off = [np.array([l["dx_mm"], l["dy_mm"]])/1000 for l in comp]
        self.kp, self.kr, self.maxp = kp, kr, max_phase
        self.k = 0; self.stage = "view"; self.ph = 0; self.t = 0; self.yaw_t = None; self.hold = None
        self.timeouts, self.log, self.done = [], [], False; self.rings, self.fixes, self.miss = [], {}, {}; self.errs, self.aim = [], None
    def _bias(self): return np.mean(self.errs, axis=0) if self.errs else np.zeros(2)
    def _look(self):
        """Uses the ring as reference: raises a vertical axis from the ring centre and places every stone relative to that axis (does not rely on stones already placed).
        If the observation right after placing shows the top tier off the axis by more than the tolerance, the stone is grasped and placed again"""
        rgbd = capture(self.env); obs = observe(self.env)
        ring = detect_ring(self.env, rgbd)
        if ring is not None: self.rings.append(ring["center"])
        self.axis = np.mean(self.rings, axis=0)                              # measure the ring centre at every observation and average to fix the axis
        cum = np.cumsum(self.rel)                                             # absolute orientation of each tier (world coordinates)
        tower = sorted([o for o in obs if o["in_ring"] and np.linalg.norm(o["xy"] - self.axis) < 0.02], key=lambda o: o["z_top"])   # only what is on the axis is the tower
        n_lv = tower[-1]["level"] if tower else 0
        if n_lv < self.k and self.miss.get(self.k, 0) < 3:                             # the stone that should have been carried is not on the tower (missed grasp, dropped): that tier once more
            self.miss[self.k] = self.miss.get(self.k, 0) + 1; self.log.append(dict(missing_level=self.k, tower_levels=n_lv)); self.k = n_lv
        if tower and self.k > 0 and n_lv == self.k:                           # inspect the stone just placed
            top = tower[-1]; lv = top["level"] - 1                                # the tower looks like one blob, so the tier is derived from the height
            if self.aim is not None: self.errs.append(top["xy"] - self.aim)         # remember the difference between aim and result (internalised self-correction)
            exy = float(np.linalg.norm(top["xy"] - self.axis)); eyaw = float(_w90(top["yaw"] - cum[lv]))
            self.log.append(dict(check_level=lv+1, axis_err_mm=round(exy*1000, 2), yaw_err_deg=round(float(np.degrees(eyaw)), 2)))
            if (exy > TOL_XY or abs(eyaw) > TOL_YAW) and self.fixes.get(lv, 0) < MAX_FIX:
                self.fixes[lv] = self.fixes.get(lv, 0) + 1; self.k -= 1          # redo the same tier (k goes back after placing)
                self.P0 = np.r_[top["xy"], top["z_top"] - H]; self.yP0 = top["yaw"]
                self.D = np.r_[self.axis - self._bias(), top["z_top"] - H]; self.ygoal = cum[lv]
                self.aim = self.D[:2].copy(); self.log.append(dict(refix_level=lv+1, bias_mm=(self._bias()*1000).round(2).tolist())); return
        if self.k >= len(COLORS): self.done = True; return                   # all tiers are within tolerance
        need = COLORS[self.k]
        free = [o for o in obs if o["level"] == 1 and o["color"] == need and np.linalg.norm(o["xy"] - self.axis) >= 0.02]   # stones outside the ring, or fallen inside the ring
        if not free:                                                          # a stone of the needed colour is not visible: observe again (arm shadow etc.)
            self.k = n_lv; self.log.append(dict(no_free_stone=need)); self.stage_retry = getattr(self, "stage_retry", 0) + 1
            if self.stage_retry > 3: self.done = True
            self.relook = True; return
        pick = min(free, key=lambda o: np.hypot(*(o["xy"] - self.axis)))
        self.P0 = np.r_[pick["xy"], pick["z_top"] - H]; self.yP0 = pick["yaw"]
        z_base = tower[-1]["z_top"] if tower else TABLE_Z
        self.D = np.r_[self.axis + self.off[self.k] - self._bias(), z_base + H]; self.ygoal = cum[self.k]
        self.aim = self.D[:2].copy()
        self.log.append(dict(k=self.k, bias_mm=(self._bias()*1000).round(2).tolist(), pick=pick["xy"].round(4).tolist(), pick_color=pick["color"], seen=len(obs), axis_mm=(self.axis*1000).round(2).tolist()))
    def act(self, o):
        if self.done: return np.r_[np.zeros(6), -1.0]
        e, R = o["robot0_eef_pos"], quat2mat(o["robot0_eef_quat"]); yE = np.arctan2(R[1, 0], R[0, 0])
        if self.stage == "view":                                           # move the arm away and observe
            dp, dr = VIEW_POS - e, mat2aa(R_DOWN @ R.T); self.t += 1
            if (np.linalg.norm(dp) < 0.02 and self.t > 10) or self.t > 150:
                self._look(); self.stage = "neutral"; self.t = 0
                if self.done: return np.r_[np.zeros(6), -1.0]
                if getattr(self, "relook", False): self.relook = False; self.stage = "view"; self.t = 0
            a = np.zeros(7); a[:3] = np.clip(dp*self.kp, -1, 1); a[3:6] = np.clip(dr*self.kr, -1, 1); a[6] = -1; return a
        if self.stage == "neutral":                                        # return above the ring centre, bring the arm back to a natural pose, then go to grasp
            dp, dr = NEUTRAL_POS - e, mat2aa(R_DOWN @ R.T); self.t += 1
            if np.linalg.norm(dp) < 0.03 or self.t > 150: self.stage = "act"; self.ph = 0; self.t = 0
            a = np.zeros(7); a[:3] = np.clip(dp*self.kp, -1, 1); a[3:6] = np.clip(dr*self.kr, -1, 1); a[6] = -1; return a
        ph = self.ph
        if ph <= 2: P, yP = self.P0, self.yP0                              # before grasping, the observed value
        else: P, yP = e + self.grip_off, yE + self.dyaw                    # after grasping, track by the position relative to the hand
        z_goal = self.D[2] + 0.003; safe = max(TABLE_Z + 0.20, z_goal + 0.13); g = -1.0
        if self.yaw_t is None:
            if ph == 0: self.yaw_t = yE + wrap90(yP - yE)
            elif ph >= 4: self.yaw_t = yE + wrap90(self.ygoal - yP)
            else: self.yaw_t = yE
        if   ph == 0: p = P + [0, 0, 0.08]
        elif ph == 1: p = P + [0, 0, 0.005]
        elif ph == 2: p = self.hold if self.hold is not None else e; g = 1.0
        elif ph == 3: p = np.r_[e[:2], safe]; g = 1.0
        elif ph == 4: p = np.r_[e[:2] + self.D[:2] - P[:2], safe]; g = 1.0
        elif ph == 5: p = e + np.r_[self.D[:2] - P[:2], z_goal - P[2]]; g = 1.0
        elif ph == 6: p = self.hold if self.hold is not None else e
        else:         p = np.r_[(self.hold if self.hold is not None else e)[:2], safe]
        if ph in (2, 6, 7) and self.hold is None: self.hold = e.copy()
        dp, dr = p - e, mat2aa(Rz(self.yaw_t) @ R_DOWN @ R.T)
        a = np.zeros(7); a[:3] = np.clip(dp*self.kp, -1, 1); a[3:6] = np.clip(dr*self.kr, -1, 1); a[6] = g
        pe, re = np.linalg.norm(dp), np.linalg.norm(dr); self.t += 1
        ok = {0: pe < 0.01 and re < 0.03, 1: pe < 0.006, 2: self.t >= 15, 3: pe < 0.015,
              4: pe < 0.008 and re < 0.02, 5: pe < 0.004, 6: self.t >= 15, 7: pe < 0.015}[ph]
        if ph == 2 and ok: self.grip_off = self.P0 - e; self.dyaw = self.yP0 - yE     # remember the relative pose at the moment of grasping
        if ok or self.t >= self.maxp:
            if not ok: self.timeouts.append((self.k, ph))
            self.ph += 1; self.t = 0; self.yaw_t = None; self.hold = None
            if self.ph > 7:
                self.k += 1; self.stage = "view"                      # look once more after the last stone, inspect, then finish
        return a
