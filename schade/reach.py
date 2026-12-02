"""How much of the goal a set goalkeeper leaves open, from where the ball was at each moment Schade might have touched
it next.

For each listed frame: the ball's ground point from the main-camera track, and the goalkeeper's place, interpolated
between measured frames and held after the last. Every shot along the ground from the ball to a point of the scoring
width (ball centre within Y = +-3.55 on the goal line, so the whole ball is in) is a straight line; the keeper's
distance to that line, from the point of his body nearest it, is what he must cover to stop it. The script prints:
the goal's angle from the ball; the largest of those distances (the hardest shot, and whether it is the near or the
far side); how far the ball travels before it passes the keeper on that shot, and the time at three shot speeds; and
the angle of goal more than r from the keeper, for three reaches r. A lofted shot is ignored: from a few metres out it
cannot clear a keeper's raised arms and still come down under the bar.
Usage: python -I reach.py <ball_track.json> <keeper frame:X:Y,...> <first> <last> <step>"""
import json
import math
import sys

import numpy as np

ball = json.load(open(sys.argv[1]))
keeper = sorted((int(f), float(x), float(y)) for f, x, y in (k.split(":") for k in sys.argv[2].split(",")))
first, last, step = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
HALF = 3.55
SPEEDS = (15.0, 20.0, 25.0)
REACH = (0.75, 1.0, 1.5)
targets = np.stack([np.zeros(711), np.linspace(-HALF, HALF, 711)], axis=1)


def keeper_at(n):
    if n <= keeper[0][0]:
        return np.array(keeper[0][1:])
    for (f0, x0, y0), (f1, x1, y1) in zip(keeper, keeper[1:]):
        if n <= f1:
            a = (n - f0) / (f1 - f0)
            return np.array([x0 + a * (x1 - x0), y0 + a * (y1 - y0)])
    return np.array(keeper[-1][1:])


print("frame  ball (X,Y)     to centre  goal angle  keeper (X,Y)   hardest shot: keeper to line, side, ball travel"
      " to keeper, time at " + "/".join(f"{v:.0f}" for v in SPEEDS) + " m/s   open angle beyond r = "
      + "/".join(f"{r}" for r in REACH) + " m")
for n in range(first, last + 1, step):
    b = np.array(ball[str(n)]["ground"][:2])
    k = keeper_at(n)
    d = targets - b
    length = np.linalg.norm(d, axis=1)
    u = d / length[:, None]
    along = np.clip(((k - b) * u).sum(axis=1), 0.0, length)
    foot = b + u * along[:, None]
    dist = np.linalg.norm(foot - k, axis=1)
    bearings = np.arctan2(d[:, 1], d[:, 0])
    goal = math.degrees(abs(bearings[-1] - bearings[0]))
    i = int(np.argmax(dist))
    side = "near" if targets[i, 1] > 0 else "far"
    times = "/".join(f"{along[i] / v:.2f}" for v in SPEEDS)
    width = np.abs(np.gradient(bearings))
    opens = "/".join(f"{math.degrees(width[dist > r].sum()):4.1f}" for r in REACH)
    print(f"{n}  ({b[0]:5.2f},{b[1]:5.2f})   {np.hypot(*b):5.2f}      {goal:5.1f}     ({k[0]:4.2f},{k[1]:4.2f})"
          f"      {dist[i]:4.2f} m  {side:4s}  {along[i]:4.2f} m   {times} s          {opens} deg")
