"""One thing seen by two cameras at the same instant: where their two lines of sight meet.

A single camera gives a line from its lens through the pixel. Two such lines from different places cross (nearly)
at the thing itself, wherever it is, in the air or on the grass. How far the two lines miss each other says how
well the two cameras agree.
"""
from __future__ import annotations

import numpy as np

from analysis import camera


def ray(cam: np.ndarray, pixel) -> tuple[np.ndarray, np.ndarray]:
    """The line of sight through a pixel: the camera's position and a unit direction."""
    ground = camera.backproject([pixel], cam, 0.0)[0]
    direction = ground - cam[:3]
    return cam[:3].copy(), direction / np.linalg.norm(direction)


def meet(origin_a, direction_a, origin_b, direction_b) -> tuple[np.ndarray, float, np.ndarray, np.ndarray]:
    """The point midway between two lines where they pass closest, the gap between them there, and the point on
    each line."""
    w = origin_a - origin_b
    a, b, c = direction_a @ direction_a, direction_a @ direction_b, direction_b @ direction_b
    d, e = direction_a @ w, direction_b @ w
    denominator = a * c - b * b
    s = (b * e - c * d) / denominator
    t = (a * e - b * d) / denominator
    on_a, on_b = origin_a + s * direction_a, origin_b + t * direction_b
    return 0.5 * (on_a + on_b), float(np.linalg.norm(on_a - on_b)), on_a, on_b


def blend_cams(cams: dict[int, np.ndarray], frame: float) -> np.ndarray:
    """The camera at a fractional frame number, between the two fitted frames either side."""
    low = int(np.floor(frame))
    if frame == low or low + 1 not in cams:
        return cams[low]
    w = frame - low
    return (1 - w) * cams[low] + w * cams[low + 1]


def blend_pixel(track: dict[int, dict], frame: float):
    """A tracked point's pixel at a fractional frame number, or None if either neighbour is missing."""
    low = int(np.floor(frame))
    if frame == low:
        row = track.get(low)
        return None if row is None else np.array([row["x"], row["y"]])
    a, b = track.get(low), track.get(low + 1)
    if a is None or b is None:
        return None
    w = frame - low
    return np.array([(1 - w) * a["x"] + w * b["x"], (1 - w) * a["y"] + w * b["y"]])
