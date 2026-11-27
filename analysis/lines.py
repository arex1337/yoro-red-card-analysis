"""Lock the pitch model onto the painted lines in a frame.

For every sample point of the model, projected with the current camera, the picture is read along the
line's normal and the centre of the white stripe found to a fraction of a pixel. The camera is then moved
to bring the model onto those centres, and the search repeated with a tighter window.
"""
from __future__ import annotations

import cv2
import numpy as np
from scipy.optimize import least_squares

from . import camera as cam_model
from . import pitch

# Broadcast graphics that hide the pitch in the Liverpool FC clip: the score bug and the club watermark.
GRAPHICS = ((85, 40, 415, 115), (1780, 10, 1900, 190))


def whiteness(bgr: np.ndarray) -> np.ndarray:
    """High on white paint, low on grass, on the yellow ball and on red shirts."""
    blue, _, red = cv2.split(bgr)
    return np.minimum(blue, red).astype(np.float32)


def grass_mask(bgr: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (32, 70, 50), (75, 255, 255))
    for x0, y0, x1, y1 in GRAPHICS:
        mask[y0:y1, x0:x1] = 0
    return mask


def _sample(image: np.ndarray, xs: np.ndarray, ys: np.ndarray, interpolation=cv2.INTER_LINEAR) -> np.ndarray:
    return cv2.remap(image, xs.astype(np.float32), ys.astype(np.float32), interpolation,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def predict(cam: np.ndarray, points: np.ndarray, tangents: np.ndarray):
    """Pixel position and unit normal of each model sample; `seen` marks those inside the picture."""
    pixels, depth = cam_model.project(points, cam)
    ahead, _ = cam_model.project(points + 0.2 * tangents, cam)
    direction = ahead - pixels
    length = np.linalg.norm(direction, axis=1)
    direction = direction / np.maximum(length, 1e-9)[:, None]
    normals = np.stack([-direction[:, 1], direction[:, 0]], axis=1)
    margin = 4
    seen = (
        (depth > 1.0) & (length > 1e-6)
        & (pixels[:, 0] > margin) & (pixels[:, 0] < cam_model.WIDTH_PX - margin)
        & (pixels[:, 1] > margin) & (pixels[:, 1] < cam_model.HEIGHT_PX - margin)
    )
    return pixels, normals, seen


def search(white: np.ndarray, grass: np.ndarray, pixels: np.ndarray, normals: np.ndarray,
           prior_sigma: float, half: float = 26.0, threshold: float = 22.0, step: float = 0.5):
    """Offset along the normal from each predicted point to the centre of the nearest white stripe.

    Returns (offsets, found). A stripe counts only if it is clearly brighter than the grass beside it,
    narrow (the brightness has fallen away 8 px either side of its peak) and has grass on both sides.
    """
    offsets = np.arange(-half, half + 1e-6, step, dtype=np.float32)
    xs = pixels[:, 0:1] + offsets[None, :] * normals[:, 0:1]
    ys = pixels[:, 1:2] + offsets[None, :] * normals[:, 1:2]
    profile = _sample(white, xs, ys)
    excess = profile - np.percentile(profile, 30, axis=1, keepdims=True)
    prior = np.exp(-0.5 * (offsets / prior_sigma) ** 2)[None, :]
    rows = np.arange(len(pixels))
    peak_at = np.argmax(excess * prior, axis=1)
    peak = excess[rows, peak_at]

    window = int(round(5.0 / step))
    index = np.clip(peak_at[:, None] + np.arange(-window, window + 1)[None, :], 0, len(offsets) - 1)
    weight = np.clip(np.take_along_axis(excess, index, axis=1) - 0.3 * peak[:, None], 0.0, None)
    centre = (weight * offsets[index]).sum(axis=1) / np.maximum(weight.sum(axis=1), 1e-6)

    reach = int(round(8.0 / step))
    inside = (peak_at - reach >= 0) & (peak_at + reach < len(offsets))
    left = excess[rows, np.clip(peak_at - reach, 0, len(offsets) - 1)]
    right = excess[rows, np.clip(peak_at + reach, 0, len(offsets) - 1)]
    narrow = (left < 0.5 * peak) & (right < 0.5 * peak)

    at = pixels + centre[:, None] * normals
    side = 9.0
    green_a = _sample(grass, at[:, 0:1] + side * normals[:, 0:1], at[:, 1:2] + side * normals[:, 1:2],
                      cv2.INTER_NEAREST)[:, 0]
    green_b = _sample(grass, at[:, 0:1] - side * normals[:, 0:1], at[:, 1:2] - side * normals[:, 1:2],
                      cv2.INTER_NEAREST)[:, 0]
    found = (peak > threshold) & inside & narrow & (green_a > 0) & (green_b > 0)
    return centre, found


def fit(frames: list[dict], cams: list[np.ndarray], free: tuple[str, ...], shared: tuple[str, ...] = (),
        step: float = 0.5, sigmas: tuple[float, ...] = (14.0, 9.0, 6.0, 4.0, 3.0, 3.0),
        names: set[str] | None = None, verbose: bool = False):
    """Fit one or several frames.

    frames  each {"white": ..., "grass": ...}
    cams    a starting camera per frame
    free    parameters that vary per frame, e.g. ("pan", "tilt", "f")
    shared  parameters with one value for all frames, e.g. ("Cx", "Cy", "Cz")
    Returns (cameras, report per frame).
    """
    points, tangents, labels = pitch.samples(step, names)
    free_at = [cam_model.NAMES.index(n) for n in free]
    shared_at = [cam_model.NAMES.index(n) for n in shared]
    cams = [np.array(c, dtype=float) for c in cams]
    # The focal length is thousands of pixels and the angles are fractions of a radian: scale the unknowns.
    unit = np.array([1.0, 1.0, 1.0, 1e-3, 1e-3, 1e-3, 10.0, 1e-2])

    def pack() -> np.ndarray:
        values = [cams[0][i] / unit[i] for i in shared_at]
        for c in cams:
            values += [c[i] / unit[i] for i in free_at]
        return np.array(values)

    def unpack(vector: np.ndarray) -> list[np.ndarray]:
        result, at = [], len(shared_at)
        for c in cams:
            new = c.copy()
            for k, i in enumerate(shared_at):
                new[i] = vector[k] * unit[i]
            for i in free_at:
                new[i] = vector[at] * unit[i]
                at += 1
            result.append(new)
        return result

    report = [{} for _ in frames]
    for round_number, sigma in enumerate(sigmas):
        targets = []
        for frame, c in zip(frames, cams):
            pixels, normals, seen = predict(c, points, tangents)
            which = np.flatnonzero(seen)
            centre, found = search(frame["white"], frame["grass"], pixels[which], normals[which], sigma)
            which = which[found]
            targets.append((which, pixels[which] + centre[found][:, None] * normals[which], normals[which]))

        def residuals(vector: np.ndarray) -> np.ndarray:
            parts = []
            for c, (which, target, normals) in zip(unpack(vector), targets):
                projected, _ = cam_model.project(points[which], c)
                parts.append(((projected - target) * normals).sum(axis=1))
            return np.concatenate(parts) if parts else np.zeros(0)

        start = pack()
        if residuals(start).size < len(start) + 2:
            raise RuntimeError("too few line points found to fit the camera")
        solution = least_squares(residuals, start, loss="soft_l1", f_scale=1.0)
        cams = unpack(solution.x)
        for k, (c, (which, target, normals)) in enumerate(zip(cams, targets)):
            projected, _ = cam_model.project(points[which], c)
            distance = ((projected - target) * normals).sum(axis=1)
            good = np.abs(distance) < 3.0
            per_line = {}
            for name in np.unique(labels[which]):
                chosen = labels[which] == name
                per_line[str(name)] = (int(chosen.sum()), float(np.sqrt(np.mean(distance[chosen & good] ** 2)))
                                       if (chosen & good).any() else float("nan"))
            report[k] = {
                "points": int(len(which)),
                "inliers": int(good.sum()),
                "rms_px": float(np.sqrt(np.mean(distance[good] ** 2))) if good.any() else float("nan"),
                "per_line": per_line,
                "which": which,
                "target": target,
                "distance": distance,
            }
        if verbose:
            print(f"  round {round_number} (sigma {sigma:g}): " + "; ".join(
                f"{r['inliers']}/{r['points']} pts, rms {r['rms_px']:.2f} px" for r in report))
    return cams, report


def overlay(bgr: np.ndarray, c: np.ndarray, report: dict | None = None, step: float = 0.1) -> np.ndarray:
    """The frame with the fitted model drawn in magenta and the measured stripe centres in cyan."""
    canvas = bgr.copy()
    points, _, _ = pitch.samples(step)
    pixels, depth = cam_model.project(points, c)
    for (x, y), z in zip(pixels, depth):
        if z > 1.0 and 0 <= x < cam_model.WIDTH_PX and 0 <= y < cam_model.HEIGHT_PX:
            canvas[int(round(y)) % cam_model.HEIGHT_PX, int(round(x)) % cam_model.WIDTH_PX] = (255, 0, 255)
    if report and "target" in report:
        for x, y in report["target"]:
            cv2.circle(canvas, (int(round(x)), int(round(y))), 2, (255, 255, 0), -1)
    return canvas
