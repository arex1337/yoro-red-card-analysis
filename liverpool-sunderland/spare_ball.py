"""The outline's size, calibrated on the spare ball lying still by the boards in the main camera's frames 341 to 356.

Usage:
    python -I liverpool-sunderland/spare_ball.py <frames_dir> <track.json> <centres.json> <first> <last>
        [--z 0.11] [--skip 30,150]

For each frame ballfit.fit runs with the radius free, on the same luma ball_line.py uses (BT.709 weights on the PNG
frames), starting from the centre in <centres.json> (the independent check's check/halfwidth.py output). The fitted
radius is compared with ball_line.py's model radius (the mean radius of the projected rim of an 11 cm ball at the
centre back-projected to height --z). The mean ratio is the --outline-scale that ball_line.py's held outline should
carry. Written by the independent check, which ran it on 3 December as their_spare.py. Only reads; writes nothing.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("frames_dir")
    ap.add_argument("track")
    ap.add_argument("centres")
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("--z", type=float, default=0.11)
    ap.add_argument("--skip", default="")
    ap.add_argument("--radius", type=float, default=0.11)
    args = ap.parse_args()
    sys.path.insert(0, str(HERE.parent))  # the repository root, for analysis/
    sys.path.append(str(HERE))
    from analysis import camera  # noqa: E402
    import ballfit  # noqa: E402

    cams = {int(k): np.array(v["cam"]) for k, v in json.loads(Path(args.track).read_text(encoding="utf-8"))["frames"].items()}
    cen = json.loads(Path(args.centres).read_text(encoding="utf-8"))
    skip = tuple(float(v) for v in args.skip.split(",")) if args.skip else None

    def model_radius_px(cam, centre_world, radius):  # copied from ball_line.py, unchanged
        ray = centre_world - cam[:3]
        ray = ray / np.linalg.norm(ray)
        u = np.cross(ray, [0.0, 0.0, 1.0])
        u /= np.linalg.norm(u)
        v = np.cross(ray, u)
        angles = np.linspace(0.0, 2.0 * np.pi, 72, endpoint=False)
        rim = centre_world + radius * (np.cos(angles)[:, None] * u + np.sin(angles)[:, None] * v)
        pix, _ = camera.project(rim, cam)
        middle, _ = camera.project(centre_world[None, :], cam)
        return float(np.mean(np.hypot(pix[:, 0] - middle[0, 0], pix[:, 1] - middle[0, 1])))

    ratios = []
    for n in range(args.first, args.last + 1):
        if str(n) not in cen or n not in cams:
            continue
        bgr = cv2.imread(str(Path(args.frames_dir) / f"f_{n:06d}.png"), cv2.IMREAD_COLOR)
        if bgr is None:
            continue
        c0 = (cen[str(n)]["cx"], cen[str(n)]["cy"])
        res = ballfit.fit(bgr, c0, 10.0, skip=skip, signal=ballfit.luma(bgr))
        if res is None:
            print(f"{n}: no fit")
            continue
        cw = camera.backproject(np.array([res["centre"]]), cams[n], args.z)[0]
        model = model_radius_px(cams[n], cw, args.radius)
        ratio = res["radius_px"] / model
        ratios.append(ratio)
        print(f"{n}: centre ({res['centre'][0]:.2f}, {res['centre'][1]:.2f}) r {res['radius_px']:.3f} model {model:.3f} "
              f"ratio {ratio:.4f} rays {res['rays']} rms {res['outline_rms_px']:.2f}")
    r = np.array(ratios)
    if len(r):
        print(f"n {len(r)}  ratio mean {r.mean():.4f}  median {np.median(r):.4f}  sd {r.std(ddof=1) if len(r) > 1 else 0:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
