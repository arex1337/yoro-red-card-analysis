"""Refine a painted line in one frame: along a rough line (x0,y0)-(x1,y1), find per column the row of peak
whiteness within +-band px (whiteness = min channel minus grass level), then fit a straight line (robustly).
Usage: python line_ridge.py <frame.png> x0 y0 x1 y1 band step"""
import sys
import cv2
import numpy as np
f, x0, y0, x1, y1, band, step = sys.argv[1], *map(float, sys.argv[2:6]), int(sys.argv[6]), int(sys.argv[7])
img = cv2.imread(f).astype(np.float32)
w = img.min(axis=2) - 0.5 * (img.max(axis=2) - img.min(axis=2))
pts = []
for x in range(int(min(x0, x1)), int(max(x0, x1)) + 1, step):
    yc = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    ys = np.arange(int(yc - band), int(yc + band) + 1)
    ys = ys[(ys >= 1) & (ys < img.shape[0] - 1)]
    col = w[ys, x]
    i = int(col.argmax())
    if col[i] - np.median(col) < 25 or i == 0 or i == len(col) - 1:
        continue
    a, b, c = col[i - 1], col[i], col[i + 1]
    off = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    pts.append((x, ys[i] + off, col[i] - np.median(col)))
P = np.array(pts)
keep = np.ones(len(P), bool)
for _ in range(5):
    A = np.column_stack([P[keep, 0], np.ones(keep.sum())]); sol, *_ = np.linalg.lstsq(A, P[keep, 1], rcond=None)
    res = P[:, 1] - (sol[0] * P[:, 0] + sol[1])
    keep = np.abs(res) < max(1.5, 2.5 * np.median(np.abs(res[keep])))
print(f"slope {sol[0]:.5f} intercept {sol[1]:.2f}  kept {keep.sum()}/{len(P)}  rms {np.sqrt((res[keep]**2).mean()):.2f}")
for (x, y, s), k, r in zip(P, keep, res):
    print(f"  x {x:5.0f} y {y:7.2f} contrast {s:5.1f} res {r:6.2f} {'' if k else 'OUT'}")
