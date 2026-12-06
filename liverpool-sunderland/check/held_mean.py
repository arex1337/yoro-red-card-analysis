"""Average the held picture's frames by parity (even = field A, odd = field B), leaving out the frames that do not
match (the one-frame glitches), and save the two mean luma images and their chroma.
Usage: python -I held_mean.py <decoded.npz> <first> <last> <ref_even> <ref_odd> <out.npz> [threshold]"""
import sys
import numpy as np
d = np.load(sys.argv[1]); frames = list(d["frames"])
first, last, ra, rb, out = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
thr = float(sys.argv[7]) if len(sys.argv) > 7 else 2.5
y = d["y"].astype(np.float32); u = d["u"].astype(np.float32); v = d["v"].astype(np.float32)
A, B = y[frames.index(ra)], y[frames.index(rb)]
sel = {"A": [], "B": []}
for k, n in enumerate(frames):
    if not (first <= n <= last):
        continue
    ref, key = (A, "A") if n % 2 == ra % 2 else (B, "B")
    if float(np.sqrt(np.mean((y[k] - ref) ** 2))) < thr:
        sel[key].append(k)
res = {}
for key, ks in sel.items():
    res[f"y{key}"] = y[ks].mean(axis=0); res[f"u{key}"] = u[ks].mean(axis=0); res[f"v{key}"] = v[ks].mean(axis=0)
    res[f"sd{key}"] = y[ks].std(axis=0)
    res[f"frames{key}"] = np.array([frames[k] for k in ks])
    print(f"field {key}: {len(ks)} frames, mean frame-to-mean rms {np.sqrt(np.mean((y[ks] - res['y' + key]) ** 2)):.2f}")
print(f"A vs B mean images rms {np.sqrt(np.mean((res['yA'] - res['yB']) ** 2)):.2f}")
np.savez_compressed(out, box=d["box"], **res)
