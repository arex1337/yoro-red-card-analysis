"""The ball's outline found ray by ray, each with its own half-way level, and a circle fitted to it.

A single threshold puts the edge in the wrong place where the ball lies over the white line: white is much less yellow
than grass, so the half-way level between ball and grass is not half-way between ball and white. Here each ray from
the first centre outward gets its own levels: the ball's yellowness inside (0.2 to 0.6 of the radius) and the
surroundings just outside (1.3 to 1.6 radii out, or a few pixels), and the edge is where the profile crosses the
half-way level between them, found by linear interpolation. A boot over part of the ball makes a short, straight
piece of outline inside the true circle; the robust loss drops it, and with `radius` given only the centre is free.
"""
from __future__ import annotations

import cv2
import numpy as np
from scipy.optimize import least_squares


def yellowness(bgr: np.ndarray) -> np.ndarray:
    b, g, r = (bgr[:, :, i].astype(np.float32) for i in range(3))
    return np.minimum(r, g) - b


def edge_points(yellow: np.ndarray, centre, radius: float, rays: int = 120, step: float = 0.2):
    """Sub-pixel outline points of the ball, one per ray, with each ray's contrast."""
    angles = np.linspace(0.0, 2.0 * np.pi, rays, endpoint=False)
    reach = np.arange(0.0, 1.75 * radius + 3.0, step, dtype=np.float32)
    xs = (centre[0] + np.cos(angles)[:, None] * reach[None, :]).astype(np.float32)
    ys = (centre[1] + np.sin(angles)[:, None] * reach[None, :]).astype(np.float32)
    profiles = cv2.remap(yellow, xs, ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    inside = (reach >= 0.2 * radius) & (reach <= 0.6 * radius)
    outside = (reach >= 1.3 * radius) & (reach <= max(1.6 * radius, radius + 4.0))
    points, contrast, kept = [], [], []
    for k in range(rays):
        p = profiles[k]
        top, ground = float(np.median(p[inside])), float(np.median(p[outside]))
        if top - ground < 40.0:
            continue
        level = 0.5 * (top + ground)
        start = int(np.searchsorted(reach, 0.5 * radius))
        j = start
        while j < len(p) and p[j] > level:
            j += 1
        if j >= len(p) or j == start:
            continue
        t = (p[j - 1] - level) / max(p[j - 1] - p[j], 1e-6)
        rho = reach[j - 1] + t * step
        points.append((centre[0] + np.cos(angles[k]) * rho, centre[1] + np.sin(angles[k]) * rho))
        contrast.append(top - ground)
        kept.append(angles[k])
    return np.array(points), np.array(contrast), np.array(kept)


def luma(bgr: np.ndarray) -> np.ndarray:
    """Brightness with the HD video weights (BT.709). Unlike colour, it is stored at full resolution in the video."""
    b, g, r = (bgr[:, :, i].astype(np.float32) for i in range(3))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def fit(bgr: np.ndarray, centre, radius: float, fixed_radius: float | None = None, rounds: int = 3,
        f_scale: float = 0.3, skip: tuple[float, float] | None = None, signal: np.ndarray | None = None):
    """Refine a ball's centre (and radius unless fixed). Returns a dict, or None if the outline is too short.

    skip (degrees, 0 to the right, 90 straight down in the picture) leaves that sector of the outline out of the fit:
    the ball's lower edge meets its own shadow, the grass and the line, and sits inside the true circle.
    signal replaces the yellowness map (for example luma(bgr)); rays without contrast in it are dropped.
    """
    yellow = yellowness(bgr) if signal is None else signal
    cx, cy, r = float(centre[0]), float(centre[1]), float(radius)
    result = None
    for _ in range(rounds):
        pts, contrast, angles = edge_points(yellow, (cx, cy), r)
        if skip is not None and len(pts):
            degrees = np.degrees(angles) % 360.0
            keep = ~((degrees > skip[0]) & (degrees < skip[1]))
            pts, contrast, angles = pts[keep], contrast[keep], angles[keep]
        if len(pts) < 20:
            return None
        if fixed_radius is None:
            sol = least_squares(lambda p: np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1]) - p[2], [cx, cy, r],
                                loss="soft_l1", f_scale=f_scale)
            cx, cy, r = sol.x
        else:
            sol = least_squares(lambda p: np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1]) - fixed_radius, [cx, cy],
                                loss="soft_l1", f_scale=f_scale)
            cx, cy = sol.x
            r = fixed_radius
        off = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r
        # The centre's uncertainty from the outline's scatter (inliers only).
        good = np.abs(off) < 1.0
        sigma = float(np.sqrt(np.mean(off[good] ** 2))) if good.sum() > 5 else float("nan")
        result = {
            "centre": [float(cx), float(cy)],
            "radius_px": float(r),
            "rays": int(len(pts)),
            "inliers": int(good.sum()),
            "outline_rms_px": sigma,
            "centre_sigma_px": sigma / np.sqrt(max(good.sum() / 2.0, 1.0)),
            "outliers_at_deg": [round(float(np.degrees(a)), 0) for a, o in zip(angles, off) if abs(o) >= 1.0],
        }
    return result
