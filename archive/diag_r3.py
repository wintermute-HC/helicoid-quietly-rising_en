import os as _os, sys as _sys; _R = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # import path after splitting into folders (sim/learning/compose/film/archive)
_sys.path[1:1] = [_p for _p in (_os.path.join(_R, _d) for _d in ("sim", "learning", "compose", "film", "archive")) if _p not in _sys.path]
import glob, json, numpy as np
from learn_common import NumpyMLP
M = "/content/mk"
print("== r3 per episode (seed, success, steps, stalls, tiers)")
for f in sorted(glob.glob(f"{M}/r3_w*.log")):
    for l in open(f):
        if l.startswith("{"):
            d = json.loads(l); print(d["seed"], d["ok"], d["steps"], d["stuck"], len(d["levels"]))
E = [np.load(f) for f in sorted(glob.glob(f"{M}/dagger_r3/ep*.npz"))]
X = np.concatenate([e["X"] for e in E]); A = np.concatenate([e["A"] for e in E])
pol = NumpyMLP(f"{M}/pol_r2.npz"); P = np.array([pol(x) for x in X])
ho, li, pg = X[:, 16] > 0.5, X[:, 17] > 0.5, X[:, 4] > 0
cat = {"before grasp": ~ho, "grasped, lifting": ho & ~li & pg, "carrying to place": ho & li & pg, "after release": ho & (X[:, 4] < 0)}
print(f"\n== by phase ({len(X)} steps in total)")
for k, m in cat.items():
    if m.sum() == 0: print(k, 0); continue
    err = np.abs(P[m, :6] - A[m, :6]).mean(0); gdis = (np.sign(P[m, 6]) != np.sign(A[m, 6])).mean()
    print(f"{k}: {m.sum()} steps ({m.mean():.0%}) | error xyz={np.round(err[:3],3)} rot={np.round(err[3:6],3)} | gripper mismatch {gdis:.1%}")
    print(f"   teacher mean xyz={np.round(A[m,:3].mean(0),3)} grip={A[m,6].mean():+.2f} / student mean xyz={np.round(P[m,:3].mean(0),3)} grip={P[m,6].mean():+.2f}")
