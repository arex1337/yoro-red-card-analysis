"""The ball against the touchline in the VAR replay's low camera, with the line's own width as the ruler.

Usage:
    python -I var_ratio.py <inset_frames_dir> <out_prefix> --frames 2291:2337 --seed 2300,266,505
                           --line 317.5,540,1,0.744 [--width 12.0] [--signal colour|luma] [--span 110]
                           [--both-sides] [--cos 1.0] [--line-method box|half] [--threshold 11.14]

No camera model is fitted. Along one row of the picture, a level camera sees the ground at one depth, so the row is
an evenly scaled picture of a straight path on the ground, and a straight path cuts two parallel lines in the ratio
of their distances. So along the row through the point under the ball,
(outer edge - point) / (inner edge - outer edge) is the point's distance past the outer edge in line widths.
  ball   a circle fitted ray by ray (ballfit.py) to the outline without its bottom, which meets its own shadow.
         The point under its centre is --cos radii straight down from the centre (1 for a camera level with the
         ball; a camera looking down at angle a sees it cos(a) radii down).
  line   --line gives a point on the stripe and its direction in the picture, roughly. Profiles across the stripe
         every 3 px along it, from 1.4 radii past the ball to --span px further (on the side away from the boots,
         or both sides with --both-sides); a straight line fitted to each edge. Each frame starts from the previous
         frame's line. With --line-method box (the default) each profile is fitted with a sharp-edged band blurred
         by a Gaussian (ball_line.box_fit), so the edges depend on neither the blur nor the brightest pixel; half
         takes the crossings half-way between the stripe's peak and the grass 14 px or more from it. The grass 10
         to 12 px out is lifted by a soft fringe. The first version took its grass level there, which pulled both
         edges inward and made the ruler about 9% short (the independent check, 3 December; README.md).
  check  the ball's own size is a second scale along the same row. The distance from the point to the outer edge,
         in ball radii, times --radius bounds the distance past the edge for any angle between the row and the
         line. The bound needs no line width; a figure above it is wrong.
Outside the pitch is to the left of the line in this picture (the assistant referee's side).
Writes <out_prefix>.json and <out_prefix>_sheet.jpg.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ballfit  # noqa: E402
from ball_line import box_fit  # noqa: E402

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.optimize import least_squares  # noqa: E402


def stripe_edges(lum, centres, unit, half=24.0, step=0.25, method="box"):
    """Edge points of a bright stripe from profiles across it, one through each of `centres`."""
    across = np.array([-unit[1], unit[0]])
    if across[0] > 0:
        across = -across  # +offsets point to the left of the picture: outside the pitch
    offsets = np.arange(-half, half + 1e-6, step, dtype=np.float32)
    outer, inner, widths = [], [], []
    for centre in centres:
        xs = (centre[0] + offsets * across[0]).astype(np.float32)[None, :]
        ys = (centre[1] + offsets * across[1]).astype(np.float32)[None, :]
        p = cv2.remap(lum, xs, ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]
        middle = np.abs(offsets) <= 7.0
        at = int(np.flatnonzero(middle)[np.argmax(p[middle])])
        top = float(p[at])
        far = np.abs(offsets - offsets[at]) >= 14.0
        if far.sum() < 8:
            continue
        ground = float(np.median(p[far]))
        if top - ground < 30:
            continue
        level = 0.5 * (top + ground)
        found = []
        for sign in (1, -1):
            j = at
            while 0 < j < len(p) - 1 and p[j] > level:
                j += sign
            if not 0 < j < len(p) - 1:
                break
            j0 = j - sign
            t = (p[j0] - level) / max(p[j0] - p[j], 1e-6)
            found.append(float(offsets[j0] + sign * t * step))
        if len(found) != 2:
            continue
        o, i = found
        if method == "box":
            boxed = box_fit(p, offsets, at, (o, i), window=22.0, ground_from=14.0, max_sigma=6.0)
            if boxed is None:
                continue
            o, i = boxed[0], boxed[1]
        outer.append(centre + o * across)
        inner.append(centre + i * across)
        widths.append(o - i)
    return np.array(outer), np.array(inner), np.array(widths)


def fit_line(points):
    """x = a + b * y, robustly (the stripe runs steeply down the picture)."""
    sol = least_squares(lambda q: q[0] + q[1] * points[:, 1] - points[:, 0], [points[:, 0].mean(), 1.3],
                        loss="soft_l1", f_scale=0.3)
    resid = sol.x[0] + sol.x[1] * points[:, 1] - points[:, 0]
    return sol.x, float(np.sqrt(np.mean(np.minimum(np.abs(resid), 1.0) ** 2)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("out_prefix")
    parser.add_argument("--frames", required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--line", required=True, help="x,y,dx,dy: a point on the stripe and its direction")
    parser.add_argument("--width", type=float, default=12.0, help="the line's width in cm (the Law's maximum)")
    parser.add_argument("--radius", type=float, default=11.0, help="the ball's radius in cm, for the size check")
    parser.add_argument("--threshold", type=float, default=11.14,
                        help="cm past the outer edge for the whole ball to be out (the largest legal ball)")
    parser.add_argument("--line-method", choices=("box", "half"), default="box")
    parser.add_argument("--signal", choices=("colour", "luma"), default="colour")
    parser.add_argument("--span", type=float, default=110.0)
    parser.add_argument("--both-sides", action="store_true")
    parser.add_argument("--skip", default="30,150")
    parser.add_argument("--cos", type=float, default=1.0)
    parser.add_argument("--start-radius", type=float, default=24.0)
    args = parser.parse_args()
    a, b = (int(v) for v in args.frames.split(":"))
    seed_frame, sx, sy = (float(v) for v in args.seed.split(","))
    lx, ly, ldx, ldy = (float(v) for v in args.line.split(","))
    skip = tuple(float(v) for v in args.skip.split(","))
    shown = json.loads((Path(args.frames_dir) / "shown.json").read_text(encoding="utf-8"))
    results, tiles, track, lines = {}, [], {}, {}
    order = list(range(int(seed_frame), b + 1)) + list(range(int(seed_frame) - 1, a - 1, -1))
    for number in order:
        bgr = cv2.imread(str(Path(args.frames_dir) / f"f_{number:06d}.png"), cv2.IMREAD_COLOR)
        if bgr is None:
            continue
        near = [n for n in (number - 1, number + 1) if n in track]
        start = np.array(track[near[0]]) if near else np.array([sx, sy])
        point, unit = (lines[near[0]] if near and near[0] in lines
                       else (np.array([lx, ly]), np.array([ldx, ldy]) / np.hypot(ldx, ldy)))
        signal = ballfit.luma(bgr) if args.signal == "luma" else None
        ball = ballfit.fit(bgr, start, args.start_radius, skip=skip, signal=signal)
        if ball is None:
            print(f"{number}: no ball outline")
            continue
        cx, cy = ball["centre"]
        r = ball["radius_px"]
        track[number] = [cx, cy]
        lum = ballfit.luma(bgr)
        t_ball = float(np.dot(np.array([cx, cy]) - point, unit))
        ts = list(np.arange(t_ball + 1.4 * r, t_ball + 1.4 * r + args.span, 3.0))
        if args.both_sides:
            ts += list(np.arange(t_ball - 1.4 * r - args.span, t_ball - 1.4 * r, 3.0))
        centres = [point + t * unit for t in ts]
        outer, inner, widths = stripe_edges(lum, centres, unit, method=args.line_method)
        if len(outer) < 8:
            print(f"{number}: only {len(outer)} line profiles")
            continue
        (ao, bo), rms_o = fit_line(outer)
        (ai, bi), rms_i = fit_line(inner)
        # The stripe's centre line, for the next frame's profiles.
        y_mid = float(np.median(outer[:, 1]))
        mid = np.array([0.5 * (ao + ai) + 0.5 * (bo + bi) * y_mid, y_mid])
        direction = np.array([0.5 * (bo + bi), 1.0])
        lines[number] = (mid, direction / np.linalg.norm(direction))
        px = cx
        py = cy + args.cos * r
        xo, xi = ao + bo * py, ai + bi * py
        past = (xo - px) / (xi - xo) * args.width
        py1 = py - 1.0
        past_up = (ao + bo * py1 - px) / ((ai + bi * py1) - (ao + bo * py1)) * args.width
        bound = (xo - px) / r * args.radius
        results[number] = {
            "shows": shown["shown"].get(str(number)),
            "ball": {"centre": [cx, cy], "radius_px": r, "rays": ball["rays"], "inliers": ball["inliers"],
                     "outline_rms_px": ball["outline_rms_px"]},
            "point_under": [px, py],
            "outer_edge": [ao, bo, rms_o], "inner_edge": [ai, bi, rms_i], "profiles": int(len(outer)),
            "row_width_px": float(xi - xo), "across_width_px": float(np.median(widths)),
            "past_outer_edge_cm": past, "past_if_point_1px_higher_cm": past_up,
            "past_bound_from_ball_size_cm": bound, "beyond_needed_cm": past - args.threshold,
            "line_method": args.line_method, "width_cm": args.width,
        }
        print(f"{number}  shows {results[number]['shows']}  ball ({cx:6.1f}, {cy:6.1f}) r {r:5.2f} "
              f"(rays {ball['rays']}, rms {ball['outline_rms_px']:.2f})  line {xi - xo:5.2f} px along the row "
              f"({np.median(widths):4.2f} across; {len(outer)} profiles, edges ±{rms_o:.2f}/{rms_i:.2f})  "
              f"past edge {past:5.1f} cm (point 1 px higher: {past_up:5.1f}; at most {bound:4.1f} by the ball's size)"
              f"  needs {args.threshold:.2f}")
        x0, y0 = int(cx) - 60, int(cy) - 45
        crop = bgr[y0:y0 + 100, x0:x0 + 140].copy()
        s = 5
        big = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)

        def at(x, y):
            return (int(round((x - x0 + 0.5) * s - 0.5)), int(round((y - y0 + 0.5) * s - 0.5)))

        for (aa, bb), colour in (((ao, bo), (255, 0, 255)), ((ai, bi), (255, 255, 0))):
            cv2.line(big, at(aa + bb * y0, y0), at(aa + bb * (y0 + 100), y0 + 100), colour, 1, cv2.LINE_AA)
        for q in outer:
            cv2.circle(big, at(*q), 2, (255, 0, 255), -1)
        for q in inner:
            cv2.circle(big, at(*q), 2, (255, 255, 0), -1)
        cv2.circle(big, at(cx, cy), int(round(r * s)), (0, 255, 0), 1, cv2.LINE_AA)
        cv2.drawMarker(big, at(px, py), (0, 0, 255), cv2.MARKER_CROSS, 16, 2)
        cv2.line(big, at(px, py), at(xo, py), (0, 0, 255), 1)
        label = f"f{number} past edge {past:.1f} cm (needs {args.threshold:.1f})"
        cv2.rectangle(big, (0, 0), (len(label) * 9 + 6, 18), (0, 0, 0), -1)
        cv2.putText(big, label, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append((number, big))
    Path(args.out_prefix + ".json").write_text(json.dumps({str(k): results[k] for k in sorted(results)}, indent=1),
                                               encoding="utf-8")
    if tiles:
        tiles.sort(key=lambda t: t[0])
        h, w = tiles[0][1].shape[:2]
        cols = 5
        rows = []
        for i in range(0, len(tiles), cols):
            row = [t[1] for t in tiles[i:i + cols]]
            row += [np.zeros((h, w, 3), np.uint8)] * (cols - len(row))
            rows.append(np.hstack([np.pad(t, ((2, 2), (2, 2), (0, 0))) for t in row]))
        cv2.imwrite(args.out_prefix + "_sheet.jpg", np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return 0


if __name__ == "__main__":
    sys.exit(main())
