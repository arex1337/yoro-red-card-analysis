"""Navy (Brentford away kit) blobs on the grass in main-camera frames: is anyone but Schade in the picture?
Only blobs whose lowest pixel lands on the pitch (inside the touchlines and goal lines, from the camera model) count.
Usage: python -I navy_blobs.py <repo> <cams.json> <frames_dir> <min_area> <frame> [<frame> ...]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import camera  # noqa: E402
from schade import ground  # noqa: E402

cams = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["frames"]
frames_dir, min_area = Path(sys.argv[3]), int(sys.argv[4])
for n in sys.argv[5:]:
    bgr = cv2.imread(str(frames_dir / f"f_{int(n):06d}.png"))
    mask = ground._navy(bgr)
    for x0, y0, x1, y1 in ground.GRAPHICS:
        mask[y0:y1, x0:x1] = 0
    count, labels, stats, cents = cv2.connectedComponentsWithStats(mask, connectivity=8)
    cam = np.array(cams[n]["cam"], dtype=float)
    found = []
    for i in range(1, count):
        x, y, w, h, area = stats[i]
        if area < min_area:
            continue
        foot = camera.backproject(np.array([[x + w / 2, y + h]]), cam, 0.0)[0]
        if not (-1.0 < foot[0] < 105.0 and -34.5 < foot[1] < 34.5):
            continue
        found.append((area, x, y, w, h, foot[0], foot[1]))
    found.sort(reverse=True)
    print(n, f"{len(found)} navy blobs on the pitch (area >= {min_area})")
    for area, x, y, w, h, fx, fy in found[:12]:
        print(f"   area {area:5d} box ({x},{y},{w},{h})  ground under it ({fx:6.2f},{fy:6.2f})")
