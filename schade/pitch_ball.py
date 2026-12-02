"""Find the yellow ball in the pitchside clip (Inside Brentford) frame by frame.

The ball is large and close to this camera, so each frame keeps the biggest yellow blob near the last one: its centre,
its area and the diameter of a disc of that area. A ball cut by the picture's edge or hidden in part reads small.

Usage:
    python -I schade/pitch_ball.py <frames_dir> <first> <last> <seed_x> <seed_y> <out.json> [--threshold 60]
"""
import argparse
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np


def yellowness(bgr):
    b, g, r = (bgr[:, :, i].astype(np.float32) for i in range(3))
    return np.minimum(r, g) - b


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("seed_x", type=float)
    parser.add_argument("seed_y", type=float)
    parser.add_argument("out")
    parser.add_argument("--threshold", type=float, default=60.0)
    parser.add_argument("--gate", type=float, default=160.0)
    args = parser.parse_args()
    last = np.array([args.seed_x, args.seed_y])
    result = {}
    for n in range(args.first, args.last + 1):
        bgr = cv2.imread(str(Path(args.frames_dir) / f"f_{n:06d}.png"))
        mask = (yellowness(bgr) > args.threshold).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        count, labels, stats, centres = cv2.connectedComponentsWithStats(mask, connectivity=8)
        best = None
        for i in range(1, count):
            area = stats[i, cv2.CC_STAT_AREA]
            if area < 150:
                continue
            d = float(np.hypot(*(centres[i] - last)))
            if d < args.gate and (best is None or area > best[1]):
                best = (i, area, d)
        if best is None:
            result[n] = {"found": False}
            print(f"{n}: not found")
            continue
        i, area, d = best
        x, y, w, h = stats[i, :4]
        cx, cy = centres[i]
        result[n] = {"found": True, "x": float(cx), "y": float(cy), "area": int(area),
                     "diameter": float(2 * math.sqrt(area / math.pi)), "box": [int(x), int(y), int(w), int(h)],
                     "jump": d}
        last = np.array([cx, cy])
        print(f"{n}: ({cx:7.1f}, {cy:7.1f}) area {area:5d} diam {result[n]['diameter']:5.1f} box {w}x{h} jump {d:5.1f}")
    Path(args.out).write_text(json.dumps({str(k): v for k, v in result.items()}, indent=0), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
