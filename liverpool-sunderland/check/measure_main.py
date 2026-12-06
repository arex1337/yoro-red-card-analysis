"""Independent measurement, main camera: how far the ball's centre is past the near touchline's outer edge.

Usage:
    python -I measure_main.py <repo_root> <decoded.npz> <track.json> <rough_ball.json> <first> <last> <out.json>
                              [--overlay-dir DIR] [--ball-height-offset M] [--level 0.5] [--order 1]

Per frame:
  line   a blurred-stripe model fitted to the luma down each picture column beside the ball (the ball's own
         columns left out), then straight lines through the stripe centres and edges, carried across the ball;
  ball   luma edge points on rays from the centre, kept only where the ray stays clear of the white line, does
         not point down into the shadow, and ends in flat grass; then a least-squares circle. A 2-D blurred-disc
         fit on the same angles is a cross-check;
  pitch  the ball centre's ray meets the plane Z = 0.11 m (+ offset); the touchline's image lines are turned
         into pitch Y at the ball's X with the frame's camera. "past" = Y(outer edge) - Y(ball centre): positive
         means the centre is beyond the outer edge, towards the main camera (outside the field).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_lib as ml  # noqa: E402


def fit_line(lum, cam, camera, cx, rho, xball, reach, gap, order):
    """Stripe fits down the columns beside the ball; returns dict with the image lines, or an error string."""
    xw = np.linspace(xball - 6.0, xball + 6.0, 241)
    mp, _ = camera.project(np.stack([xw, np.full_like(xw, -33.94), np.zeros_like(xw)], axis=1), cam)
    idx = np.argsort(mp[:, 0])

    def y_model(x):
        return float(np.interp(x, mp[idx, 0], mp[idx, 1]))

    cols = []
    for x in range(int(cx - reach), int(cx + reach) + 1):
        if abs(x - cx) < rho + gap:
            continue
        yp = y_model(x)
        y0 = int(round(yp)) - 12
        ys = np.arange(y0, y0 + 25, dtype=float)
        prof = lum[y0:y0 + 25, x].astype(float)
        fit = ml.line_profile_fit(prof, ys, yp)
        if fit is None:
            continue
        up, down = ml.half_max_edges(prof, ys, fit["b_in"], fit["b_out"])
        fit.update({"x": x, "hm_up": up, "hm_down": down})
        fit["good"] = bool(fit["rms"] < 7.0 and 2.0 <= fit["w"] <= 7.5 and 0.25 <= fit["s"] <= 2.6
                           and 50 <= fit["A"] <= 160 and 75 <= fit["b_in"] <= 140 and 75 <= fit["b_out"] <= 140
                           and up is not None and down is not None)
        cols.append(fit)
    gc = [c for c in cols if c["good"]]
    if len(gc) < 20:
        return f"only {len(gc)} clean line columns"
    X = np.array([c["x"] for c in gc], float)
    C = np.array([c["c"] for c in gc])
    W = np.array([c["w"] for c in gc])
    coef_c, keep, rms_c = ml.robust_line(X, C, order)
    Xk = X[keep]
    coef_lo, _, rms_lo = ml.robust_line(Xk, (C + W / 2.0)[keep], order)
    coef_hi, _, rms_hi = ml.robust_line(Xk, (C - W / 2.0)[keep], order)
    coef_hmd, _, _ = ml.robust_line(Xk, np.array([c["hm_down"] for c in gc])[keep], order)
    coef_hmu, _, _ = ml.robust_line(Xk, np.array([c["hm_up"] for c in gc])[keep], order)
    slope = math.atan(np.polyval(np.polyder(coef_c), cx))
    # standard error of the centre line at the ball's column
    A = np.vander(Xk - cx, order + 1)
    cov = np.linalg.pinv(A.T @ A) * rms_c ** 2
    return {"coef_c": coef_c, "coef_lo": coef_lo, "coef_hi": coef_hi, "coef_hmd": coef_hmd, "coef_hmu": coef_hmu,
            "rms_c": rms_c, "rms_lo": rms_lo, "rms_hi": rms_hi, "n": int(keep.sum()),
            "left": int((Xk < cx).sum()), "right": int((Xk > cx).sum()),
            "w_med": float(np.median(W[keep])), "s_med": float(np.median(np.array([c["s"] for c in gc])[keep])),
            "slope": slope, "se_c_at_ball": float(math.sqrt(cov[-1, -1])),
            "model_minus_measured": y_model(cx) - float(np.polyval(coef_c, cx)), "columns": gc}


def outline_half_extent(camera, cam, cx, cy, zc, theta):
    """Half-extent, across the direction theta (picture angle, y down), of an 11 cm ball's projected outline."""
    C = camera.backproject(np.array([[cx, cy]]), cam, zc)[0]
    O = cam[:3]
    d = float(np.linalg.norm(C - O))
    u = (C - O) / d
    cc = C - (ml.R_BALL ** 2 / d) * u
    rs = ml.R_BALL * math.sqrt(1.0 - ml.R_BALL ** 2 / d ** 2)
    a = np.cross(u, [0.0, 0.0, 1.0])
    a /= np.linalg.norm(a)
    b = np.cross(u, a)
    t = np.linspace(0.0, 2.0 * math.pi, 721)
    img, _ = camera.project(cc[None] + rs * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b), cam)
    mid, _ = camera.project(C[None], cam)
    n = np.array([-math.sin(theta), math.cos(theta)])
    proj = (img - mid[0]) @ n
    return float(0.5 * (proj.max() - proj.min()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_root")
    ap.add_argument("decoded")
    ap.add_argument("track")
    ap.add_argument("rough")
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("out")
    ap.add_argument("--overlay-dir", default=None)
    ap.add_argument("--ball-height-offset", type=float, default=0.0)
    ap.add_argument("--level", type=float, default=0.5)
    ap.add_argument("--line-reach", type=float, default=110.0)
    ap.add_argument("--line-gap", type=float, default=5.0)
    ap.add_argument("--order", type=int, default=1)
    ap.add_argument("--step", type=float, default=2.0, help="ray spacing in degrees")
    ap.add_argument("--down-sector", default="215,325")
    ap.add_argument("--ball-model", default="circle", choices=["circle", "topfix"],
                    help="circle: free circle; topfix: short semi-axis held at s * camera radius, long axis along the "
                         "ball's image motion, fitted to the upper half of the outline only")
    ap.add_argument("--radius-scale", type=float, default=1.0, help="s for --ball-model topfix")
    ap.add_argument("--outline-scale", type=float, default=None,
                    help="topfix: hold the short semi-axis at c times the half-extent, across the motion, of an 11 cm "
                         "ball's outline projected through the camera (off-axis stretch and k1 included), instead of "
                         "s times the on-axis radius")
    ap.add_argument("--upper", default="0,180", help="ray angles used by topfix")
    args = ap.parse_args()

    sys.path.insert(0, args.repo_root)
    from analysis import camera  # noqa: E402

    data = np.load(args.decoded)
    frames = list(data["frames"])
    track = json.loads(Path(args.track).read_text(encoding="utf-8"))["frames"]
    rough = json.loads(Path(args.rough).read_text(encoding="utf-8"))
    down = tuple(float(v) for v in args.down_sector.split(","))
    results = {}
    for number in range(args.first, args.last + 1):
        if str(number) not in track or str(number) not in rough or number not in frames:
            continue
        k = frames.index(number)
        lum = data["y"][k].astype(np.float32)
        cam = np.array(track[str(number)]["cam"], dtype=float)
        cx, cy = rough[str(number)]["x"], rough[str(number)]["y"]
        zc = ml.R_BALL + args.ball_height_offset
        ball3 = camera.backproject(np.array([[cx, cy]]), cam, zc)[0]
        dist = float(np.linalg.norm(ball3 - cam[:3]))
        rho_exp = cam[6] * ml.R_BALL / math.sqrt(dist ** 2 - ml.R_BALL ** 2)

        line = fit_line(lum, cam, camera, cx, rho_exp + 1.5, ball3[0], args.line_reach, args.line_gap, args.order)
        if isinstance(line, str):
            results[number] = {"error": line}
            print(f"{number}: {line}")
            continue
        half_v = line["w_med"] / 2.0

        angles = np.arange(0.0, 360.0, args.step)
        rho = rho_exp
        ok = []
        long_axis = float("nan")
        best = None
        for _ in range(4):
            rays = ml.ray_edges(lum, cx, cy, rho, angles, line=(line["coef_c"], half_v), down_sector=down,
                                level=args.level)
            ok = [r for r in rays if r["ok"]]
            if args.ball_model == "topfix":
                lo_a, hi_a = (float(v) for v in args.upper.split(","))
                ok = [r for r in ok if lo_a <= r["angle"] <= hi_a]
            if len(ok) < (8 if args.ball_model == "topfix" else 10):
                if best is not None:  # keep the last good fit rather than lose the frame
                    cx, cy, rho, ok, xs, ys, frms, fcov, rays, long_axis = best
                break
            xs = np.array([r["x"] for r in ok])
            ys = np.array([r["y"] for r in ok])
            if args.ball_model == "topfix":
                pv = rough.get(str(number - 1)), rough.get(str(number + 1))
                vx, vy = ((pv[1]["x"] - pv[0]["x"]) / 2.0, (pv[1]["y"] - pv[0]["y"]) / 2.0) if all(pv) else (1.0, 0.0)
                theta = math.atan2(vy, vx)
                bfix = args.radius_scale * rho_exp
                if args.outline_scale is not None:
                    bfix = args.outline_scale * outline_half_extent(camera, cam, cx, cy, zc, theta)
                fcx, fcy, fa, frms, fcov = ml.fit_ellipse_fixed_minor(xs, ys, bfix, theta, (cx, cy, max(rho, bfix)))
                frho = bfix
                long_axis = fa
            else:
                fcx, fcy, frho, frms, fcov = ml.fit_circle(xs, ys)
            # one round of outlier removal on the circle residuals
            res = np.hypot(xs - fcx, ys - fcy) - frho
            good = np.abs(res) <= max(2.5 * frms, 0.25)
            if args.ball_model == "circle" and good.sum() >= 10 and not good.all():
                xs, ys = xs[good], ys[good]
                ok = [r for r, g in zip(ok, good) if g]
                fcx, fcy, frho, frms, fcov = ml.fit_circle(xs, ys)
            cx, cy, rho = fcx, fcy, frho
            best = (cx, cy, rho, ok, xs, ys, frms, fcov, rays, long_axis)
        if len(ok) < (8 if args.ball_model == "topfix" else 10):
            results[number] = {"error": f"only {len(ok)} clean rays"}
            print(f"{number}: only {len(ok)} clean rays")
            continue
        okang = np.array([r["angle"] for r in ok])
        hcx, hcy, _, hrms, _ = ml.fit_circle(xs, ys, fixed_radius=rho_exp)
        disc = ml.ball_disc_fit(lum, cx, cy, rho, okang, half_width_deg=args.step / 2.0)

        b3 = camera.backproject(np.array([[cx, cy]]), cam, zc)[0]
        Xb, Yb = float(b3[0]), float(b3[1])
        Yc = ml.y_on_image_curve(camera, cam, Xb, line["coef_c"])
        Ylo = ml.y_on_image_curve(camera, cam, Xb, line["coef_lo"])
        Yhi = ml.y_on_image_curve(camera, cam, Xb, line["coef_hi"])
        Yhmd = ml.y_on_image_curve(camera, cam, Xb, line["coef_hmd"])
        Yhmu = ml.y_on_image_curve(camera, cam, Xb, line["coef_hmu"])
        Yfix = float(camera.backproject(np.array([[hcx, hcy]]), cam, zc)[0][1])
        Ydisc = float(camera.backproject(np.array([[disc["cx"], disc["cy"]]]), cam, zc)[0][1])
        g, _ = camera.project(np.array([[Xb, Yb, 0.0]]), cam)
        gx, gy = float(g[0, 0]), float(g[0, 1])
        nrm = np.array([-math.sin(line["slope"]), math.cos(line["slope"])])
        perp_px = (gy - np.polyval(line["coef_lo"], gx)) * math.cos(line["slope"])
        p2, _ = camera.project(np.array([[Xb, Yb, 0.0], [Xb, Yb - 0.01, 0.0]]), cam)
        px_per_m = float((p2[1] - p2[0]) @ nrm) * 100.0
        # sensitivity of past to the centre's perpendicular position: d(past)/d(px outward)
        cen_perp = (cy - np.polyval(line["coef_lo"], cx)) * math.cos(line["slope"])
        sector = {"top": [], "sides": []}
        for r in ok:
            (sector["top"] if 45 <= r["angle"] <= 135 else sector["sides"]).append(r["angle"])
        res = {
            "ball": {"cx": cx, "cy": cy, "rho": rho, "rho_expected": rho_exp, "rms": frms, "rays": len(ok),
                     "angles": [float(a) for a in okang], "se_cx": float(math.sqrt(fcov[0, 0])),
                     "se_cy": float(math.sqrt(fcov[1, 1])), "se_rho": float(math.sqrt(fcov[2, 2])), "long_axis": long_axis,
                     "model": args.ball_model, "radius_scale": args.radius_scale,
                     "fixed_r": {"cx": hcx, "cy": hcy, "rms": hrms}, "disc": disc,
                     "min_angle": float(okang.min()), "max_angle": float(okang.max()),
                     "points": [[float(r["x"]), float(r["y"]), float(r["angle"])] for r in ok],
                     "all_rays": [[float(r["angle"]), float(r["edge"]), r["ok"], ";".join(r["why"])] for r in rays]},
            "line": {k2: (list(map(float, v)) if k2.startswith("coef") else v) for k2, v in line.items()
                     if k2 != "columns"},
            "pitch": {"X": Xb, "Y_ball": Yb, "Y_line_centre": Yc, "Y_outer_fit": Ylo, "Y_inner_fit": Yhi,
                      "Y_outer_halfmax": Yhmd, "Y_inner_halfmax": Yhmu,
                      "width_fit_m": Yhi - Ylo, "width_halfmax_m": Yhmu - Yhmd,
                      "ball_diameter_m": 2.0 * rho / rho_exp * ml.R_BALL,
                      "past_outer_fit": Ylo - Yb, "past_centre_minus_6cm": (Yc - 0.06) - Yb,
                      "past_outer_halfmax": Yhmd - Yb, "past_fixed_radius": Ylo - Yfix, "past_disc": Ylo - Ydisc,
                      "ground_px": [gx, gy], "perp_px_past_outer": float(perp_px), "px_per_m_Y": px_per_m,
                      "centre_perp_px_from_outer": float(cen_perp)},
        }
        results[number] = res
        L = line
        print(f"{number}: ball ({cx:7.2f},{cy:7.2f}) rho {rho:5.2f}/{rho_exp:5.2f} rays {len(ok):3d} "
              f"[{okang.min():3.0f}..{okang.max():3.0f}] rms {frms:4.2f} se_cy {math.sqrt(fcov[1, 1]):4.2f} | "
              f"line n {L['n']:3d} w {L['w_med']:4.2f} s {L['s_med']:4.2f} rms {L['rms_c']:4.2f} "
              f"m-m {L['model_minus_measured']:+5.2f} | width {100 * (Yhi - Ylo):5.1f} ball {200 * rho / rho_exp * ml.R_BALL:5.1f}cm "
              f"| past edge {100 * (Ylo - Yb):6.2f} c-6 {100 * ((Yc - 0.06) - Yb):6.2f} hm {100 * (Yhmd - Yb):6.2f} "
              f"fixR {100 * (Ylo - Yfix):6.2f} disc {100 * (Ylo - Ydisc):6.2f}")

        if args.overlay_dir:
            od = Path(args.overlay_dir)
            od.mkdir(parents=True, exist_ok=True)
            S = 10
            x0, y0 = int(cx) - 32, int(cy) - 20
            crop = data["y"][k][y0:y0 + 40, x0:x0 + 64]
            big = cv2.resize(cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST)

            def P(x, y):
                return (int(round((x - x0 + 0.5) * S)), int(round((y - y0 + 0.5) * S)))
            for a in np.arange(0, 360, 1.0):
                t = math.radians(a)
                cv2.circle(big, P(cx + rho * math.cos(t), cy - rho * math.sin(t)), 1, (255, 0, 255), -1)
            for r in rays:
                if r["edge"] == r["edge"]:
                    cv2.circle(big, P(r["x"], r["y"]), 3, (0, 255, 0) if r["ok"] else (0, 0, 255), -1)
            for coef, colour in ((line["coef_lo"], (0, 140, 255)), (line["coef_hi"], (255, 200, 0)),
                                 (line["coef_c"], (200, 200, 200))):
                for xx in np.arange(x0, x0 + 64, 0.2):
                    cv2.circle(big, P(xx, np.polyval(coef, xx)), 1, colour, -1)
            cv2.drawMarker(big, P(cx, cy), (255, 0, 255), cv2.MARKER_CROSS, 16, 2)
            cv2.drawMarker(big, P(gx, gy), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 16, 2)
            cv2.putText(big, f"{number} past {100 * (Ylo - Yb):.1f} cm", (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (255, 255, 255), 2)
            cv2.imwrite(str(od / f"ov_{number:06d}.png"), big)

    Path(args.out).write_text(json.dumps(results, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
