"""Pitchside crops held still against the far crowd.

Each frame is shifted back by the camera's pan and tilt since a reference frame, measured by phase correlation on
three strips of crowd at the top of the picture (the median of the three, so that one strip spoiled by a raised arm
or a graphic does not count). Anything fixed on the ground then keeps its grid place from frame to frame: a planted
boot is a boot that does not move. Good to a few pixels for the grass near the players, as long as the camera only
turns (a hand-held camera also shifts a little, which moves near things against the far crowd).

Usage: python stab_crops.py <frames_dir> <out.jpg> <ref> <first> <last> <x0> <y0> <x1> <y1> <scale> <grid> [per_row]
The region x0..y1 is in the reference frame's pixels. Prints each frame's offset from the reference."""
import sys

import cv2
import numpy as np

fd, out = sys.argv[1], sys.argv[2]
ref, first, last = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
x0, y0, x1, y1 = (int(v) for v in sys.argv[6:10])
scale, grid = float(sys.argv[10]), int(sys.argv[11])
per_row = int(sys.argv[12]) if len(sys.argv) > 12 else 3
STRIPS = ((0, 200, 0, 640), (0, 200, 640, 1280), (0, 200, 1280, 1920))
lo, hi = min(first, ref), max(last, ref)


def gray(n):
    return cv2.imread(f"{fd}/f_{n:06d}.png", cv2.IMREAD_GRAYSCALE).astype(np.float32)


hann = [cv2.createHanningWindow((c1 - c0, r1 - r0), cv2.CV_32F) for r0, r1, c0, c1 in STRIPS]
step = {}
prev = gray(lo)
last_dx = None
for n in range(lo + 1, hi + 1):
    cur = gray(n)
    sh = [cv2.phaseCorrelate(prev[r0:r1, c0:c1], cur[r0:r1, c0:c1], h)[0]
          for (r0, r1, c0, c1), h in zip(STRIPS, hann)]
    # The pan changes smoothly: keep the strips within 20 px of the last accepted step (a raised arm or a graphic
    # crossing a strip throws it far off), and the median of all three when none is.
    kept = [s for s in sh if last_dx is None or abs(s[0] - last_dx) <= 20] or sh
    step[n] = (float(np.median([s[0] for s in kept])), float(np.median([s[1] for s in kept])))
    last_dx = step[n][0]
    print(f"{n}: step dx {step[n][0]:7.1f} dy {step[n][1]:6.1f}   strips dx "
          + " ".join(f"{s[0]:7.1f}" for s in sh) + (f"   ({3 - len(kept)} dropped)" if len(kept) < 3 else ""))
    prev = cur
off = {ref: (0.0, 0.0)}
for n in range(ref + 1, hi + 1):
    off[n] = (off[n - 1][0] + step[n][0], off[n - 1][1] + step[n][1])
for n in range(ref - 1, lo - 1, -1):
    off[n] = (off[n + 1][0] - step[n + 1][0], off[n + 1][1] - step[n + 1][1])

tiles = []
for n in range(first, last + 1):
    img = cv2.imread(f"{fd}/f_{n:06d}.png")
    ox, oy = off[n]
    # a point at (x, y) in the reference frame is at (x + ox, y + oy) in frame n
    m = np.float32([[1, 0, -ox], [0, 1, -oy]])
    held = cv2.warpAffine(img, m, (img.shape[1] + 4000, img.shape[0]), borderValue=(30, 30, 30))
    crop = cv2.resize(held[y0:y1, x0:x1], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    for gx in range((x0 // grid + 1) * grid, x1, grid):
        X = int((gx - x0) * scale)
        cv2.line(crop, (X, 0), (X, crop.shape[0]), (0, 255, 255), 1)
        cv2.putText(crop, str(gx), (X + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    for gy in range((y0 // grid + 1) * grid, y1, grid):
        Y = int((gy - y0) * scale)
        cv2.line(crop, (0, Y), (crop.shape[1], Y), (255, 255, 0), 1)
        cv2.putText(crop, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 0), 1)
    cv2.rectangle(crop, (0, crop.shape[0] - 16), (110, crop.shape[0]), (0, 0, 0), -1)
    cv2.putText(crop, f"{n}", (3, crop.shape[0] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    tiles.append(crop)
    print(f"{n}: offset from {ref}: ({ox:.1f}, {oy:.1f})")
rows = [tiles[i:i + per_row] for i in range(0, len(tiles), per_row)]
w = max(sum(t.shape[1] + 4 for t in r) for r in rows)
sheet = np.vstack([cv2.copyMakeBorder(np.hstack([cv2.copyMakeBorder(t, 0, 4, 0, 4, cv2.BORDER_CONSTANT,
                                                                    value=(40, 40, 40)) for t in r]),
                                      0, 0, 0, w - sum(t.shape[1] + 4 for t in r), cv2.BORDER_CONSTANT,
                                      value=(40, 40, 40)) for r in rows])
cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
print(out, sheet.shape)
