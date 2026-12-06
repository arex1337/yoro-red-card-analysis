"""Fit the camera to one frame of the right-hand end, from landmarks read by eye, then lock it onto the lines.

Usage:
    python -I fit_key.py <frame.png> <landmarks.json> <out_prefix> [--free Cx,Cy,Cz,pan,tilt,roll,f]
                         [--start cam.json] [--k1 K] [--names goal_line,touch_near,...]

Like scripts/fit_keyframe.py, with the pitch model turned to the right-hand end (ground.py). With --start, the
camera starts from that file (its position, say) and only the landmarks' pan, tilt and zoom are taken from the
homography. Writes <out_prefix>_overlay.jpg and <out_prefix>_cam.json and prints the fit per line.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the repository root, for analysis/
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ground  # noqa: E402

ground.install()  # Anfield's markings at the right-hand end, as the cameras were fitted

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import camera, lines, pitch  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frame")
    parser.add_argument("landmarks")
    parser.add_argument("out_prefix")
    parser.add_argument("--free", default="Cx,Cy,Cz,pan,tilt,roll,f")
    parser.add_argument("--start", default=None)
    parser.add_argument("--k1", type=float, default=None)
    parser.add_argument("--names", default=None)
    args = parser.parse_args()

    bgr = cv2.imread(args.frame, cv2.IMREAD_COLOR)
    if bgr is None:
        print(f"cannot read {args.frame}", file=sys.stderr)
        return 2
    by_eye = json.loads(Path(args.landmarks).read_text(encoding="utf-8"))
    known = pitch.landmarks()
    world = np.array([known[name] for name in by_eye])
    pixels = np.array([by_eye[name] for name in by_eye], dtype=float)
    start = camera.from_homography(world, pixels)
    print("from the landmarks:", camera.describe(start))
    if args.start:
        given = json.loads(Path(args.start).read_text(encoding="utf-8"))
        for key, value in given.items():
            if key in camera.NAMES:
                start[camera.NAMES.index(key)] = value
        print("start, with the given values:", camera.describe(start))
    if args.k1 is not None:
        start[7] = args.k1
    free = tuple(args.free.split(","))
    # First bring the free values onto the landmarks themselves, so the line search starts close.
    from scipy.optimize import least_squares
    at = [camera.NAMES.index(n) for n in free]
    unit = np.array([1.0, 1.0, 1.0, 1e-3, 1e-3, 1e-3, 10.0, 1e-2])[at]
    ground = np.column_stack([world, np.zeros(len(world))])

    def off(vector):
        trial = start.copy()
        trial[at] = vector * unit
        return (camera.project(ground, trial)[0] - pixels).ravel()

    solved = least_squares(off, start[at] / unit, loss="soft_l1", f_scale=3.0)
    start[at] = solved.x * unit
    print("on the landmarks:", camera.describe(start))
    projected, _ = camera.project(np.column_stack([world, np.zeros(len(world))]), start)
    for name, p, q in zip(by_eye, pixels, projected):
        print(f"  {name:22s} by eye ({p[0]:7.1f}, {p[1]:7.1f})  model ({q[0]:7.1f}, {q[1]:7.1f})  "
              f"off {np.hypot(*(p - q)):5.1f} px")

    frame = {"white": lines.whiteness(bgr), "grass": lines.grass_mask(bgr)}
    names = set(args.names.split(",")) if args.names else None
    cams, report = lines.fit([frame], [start], free=free, names=names, verbose=True)
    print("fitted to the lines:", camera.describe(cams[0]))
    for name, (count, rms) in sorted(report[0]["per_line"].items()):
        print(f"  {name:14s} {count:4d} points  rms {rms:.2f} px")
    cv2.imwrite(args.out_prefix + "_overlay.jpg", lines.overlay(bgr, cams[0], report[0]), [cv2.IMWRITE_JPEG_QUALITY, 92])
    Path(args.out_prefix + "_cam.json").write_text(json.dumps(dict(zip(camera.NAMES, map(float, cams[0]))), indent=1),
                                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
