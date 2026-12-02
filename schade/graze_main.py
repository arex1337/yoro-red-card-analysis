"""The same bend test on the main camera's ball track: does the ball's ground motion bend at any frame of the 15's
moment?

The main camera stands still, so unlike the hand-held pitchside camera its own motion adds nothing. The ball's
ground places are split along the camera's picture (image right, where a pixel is about 15 mm) and along its line of
sight (where the camera's height foreshortens the grass, so a pixel is about four times as much). For each component
and each frame k given, a straight line with a bend at k is fitted to the frames given, and the bend is printed in
m/s with its standard error.
Usage: python -I graze_main.py <ball_track.json> <fit_first> <fit_last> <bend_first> <bend_last> [skip,...]"""
import json
import sys

import numpy as np

track = json.load(open(sys.argv[1]))
fit_first, fit_last, bend_first, bend_last = (int(v) for v in sys.argv[2:6])
skip = {int(v) for v in sys.argv[6].split(",")} if len(sys.argv) > 6 and sys.argv[6] else set()
RIGHT = np.array([-0.655, 0.757])    # the main camera's image right on the grass
SIGHT = np.array([-0.757, -0.655])   # its line of sight on the grass
frames = [n for n in range(fit_first, fit_last + 1) if str(n) in track and n not in skip]
t = np.array(frames, dtype=float)
ground = np.array([track[str(n)]["ground"][:2] for n in frames])
for name, axis in (("pitch X", np.array([1.0, 0.0])), ("pitch Y", np.array([0.0, 1.0])),
                   ("across the main camera", RIGHT), ("along its line of sight", SIGHT)):
    y = ground @ axis
    line = np.polyfit(t, y, 1)
    rms = np.sqrt(np.mean((y - np.polyval(line, t)) ** 2))
    print(f"{name}: one straight line {line[0] * 50:+.2f} m/s, rms {rms * 1000:.0f} mm")
    quad = np.polyfit(t, y, 2)
    rms_q = np.sqrt(np.mean((y - np.polyval(quad, t)) ** 2))
    print(f"   one steadily slowing roll: {quad[0] * 2 * 2500:+.2f} m/s/s, rms {rms_q * 1000:.0f} mm")
    for k in range(bend_first, bend_last + 1):
        out = []
        for model in ("line", "slowing"):
            cols = [np.ones_like(t), t - k] + ([(t - k) ** 2] if model == "slowing" else []) + [np.maximum(0.0, t - k)]
            X = np.stack(cols, axis=1)
            coef, *_ = np.linalg.lstsq(X, y, rcond=None)
            s2 = float(np.sum((y - X @ coef) ** 2)) / (len(t) - X.shape[1])
            se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
            out.append(f"{model} {coef[-1] * 50:+.2f} +- {se[-1] * 50:.2f}")
        print(f"   bend at {k} (m/s): " + ";  ".join(out))
    # Gradual or sudden: a steady curve against the best single bend anywhere in the window (same number of terms).
    best = None
    scan = []
    for k in np.arange(t[0] + 1.5, t[-1] - 1.0, 0.5):
        X = np.stack([np.ones_like(t), t - k, np.maximum(0.0, t - k)], axis=1)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        r = np.sqrt(np.mean((y - X @ coef) ** 2))
        scan.append(f"{k:.1f}: {r * 1000:.1f} mm, {coef[2] * 50:+.2f}")
        if best is None or r < best[0]:
            best = (r, k, coef[2] * 50)
    print(f"   steady curve rms {rms_q * 1000:.1f} mm against the best single bend rms {best[0] * 1000:.1f} mm "
          f"(at {best[1]:.1f}, {best[2]:+.2f} m/s); a straight line {rms * 1000:.1f} mm")
    print("   a single bend at each place (rms, size in m/s): " + ";  ".join(scan))
