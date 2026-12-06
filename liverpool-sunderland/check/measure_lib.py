"""Shared pieces of the independent measurement: ball outline, line profile, conversion to the pitch.

Everything here works on the decoded LUMA plane (full resolution). The chroma planes of this AV1 file are
4:2:0, half resolution, so colour is only used to seed positions and to flag contaminated rays, never to
place an edge.
"""
from __future__ import annotations

import math

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.special import ndtr  # standard normal CDF

R_BALL = 0.11


# ----------------------------------------------------------------------------------------------- sampling
def sample(img: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """Bilinear samples of a float32 image at (xs, ys); pixel centres are at integer coordinates."""
    return cv2.remap(img, xs.astype(np.float32), ys.astype(np.float32), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)


# ----------------------------------------------------------------------------------------------- ball
def _crossing(prof: np.ndarray, s: np.ndarray, mid: float, start: int) -> float:
    below = np.flatnonzero(prof[start:] < mid)
    if not below.size:
        return float("nan")
    k = start + int(below[0])
    if k == 0:
        return float(s[0])
    p0, p1 = prof[k - 1], prof[k]
    frac = (p0 - mid) / (p0 - p1) if p0 != p1 else 0.5
    return float(s[k - 1] + frac * (s[k] - s[k - 1]))


def ray_edges(lum: np.ndarray, cx: float, cy: float, rho0: float, angles_deg: np.ndarray,
              grass: tuple[float, float] = (80.0, 135.0), line=None, line_clear: float = 2.5,
              down_sector: tuple[float, float] = (215.0, 325.0), level: float = 0.5, near_from=None,
              min_contrast: float = 70.0, zones: tuple[float, float, float, float] = (4.0, 1.8, 2.2, 7.0)):
    """Edge radius along each ray from (cx, cy), found where the luma crosses `level` of the way from the grass
    just outside the edge to the ball just inside it (0.5 = halfway). Angle 90 is straight up the picture.

    line          optional (coef_centre, half_width_px): a ray is rejected if its outer part comes within
                  half_width + line_clear px (vertically) of the line's centre, because the white line has the
                  ball's luma and would move the edge. The check runs from 2 px inside the edge outwards
                  (inside the outline the ball hides the line); near_from (in rho0) starts it further in;
    down_sector   rays pointing into this sector (degrees) are rejected: the shadow lies under the ball.
    min_contrast  least ball-minus-grass luma step for a ray to count;
    zones         (in_far, in_near, out_near, out_far) px from the edge where the ball and grass levels are read.
    Returns a list of dicts, one per ray, with the edge point and the reasons a ray is rejected.
    """
    zi0, zi1, zo0, zo1 = zones
    s = np.arange(0.0, 2.2 * rho0, 0.05)
    out = []
    for a in angles_deg:
        t = math.radians(a)
        dx, dy = math.cos(t), -math.sin(t)
        xs = (cx + s * dx)[None, :]
        ys = (cy + s * dy)[None, :]
        prof = sample(lum, xs, ys)[0]
        reasons = []
        start = int(np.searchsorted(s, 0.6 * rho0))
        # first pass with wide zones, then zones placed relative to the edge found
        lin = float(np.median(prof[(s >= 0.5 * rho0) & (s <= 0.75 * rho0)]))
        lout = float(np.median(prof[(s >= 1.35 * rho0) & (s <= 2.0 * rho0)]))
        edge = _crossing(prof, s, lout + level * (lin - lout), start)
        if edge == edge:
            zin = (s >= edge - zi0) & (s <= edge - zi1)
            zout = (s >= edge + zo0) & (s <= edge + zo1)
            if zin.any() and zout.any():
                lin = float(np.median(prof[zin]))
                lout = float(np.median(prof[zout]))
                edge = _crossing(prof, s, lout + level * (lin - lout), start)
        if edge != edge:
            reasons.append("no crossing")
        else:
            zout = (s >= edge + zo0) & (s <= edge + zo1)
            beyond = prof[zout]
            if not (grass[0] <= lout <= grass[1]):
                reasons.append(f"outside level {lout:.0f}")
            if beyond.size and (beyond.max() - beyond.min() > 26.0):
                reasons.append("outside not flat")
            if not (0.7 * rho0 <= edge <= 1.35 * rho0):
                reasons.append(f"edge at {edge / rho0:.2f} rho0")
        if lin - lout < min_contrast:
            reasons.append(f"contrast {lin - lout:.0f}")
        a360 = a % 360.0
        if down_sector[0] <= a360 <= down_sector[1]:
            reasons.append("down sector")
        if line is not None and edge == edge:
            coef, half = line
            # the edge itself must be line_clear px clear of the stripe; the grass zone beyond it 1.2 px
            first = edge - 2.0 if near_from is None else near_from * rho0
            for lo, hi, clear in ((first, edge + 1.5, line_clear), (edge + 1.5, edge + zo1, 1.2)):
                reach = (s >= lo) & (s <= hi)
                if reach.any():
                    gap = np.abs((cy + s[reach] * dy) - np.polyval(coef, cx + s[reach] * dx))
                    if gap.min() < half + clear:
                        reasons.append("near line")
                        break
        out.append({"angle": float(a), "edge": edge, "x": cx + edge * dx if edge == edge else float("nan"),
                    "y": cy + edge * dy if edge == edge else float("nan"), "lin": lin, "lout": lout,
                    "ok": not reasons, "why": reasons})
    return out


def fit_circle(x: np.ndarray, y: np.ndarray, fixed_radius: float | None = None):
    """Least-squares circle (geometric distance). Returns (cx, cy, r, rms, covariance of (cx, cy[, r]))."""
    # algebraic start (Kasa)
    a = np.stack([x, y, np.ones_like(x)], axis=1)
    b = x * x + y * y
    sol, *_ = np.linalg.lstsq(a, b, rcond=None)
    cx0, cy0 = sol[0] / 2.0, sol[1] / 2.0
    r0 = math.sqrt(max(sol[2] + cx0 * cx0 + cy0 * cy0, 1e-6))
    if fixed_radius is None:
        def res(p):
            return np.hypot(x - p[0], y - p[1]) - p[2]
        p0 = [cx0, cy0, r0]
    else:
        def res(p):
            return np.hypot(x - p[0], y - p[1]) - fixed_radius
        p0 = [cx0, cy0]
    sol = least_squares(res, p0)
    resid = res(sol.x)
    dof = max(len(x) - len(p0), 1)
    rms = float(math.sqrt((resid ** 2).sum() / dof))
    jtj = sol.jac.T @ sol.jac
    cov = np.linalg.pinv(jtj) * rms ** 2
    r = float(sol.x[2]) if fixed_radius is None else float(fixed_radius)
    return float(sol.x[0]), float(sol.x[1]), r, rms, cov


def ball_disc_fit(lum: np.ndarray, cx: float, cy: float, rho: float, valid_angles: np.ndarray,
                  half_width_deg: float = 2.0):
    """2-D fit of a blurred disc with a shaded inside over a planar grass background, on the pixels of an annulus
    whose polar angle lies within the valid ray angles (so line, shadow and boot pixels are left out).

    Returns dict with cx, cy, rho, sigma and their standard errors.
    """
    h = int(math.ceil(1.8 * rho)) + 2
    x0, y0 = int(round(cx)) - h, int(round(cy)) - h
    patch = lum[y0:y0 + 2 * h + 1, x0:x0 + 2 * h + 1].astype(np.float64)
    yy, xx = np.mgrid[y0:y0 + 2 * h + 1, x0:x0 + 2 * h + 1].astype(np.float64)
    dx, dy = xx - cx, yy - cy
    rr = np.hypot(dx, dy)
    ang = (np.degrees(np.arctan2(-dy, dx)) + 360.0) % 360.0
    va = np.sort((np.asarray(valid_angles) + 360.0) % 360.0)
    # angular membership: within half_width of a valid ray angle (rays are spaced a few degrees apart)
    dist = np.min(np.abs(((ang[..., None] - va[None, None, :]) + 180.0) % 360.0 - 180.0), axis=-1)
    use = (dist <= half_width_deg + 1.5) & (rr >= 0.45 * rho) & (rr <= 1.65 * rho)
    X, Y, V = xx[use], yy[use], patch[use]

    def model(p):
        pcx, pcy, prho, psig, ain, gxi, gyi, aout, gxo, gyo = p
        r = np.hypot(X - pcx, Y - pcy)
        alpha = ndtr((prho - r) / max(psig, 0.2))
        inside = ain + gxi * (X - pcx) + gyi * (Y - pcy)
        outside = aout + gxo * (X - pcx) + gyo * (Y - pcy)
        return outside + (inside - outside) * alpha

    p0 = [cx, cy, rho, 0.9, float(np.percentile(V, 90)), 0.0, 0.0, float(np.percentile(V, 10)), 0.0, 0.0]
    sol = least_squares(lambda p: model(p) - V, p0, loss="soft_l1", f_scale=6.0)
    resid = model(sol.x) - V
    dof = max(len(V) - len(p0), 1)
    s2 = float((resid ** 2).sum() / dof)
    cov = np.linalg.pinv(sol.jac.T @ sol.jac) * s2
    se = np.sqrt(np.clip(np.diag(cov), 0, None))
    return {"cx": float(sol.x[0]), "cy": float(sol.x[1]), "rho": float(sol.x[2]), "sigma": float(sol.x[3]),
            "se_cx": float(se[0]), "se_cy": float(se[1]), "se_rho": float(se[2]), "n": int(len(V)),
            "rms": float(math.sqrt(s2)), "inside": float(sol.x[4]), "outside": float(sol.x[7])}


# ----------------------------------------------------------------------------------------------- line
def line_profile_fit(prof: np.ndarray, ys: np.ndarray, guess: float, w0: float = 4.0, w_max: float = 12.0,
                     s0: float = 0.9, s_max: float = 4.0, c_range: float = 6.0):
    """Fit a blurred stripe on a stepped background to a luma profile across the line.

    Model: background b_in before the line centre, b_out after it (blurred step), plus a stripe of amplitude A
    between c - w/2 and c + w/2, all blurred by a Gaussian of sigma s. ys increase outwards (down the picture).
    w0, s0 start the width and blur; w_max, s_max, c_range bound them (defaults suit the main camera's 4 px line).
    Returns dict(c, w, s, A, b_in, b_out, rms) or None.
    """
    peak = int(np.argmax(prof))
    c0 = float(ys[peak]) if abs(ys[peak] - guess) < 8 else guess
    b_in0 = float(np.median(prof[:4]))
    b_out0 = float(np.median(prof[-4:]))
    a0 = float(prof.max() - 0.5 * (b_in0 + b_out0))

    def model(p):
        c, w, s, a, bi, bo = p
        s = max(s, 0.2)
        step = bi + (bo - bi) * ndtr((ys - c) / s)
        stripe = a * (ndtr((ys - (c - w / 2.0)) / s) - ndtr((ys - (c + w / 2.0)) / s))
        return step + stripe

    try:
        sol = least_squares(lambda p: model(p) - prof, [c0, w0, s0, a0, b_in0, b_out0],
                            bounds=([c0 - c_range, 0.5, 0.2, 5, 0, 0], [c0 + c_range, w_max, s_max, 250, 255, 255]))
    except ValueError:
        return None
    resid = model(sol.x) - prof
    c, w, s, a, bi, bo = sol.x
    return {"c": float(c), "w": float(w), "s": float(s), "A": float(a), "b_in": float(bi), "b_out": float(bo),
            "rms": float(np.sqrt(np.mean(resid ** 2)))}


def half_max_edges(prof: np.ndarray, ys: np.ndarray, b_in: float, b_out: float):
    """Model-free edges: where the profile crosses halfway between its peak and the background on each side."""
    k = int(np.argmax(prof))
    peak = float(prof[k])
    lo_level = 0.5 * (peak + b_in)
    hi_level = 0.5 * (peak + b_out)
    up = None
    for j in range(k, 0, -1):
        if prof[j - 1] < lo_level <= prof[j]:
            up = ys[j - 1] + (lo_level - prof[j - 1]) / (prof[j] - prof[j - 1]) * (ys[j] - ys[j - 1])
            break
    down = None
    for j in range(k, len(prof) - 1):
        if prof[j] >= hi_level > prof[j + 1]:
            down = ys[j] + (prof[j] - hi_level) / (prof[j] - prof[j + 1]) * (ys[j + 1] - ys[j])
            break
    return up, down


def robust_line(x: np.ndarray, y: np.ndarray, order: int = 1, clip: float = 2.5, rounds: int = 5):
    """Polynomial fit y(x) with iterative sigma clipping. Returns (coefficients highest first, keep mask, rms)."""
    keep = np.ones(len(x), bool)
    for _ in range(rounds):
        coef = np.polyfit(x[keep], y[keep], order)
        res = y - np.polyval(coef, x)
        rms = float(np.sqrt(np.mean(res[keep] ** 2)))
        new = np.abs(res) <= max(clip * rms, 0.15)
        if (new == keep).all():
            break
        keep = new
    coef = np.polyfit(x[keep], y[keep], order)
    res = y - np.polyval(coef, x)
    return coef, keep, float(np.sqrt(np.mean(res[keep] ** 2)))


# ----------------------------------------------------------------------------------------------- pitch
def y_on_image_curve(camera, cam: np.ndarray, x_world: float, coef: np.ndarray, start: float = -34.0) -> float:
    """The pitch Y (at Z = 0, at the given X) whose image lies on the image curve y = polyval(coef, x)."""
    def gap(yw):
        p, _ = camera.project(np.array([[x_world, yw, 0.0]]), cam)
        return float(p[0, 1] - np.polyval(coef, p[0, 0]))
    a, b = start - 0.5, start + 0.5
    fa, fb = gap(a), gap(b)
    for _ in range(60):  # secant / bisection hybrid
        m = b - fb * (b - a) / (fb - fa) if fb != fa else 0.5 * (a + b)
        if not (min(a, b) < m < max(a, b)):
            m = 0.5 * (a + b)
        fm = gap(m)
        if abs(fm) < 1e-7:
            return m
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b, fb = m, fm
    return m


def fit_ellipse_fixed_minor(x: np.ndarray, y: np.ndarray, b: float, theta: float, start: tuple[float, float, float]):
    """Ellipse with its long axis along `theta` (radians, image coordinates) and its short semi-axis held at b:
    the ball's true radius, untouched by motion along theta. Fits centre and the long semi-axis a (>= b).
    Returns (cx, cy, a, rms, covariance of (cx, cy, a))."""
    c, s = math.cos(theta), math.sin(theta)

    def res(p):
        u = (x - p[0]) * c + (y - p[1]) * s
        v = -(x - p[0]) * s + (y - p[1]) * c
        q = np.sqrt((u / p[2]) ** 2 + (v / b) ** 2)
        return (q - 1.0) * np.hypot(u, v) / np.maximum(q, 1e-9)
    sol = least_squares(res, list(start), bounds=([-np.inf, -np.inf, b * 0.98], [np.inf, np.inf, b * 1.6]))
    r = res(sol.x)
    dof = max(len(x) - 3, 1)
    rms = float(math.sqrt((r ** 2).sum() / dof))
    cov = np.linalg.pinv(sol.jac.T @ sol.jac) * rms ** 2
    return float(sol.x[0]), float(sol.x[1]), float(sol.x[2]), rms, cov
