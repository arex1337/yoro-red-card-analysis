"""Follow the main camera through the live shot, frame by frame, from a fitted key frame.

The first video's `scripts/track_camera.py`, with three changes for this shot: a frame whose predicted view
holds too few of the pitch model's points ends that direction cleanly instead of failing; each direction's
frames are kept when it ends; and every frame's fit is printed, so a drifting track shows where it drifts.

Usage:
    python -I schade/track_camera.py <frames_dir> <key_cam.json> <key_frame> <first> <last> <out.json>
        [--free pan,tilt,roll,f] [--shared-from joint.shared.json] [--min-points 40]
        [--overlay-every N --overlay-dir DIR]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import camera, lines, pitch  # noqa: E402
from schade import ground  # noqa: E402

ground.install()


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
    parser.add_argument("--shared-from", default=None, help="a joint fit's .shared.json: position and any held values")
    parser.add_argument("--min-points", type=int, default=40)
    parser.add_argument("--overlay-every", type=int, default=0)
    parser.add_argument("--overlay-dir", default=None)
    args = parser.parse_args()

    frames_dir = Path(args.frames_dir)
    key = json.loads(Path(args.key_cam).read_text(encoding="utf-8"))
    if str(args.key_frame) in key:  # a joint fit's output: {"frame number": [camera vector]}
        key_cam = np.array(key[str(args.key_frame)], dtype=float)
    elif "frames" in key:  # a track: {"frames": {"number": {"cam": [...]}}}
        key_cam = np.array(key["frames"][str(args.key_frame)]["cam"], dtype=float)
    else:
        key_cam = np.array([key[name] for name in camera.NAMES])
    if args.shared_from:
        for name, value in json.loads(Path(args.shared_from).read_text(encoding="utf-8")).items():
            key_cam[camera.NAMES.index(name)] = float(value)
    free = tuple(args.free.split(","))
    points, tangents, _ = pitch.samples(0.5)
    results: dict[int, dict] = {}

    def run(order: list[int]):
        previous, change = key_cam.copy(), np.zeros(len(camera.NAMES))
        for number in order:
            bgr, frame = load(frames_dir, number)
            start = previous + change
            _, _, seen = lines.predict(start, points, tangents)
            if seen.sum() < args.min_points:
                print(f"frame {number}: only {seen.sum()} model points in view; stopping this direction")
                break
            try:
                cams, report = lines.fit([frame], [start], free=free, sigmas=(12.0, 7.0, 4.0, 3.0, 3.0))
            except (RuntimeError, cv2.error) as error:
                print(f"frame {number}: {error}; stopping this direction")
                break
            cam, rep = cams[0], report[0]
            if rep["inliers"] < args.min_points:
                print(f"frame {number}: {rep['inliers']} inliers; stopping this direction")
                break
            results[number] = {
                "cam": [float(v) for v in cam],
                "points": rep["points"],
                "inliers": rep["inliers"],
                "rms_px": rep["rms_px"],
                "per_line": {k: [v[0], v[1]] for k, v in rep["per_line"].items()},
            }
            print(f"{number:6d} {rep['inliers']:4d}/{rep['points']:<4d} rms {rep['rms_px']:5.2f}  "
                  f"pan {np.degrees(cam[3]):8.3f} tilt {np.degrees(cam[4]):7.3f} f {cam[6]:7.1f}  "
                  + ",".join(f"{k}:{v[0]}" for k, v in sorted(rep["per_line"].items())), flush=True)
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
