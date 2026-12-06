"""Measure the ball against the near touchline in the main camera, frame by frame.

Usage:
    python -I ball_line.py <frames_dir> <track.json> <out_prefix> --first A --last B --seed frame,x,y
                           [--radius 0.11] [--height 0.0] [--sheet-every 2] [--outline-scale 1.0] [--threshold R]

Per frame:
  ball    the yellow blob nearest the prediction. Its centre is a circle fitted, with a robust loss, to the blob's
          edge, found on a 4x enlargement at half-way between the ball's yellow and its surroundings. A boot over
          part of the ball pulls a few edge points off the circle and the robust loss lets them go. The
          yellowness-weighted centroid is kept as a check.
  line    the near touchline's stripe, read across its width every 0.2 m along it, from 0.45 m to 4 m either side
          of the ball. A profile counts only with grass on both sides and one clean peak. The stripe's two edges
          are where the brightness crosses half-way between grass and the peak. Each edge is turned into pitch
          metres on the grass (Z=0) with the frame's camera, and the outer edge (the camera's side) is fitted with a
          straight line along X.
  answer  the ball's centre, turned into pitch metres at the height of its own radius (a ball on the grass, plus
          --height if it was off it), and its distance past the line's outer edge. The whole ball is over the whole
          line once that distance exceeds the radius (Law 9). --threshold sets that radius for the verdict: 0.1114
          for the largest ball Law 2 allows (70 cm round). It defaults to --radius.
  scale   with --edges rays-model the outline is held at --outline-scale times the camera's projected rim of a ball
          of --radius. The traced outline (the half-way crossing) sits inside the true rim, so calibrate the scale on
          a ball that is not moving. On this footage, ballfit.fit with the radius free on the spare ball, frames 341
          to 356, gives 0.953 on the upper arc (spare_ball.py, 3 December). Held at 1, the
          centre came out about 1.2 cm too far past the line.
Writes <out_prefix>.json and <out_prefix>_sheet.jpg (enlarged crops: the fitted ball in green, the measured outer
edge in magenta, and in cyan the line the ball's centre had to cross for the whole ball to be out).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the repository root, for analysis/
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ground  # noqa: E402

ground.install()  # Anfield's markings at the right-hand end, as the cameras were fitted
import ballfit  # noqa: E402

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.optimize import least_squares  # noqa: E402

from analysis import camera, lines, pitch  # noqa: E402

TOUCH_CENTRE_Y = -(pitch.WIDTH / 2.0 - pitch.LINE / 2.0)


def yellowness(bgr):
    b, g, r = (bgr[:, :, i].astype(np.float32) for i in range(3))
    return np.minimum(r, g) - b


def find_ball(bgr, guess, gate):
    x0, y0 = int(round(guess[0])) - 40, int(round(guess[1])) - 40
    x0, y0 = max(x0, 0), max(y0, 0)
    window = yellowness(bgr[y0:y0 + 80, x0:x0 + 80])
    base, peak = float(np.median(window)), float(np.percentile(window, 99.7))
    if peak - base < 50:
        return None
    level = 0.5 * (base + peak)
    big = cv2.resize(window, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    mask = (big > level).astype(np.uint8)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    best = None
    for contour in contours:
        area = cv2.contourArea(contour) / 16.0
        if not 60 <= area <= 600:
            continue
        pts = contour[:, 0, :].astype(float)
        pts = np.column_stack([x0 + (pts[:, 0] + 0.5) / 4.0 - 0.5, y0 + (pts[:, 1] + 0.5) / 4.0 - 0.5])
        centre = pts.mean(axis=0)
        distance = np.hypot(*(centre - guess))
        if distance <= gate and (best is None or distance < best[0]):
            best = (distance, pts, area)
    if best is None:
        return None
    _, pts, area = best
    # Algebraic circle, then a robust geometric one.
    a = np.column_stack([pts[:, 0], pts[:, 1], np.ones(len(pts))])
    rhs = pts[:, 0] ** 2 + pts[:, 1] ** 2
    sol, *_ = np.linalg.lstsq(a, rhs, rcond=None)
    cx, cy = sol[0] / 2, sol[1] / 2
    radius = np.sqrt(sol[2] + cx * cx + cy * cy)
    fit = least_squares(lambda p: np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1]) - p[2], [cx, cy, radius],
                        loss="soft_l1", f_scale=0.25)
    cx, cy, radius = fit.x
    off = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - radius
    weight = np.clip(window - level, 0, None)
    ys, xs = np.mgrid[0:window.shape[0], 0:window.shape[1]]
    centroid = (float((weight * (xs + x0)).sum() / weight.sum()), float((weight * (ys + y0)).sum() / weight.sum()))
    return {
        "centre": [float(cx), float(cy)],
        "radius_px": float(radius),
        "centroid": list(centroid),
        "area_px": float(area),
        "edge_rms_px": float(np.sqrt(np.mean(np.minimum(np.abs(off), 1.5) ** 2))),
        "edge_points": int(len(pts)),
        "edge_off_circle": int((np.abs(off) > 0.75).sum()),
    }


def model_radius_px(cam, centre_world, radius):
    """The ball's outline radius in pixels that the camera model predicts for a ball of this radius here."""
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


def box_fit(p, offsets, at, level_edges, window=9.0, ground_from=6.0, max_sigma=4.0):
    """The stripe as a sharp-edged band blurred by a Gaussian, fitted to one profile: its two edges and the blur.

    Returns (outer, inner, sigma) in profile offsets, or None. Half-way crossings put the edges of a narrow, blurred
    stripe too far apart; the fitted band's edges do not depend on the blur. The fit uses the samples within `window`
    of the peak, and starts its grass level from those `ground_from` or more away.
    """
    from scipy.special import erf

    keep = np.abs(offsets - offsets[at]) <= window
    x, y = offsets[keep], p[keep]
    outer0, inner0 = level_edges

    def model(q):
        ground, top, inner, outer, sigma = q
        s = np.sqrt(2.0) * max(abs(sigma), 0.2)
        return ground + (top - ground) * 0.5 * (erf((x - inner) / s) - erf((x - outer) / s))

    start = [float(np.median(y[np.abs(x - offsets[at]) >= ground_from])), float(p[at]), inner0, outer0, 1.0]
    sol = least_squares(lambda q: model(q) - y, start, loss="soft_l1", f_scale=8.0)
    ground, top, inner, outer, sigma = sol.x
    if not (outer > inner and 0.2 < abs(sigma) < max_sigma and top - ground > 30):
        return None
    return float(outer), float(inner), float(abs(sigma))


def line_edges(bgr, white, grass, cam, xs_pitch, half=14.0, step=0.25, method="half"):
    """Outer and inner edge of the touchline's stripe at each X, as pitch points on the grass, and as pixels."""
    centre = np.column_stack([xs_pitch, np.full(len(xs_pitch), TOUCH_CENTRE_Y), np.zeros(len(xs_pitch))])
    pix, depth = camera.project(centre, cam)
    outward, _ = camera.project(centre + np.array([0.0, -0.3, 0.0]), cam)
    normal = outward - pix  # points to the camera's side of the line (outside the pitch)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    along, _ = camera.project(centre + np.array([0.3, 0.0, 0.0]), cam)
    tangent = along - pix
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    # The profile runs along the image normal of the line (perpendicular to its tangent), oriented outward.
    perp = np.column_stack([-tangent[:, 1], tangent[:, 0]])
    perp *= np.sign((perp * normal).sum(axis=1))[:, None]
    offsets = np.arange(-half, half + 1e-6, step, dtype=np.float32)
    sx = (pix[:, 0:1] + offsets[None, :] * perp[:, 0:1]).astype(np.float32)
    sy = (pix[:, 1:2] + offsets[None, :] * perp[:, 1:2]).astype(np.float32)
    profiles = cv2.remap(white, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    green = cv2.remap(grass, sx, sy, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    out = []
    for k in range(len(xs_pitch)):
        if depth[k] < 1.0 or not (5 < pix[k, 0] < camera.WIDTH_PX - 5 and 5 < pix[k, 1] < camera.HEIGHT_PX - 5):
            continue
        p = profiles[k]
        near = np.abs(offsets) <= 6.0
        if not near.any():
            continue
        at = int(np.flatnonzero(near)[np.argmax(p[near])])
        top = float(p[at])
        far = np.abs(offsets - offsets[at]) >= 7.0
        if far.sum() < 10 or (green[k][far] == 0).mean() > 0.15:
            continue  # something other than grass beside the stripe: a boot, a leg, the ball
        ground = float(np.median(p[far]))
        if top - ground < 40:
            continue
        level = 0.5 * (top + ground)
        edges = []
        for direction in (1, -1):
            j = at
            while 0 < j < len(p) - 1 and p[j] > level:
                j += direction
            if not 0 < j < len(p) - 1:
                break
            j0 = j - direction
            t = (p[j0] - level) / max(p[j0] - p[j], 1e-6)
            edges.append(float(offsets[j0] + direction * t * step))
        if len(edges) != 2:
            continue
        sigma = float("nan")
        if method == "box":
            boxed = box_fit(p, offsets, at, edges)
            if boxed is None:
                continue
            edges = [boxed[0], boxed[1]]
            sigma = boxed[2]
        outer_px = pix[k] + edges[0] * perp[k]
        inner_px = pix[k] + edges[1] * perp[k]
        outer = camera.backproject(outer_px[None, :], cam, 0.0)[0]
        inner = camera.backproject(inner_px[None, :], cam, 0.0)[0]
        out.append({"X": float(xs_pitch[k]), "outer": outer.tolist(), "inner": inner.tolist(),
                    "outer_px": outer_px.tolist(), "inner_px": inner_px.tolist(),
                    "width_px": float(edges[0] - edges[1]), "contrast": top - ground, "blur_px": sigma})
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("track")
    parser.add_argument("out_prefix")
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--radius", type=float, default=pitch.BALL_RADIUS)
    parser.add_argument("--threshold", type=float, default=None,
                        help="the radius the centre must clear for the whole ball to be out (m; default --radius)")
    parser.add_argument("--outline-scale", type=float, default=1.0,
                        help="rays-model: hold the outline at this fraction of the projected rim (calibrate it)")
    parser.add_argument("--height", type=float, default=0.0, help="the ball's lowest point above the grass (m)")
    parser.add_argument("--sheet-every", type=int, default=2)
    parser.add_argument("--gate", type=float, default=20.0)
    parser.add_argument("--edges", choices=("threshold", "rays", "rays-fixed", "rays-model"), default="rays",
                        help="threshold: one level for the whole blob; rays: each ray its own level (ballfit.py); "
                             "rays-fixed: the same with the radius held at --fixed-radius; rays-model: held at the "
                             "radius the camera model predicts for a ball of --radius where the ball is")
    parser.add_argument("--fixed-radius", type=float, default=8.0)
    parser.add_argument("--skip", default=None,
                        help="leave this sector of the outline out of the ray fit, in degrees (90 is straight down), "
                             "for example 30,150 for the upper arc only")
    parser.add_argument("--signal", choices=("colour", "luma"), default="colour",
                        help="colour: the ball's yellowness and the line's whiteness (min of blue and red); luma: "
                             "brightness for both, which the video stores at full resolution")
    parser.add_argument("--line-method", choices=("half", "box"), default="half",
                        help="half: the stripe's edges where it crosses half-way; box: a blurred band fitted to it")
    args = parser.parse_args()
    skip = tuple(float(v) for v in args.skip.split(",")) if args.skip else None
    threshold = args.threshold if args.threshold is not None else args.radius

    cams ={int(k): np.array(v["cam"]) for k, v in json.loads(Path(args.track).read_text(encoding="utf-8"))["frames"].items()}
    seed_frame, sx, sy = (float(v) for v in args.seed.split(","))
    order = list(range(int(seed_frame), args.last + 1)) + list(range(int(seed_frame) - 1, args.first - 1, -1))
    results, previous = {}, {}
    tiles = []
    for number in order:
        if number not in cams:
            continue
        bgr = cv2.imread(str(Path(args.frames_dir) / f"f_{number:06d}.png"), cv2.IMREAD_COLOR)
        if bgr is None:
            continue
        forward = number >= seed_frame
        neighbour = number - 1 if forward else number + 1
        before = number - 2 if forward else number + 2
        if neighbour in previous and before in previous:
            guess = 2 * np.array(previous[neighbour]) - np.array(previous[before])
        elif neighbour in previous:
            guess = np.array(previous[neighbour])
        else:
            guess = np.array([sx, sy])
        ball = find_ball(bgr, guess, args.gate)
        if ball is None:
            print(f"frame {number}: no ball near ({guess[0]:.0f}, {guess[1]:.0f})")
            continue
        cam = cams[number]
        z = args.radius + args.height
        signal = ballfit.luma(bgr) if args.signal == "luma" else None
        if args.edges != "threshold":
            fixed = args.fixed_radius if args.edges == "rays-fixed" else None
            better = ballfit.fit(bgr, ball["centre"], ball["radius_px"], fixed_radius=fixed, skip=skip, signal=signal)
            if better is not None and args.edges == "rays-model":
                for _ in range(2):
                    here = camera.backproject(np.array([better["centre"]]), cam, z)[0]
                    predicted = args.outline_scale * model_radius_px(cam, here, args.radius)
                    better = ballfit.fit(bgr, better["centre"], predicted, fixed_radius=predicted, skip=skip,
                                         signal=signal)
                    if better is None:
                        break
            if better is not None:
                ball["threshold_centre"] = ball["centre"]
                ball.update({"centre": better["centre"], "radius_px": better["radius_px"],
                             "edge_rms_px": better["outline_rms_px"], "rays": better["rays"],
                             "ray_inliers": better["inliers"], "centre_sigma_px": better["centre_sigma_px"],
                             "outliers_at_deg": better["outliers_at_deg"]})
        previous[number] = ball["centre"]
        centre_world = camera.backproject(np.array([ball["centre"]]), cam, z)[0]
        centroid_world = camera.backproject(np.array([ball["centroid"]]), cam, z)[0]
        xb = centre_world[0]
        xs_pitch = np.concatenate([np.arange(xb - 4.0, xb - 0.45, 0.2), np.arange(xb + 0.45, xb + 4.0, 0.2)])
        white = signal if signal is not None else lines.whiteness(bgr)
        grass = lines.grass_mask(bgr)
        # The ball itself is not grass: keep it out of the line's profiles.
        grass[yellowness(bgr) > 110] = 0
        edges = line_edges(bgr, white, grass, cam, xs_pitch, method=args.line_method)
        if len(edges) < 6:
            print(f"frame {number}: only {len(edges)} line profiles")
            continue
        ex = np.array([e["outer"][0] for e in edges])
        ey = np.array([e["outer"][1] for e in edges])
        iy = np.array([e["inner"][1] for e in edges])
        fit = least_squares(lambda p: p[0] + p[1] * (ex - xb) - ey, [ey.mean(), 0.0], loss="soft_l1", f_scale=0.01)
        outer_at_ball = float(fit.x[0])
        resid = ey - (fit.x[0] + fit.x[1] * (ex - xb))
        width = iy - ey
        past = outer_at_ball - float(centre_world[1])
        past_centroid = outer_at_ball - float(centroid_world[1])
        # The image's metres per pixel at the ball, across the line.
        nudge = camera.backproject(np.array([ball["centre"], [ball["centre"][0], ball["centre"][1] + 1.0]]), cam, z)
        results[number] = {
            "ball_px": ball,
            "ball_world": centre_world.tolist(),
            "outer_edge_y": outer_at_ball,
            "edge_slope": float(fit.x[1]),
            "edge_rms_m": float(np.sqrt(np.mean(np.minimum(np.abs(resid), 0.05) ** 2))),
            "edge_profiles": len(edges),
            "line_width_m": float(np.median(width)),
            "line_blur_px": float(np.nanmedian([e["blur_px"] for e in edges])) if args.line_method == "box" else None,
            "past_outer_edge_m": past,
            "past_outer_edge_centroid_m": past_centroid,
            "beyond_needed_m": past - threshold,
            "threshold_m": threshold,
            "outline_scale": args.outline_scale,
            "metres_per_px_down": float(np.hypot(*(nudge[1, :2] - nudge[0, :2]))),
            "model_radius_px": model_radius_px(cam, centre_world, args.radius),
            # Pitch metres the ball's centre moves across the line for each pixel down, and for each metre it sits
            # lower than assumed (the same picture, a lower ball: further from the camera).
            "past_per_px_down_m": float(nudge[0, 1] - nudge[1, 1]),
            "past_per_m_lower": float(camera.backproject(np.array([ball["centre"]]), cam, z)[0][1]
                                      - camera.backproject(np.array([ball["centre"]]), cam, z - 0.01)[0][1]) / 0.01,
        }
        print(f"{number:5d}  ball ({ball['centre'][0]:7.2f}, {ball['centre'][1]:7.2f}) r {ball['radius_px']:4.2f} px "
              f"(model {results[number]['model_radius_px']:4.2f}) "
              f"rms {ball['edge_rms_px']:.2f}  X {centre_world[0]:6.2f}  Y {centre_world[1]:7.3f}  "
              f"edge {outer_at_ball:7.3f} (±{results[number]['edge_rms_m'] * 100:.1f} cm, {len(edges)})  "
              f"line {np.median(width) * 100:4.1f} cm  past edge {past * 100:6.1f} cm (centroid {past_centroid * 100:6.1f})"
              f"  needs {threshold * 100:.2f}")
        if (number - args.first) % args.sheet_every == 0:
            cx, cy = ball["centre"]
            x0, y0 = int(cx) - 45, int(cy) - 30
            crop = bgr[y0:y0 + 60, x0:x0 + 90].copy()
            scale = 6
            big = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)

            def to_big(p):
                return (int(round((p[0] - x0 + 0.5) * scale - 0.5)), int(round((p[1] - y0 + 0.5) * scale - 0.5)))

            # The line the ball's centre had to cross: points at the outer edge minus one radius, at the centre's height.
            xs_line = np.linspace(xb - 1.5, xb + 1.5, 61)
            critical = np.column_stack([xs_line, fit.x[0] + fit.x[1] * (xs_line - xb) - threshold, np.full(61, z)])
            cpix, _ = camera.project(critical, cam)
            for a, b in zip(cpix[:-1], cpix[1:]):
                cv2.line(big, to_big(a), to_big(b), (255, 255, 0), 1, cv2.LINE_AA)
            for e in edges:
                cv2.circle(big, to_big(e["outer_px"]), 3, (255, 0, 255), -1)
            cv2.circle(big, to_big((cx, cy)), int(round(ball["radius_px"] * scale)), (0, 255, 0), 1, cv2.LINE_AA)
            cv2.drawMarker(big, to_big((cx, cy)), (0, 255, 0), cv2.MARKER_CROSS, 10, 1)
            label = f"f{number}  past edge {past * 100:5.1f} cm (needs {threshold * 100:.1f})"
            cv2.rectangle(big, (0, 0), (len(label) * 9 + 6, 18), (0, 0, 0), -1)
            cv2.putText(big, label, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
            tiles.append((number, big))

    Path(args.out_prefix + ".json").write_text(json.dumps({str(k): results[k] for k in sorted(results)}, indent=1),
                                               encoding="utf-8")
    if tiles:
        tiles.sort(key=lambda t: t[0])
        cols = 4
        h, w = tiles[0][1].shape[:2]
        rows = []
        for start in range(0, len(tiles), cols):
            row = [t[1] for t in tiles[start:start + cols]]
            row += [np.zeros((h, w, 3), np.uint8)] * (cols - len(row))
            rows.append(np.hstack([np.pad(t, ((2, 2), (2, 2), (0, 0))) for t in row]))
        cv2.imwrite(args.out_prefix + "_sheet.jpg", np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return 0


if __name__ == "__main__":
    sys.exit(main())
