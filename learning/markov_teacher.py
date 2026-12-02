# teacher determined by the state alone (Markovised): decides its action only from what the student sees (the same ring-coordinate features)
# It has no phase number or timer, so it returns the right answer (correction) in any state the student wanders into.
import os as _os, sys as _sys; _R = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # import path after splitting into folders (sim/learning/compose/film/archive)
_sys.path[1:1] = [_p for _p in (_os.path.join(_R, _d) for _d in ("sim", "learning", "compose", "film", "archive")) if _p not in _sys.path]
import numpy as np
from expert import R_DOWN, Rz, mat2aa
from twist_env import quat2mat, wrap90
from tower_env import TABLE_Z
from learn_common import eef, gap
KP, KR = 10.0, 2.0
def teacher(o, tr, D, ygoal):
    e, yE = eef(o); R = quat2mat(o["robot0_eef_quat"]); S = tr.S; held = tr.off is not None
    z_goal = D[2] + 0.003; safe = max(TABLE_Z + 0.20, z_goal + 0.13); g = -1.0; yaw_t = yE
    if not held and not tr.held_once:                                   # until grasped
        dxy = np.linalg.norm(S[:2] - e[:2]); yerr = wrap90(tr.yS - yE); yaw_t = yE + yerr
        grasp = S + np.array([0, 0, 0.005])
        if tr.prev_g > 0 and gap(o) >= 0.065: p, g = grasp, 1.0              # in the middle of closing
        elif tr.prev_g > 0: p = np.r_[e[:2], S[2] + 0.08]                     # fully closed but nothing grasped: open and rise
        elif dxy > 0.012 and e[2] < S[2] + 0.06: p = np.r_[e[:2], S[2] + 0.08]   # off sideways at a low position: first move straight above
        elif dxy > 0.01 or (abs(yerr) > 0.03 and e[2] > S[2] + 0.07): p = S + np.array([0, 0, 0.08])
        else:
            p = grasp
            if np.linalg.norm(grasp - e) < 0.006: g = 1.0                   # arrived at the grasp position: close
    elif held:                                                         # grasping
        g = 1.0; yerr = wrap90(ygoal - tr.yS); dxy = D[:2] - S[:2]
        if not tr.lifted: p = np.r_[e[:2], safe]                           # first to a safe height
        else:
            yaw_t = yE + yerr; low = e[2] < safe - 0.03
            if low and np.linalg.norm(dxy) > 0.015: p = np.r_[e[:2], safe]   # far off at a low position: go back up
            elif (not low) and (np.linalg.norm(dxy) > 0.008 or abs(yerr) > 0.02): p = np.r_[e[:2] + dxy, safe]   # carry and rotate high above
            else:
                d = np.r_[dxy, z_goal - S[2]]; p = e + d                     # align while lowering
                if np.linalg.norm(d) < 0.004: g = -1.0                      # arrived at the placing position: release
    else:                                                              # after release
        p = e.copy() if gap(o) < 0.07 else np.r_[e[:2], safe]               # wait until the fingers are fully open, then rise
    dp, dr = p - e, mat2aa(Rz(yaw_t) @ R_DOWN @ R.T)
    a = np.zeros(7); a[:3] = np.clip(dp*KP, -1, 1); a[3:6] = np.clip(dr*KR, -1, 1); a[6] = g
    return a
