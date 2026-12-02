"""Old Trafford and the Brentford FC clip: what differs from the first video's pitch and pictures.

The goal Brentford attacked in the second half is on the RIGHT of the main camera's picture, where the first
video's was on the left. The pitch frame is the first video's turned half a turn about the vertical, so that
it stays right-handed:

    X  from the back edge of the attacked goal line towards halfway;
    Y  across the pitch, 0 at the centre of the goal, POSITIVE TOWARDS THE MAIN CAMERA;
    Z  up.

`analysis.pitch` is symmetric in Y, so its figures serve unchanged; only its words flip. Its "far" side is
this incident's near side (the main camera's), and its "near" is this incident's far side. `landmarks()` below
gives the points under this incident's names. The per-marking reports of `analysis.lines.fit` keep the module's
names: there, "pen_far" is the penalty area's side line nearer the main camera.
"""
from __future__ import annotations

import numpy as np

from analysis import figure, lines, pitch

# Old Trafford, between the outside edges of the lines: 105 x 68 m on the Premier League's stadium page
# (https://www.premierleague.com/clubs/12/Man-Utd/stadium). The fit leans on the Law's markings at the attacked
# end, which do not depend on it.
LENGTH = 105.0
WIDTH = 68.0

# Broadcast graphics that hide the pitch in Brentford FC's clip: the score bug with its clock box,
# and the "Premier League 2026/27" watermark (x0, y0, x1, y1).
GRAPHICS = ((90, 60, 480, 150), (1655, 950, 1835, 1012))

# Old Trafford's grass in OpenCV's 8-bit Lab (a and b after subtracting 128), measured on main-camera frames
# 26100, 26150 and 26200: a -23 to -19 and b 46 to 58 from the 5th to the 95th percentile. Its two mown tones
# differ in lightness more than in colour, so the two ends of the colour axis span that range.
GRASS_DARK = np.array([-22.0, 57.0])
GRASS_LIGHT = np.array([-19.5, 46.0])


def _navy(bgr: np.ndarray) -> np.ndarray:
    """Brentford's away kit (navy shirt and shorts): dark and nearly grey, where the grass has almost no blue.

    The United 15's black socks pass this test too, so his trunk is told apart by size and place, not colour."""
    b, g, r = (bgr[:, :, i].astype(np.int16) for i in range(3))
    darkest = np.maximum(np.maximum(b, g), r)
    return ((b > 25) & (darkest < 95) & (g - b < 25) & (r - b < 30)).astype(np.uint8)


def kit_mask(bgr: np.ndarray, kit: str, markings: np.ndarray) -> np.ndarray:
    """`analysis.figure.kit_mask` with Brentford's navy added."""
    if kit == "navy":
        return _navy(bgr)
    return _module_kit_mask(bgr, kit, markings)


_module_kit_mask = figure.kit_mask


def _flip(name: str) -> str:
    if "far" in name:
        return name.replace("far", "near")
    if "near" in name:
        return name.replace("near", "far")
    return name


def landmarks() -> dict[str, tuple[float, float]]:
    """`analysis.pitch.landmarks()` with this incident's names: "near" is the main camera's side (+Y)."""
    return {_flip(name): xy for name, xy in _module_landmarks().items()}


_module_landmarks = pitch.landmarks


def install() -> None:
    """Set the shared modules for this ground and clip, for the life of this process."""
    if WIDTH != pitch.WIDTH:
        raise ValueError("the pitch module fixes its half width at import; change it there first")
    pitch.LENGTH = LENGTH
    lines.GRAPHICS = GRAPHICS
    pitch.landmarks = landmarks
    figure.GRASS_DARK, figure.GRASS_LIGHT = GRASS_DARK, GRASS_LIGHT
    figure.kit_mask = kit_mask
