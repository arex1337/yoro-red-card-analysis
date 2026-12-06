"""Low camera, held picture (VAR inset): the point under the ball's centre against the touchline's outer edge,
counted along the picture row through that point, in line widths.

Usage:
    python -I var_measure.py <held_mean.npz> <out.json> [--field A|B|AB] [--seed X Y] [--rho0 R]
                             [--rows Y0 Y1] [--order 1] [--roll-deg D] [--level 0.5] [--overlay PNG]
                             [--ground silhouette|centre-r] [--down-sector a,b]

Coordinates are those of the decoded box (held_mean.npz's "box" gives its offset in the 1920x1080 frame).
  line    a blurred-stripe model fitted to the luma along each row below the ball (the stripe crosses rows at about
          39 degrees); robust straight lines (or --order 2) through the stripe's outer (left) and inner (right) edges;
  ball    luma edge points on rays from the centre (half level between ball and grass), rays that end in the line,
          the boot or the shadow dropped; a least-squares circle;
  under   the point under the centre: the centre moved down by the ball's image radius (times cos of the view's
          elevation, about 0.99, a 0.2 px effect taken into the error budget), turned by --roll-deg if the picture
          is rolled;
  count   along that point's row: (outer-edge x - point x) / (inner-edge x - outer-edge x), in line widths; the
          two edges are parallel on the ground, so the count is the ratio of the perpendicular distances.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_lib as ml  # noqa: E402


def stripe_rows(lum, rows, x_guess, half_window=36):
    """Fit the stripe along each row; x_guess(y) gives a rough stripe centre. Returns list of dicts."""
    out = []
    for y in rows:
        xc = x_guess(y)
        x0 = int(round(xc)) - half_window
        xs = np.arange(x0, x0 + 2 * half_window + 1, dtype=float)
        prof = lum[y, x0:x0 + 2 * half_window + 1].astype(float)
        # the stripe model takes a coordinate that increases outwards; outwards here is to the left (-x)
        s = -xs[::-1]
        p = prof[::-1]
        fit = ml.line_profile_fit(p, s, -xc, w0=24.0, w_max=45.0, s0=1.5, s_max=6.0, c_range=14.0)
        if fit is None:
            continue
        up, down = ml.half_max_edges(p, s, fit["b_in"], fit["b_out"])
        good = bool(fit["rms"] < 9.0 and 8.0 <= fit["w"] <= 45.0 and 0.3 <= fit["s"] <= 6.0 and 30 <= fit["A"] <= 140
                    and up is not None and down is not None)
        out.append({"y": int(y), "c": -fit["c"], "w": fit["w"], "s": fit["s"], "A": fit["A"], "rms": fit["rms"],
                    "outer": -fit["c"] - fit["w"] / 2.0, "inner": -fit["c"] + fit["w"] / 2.0,
                    "hm_outer": -down if down is not None else None, "hm_inner": -up if up is not None else None,
                    "good": good})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("held")
    ap.add_argument("out")
    ap.add_argument("--field", default="AB", choices=["A", "B", "AB"])
    ap.add_argument("--seed", nargs=2, type=float, default=[273.0, 550.0])
    ap.add_argument("--rho0", type=float, default=20.5)
    ap.add_argument("--rows", nargs=2, type=int, default=[576, 680])
    ap.add_argument("--order", type=int, default=1)
    ap.add_argument("--roll-deg", type=float, default=0.0, help="picture roll, positive = picture turned clockwise")
    ap.add_argument("--level", type=float, default=0.5)
    ap.add_argument("--ground", default="centre-r", choices=["centre-r", "silhouette"])
    ap.add_argument("--elev-cos", type=float, default=0.99)
    ap.add_argument("--down-sector", default="215,325")
    ap.add_argument("--line-width-cm", type=float, default=12.0)
    ap.add_argument("--min-contrast", type=float, default=50.0)
    ap.add_argument("--zones", default="6,2.5,3,9", help="ball/grass level zones, px from the edge")
    ap.add_argument("--overlay", default=None)
    args = ap.parse_args()

    d = np.load(args.held)
    if args.field == "AB":
        lum = 0.5 * (d["yA"] + d["yB"])
    else:
        lum = d["y" + args.field]
    lum = lum.astype(np.float32)

    # ---- line: rough centre from a straight guess through two hand-read points, then refined twice
    def guess(y):
        return 303.0 + 12.0 + (y - 572.0) * 1.24
    rows = list(range(args.rows[0], args.rows[1] + 1))
    fits = stripe_rows(lum, rows, guess)
    for _ in range(2):
        g = [f for f in fits if f["good"]]
        Y = np.array([f["y"] for f in g], float)
        coef, keep, _ = ml.robust_line(Y, np.array([f["c"] for f in g]), 1)
        fits = stripe_rows(lum, rows, lambda y, c=coef: float(np.polyval(c, y)))
    g = [f for f in fits if f["good"]]
    Y = np.array([f["y"] for f in g], float)
    C = np.array([f["c"] for f in g])
    coef_c, keep, rms_c = ml.robust_line(Y, C, args.order)
    Yk = Y[keep]
    lines = {}
    for key in ("outer", "inner", "hm_outer", "hm_inner"):
        vals = np.array([f[key] for f in g])[keep]
        lines[key] = ml.robust_line(Yk, vals, args.order)
    w_row = float(np.median(np.array([f["w"] for f in g])[keep]))
    s_med = float(np.median(np.array([f["s"] for f in g])[keep]))
    slope_dx_dy = float(np.polyval(np.polyder(coef_c), np.mean(Yk)))

    # ---- ball
    cx, cy = args.seed
    rho = args.rho0
    down = tuple(float(v) for v in args.down_sector.split(","))
    # the line passes behind the ball here, so no line filter: rays whose outside is the line, the boot or the
    # shadow fail the grass-level, flatness or contrast tests instead
    zones = tuple(float(v) for v in args.zones.split(","))
    ok = []
    best = None
    for _ in range(5):
        rays = ml.ray_edges(lum, cx, cy, rho, np.arange(0.0, 360.0, 2.0), grass=(80.0, 140.0),
                            line=None, down_sector=down, level=args.level, min_contrast=args.min_contrast,
                            zones=zones)
        ok = [r for r in rays if r["ok"]]
        if len(ok) < 12:
            if best is not None:
                cx, cy, rho, ok, frms, fcov, rays = best
            break
        xs = np.array([r["x"] for r in ok])
        ys = np.array([r["y"] for r in ok])
        fcx, fcy, frho, frms, fcov = ml.fit_circle(xs, ys)
        res = np.hypot(xs - fcx, ys - fcy) - frho
        good = np.abs(res) <= max(2.5 * frms, 0.3)
        if good.sum() >= 12 and not good.all():
            xs, ys = xs[good], ys[good]
            ok = [r for r, k in zip(ok, good) if k]
            fcx, fcy, frho, frms, fcov = ml.fit_circle(xs, ys)
        cx, cy, rho = fcx, fcy, frho
        best = (cx, cy, rho, ok, frms, fcov, rays)
    if len(ok) < 12:
        print(f"only {len(ok)} clean rays")
        return 1
    angles = np.array([r["angle"] for r in ok])

    # ---- point under the centre
    roll = math.radians(args.roll_deg)
    drop = rho * (args.elev_cos if args.ground == "centre-r" else 1.0)
    gx, gy = cx + drop * math.sin(roll), cy + drop * math.cos(roll)
    out_x = float(np.polyval(lines["outer"][0], gy))
    in_x = float(np.polyval(lines["inner"][0], gy))
    hmo = float(np.polyval(lines["hm_outer"][0], gy))
    hmi = float(np.polyval(lines["hm_inner"][0], gy))
    count = (out_x - gx) / (in_x - out_x)
    count_hm = (hmo - gx) / (hmi - hmo)
    # sensitivities, in line widths: per px of the point's row (down) and per px of its x (right)
    d_row = (float(np.polyval(np.polyder(lines["outer"][0]), gy)) * (in_x - out_x)) / (in_x - out_x) ** 2
    res = {
        "field": args.field,
        "ball": {"cx": cx, "cy": cy, "rho": rho, "rms": frms, "rays": len(ok), "se_cx": float(math.sqrt(fcov[0, 0])),
                 "se_cy": float(math.sqrt(fcov[1, 1])), "se_rho": float(math.sqrt(fcov[2, 2])),
                 "angles": [float(v) for v in angles]},
        "line": {"coef_c": list(map(float, coef_c)), "rms_c": rms_c, "n": int(keep.sum()), "w_row_px": w_row,
                 "blur_sigma_px": s_med, "dx_per_row": slope_dx_dy,
                 "angle_to_row_deg": math.degrees(math.atan2(1.0, slope_dx_dy)),
                 "outer_coef": list(map(float, lines["outer"][0])), "inner_coef": list(map(float, lines["inner"][0]))},
        "under": {"x": gx, "y": gy, "roll_deg": args.roll_deg, "drop_px": drop},
        "count": {"outer_x": out_x, "inner_x": in_x, "width_row_px": in_x - out_x,
                  "dist_row_px": out_x - gx, "line_widths": count, "line_widths_halfmax": count_hm,
                  "past_cm": count * args.line_width_cm, "past_cm_halfmax": count_hm * args.line_width_cm,
                  "per_px_down_lw": d_row, "per_px_right_lw": -1.0 / (in_x - out_x)},
    }
    Path(args.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"field {args.field}: ball ({cx:.2f},{cy:.2f}) r {rho:.2f} rms {frms:.2f} rays {len(ok)} "
          f"[{angles.min():.0f}..{angles.max():.0f}] se_cy {math.sqrt(fcov[1, 1]):.2f} se_r {math.sqrt(fcov[2, 2]):.2f}")
    print(f"  line: n {keep.sum()} rms {rms_c:.2f} width along row {w_row:.2f} px, blur {s_med:.2f} px, "
          f"{slope_dx_dy:.3f} px right per row ({math.degrees(math.atan2(1.0, slope_dx_dy)):.1f} deg to the row)")
    print(f"  under ({gx:.2f},{gy:.2f}): outer edge x {out_x:.2f}, inner {in_x:.2f} -> {out_x - gx:.2f} px beyond the "
          f"outer edge = {count:.3f} line widths = {count * args.line_width_cm:.2f} cm "
          f"(half-max edges {count_hm:.3f} = {count_hm * args.line_width_cm:.2f} cm)")
    print(f"  sensitivity: {d_row:+.4f} lw per px down, {-1.0 / (in_x - out_x):+.4f} lw per px right")

    if args.overlay:
        import cv2
        S = 6
        x0, y0 = int(cx) - 40, int(cy) - 40
        crop = np.clip(lum[y0:y0 + 100, x0:x0 + 130], 0, 255).astype(np.uint8)
        big = cv2.resize(cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST)

        def P(x, y):
            return (int(round((x - x0 + 0.5) * S)), int(round((y - y0 + 0.5) * S)))
        for t in np.arange(0, 360, 1.0):
            tt = math.radians(t)
            cv2.circle(big, P(cx + rho * math.cos(tt), cy - rho * math.sin(tt)), 1, (255, 0, 255), -1)
        for r in rays:
            if r["edge"] == r["edge"]:
                cv2.circle(big, P(r["x"], r["y"]), 2, (0, 255, 0) if r["ok"] else (0, 0, 255), -1)
        for key, colour in (("outer", (0, 140, 255)), ("inner", (255, 200, 0))):
            for yy in np.arange(y0, y0 + 100, 0.25):
                cv2.circle(big, P(np.polyval(lines[key][0], yy), yy), 1, colour, -1)
        cv2.drawMarker(big, P(cx, cy), (255, 0, 255), cv2.MARKER_CROSS, 14, 2)
        cv2.drawMarker(big, P(gx, gy), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 14, 2)
        cv2.line(big, P(gx, gy), P(out_x, gy), (0, 0, 255), 1)
        cv2.putText(big, f"{count:.2f} lw = {count * args.line_width_cm:.1f} cm", (8, 24), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (255, 255, 255), 2)
        cv2.imwrite(args.overlay, big)
    return 0


if __name__ == "__main__":
    sys.exit(main())
