"""The pitchside ball in the reference frame's pixels (camera turn and zoom taken out by the background homography),
with its diameter there (which grows as 1/distance), and the change of fitted velocity before and after each frame.
Usage: python pitch_ball_ref.py <ball.json> <homog.json> <first> <last> <half>"""
import json, sys
import numpy as np
ball = json.load(open(sys.argv[1])); T = {int(k): np.array(v) for k, v in json.load(open(sys.argv[2]))["to_ref"].items()}
first, last, half = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
def to_ref(n, x, y):
    p = T[n] @ np.array([x, y, 1.0]); return p[:2] / p[2]
rows = {}
for k, v in ball.items():
    n = int(k)
    if not v.get("found") or n not in T:
        continue
    c = to_ref(n, v["x"], v["y"]); e = to_ref(n, v["x"] + 10, v["y"])
    s = np.hypot(*(e - c)) / 10
    rows[n] = (c[0], c[1], v["diameter"] * s, v["area"], v["x"], v["y"])
def fit(a, b, idx):
    ns = [n for n in range(a, b + 1) if n in rows]
    if len(ns) < max(3, (b - a + 1) // 2): return None
    t = np.array(ns, float); P = np.array([[rows[n][i] for i in idx] for n in ns])
    A = np.column_stack([np.ones_like(t), t - t.mean()]); sol, *_ = np.linalg.lstsq(A, P, rcond=None)
    return sol[1], float(np.sqrt(((P - A @ sol) ** 2).sum(1).mean()))
print("frame   ref_x   ref_y  diam_ref  area   frame_x frame_y |  v_before(x,y)   v_after(x,y)  |dv|  rmsb rmsa")
for n in range(first, last + 1):
    if n not in rows:
        print(f"{n:5d}  missing"); continue
    r = rows[n]
    line = f"{n:5d} {r[0]:7.1f} {r[1]:7.1f}  {r[2]:6.1f}  {r[3]:5d}  {r[4]:7.1f} {r[5]:7.1f} |"
    b, a = fit(n - half, n - 1, (0, 1)), fit(n, n + half - 1, (0, 1))
    if b and a:
        line += f" {b[0][0]:6.2f} {b[0][1]:6.2f}   {a[0][0]:6.2f} {a[0][1]:6.2f}  {np.hypot(*(a[0] - b[0])):5.2f}  {b[1]:4.1f} {a[1]:4.1f}"
    print(line)
