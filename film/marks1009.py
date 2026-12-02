# 10/9: to decide the 2× sections of the film, re-simulate the same scene as the shoot (seed 70300, student pol_r5 alone) without rendering,
#       and record the moment (step count) of the observation before each stone is carried. Check that the step count matches the 1,897 of the shoot.
# output: marks1009.json (fa = observation of the 2nd stone, fb = observation of the 5th stone; both are frame numbers in main.mp4 = 40 still frames at the start + step count)
import os as _os, sys as _sys; _R = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
_sys.path[1:1] = [_p for _p in (_os.path.join(_R, _d) for _d in ("sim", "learning", "compose", "film", "archive")) if _p not in _sys.path]
import os; os.environ.setdefault('MUJOCO_GL', 'egl'); os.environ.setdefault('PYOPENGL_PLATFORM', 'egl')
import json, numpy as np, robosuite as suite
from tower_env import RingTower
from test_markov import MarkovTower
from learn_common import NumpyMLP
SEED = 70300; REL = [0, 22.5, 22.5, 22.5, 22.5]
POL = os.environ.get('POL', os.path.join(_R, 'policy', 'pol_r5.npz')); OUT = os.environ.get('MARKS', 'marks1009.json')
env = RingTower(robots="Panda", controller_configs=suite.load_controller_config(default_controller="OSC_POSE"),
                has_renderer=False, has_offscreen_renderer=True, use_camera_obs=False, control_freq=20, horizon=8000, ignore_done=True)
np.random.seed(SEED); o = env.reset()
ex = MarkovTower(env, REL, pol=NumpyMLP(POL), beta=0.0, seed=SEED)
n = 0; looks = []; orig = ex._look
def lk():
    orig(); looks.append(dict(step=n, k=int(ex.k)))
ex._look = lk
while not ex.done and n < 6000 and ex.stuck < 3:
    o, *_ = env.step(ex.act(o)); n += 1
k1 = [l['step'] for l in looks if l['k'] == 1]; k4 = [l['step'] for l in looks if l['k'] == 4]
M = dict(steps=n, fa=40 + k1[0], fb=40 + k4[0], looks=looks)
json.dump(M, open(OUT, 'w')); print('MARKS', json.dumps(M), flush=True)
if n != 1897: raise SystemExit(f'step count does not match the shoot: {n}')
# 10/9 result: steps=1897, fa=658, fb=1543
