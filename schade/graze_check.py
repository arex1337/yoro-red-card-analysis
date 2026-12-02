"""A frame-by-frame check for a graze at the 15's moment on the pitchside clip: does the ball's motion bend at any
frame of 747 to 750?

The ball's edges are found to a fraction of a pixel on a yellowness score, min(R, G) - B, which lights the yellow
ball and leaves grass, white boots, dark boots and red socks dark. The top and bottom edges come from a band of
columns through the ball's centre, the left and right edges from a band of rows. The camera's whip pan smears the
picture sideways, which widens the ball but leaves its top and bottom edges sharp, and moves its left and right edges
alike, so the midpoints still give its centre. The pan and tilt come from three crowd strips at the top of the
picture, as in `stab_crops.py`, and the ball's centre is put into the reference frame's pixels.

For each component (the centre across the picture, the centre up the picture, and the log of the ball's height in the
picture, which changes with its distance from the camera) and each frame k from 747 to 750, a straight line with a
bend at k is fitted to the frames given, and the bend is printed with its standard error. The same is then done in
metres (see the note before that part), with a scan of the single bend's place against a steady curve, and two
bends: one at 747 to 748 on top of one at 749.5 or 750.
Usage: python -I graze_check.py <frames_dir> <pitch_ball.json> <ref> <first> <last> <fit_first> <fit_last>
       [skip,skip,...]"""
import json
import sys

import cv2
import numpy as np

fd, track_path = sys.argv[1], sys.argv[2]
ref, first, last, fit_first, fit_last = (int(v) for v in sys.argv[3:8])
skip = {int(v) for v in sys.argv[8].split(",")} if len(sys.argv) > 8 and sys.argv[8] else set()
track = json.load(open(track_path))
STRIPS = ((0, 200, 0, 640), (0, 200, 640, 1280), (0, 200, 1280, 1920))
BALL_M = 0.22


def gray(n):
    return cv2.imread(f"{fd}/f_{n:06d}.png", cv2.IMREAD_GRAYSCALE).astype(np.float32)


def crossing(profile, start, level, step):
    """The first place from `start`, moving by `step`, where the profile falls below `level`; linear between samples."""
    i = start
    while 0 <= i + step < len(profile):
        a, b = profile[i], profile[i + step]
        if a >= level > b:
            return i + step * (a - level) / (a - b)
        i += step
    return float("nan")


def refine(profile, guess, level, step):
    """Sub-pixel crossing of `level` within 4 px of a whole-pixel boundary `guess` (inside at guess, outside beyond),
    so the ball's own darker stripes never count as its edge."""
    for i in range(guess - 4 * step, guess + 5 * step, step):
        j = i + step
        if 0 <= i < len(profile) and 0 <= j < len(profile) and profile[i] >= level > profile[j]:
            return i + step * (profile[i] - level) / (profile[i] - profile[j])
    return float(guess)


def edges(img, cx, cy, half_w, half_h):
    """Top, bottom, left, right edges of the yellow ball around (cx, cy): the ball's filled mask finds each edge to
    the pixel, and the yellowness score just there refines it."""
    b, g, r = (img[:, :, i].astype(np.float32) for i in range(3))
    score = np.clip(np.minimum(r, g) - b, 0, 255)
    x0, x1 = int(cx - half_w - 40), int(cx + half_w + 40)
    y0, y1 = int(cy - half_h - 40), int(cy + half_h + 40)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, score.shape[1]), min(y1, score.shape[0])
    sub = score[y0:y1, x0:x1]
    icx, icy = int(round(cx - x0)), int(round(cy - y0))
    inside = np.percentile(sub[max(icy - 20, 0):icy + 21, max(icx - 20, 0):icx + 21], 75)
    outside = np.median(np.concatenate([sub[:12].ravel(), sub[-12:].ravel()]))
    level = (inside + outside) / 2
    mask = (sub > level).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if count < 2:
        return (float("nan"),) * 4
    keep = labels == labels[icy, icx] if labels[icy, icx] > 0 else labels == 1 + int(np.argmax(stats[1:, 4]))
    ys, xs = np.nonzero(keep)
    ccx, ccy = int(round(xs.mean())), int(round(ys.mean()))
    tops, bottoms, lefts, rights = [], [], [], []
    for c in range(ccx - 15, ccx + 16):
        rows_in = np.nonzero(keep[:, c])[0] if 0 <= c < keep.shape[1] else []
        if len(rows_in):
            tops.append(refine(sub[:, c], int(rows_in[0]), level, -1))
            bottoms.append(refine(sub[:, c], int(rows_in[-1]), level, +1))
    for rr in range(ccy - 10, ccy + 11):
        cols_in = np.nonzero(keep[rr, :])[0] if 0 <= rr < keep.shape[0] else []
        if len(cols_in):
            lefts.append(refine(sub[rr, :], int(cols_in[0]), level, -1))
            rights.append(refine(sub[rr, :], int(cols_in[-1]), level, +1))
    return (float(np.median(tops)) + y0, float(np.median(bottoms)) + y0,
            float(np.median(lefts)) + x0, float(np.median(rights)) + x0)


hann = [cv2.createHanningWindow((c1 - c0, r1 - r0), cv2.CV_32F) for r0, r1, c0, c1 in STRIPS]
lo, hi = min(first, ref), max(last, ref)
step = {}
prev = gray(lo)
last_dx = None
for n in range(lo + 1, hi + 1):
    cur = gray(n)
    sh = [cv2.phaseCorrelate(prev[r0:r1, c0:c1], cur[r0:r1, c0:c1], h)[0] for (r0, r1, c0, c1), h in zip(STRIPS, hann)]
    kept = [s for s in sh if last_dx is None or abs(s[0] - last_dx) <= 20] or sh
    step[n] = (float(np.median([s[0] for s in kept])), float(np.median([s[1] for s in kept])))
    last_dx = step[n][0]
    prev = cur
off = {ref: (0.0, 0.0)}
for n in range(ref + 1, hi + 1):
    off[n] = (off[n - 1][0] + step[n][0], off[n - 1][1] + step[n][1])
for n in range(ref - 1, lo - 1, -1):
    off[n] = (off[n + 1][0] - step[n + 1][0], off[n + 1][1] - step[n + 1][1])

rows = {}
print("frame   pan offset (x, y)    top     bottom   height   left     right    width    centre in ref (x, y)")
for n in range(first, last + 1):
    t = track.get(str(n))
    if not t or not t.get("found"):
        print(n, "no track")
        continue
    img = cv2.imread(f"{fd}/f_{n:06d}.png")
    bx, by, bw, bh = t["box"]
    top, bottom, left, right = edges(img, t["x"], t["y"], bw / 2, bh / 2)
    # one refinement round, centred on the measured edges
    top, bottom, left, right = edges(img, (left + right) / 2, (top + bottom) / 2, (right - left) / 2,
                                     (bottom - top) / 2)
    ox, oy = off[n]
    cx, cy = (left + right) / 2 - ox, (top + bottom) / 2 - oy
    rows[n] = (cx, cy, bottom - top)
    flag = "  (skipped in the fits)" if n in skip else ""
    print(f"{n}   ({ox:8.1f},{oy:6.1f})   {top:7.2f}  {bottom:7.2f}  {bottom - top:6.2f}  {left:7.2f}  {right:7.2f}"
          f"  {right - left:6.2f}   ({cx:8.2f},{cy:8.2f}){flag}")

fit = [n for n in range(fit_first, fit_last + 1) if n in rows and n not in skip]
height = np.median([rows[n][2] for n in fit])
per_px = BALL_M / height * 50.0
print(f"\nfit frames {fit}; ball height {height:.1f} px, so 1 px a frame across the picture is {per_px:.3f} m/s")
names = ("across (x)", "up (y)", "log height")
for c, name in enumerate(names):
    y = np.array([rows[n][c] if c < 2 else np.log(rows[n][2]) for n in fit])
    t = np.array(fit, dtype=float)
    line = np.polyfit(t, y, 1)
    rms = np.sqrt(np.mean((y - np.polyval(line, t)) ** 2))
    quad = np.polyfit(t, y, 2)
    rms_q = np.sqrt(np.mean((y - np.polyval(quad, t)) ** 2))
    print(f"{name}: one straight line, slope {line[0]:+.4f} a frame, rms {rms:.4f}; one smooth curve, rms {rms_q:.4f}")
    for k in range(747, 751):
        for model in ("line", "curve"):
            cols = [np.ones_like(t), t - k] + ([(t - k) ** 2] if model == "curve" else []) + [np.maximum(0.0, t - k)]
            X = np.stack(cols, axis=1)
            coef, *_ = np.linalg.lstsq(X, y, rcond=None)
            dof = len(t) - X.shape[1]
            s2 = float(np.sum((y - X @ coef) ** 2)) / dof if dof > 0 else float("nan")
            se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
            unit = f"= {coef[-1] * per_px:+.3f} +- {se[-1] * per_px:.3f} m/s" if c < 2 else \
                "(times the range in metres times 50: m/s along the line of sight)"
            print(f"   bend at {k} on a {model:5s}: {coef[-1]:+.4f} +- {se[-1]:.4f} a frame {unit}")

# In the reference frame's camera, a ball rolling straight at a steady speed moves in a straight line at a steady
# speed in metres, but its picture curves as it comes closer. Its height in the picture gives its distance as a
# multiple of the focal length, so its sideways and vertical places in metres are (pixel - centre) x ball / height,
# with no focal length needed. The height is taken from a straight-line fit of 1 / height (which is proportional to
# the distance, and changes steadily for a steady approach), so its frame-to-frame noise does not enter.
t = np.array(fit, dtype=float)
inv_h = np.polyval(np.polyfit(t, [1.0 / rows[n][2] for n in fit], 1), t)
for c, name in enumerate(("across, metres", "up, metres")):
    centre = 960.0 if c == 0 else 540.0
    y = np.array([(rows[n][c] - centre) * BALL_M for n in fit]) * inv_h
    line = np.polyfit(t, y, 1)
    rms = np.sqrt(np.mean((y - np.polyval(line, t)) ** 2))
    print(f"{name}: one straight line, {line[0] * 50:+.3f} m/s, rms {rms * 1000:.1f} mm")
    for k in range(747, 751):
        X = np.stack([np.ones_like(t), t - k, np.maximum(0.0, t - k)], axis=1)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        dof = len(t) - 3
        s2 = float(np.sum((y - X @ coef) ** 2)) / dof
        se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
        print(f"   bend at {k}: {coef[2] * 50:+.3f} +- {se[2] * 50:.3f} m/s")
    quad = np.polyfit(t, y, 2)
    rms_q = np.sqrt(np.mean((y - np.polyval(quad, t)) ** 2))
    best = None
    scan = []
    for k in np.arange(t[0] + 1.5, t[-1] - 1.0, 0.5):
        X = np.stack([np.ones_like(t), t - k, np.maximum(0.0, t - k)], axis=1)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        r = np.sqrt(np.mean((y - X @ coef) ** 2))
        scan.append(f"{k:.1f}: {r * 1000:.1f} mm, {coef[2] * 50:+.2f} m/s")
        if best is None or r < best[0]:
            best = (r, k, coef[2] * 50)
    print(f"   steady curve rms {rms_q * 1000:.1f} mm against the best single bend rms {best[0] * 1000:.1f} mm "
          f"(at {best[1]:.1f}, {best[2]:+.2f} m/s)")
    print("   a single bend at each place (rms, size): " + ";  ".join(scan))
    # A touch at 747 to 748 on top of the change found near 750: two bends, the second held at 749.5 or 750.
    for k1 in (747.0, 747.5, 748.0):
        for k2 in (749.5, 750.0):
            X = np.stack([np.ones_like(t), t - k2, np.maximum(0.0, t - k1), np.maximum(0.0, t - k2)], axis=1)
            coef, *_ = np.linalg.lstsq(X, y, rcond=None)
            s2 = float(np.sum((y - X @ coef) ** 2)) / (len(t) - 4)
            se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
            print(f"   two bends, at {k1} and {k2}: {coef[2] * 50:+.2f} +- {se[2] * 50:.2f} and "
                  f"{coef[3] * 50:+.2f} +- {se[3] * 50:.2f} m/s")
