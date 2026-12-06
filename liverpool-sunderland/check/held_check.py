"""Which frames hold the same picture: luma rms difference of each frame against two reference frames of opposite
parity (a frozen interlaced frame shown through a bob deinterlacer alternates between its two fields), in a crop.
Prints the runs of frames that match either reference within a threshold, and which reference each matches.
Usage: python -I held_check.py <decoded.npz> <reference_even> <reference_odd> [threshold]"""
import sys
import numpy as np
d = np.load(sys.argv[1]); frames = list(d["frames"])
ra, rb = int(sys.argv[2]), int(sys.argv[3])
thr = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
y = d["y"].astype(np.float32)
A, B = y[frames.index(ra)], y[frames.index(rb)]
lab = []
for k, n in enumerate(frames):
    da = float(np.sqrt(np.mean((y[k] - A) ** 2))); db = float(np.sqrt(np.mean((y[k] - B) ** 2)))
    lab.append((n, da, db, "A" if da < thr and da <= db else ("B" if db < thr else "-")))
runs = []
for n, da, db, l in lab:
    if runs and runs[-1][2] == (l != "-"):
        runs[-1][1] = n
    else:
        runs.append([n, n, l != "-"])
for a, b, held in runs:
    if held:
        sub = [x for x in lab if a <= x[0] <= b]
        pa = sorted(set(x[0] % 2 for x in sub if x[3] == "A")); pb = sorted(set(x[0] % 2 for x in sub if x[3] == "B"))
        print(f"held {a}-{b} ({b - a + 1} frames): matches A {sum(x[3] == 'A' for x in sub)} (parity {pa}), "
              f"B {sum(x[3] == 'B' for x in sub)} (parity {pb}); max rms to its match "
              f"{max(min(x[1], x[2]) for x in sub):.2f}")
    else:
        print(f"moving {a}-{b} ({b - a + 1} frames)")
print(f"rms A vs B: {float(np.sqrt(np.mean((A - B) ** 2))):.2f}")
