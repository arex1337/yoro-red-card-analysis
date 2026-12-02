"""How much clear grass lies between the ball and the nearest boot or leg on the main camera, frame by frame.

Two things that touch also touch in every picture of them: the point of contact is in both outlines. So where the
ball's outline is separated from every boot and leg by grass, nothing touched it in that frame. This measures that
gap, separately for white things (boots, and Schade's white socks) and dark things (the 15's dark socks, and the
shadow under a boot). In a window around the tracked ball:
- the ball is the connected yellow blob at its centre (yellowness min(R, G) - B more than 45 above the window's
  median, which is the grass);
- white is blue over 0.6 of green with green over 140;
- dark is brightness (the largest channel) under 0.8 of the grass's and colour spread (largest minus smallest
  channel) under 0.7 of the grass's. The ball's own soft shadow on the grass is lighter than that and is not counted.
Specks under 6 px are dropped. The window is 60 px either side of the ball's centre, from 15 px above it (under the
white pitch line) to 25 px below. For each frame the script prints the gap from the ball's outline to the nearest
white and the nearest dark pixel, in pixels and in metres at the ball's distance (from the ball's size in the
picture, 0.22 m across: the median over the frames where at least 12 px of it shows, since a boot hides part of it in
some), with where that pixel is (its offset from the ball's centre); and it draws a sheet with the
ball outlined in yellow, white things in magenta, dark things in blue and each gap in cyan.
Usage: python -I clearance.py <frames_dir> <ball_track.json> <first> <last> <out.jpg>"""
import json
import sys

import cv2
import numpy as np

fd, track = sys.argv[1], json.load(open(sys.argv[2]))
first, last, out = int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
HALF_W, ABOVE, BELOW, SCALE, MIN_PX = 60, 15, 25, 5, 6


def keep_big(mask):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    big = [k for k in range(1, count) if stats[k, cv2.CC_STAT_AREA] >= MIN_PX]
    return np.isin(labels, big).astype(np.uint8)


tiles = []
rows = []
for n in range(first, last + 1):
    t = track[str(n)]
    cx, cy = int(round(t["x"])), int(round(t["y"]))
    img = cv2.imread(f"{fd}/f_{n:06d}.png")
    x0, x1, y0, y1 = cx - HALF_W, cx + HALF_W + 1, cy - ABOVE, cy + BELOW + 1
    sub = img[y0:y1, x0:x1]
    b, g, r = (sub[:, :, i].astype(np.int16) for i in range(3))
    score = np.minimum(r, g) - b
    ball = (score > float(np.median(score)) + 45).astype(np.uint8)
    count, labels = cv2.connectedComponents(ball, connectivity=8)
    ic, jc = cy - y0, cx - x0
    ids = [v for v in np.unique(labels[max(ic - 3, 0):ic + 4, max(jc - 3, 0):jc + 4]) if v > 0]
    ball = np.isin(labels, ids).astype(np.uint8) if ids else ball
    bright = np.maximum(np.maximum(r, g), b)
    chroma = bright - np.minimum(np.minimum(r, g), b)
    white = keep_big((((b > 0.6 * g) & (g > 140)) & (ball == 0)).astype(np.uint8))
    dark = keep_big((((bright < 0.8 * float(np.median(bright))) & (chroma < 0.7 * float(np.median(chroma))))
                     & (ball == 0)).astype(np.uint8))
    dist = cv2.distanceTransform(1 - ball, cv2.DIST_L2, 5)
    across = 2.0 * np.sqrt(ball.sum() / np.pi)
    tile = cv2.resize(sub, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST)
    big = cv2.resize(ball, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST)
    cv2.drawContours(tile, cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, (0, 255, 255), 1)
    cols = []
    for mask, colour in ((white, (255, 0, 255)), (dark, (255, 0, 0))):
        if not mask.any():
            cols.append(None)
            continue
        big = cv2.resize(mask, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST)
        cv2.drawContours(tile, cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, colour, 1)
        d = np.where(mask > 0, dist, np.inf)
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        gap = float(d[i, j])
        cols.append((gap, j - jc, i - ic))
        d2 = np.where(ball > 0, cv2.distanceTransform(1 - mask, cv2.DIST_L2, 5), np.inf)
        bi, bj = np.unravel_index(int(np.argmin(d2)), d2.shape)
        cv2.line(tile, (int((bj + 0.5) * SCALE), int((bi + 0.5) * SCALE)),
                 (int((j + 0.5) * SCALE), int((i + 0.5) * SCALE)), (255, 255, 0), 2)
    rows.append((n, across, cols))
    cv2.rectangle(tile, (0, 0), (60, 16), (0, 0, 0), -1)
    cv2.putText(tile, str(n), (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    tiles.append(tile)
m_per_px = 0.22 / float(np.median([a for _, a, _ in rows if a >= 12] or [a for _, a, _ in rows]))
print(f"1 px at the ball is {m_per_px * 1000:.1f} mm")
print("frame  ball px shown   nearest white: gap px, m, at (dx, dy)    nearest dark: gap px, m, at (dx, dy)")
for n, across, cols in rows:
    text = [f"{c[0]:5.1f} px  {c[0] * m_per_px:4.2f} m  at ({c[1]:+4d},{c[2]:+4d})" if c else "none in the window"
            for c in cols]
    print(f"{n}  {across:5.1f}           {text[0]:36s}  {text[1]}")
per_row = 3
blank = np.zeros_like(tiles[0])
rows = [np.hstack(tiles[k:k + per_row] + [blank] * (per_row - len(tiles[k:k + per_row])))
        for k in range(0, len(tiles), per_row)]
cv2.imwrite(out, np.vstack(rows))
print(out)
