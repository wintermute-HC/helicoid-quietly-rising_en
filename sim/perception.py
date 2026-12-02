# perception: from the top-down depth image, estimates the position, orientation and colour of the stones (cubes) and the top tier of the tower (no simulator ground truth)
import numpy as np
from scipy import ndimage
from tower_env import RING_C, RING_R, RING_r, TABLE_Z, H, TOPCAM_Z, TOPCAM_FOVY
RES = 512
def capture(env):
    rgb, d = env.sim.render(width=RES, height=RES, camera_name="topcam", depth=True)
    m = env.sim.model; ext = m.stat.extent; near, far = m.vis.map.znear*ext, m.vis.map.zfar*ext
    depth = near / (1 - d*(1 - near/far))                      # depth buffer → distance (m)
    return rgb[::-1], depth[::-1]                                # turn the image the right way up
def to_world(depth):
    f = (RES/2) / np.tan(np.radians(TOPCAM_FOVY)/2); c = (RES-1)/2
    v, u = np.mgrid[0:RES, 0:RES]
    x = RING_C[0] + (u - c)*depth/f; y = RING_C[1] - (v - c)*depth/f; z = TOPCAM_Z - depth
    return x, y, z
def _hull(P):
    P = sorted(map(tuple, P)); cross = lambda o, a, b: (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])
def _square_fit(P):                                              # orientation (= square orientation, 90° period) and centre of the minimum bounding rectangle
    Hh = _hull(P); best = None
    for i in range(len(Hh)):
        e = Hh[(i+1) % len(Hh)] - Hh[i]; a = np.arctan2(e[1], e[0])
        R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); Q = Hh @ R.T
        area = np.ptp(Q[:, 0]) * np.ptp(Q[:, 1])
        if best is None or area < best[0]:
            mid = np.array([Q[:, 0].min()+Q[:, 0].max(), Q[:, 1].min()+Q[:, 1].max()])/2
            best = (area, a, mid @ R)                             # move the centre of the rotated coordinates back to the original
    a = (best[1] + np.pi/4) % (np.pi/2) - np.pi/4
    return best[2], a
def observe(env):
    """Returns: [{"xy","z_top","yaw","color","level","in_ring"}] stones on the table and the top tier of the tower"""
    rgb, depth = capture(env); x, y, z = to_world(depth)
    r = np.hypot(x - RING_C[0], y - RING_C[1])
    mask = (z > TABLE_Z + 0.01) & (z < TABLE_Z + 0.40) & ~((r > RING_R - RING_r - 0.004) & (r < RING_R + RING_r + 0.004)) & (r < 0.36)
    lab, n = ndimage.label(mask); out = []
    for k in range(1, n+1):
        sel = lab == k
        if sel.sum() < 80: continue
        zt = z[sel].max(); top = sel & (z > zt - 0.004)
        P = np.c_[x[top], y[top]]
        if len(P) < 30: continue
        c, yaw = _square_fit(P); lum = rgb[top].mean()
        out.append(dict(xy=c, z_top=float(zt), yaw=float(yaw), color="B" if lum < 110 else "W",
                        level=int(round((zt - TABLE_Z)/(2*H))), in_ring=bool(np.hypot(*(c - RING_C)) < RING_R - RING_r), npix=int(top.sum())))
    return out
def detect_ring(env, rgbd=None):
    """Finds the ring in the top-down depth image and computes its centre and radius in world coordinates (the ring position is not used as prior knowledge).
    Takes the largest connected component of pixels near the ring's top height (table + 2r) as the ring and fits a circle by least squares"""
    rgb, depth = rgbd if rgbd is not None else capture(env); x, y, z = to_world(depth)
    band = (z > TABLE_Z + 2*RING_r - 0.012) & (z < TABLE_Z + 2*RING_r + 0.004)
    lab, n = ndimage.label(band)
    if n == 0: return None
    k = 1 + int(np.argmax(ndimage.sum(band, lab, range(1, n+1)))); sel = lab == k
    X, Y = x[sel], y[sel]; A = np.c_[2*X, 2*Y, np.ones_like(X)]
    cx, cy, c = np.linalg.lstsq(A, X**2 + Y**2, rcond=None)[0]
    return dict(center=np.array([cx, cy]), radius=float(np.sqrt(c + cx**2 + cy**2)), npix=int(sel.sum()))
