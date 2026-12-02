"""Pitch places of picked pixels on the main camera (feet on the grass at height 0, or any height).
Usage: python -I where.py <repo> <cams.json> <frame> <label:x:y[:height]> [...]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

from analysis import camera  # noqa: E402

cams = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["frames"]
n = int(sys.argv[3])
cam = np.array(cams[str(n)]["cam"], dtype=float)
for spec in sys.argv[4:]:
    parts = spec.split(":")
    label, x, y = parts[0], float(parts[1]), float(parts[2])
    h = float(parts[3]) if len(parts) > 3 else 0.0
    p = camera.backproject(np.array([[x, y]]), cam, h)[0]
    print(f"{n} {label:14s} px ({x:7.1f},{y:6.1f}) h {h:4.2f} -> X {p[0]:6.2f}  Y {p[1]:6.2f}")
