"""A broadcast camera on a fixed mount: one position, with pan, tilt, roll and zoom changing per frame.

A camera is the vector (Cx, Cy, Cz, pan, tilt, roll, f, k1):
  C     its position in pitch metres;
  pan   rotation about the vertical, 0 looking straight across the pitch (+Y), positive towards -X (the
        left goal on screen);
  tilt  positive looking down;
  roll  about the optical axis;
  f     focal length in pixels (square pixels, principal point at the picture's centre);
  k1    one radial distortion term on normalised coordinates.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

WIDTH_PX, HEIGHT_PX = 1920, 1080
CX, CY = WIDTH_PX / 2.0, HEIGHT_PX / 2.0
NAMES = ("Cx", "Cy", "Cz", "pan", "tilt", "roll", "f", "k1")


def axes(pan: float, tilt: float, roll: float) -> np.ndarray:
    """Rows are the camera's right, down and forward axes in pitch coordinates."""
    cp, sp, ct, st = math.cos(pan), math.sin(pan), math.cos(tilt), math.sin(tilt)
    forward = np.array([-sp * ct, cp * ct, -st])
    right0 = np.array([cp, sp, 0.0])
    down0 = np.cross(forward, right0)
    cr, sr = math.cos(roll), math.sin(roll)
    return np.stack([cr * right0 + sr * down0, -sr * right0 + cr * down0, forward])


def angles(rotation: np.ndarray) -> tuple[float, float, float]:
    """Pan, tilt and roll of a world-to-camera rotation whose rows are right, down, forward."""
    right, forward = rotation[0], rotation[2]
    pan = math.atan2(-forward[0], forward[1])
    tilt = math.asin(max(-1.0, min(1.0, -forward[2])))
    right0 = np.array([math.cos(pan), math.sin(pan), 0.0])
    down0 = np.cross(forward, right0)
    return pan, tilt, math.atan2(float(right @ down0), float(right @ right0))


def project(points: np.ndarray, cam: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pitch points (N, 3) to pixels (N, 2), and their depth along the optical axis."""
    rotation = axes(cam[3], cam[4], cam[5])
    local = (np.asarray(points, dtype=float) - cam[:3]) @ rotation.T
    depth = local[:, 2]
    safe = np.where(np.abs(depth) < 1e-9, 1e-9, depth)
    x, y = local[:, 0] / safe, local[:, 1] / safe
    scale = 1.0 + cam[7] * (x * x + y * y)
    return np.stack([CX + cam[6] * x * scale, CY + cam[6] * y * scale], axis=1), depth


def backproject(pixels: np.ndarray, cam: np.ndarray, height: float | np.ndarray = 0.0) -> np.ndarray:
    """Pixels (N, 2) to the pitch points (N, 3) at the given height above the grass."""
    pixels = np.atleast_2d(np.asarray(pixels, dtype=float))
    xd, yd = (pixels[:, 0] - CX) / cam[6], (pixels[:, 1] - CY) / cam[6]
    x, y = xd.copy(), yd.copy()
    for _ in range(8):  # undo the radial term by fixed-point iteration
        scale = 1.0 + cam[7] * (x * x + y * y)
        x, y = xd / scale, yd / scale
    rays = np.stack([x, y, np.ones_like(x)], axis=1) @ axes(cam[3], cam[4], cam[5])
    travel = (np.asarray(height, dtype=float) - cam[2]) / rays[:, 2]
    return cam[:3] + travel[:, None] * rays


def from_homography(world_xy: np.ndarray, pixels: np.ndarray) -> np.ndarray:
    """A first camera from four or more points on the grass, by decomposing their homography."""
    homography, _ = cv2.findHomography(np.asarray(world_xy, dtype=float), np.asarray(pixels, dtype=float), 0)
    shift = np.array([[1.0, 0.0, -CX], [0.0, 1.0, -CY], [0.0, 0.0, 1.0]])
    h = shift @ homography
    h1, h2 = h[:, 0], h[:, 1]
    # r1 and r2 are orthogonal and equally long once the focal length is divided out: two estimates of f^2.
    estimates = []
    denominator = h1[2] * h2[2]
    if abs(denominator) > 1e-12:
        estimates.append(-(h1[0] * h2[0] + h1[1] * h2[1]) / denominator)
    denominator = h1[2] ** 2 - h2[2] ** 2
    if abs(denominator) > 1e-12:
        estimates.append((h2[0] ** 2 + h2[1] ** 2 - h1[0] ** 2 - h1[1] ** 2) / denominator)
    estimates = [e for e in estimates if e > 0]
    if not estimates:
        raise ValueError("the points do not constrain the focal length")
    f = math.sqrt(float(np.median(estimates)))
    a = np.diag([1.0 / f, 1.0 / f, 1.0]) @ h
    scale = 2.0 / (np.linalg.norm(a[:, 0]) + np.linalg.norm(a[:, 1]))
    best = None
    for sign in (1.0, -1.0):
        r1, r2, t = sign * scale * a[:, 0], sign * scale * a[:, 1], sign * scale * a[:, 2]
        u, _, vt = np.linalg.svd(np.stack([r1, r2, np.cross(r1, r2)], axis=1))
        rotation = u @ vt
        if np.linalg.det(rotation) < 0:
            continue
        centre = -rotation.T @ t
        if centre[2] > 0:
            best = (rotation, centre)
    if best is None:
        raise ValueError("no camera above the grass fits the points")
    rotation, centre = best
    pan, tilt, roll = angles(rotation)
    return np.array([centre[0], centre[1], centre[2], pan, tilt, roll, f, 0.0])


def describe(cam: np.ndarray) -> str:
    return (
        f"C=({cam[0]:.2f}, {cam[1]:.2f}, {cam[2]:.2f}) m  pan={math.degrees(cam[3]):.3f}  "
        f"tilt={math.degrees(cam[4]):.3f}  roll={math.degrees(cam[5]):.3f} deg  f={cam[6]:.1f} px  k1={cam[7]:.4f}"
    )
