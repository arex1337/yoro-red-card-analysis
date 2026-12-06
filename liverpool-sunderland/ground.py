"""Anfield's pitch for this clip: analysis/pitch.py with its end markings turned to the right-hand goal.

The first video measured the left-hand goal (X near 0). Liverpool attack the right-hand goal in this clip, so its
markings sit at X near pitch.LENGTH. `install()` replaces pitch.segments, pitch.arcs and pitch.landmarks with the
same figures mirrored about the halfway line (X -> LENGTH - X), keeping the first video's axes: X from the left goal
line, Y positive away from the main camera, Z up. The touchlines, the halfway line and the centre circle are
unchanged. The cameras in data/cams.json were fitted with exactly this model. Nothing in analysis/ is edited.
"""
from __future__ import annotations

import math

from analysis import pitch

END_NAMES = {"goal_line", "pen_front", "pen_far", "pen_near", "six_front", "six_far", "six_near"}
_LEFT = {}


def _segments():
    result = {}
    for name, ((x0, y0), (x1, y1)) in _LEFT["segments"]().items():
        result[name] = ((pitch.LENGTH - x0, y0), (pitch.LENGTH - x1, y1)) if name in END_NAMES else ((x0, y0), (x1, y1))
    return result


def _arcs():
    result = {}
    for name, (cx, cy, radius, a0, a1) in _LEFT["arcs"]().items():
        result[name] = (pitch.LENGTH - cx, cy, radius, math.pi - a1, math.pi - a0) if name == "pen_arc" else (cx, cy, radius, a0, a1)
    return result


def _landmarks():
    result = {}
    for name, (x, y) in _LEFT["landmarks"]().items():
        result[name] = (x, y) if name.startswith(("halfway", "centre", "circle")) else (pitch.LENGTH - x, y)
    return result


def install() -> None:
    """Turn the shared pitch model to this clip's end, once, for the life of this process."""
    if _LEFT:
        return
    _LEFT.update(segments=pitch.segments, arcs=pitch.arcs, landmarks=pitch.landmarks)
    pitch.segments, pitch.arcs, pitch.landmarks = _segments, _arcs, _landmarks
