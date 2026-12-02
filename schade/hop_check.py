"""Is a change of the ball's apparent ground track a hop or a touch? On the main camera a ball at height h shows
displaced by h * (horizontal range / camera height) along the line of sight, away from the camera. Fit a straight
line to a clean stretch, then split each later frame's residual into the part along the line of sight (height, if
positive) and the part across it (a real sideways change, which a hop cannot make).
Usage: python hop_check.py <track.json> <fit_first> <fit_last> <first> <last> <cam_x> <cam_y> <cam_z>"""
import json
import sys

import numpy as np

track = json.load(open(sys.argv[1]))
fa, fb, first, last = (int(v) for v in sys.argv[2:6])
cam = np.array([float(v) for v in sys.argv[6:9]])
rows = {int(k): np.array(v["ground"]) for k, v in track.items() if v.get("found") and "ground" in v}
ns = [n for n in range(fa, fb + 1) if n in rows]
t = np.array(ns, float)
P = np.array([rows[n] for n in ns])
A = np.column_stack([np.ones_like(t), t])
sol, *_ = np.linalg.lstsq(A, P, rcond=None)
print(f"fit {fa}-{fb}: v = ({sol[1][0] * 50:.2f}, {sol[1][1] * 50:.2f}) m/s, rms {np.sqrt(((P - A @ sol) ** 2).sum(1).mean()):.3f} m")
print("frame    resX    resY   along(m)  across(m)  height_if_hop(m)")
for n in range(first, last + 1):
    if n not in rows:
        continue
    p = rows[n]
    res = p - (sol[0] + sol[1] * n)
    d = p - cam[:2]
    rng = np.linalg.norm(d)
    u = d / rng
    along = float(res @ u)
    across = float(res @ np.array([-u[1], u[0]]))
    print(f"{n:6d} {res[0]:7.3f} {res[1]:7.3f}   {along:7.3f}   {across:7.3f}     {along * cam[2] / rng:7.3f}")
