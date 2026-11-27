"""Fit several frames together so that they share one camera position (and, optionally, one distortion term).

Usage:
    python -I scripts/joint_fit.py <frames_dir> <tracked.json> <out.json> --frames 250,270,300 [--shared Cx,Cy,Cz]
                                   [--free pan,tilt,roll,f]

A single frame cannot tell a long lens far away from a shorter lens nearby. Frames at different pans and
zooms, forced to share one position, can.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import camera, lines  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("tracked")
    parser.add_argument("out")
    parser.add_argument("--frames", required=True)
    parser.add_argument("--shared", default="Cx,Cy,Cz")
    parser.add_argument("--free", default="pan,tilt,roll,f")
    parser.add_argument("--length", type=float, default=None, help="try another pitch length (m)")
    parser.add_argument("--start", default=None, help="json of shared starting values, e.g. a previous joint fit")
    args = parser.parse_args()
    if args.length is not None:
        from analysis import pitch
        pitch.LENGTH = args.length

    tracked = json.loads(Path(args.tracked).read_text(encoding="utf-8"))["frames"]
    numbers = [int(n) for n in args.frames.split(",")]
    frames, cams = [], []
    for number in numbers:
        bgr = cv2.imread(str(Path(args.frames_dir) / f"f_{number:06d}.png"), cv2.IMREAD_COLOR)
        frames.append({"white": lines.whiteness(bgr), "grass": lines.grass_mask(bgr)})
        cams.append(np.array(tracked[str(number)]["cam"]))
    shared = tuple(n for n in args.shared.split(",") if n)
    free = tuple(n for n in args.free.split(",") if n)
    given = json.loads(Path(args.start).read_text(encoding="utf-8")) if args.start else {}
    for name in shared:  # shared values start from the given value, or else from the mean
        index = camera.NAMES.index(name)
        mean = float(given.get(name, np.mean([c[index] for c in cams])))
        for c in cams:
            c[index] = mean
    for name, value in given.items():  # values that are given but not fitted are held
        if name not in shared and name in camera.NAMES:
            for c in cams:
                c[camera.NAMES.index(name)] = float(value)
    cams, report = lines.fit(frames, cams, free=free, shared=shared, sigmas=(6.0, 4.0, 3.0, 3.0, 3.0), verbose=True)
    print("shared:", ", ".join(f"{name}={cams[0][camera.NAMES.index(name)]:.4f}" for name in shared))
    print("frame   pan      tilt     roll     f        k1       inliers  rms")
    for number, c, rep in zip(numbers, cams, report):
        print(f"{number:5d}  {np.degrees(c[3]):7.3f}  {np.degrees(c[4]):7.3f}  {np.degrees(c[5]):7.3f}  {c[6]:7.1f}  "
              f"{c[7]:7.4f}  {rep['inliers']:5d}  {rep['rms_px']:.3f}")
    total = np.concatenate([rep["distance"][np.abs(rep["distance"]) < 3.0] for rep in report])
    print(f"overall rms {np.sqrt(np.mean(total ** 2)):.3f} px over {len(total)} points")
    by_line: dict[str, list[float]] = {}
    for rep in report:
        for name, (count, rms) in rep["per_line"].items():
            if count and rms == rms:
                by_line.setdefault(name, []).append(rms)
    print("per marking (mean of frame rms):", ", ".join(f"{k} {np.mean(v):.2f}" for k, v in sorted(by_line.items())))
    Path(args.out).write_text(json.dumps({str(n): [float(v) for v in c] for n, c in zip(numbers, cams)}), encoding="utf-8")
    shared_out = {name: float(cams[0][camera.NAMES.index(name)]) for name in shared}
    Path(args.out).with_suffix(".shared.json").write_text(json.dumps(shared_out, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
