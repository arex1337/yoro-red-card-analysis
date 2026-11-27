"""Fit the camera to one frame, starting from a few landmarks read off the picture by eye.

Usage:
    python -I scripts/fit_keyframe.py <frame.png> <landmarks.json> <out_prefix>

landmarks.json: {"name of a pitch.landmarks() point": [pixel x, pixel y], ...}
Writes <out_prefix>_overlay.jpg and <out_prefix>_cam.json and prints the fit.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import camera, lines, pitch  # noqa: E402


def main() -> int:
    frame_path, landmark_path, out_prefix = sys.argv[1], sys.argv[2], sys.argv[3]
    bgr = cv2.imread(frame_path, cv2.IMREAD_COLOR)
    if bgr is None:
        print(f"cannot read {frame_path}", file=sys.stderr)
        return 2
    by_eye = json.loads(Path(landmark_path).read_text(encoding="utf-8"))
    known = pitch.landmarks()
    world = np.array([known[name] for name in by_eye])
    pixels = np.array([by_eye[name] for name in by_eye], dtype=float)

    start = camera.from_homography(world, pixels)
    print("from the landmarks:", camera.describe(start))
    projected, _ = camera.project(np.column_stack([world, np.zeros(len(world))]), start)
    for name, p, q in zip(by_eye, pixels, projected):
        print(f"  {name:22s} by eye ({p[0]:7.1f}, {p[1]:7.1f})  model ({q[0]:7.1f}, {q[1]:7.1f})  "
              f"off {np.hypot(*(p - q)):5.1f} px")

    frame = {"white": lines.whiteness(bgr), "grass": lines.grass_mask(bgr)}
    free = ("Cx", "Cy", "Cz", "pan", "tilt", "roll", "f")
    cams, report = lines.fit([frame], [start], free=free, verbose=True)
    print("fitted to the lines:", camera.describe(cams[0]))
    for name, (count, rms) in sorted(report[0]["per_line"].items()):
        print(f"  {name:14s} {count:4d} points  rms {rms:.2f} px")

    cv2.imwrite(out_prefix + "_overlay.jpg", lines.overlay(bgr, cams[0], report[0]), [cv2.IMWRITE_JPEG_QUALITY, 92])
    Path(out_prefix + "_cam.json").write_text(json.dumps(dict(zip(camera.NAMES, map(float, cams[0]))), indent=1),
                                              encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
