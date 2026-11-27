"""Follow the camera through a shot, frame by frame, from one fitted key frame.

Usage:
    python -I scripts/track_camera.py <frames_dir> <key_cam.json> <key_frame> <first> <last> <out.json>
                                      [--free pan,tilt,roll,f] [--overlay-every N] [--overlay-dir DIR]

The camera's position stays as the key frame has it. Each frame starts from the previous frame's camera
plus the last frame-to-frame change, so a steady pan is followed without a wide search.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import camera, lines  # noqa: E402


def load(frames_dir: Path, number: int):
    bgr = cv2.imread(str(frames_dir / f"f_{number:06d}.png"), cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(f"frame {number} missing in {frames_dir}")
    return bgr, {"white": lines.whiteness(bgr), "grass": lines.grass_mask(bgr)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("key_cam")
    parser.add_argument("key_frame", type=int)
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("out")
    parser.add_argument("--free", default="pan,tilt,roll,f")
    parser.add_argument("--overlay-every", type=int, default=0)
    parser.add_argument("--overlay-dir", default=None)
    args = parser.parse_args()

    frames_dir = Path(args.frames_dir)
    key = json.loads(Path(args.key_cam).read_text(encoding="utf-8"))
    if str(args.key_frame) in key:  # a joint fit's output: {"frame number": [camera vector]}
        key_cam = np.array(key[str(args.key_frame)], dtype=float)
    else:
        key_cam = np.array([key[name] for name in camera.NAMES])
    free = tuple(args.free.split(","))
    results: dict[int, dict] = {}

    def run(order: list[int]):
        previous, change = key_cam.copy(), np.zeros(len(camera.NAMES))
        for number in order:
            bgr, frame = load(frames_dir, number)
            start = previous + change
            try:
                cams, report = lines.fit([frame], [start], free=free, sigmas=(12.0, 7.0, 4.0, 3.0, 3.0))
            except RuntimeError as error:
                print(f"frame {number}: {error}; stopping this direction")
                break
            cam, rep = cams[0], report[0]
            results[number] = {
                "cam": [float(v) for v in cam],
                "points": rep["points"],
                "inliers": rep["inliers"],
                "rms_px": rep["rms_px"],
                "per_line": {k: [v[0], v[1]] for k, v in rep["per_line"].items()},
            }
            if number != args.key_frame:
                change = cam - previous
                change[:3] = 0.0
            previous = cam
            if args.overlay_every and args.overlay_dir and number % args.overlay_every == 0:
                Path(args.overlay_dir).mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(Path(args.overlay_dir) / f"overlay_{number:06d}.jpg"),
                            lines.overlay(bgr, cam, rep), [cv2.IMWRITE_JPEG_QUALITY, 88])

    run(list(range(args.key_frame, args.last + 1)))
    run(list(range(args.key_frame - 1, args.first - 1, -1)))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({"names": camera.NAMES, "free": free,
                                          "frames": {str(k): results[k] for k in sorted(results)}}),
                              encoding="utf-8")
    print(f"{len(results)} frames fitted, {min(results)} to {max(results)}")
    print("frame  points inliers  rms    pan      tilt     roll     f       lines")
    for number in sorted(results):
        if number % 10 == 0 or results[number]["inliers"] < 60:
            r = results[number]
            cam = r["cam"]
            print(f"{number:5d}  {r['points']:5d}  {r['inliers']:5d}  {r['rms_px']:5.2f}  "
                  f"{np.degrees(cam[3]):7.3f}  {np.degrees(cam[4]):7.3f}  {np.degrees(cam[5]):7.3f}  {cam[6]:7.1f}  "
                  + ",".join(f"{k}:{v[0]}" for k, v in sorted(r["per_line"].items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
