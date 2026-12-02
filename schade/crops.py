"""Labelled crops of several regions of several frames, each enlarged, with a pixel grid, in one sheet.
Usage: python crops.py <frames_dir> <out.jpg> <scale> <grid_px> <n:x0:y0:x1:y1:label> [...]"""
import sys

import cv2
import numpy as np

frames_dir, out, scale, grid = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
tiles = []
for spec in sys.argv[5:]:
    n, x0, y0, x1, y1, label = spec.split(":")
    n, x0, y0, x1, y1 = int(n), int(x0), int(y0), int(x1), int(y1)
    img = cv2.imread(f"{frames_dir}/f_{n:06d}.png")
    crop = cv2.resize(img[y0:y1, x0:x1], None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    for gx in range((x0 // grid + 1) * grid, x1, grid):
        X = int((gx - x0) * scale)
        cv2.line(crop, (X, 0), (X, crop.shape[0]), (0, 255, 255), 1)
        cv2.putText(crop, str(gx), (X + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    for gy in range((y0 // grid + 1) * grid, y1, grid):
        Y = int((gy - y0) * scale)
        cv2.line(crop, (0, Y), (crop.shape[1], Y), (255, 255, 0), 1)
        cv2.putText(crop, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 0), 1)
    cv2.rectangle(crop, (0, crop.shape[0] - 16), (150, crop.shape[0]), (0, 0, 0), -1)
    cv2.putText(crop, f"{n} {label}", (3, crop.shape[0] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    tiles.append(crop)
h = max(t.shape[0] for t in tiles)
tiles = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(40, 40, 40)) for t in tiles]
rows, row, width = [], [], 0
for t in tiles:
    if width + t.shape[1] > 1900 and row:
        rows.append(row)
        row, width = [], 0
    row.append(t)
    width += t.shape[1]
rows.append(row)
W = max(sum(t.shape[1] for t in r) for r in rows)
sheet = np.vstack([cv2.copyMakeBorder(np.hstack(r), 0, 4, 0, W - sum(t.shape[1] for t in r), cv2.BORDER_CONSTANT,
                                      value=(40, 40, 40)) for r in rows])
cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
print(out, sheet.shape)
