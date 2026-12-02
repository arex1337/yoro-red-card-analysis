"""Where a pitch place shows in main-camera frames: print its pixel in each listed frame.
Usage: python -I proj.py <repo> <cams.json> <X> <Y> <Z> <frame> [<frame> ...]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

from analysis import camera  # noqa: E402

cams = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["frames"]
point = np.array([[float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])]])
for n in sys.argv[6:]:
    px, _ = camera.project(point, np.array(cams[n]["cam"], dtype=float))
    print(n, f"{px[0][0]:.0f} {px[0][1]:.0f}")
