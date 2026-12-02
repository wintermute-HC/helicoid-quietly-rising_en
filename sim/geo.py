import numpy as np
from twist_env import quat2mat, wrap90
def geo_yaw(qxyzw):                    # orientation of the cube as a shape: the azimuth of the horizontal axis after removing the axis closest to vertical (correct even for a stone lying on its side)
    R = quat2mat(qxyzw); v = int(np.argmax(np.abs(R[2, :]))); h = R[:, (v+1) % 3]
    return np.arctan2(h[1], h[0])
