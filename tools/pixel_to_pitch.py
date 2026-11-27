"""Turn picture positions of one frame into pitch positions.

Usage:
    python -I tools/pixel_to_pitch.py <cams.json> <frame> name=x,y [name=x,y ...] [--height 0.0]

Each picture position is taken to be a point at --height metres above the grass (0 for feet on the ground). Prints
X (metres from the attacked goal line), Y (metres from the middle of the goal, positive away from the main camera),
the distance to the middle of the goal, and how far one pixel up or down moves the point (the depth one pixel is
worth there), which says how much to trust a position read by eye.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from analysis import camera  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("cams")
    parser.add_argument("frame", type=int)
    parser.add_argument("points", nargs="+")
    parser.add_argument("--height", type=float, default=0.0)
    args = parser.parse_args()

    cam = np.array(json.loads(Path(args.cams).read_text(encoding="utf-8"))["frames"][str(args.frame)]["cam"], dtype=float)
    print("name            pixel            X       Y     to goal   1 px across / in depth (m)")
    for item in args.points:
        name, rest = item.split("=")
        x, y = (float(v) for v in rest.split(","))
        here = camera.backproject(np.array([[x, y]]), cam, args.height)[0]
        across = camera.backproject(np.array([[x + 1, y]]), cam, args.height)[0]
        depth = camera.backproject(np.array([[x, y + 1]]), cam, args.height)[0]
        print(f"{name:14s} ({x:7.1f},{y:7.1f})  {here[0]:6.2f}  {here[1]:6.2f}  {np.hypot(here[0], here[1]):6.2f}    "
              f"{np.hypot(*(across - here)[:2]):.3f} / {np.hypot(*(depth - here)[:2]):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
