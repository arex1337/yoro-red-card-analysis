"""Rough ball position per frame from colour (yellow: red and green high, blue low), for seeding the fits.

Usage: python -I rough_ball.py <png_dir> <first> <last> <x0> <y0> <x1> <y1> <out.json>
Searches only inside the box. Reports the centroid and pixel count of the largest yellow blob.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np


def main() -> int:
    png_dir = Path(sys.argv[1])
    first, last = int(sys.argv[2]), int(sys.argv[3])
    x0, y0, x1, y1 = (int(v) for v in sys.argv[4:8])
    result = {}
    for number in range(first, last + 1):
        bgr = cv2.imread(str(png_dir / f"f_{number:06d}.png"), cv2.IMREAD_COLOR)[y0:y1, x0:x1].astype(np.int32)
        b, g, r = bgr[..., 0], bgr[..., 1], bgr[..., 2]
        mask = ((r - b) > 110) & (g > 170) & (r > 150)
        count, labels, stats, cents = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
        if count < 2:
            continue
        k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        result[number] = {"x": float(cents[k][0] + x0), "y": float(cents[k][1] + y0), "area": int(stats[k, cv2.CC_STAT_AREA])}
    Path(sys.argv[8]).write_text(json.dumps(result, indent=1), encoding="utf-8")
    for number, v in result.items():
        print(number, round(v["x"], 1), round(v["y"], 1), v["area"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
