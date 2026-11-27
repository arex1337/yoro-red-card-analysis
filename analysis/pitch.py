"""The pitch as Law 1 fixes it, in metres.

Axes: X runs from the back edge of the goal line Liverpool attack (the left goal on screen) towards the
halfway line; Y runs across the pitch, 0 at the centre of that goal, positive away from the main camera;
Z is up.

Law 1 measures every figure to the OUTSIDE of its lines ("the lines are part of the area they enclose"),
the penalty mark to its centre, and the goal between the insides of the posts. A painted line's centre
therefore sits half a line width inside the figure it bounds. LINE is the assumed line width: the Law's
maximum of 12 cm, which is also the width the goal line must share with the posts.
"""
from __future__ import annotations

import math

import numpy as np

LINE = 0.12
LENGTH = 101.0  # Anfield, between the outside edges of the goal lines
WIDTH = 68.0
GOAL_HALF = 3.66  # half of the 7.32 m between the insides of the posts
GOAL_HEIGHT = 2.44  # ground to the underside of the crossbar
PEN_DEPTH = 16.5
PEN_HALF = GOAL_HALF + 16.5  # 20.16
SIX_DEPTH = 5.5
SIX_HALF = GOAL_HALF + 5.5  # 9.16
PEN_MARK = 11.0
CIRCLE_R = 9.15
BALL_RADIUS = 0.11  # a size 5 ball is 68 to 70 cm round

_H = LINE / 2.0
_HW = WIDTH / 2.0


def segments() -> dict[str, tuple[tuple[float, float], tuple[float, float]]]:
    """Centre lines of the straight markings at the attacked end, plus the halfway line."""
    pen_x, pen_y = PEN_DEPTH - _H, PEN_HALF - _H
    six_x, six_y = SIX_DEPTH - _H, SIX_HALF - _H
    return {
        "goal_line": ((_H, -(_HW - _H)), (_H, _HW - _H)),
        "touch_far": ((_H, _HW - _H), (LENGTH - _H, _HW - _H)),
        "touch_near": ((_H, -(_HW - _H)), (LENGTH - _H, -(_HW - _H))),
        "pen_front": ((pen_x, -pen_y), (pen_x, pen_y)),
        "pen_far": ((_H, pen_y), (pen_x, pen_y)),
        "pen_near": ((_H, -pen_y), (pen_x, -pen_y)),
        "six_front": ((six_x, -six_y), (six_x, six_y)),
        "six_far": ((_H, six_y), (six_x, six_y)),
        "six_near": ((_H, -six_y), (six_x, -six_y)),
        "halfway": ((LENGTH / 2.0, -(_HW - _H)), (LENGTH / 2.0, _HW - _H)),
    }


def arcs() -> dict[str, tuple[float, float, float, float, float]]:
    """Circular markings as (centre X, centre Y, centre-line radius, start angle, end angle), radians."""
    radius = CIRCLE_R - _H
    half_angle = math.acos((PEN_DEPTH - PEN_MARK) / radius)  # where the arc meets the penalty-area line
    return {
        "pen_arc": (PEN_MARK, 0.0, radius, -half_angle, half_angle),
        "centre_circle": (LENGTH / 2.0, 0.0, radius, -math.pi, math.pi),
    }


def samples(step: float = 0.5, names: set[str] | None = None):
    """Points along every marking, about `step` metres apart.

    Returns (points (N, 3), unit tangents (N, 3), name of the marking for each point).
    """
    points, tangents, labels = [], [], []
    for name, ((x0, y0), (x1, y1)) in segments().items():
        if names is not None and name not in names:
            continue
        length = math.hypot(x1 - x0, y1 - y0)
        count = max(2, int(round(length / step)) + 1)
        for t in np.linspace(0.0, 1.0, count):
            points.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0), 0.0))
            tangents.append(((x1 - x0) / length, (y1 - y0) / length, 0.0))
            labels.append(name)
    for name, (cx, cy, radius, a0, a1) in arcs().items():
        if names is not None and name not in names:
            continue
        count = max(3, int(round(radius * (a1 - a0) / step)) + 1)
        for a in np.linspace(a0, a1, count):
            points.append((cx + radius * math.cos(a), cy + radius * math.sin(a), 0.0))
            tangents.append((-math.sin(a), math.cos(a), 0.0))
            labels.append(name)
    return np.array(points), np.array(tangents), np.array(labels)


def landmarks() -> dict[str, tuple[float, float]]:
    """Named points on the outside corners of the figures, for a first rough fit by hand."""
    arc_half = math.sqrt(CIRCLE_R**2 - (PEN_DEPTH - PEN_MARK) ** 2)  # 7.31 m
    return {
        "pen_far_corner": (PEN_DEPTH, PEN_HALF),
        "pen_near_corner": (PEN_DEPTH, -PEN_HALF),
        "pen_far_goal_line": (0.0, PEN_HALF),
        "pen_near_goal_line": (0.0, -PEN_HALF),
        "six_far_corner": (SIX_DEPTH, SIX_HALF),
        "six_near_corner": (SIX_DEPTH, -SIX_HALF),
        "six_far_goal_line": (0.0, SIX_HALF),
        "six_near_goal_line": (0.0, -SIX_HALF),
        "pen_mark": (PEN_MARK, 0.0),
        "arc_far": (PEN_DEPTH, arc_half),
        "arc_near": (PEN_DEPTH, -arc_half),
        "arc_top": (PEN_MARK + CIRCLE_R, 0.0),
        "corner_far": (0.0, _HW),
        "corner_near": (0.0, -_HW),
        "post_far": (0.0, GOAL_HALF),
        "post_near": (0.0, -GOAL_HALF),
        "halfway_far": (LENGTH / 2.0, _HW),
        "halfway_near": (LENGTH / 2.0, -_HW),
        "centre_mark": (LENGTH / 2.0, 0.0),
        "circle_goal_side": (LENGTH / 2.0 - CIRCLE_R, 0.0),
        "circle_far": (LENGTH / 2.0, CIRCLE_R),
        "circle_near": (LENGTH / 2.0, -CIRCLE_R),
    }
