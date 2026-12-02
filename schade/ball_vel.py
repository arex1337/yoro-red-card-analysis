"""Ball velocity from straight-line fits over a sliding window, and the change between the windows before and
after each frame: a touch shows as a peak of that change. Usage: python ball_vel.py track.json first last half"""
import json, sys
import numpy as np
d = json.load(open(sys.argv[1])); first, last, half = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
rows = {int(k): v["ground"] for k, v in d.items() if v.get("found") and "ground" in v}
def fit(a, b):
    ns = [n for n in range(a, b + 1) if n in rows]
    if len(ns) < max(3, (b - a + 1) // 2): return None
    t = np.array(ns, float); P = np.array([rows[n] for n in ns])
    A = np.column_stack([np.ones_like(t), t - t.mean()])
    sol, *_ = np.linalg.lstsq(A, P, rcond=None)
    res = P - A @ sol
    return sol[1] * 50.0, float(np.sqrt((res ** 2).sum(1).mean()))
print("frame   vx_before vy_before  vx_after vy_after   |dv| m/s  speed_b speed_a  head_b head_a  rms_b rms_a")
for n in range(first, last + 1):
    b = fit(n - half, n - 1); a = fit(n, n + half - 1)
    if b is None or a is None: continue
    dv = a[0] - b[0]
    hb = np.degrees(np.arctan2(b[0][1], b[0][0])) % 360; ha = np.degrees(np.arctan2(a[0][1], a[0][0])) % 360
    print(f"{n:6d}  {b[0][0]:7.2f} {b[0][1]:7.2f}   {a[0][0]:7.2f} {a[0][1]:7.2f}   {np.hypot(*dv):6.2f}   {np.hypot(*b[0]):6.2f} {np.hypot(*a[0]):6.2f}  {hb:6.1f} {ha:6.1f}  {b[1]:.3f} {a[1]:.3f}")
