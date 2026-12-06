"""Shape of a ball's image from luma edges: free ellipse (centre, semi-axes, tilt) per frame.

Usage:
    python -I ball_shape.py <decoded.npz> <out.json> <first> <last> <seed_x> <seed_y> <rho0>
                            [--track rough.json] [--exclude a0,a1] [--level 0.5]

The seed is either fixed (a static ball) or read per frame from a rough-position file (--track). Rays in the
excluded sector (degrees, 90 = up) are dropped, e.g. the stand under a spare ball. Each ray's edge is where the
luma crosses halfway between the ball just inside and the grass just outside; rays whose outside is not flat
grass are dropped. The ellipse is fitted to the edge points by geometric least squares.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_lib as ml  # noqa: E402


def ellipse_fit(x, y, start):
    def res(p):
        cx, cy, a, b, t = p
        c, s = math.cos(t), math.sin(t)
        u = (x - cx) * c + (y - cy) * s
        v = -(x - cx) * s + (y - cy) * c
        # approximate geometric distance: radial scaling of the algebraic residual
        q = np.sqrt((u / a) ** 2 + (v / b) ** 2)
        return (q - 1.0) * np.sqrt((u ** 2 + v ** 2)) / np.maximum(q, 1e-9)
    sol = least_squares(res, start)
    r = res(sol.x)
    return sol.x, float(np.sqrt(np.mean(r ** 2)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("decoded")
    ap.add_argument("out")
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("seed_x", type=float)
    ap.add_argument("seed_y", type=float)
    ap.add_argument("rho0", type=float)
    ap.add_argument("--track", default=None)
    ap.add_argument("--exclude", default="")
    ap.add_argument("--level", type=float, default=0.5)
    args = ap.parse_args()
    data = np.load(args.decoded)
    frames = list(data["frames"])
    rough = json.loads(Path(args.track).read_text(encoding="utf-8")) if args.track else None
    excl = tuple(float(v) for v in args.exclude.split(",")) if args.exclude else (999.0, 999.0)
    out = {}
    print("frame  rays  cx       cy       a      b      b/a    tilt   rms   (a along the tilt, 0 = horizontal)")
    for number in range(args.first, args.last + 1):
        if number not in frames:
            continue
        lum = data["y"][frames.index(number)].astype(np.float32)
        if rough:
            cx, cy = rough[str(number)]["x"], rough[str(number)]["y"]
        else:
            cx, cy = args.seed_x, args.seed_y
        rho = args.rho0
        p = None
        for _ in range(4):
            rays = ml.ray_edges(lum, cx, cy, rho, np.arange(0.0, 360.0, 2.0), down_sector=excl, level=args.level)
            ok = [r for r in rays if r["ok"]]
            if len(ok) < 20:
                break
            x = np.array([r["x"] for r in ok])
            y = np.array([r["y"] for r in ok])
            p, rms = ellipse_fit(x, y, [cx, cy, rho, rho, 0.0] if p is None else p)
            cx, cy, rho = p[0], p[1], 0.5 * (abs(p[2]) + abs(p[3]))
        if p is None:
            continue
        a, b, t = abs(p[2]), abs(p[3]), p[4]
        if b > a:  # report a as the longer axis
            a, b, t = b, a, t + math.pi / 2
        t = (t + math.pi / 2) % math.pi - math.pi / 2
        out[number] = {"cx": float(p[0]), "cy": float(p[1]), "a": float(a), "b": float(b), "tilt_deg": math.degrees(t),
                       "rms": rms, "rays": len(ok)}
        print(f"{number:5d} {len(ok):4d}  {p[0]:8.2f} {p[1]:8.2f} {a:6.2f} {b:6.2f} {b / a:6.3f} {math.degrees(t):6.1f} {rms:5.2f}")
    Path(args.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    if out:
        ratios = np.array([v["b"] / v["a"] for v in out.values()])
        tilts = np.array([v["tilt_deg"] for v in out.values()])
        print(f"median b/a {np.median(ratios):.3f} (IQR {np.percentile(ratios, 25):.3f}-{np.percentile(ratios, 75):.3f}), "
              f"median tilt {np.median(tilts):.1f} deg over {len(out)} frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
