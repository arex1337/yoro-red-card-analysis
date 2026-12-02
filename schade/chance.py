"""The goal as seen from the ball: distances, the angle the goal mouth fills, where the goalkeeper stands in it, and
how far the ball's heading points away from the goal.
Usage: python chance.py <label:ballX:ballY:heading_deg:keeperX:keeperY> [...]
Posts' inner edges at Y = +-3.66 on the goal line X = 0 (Y positive towards the main camera, the near post +3.66)."""
import math
import sys

NEAR, FAR = (0.0, 3.66), (0.0, -3.66)


def bearing(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 360.0


def diff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


print("label        ball(X,Y)       d_centre d_nearpost  goal_angle  near_post|keeper|far_post (deg)  keeper: gap_near gap_far  heading_off_goal")
for spec in sys.argv[1:]:
    label, *v = spec.split(":")
    bx, by, head, kx, ky = (float(x) for x in v)
    b = (bx, by)
    a_near, a_far, a_keep, a_ctr = bearing(b, NEAR), bearing(b, FAR), bearing(b, (kx, ky)), bearing(b, (0.0, 0.0))
    goal = abs(diff(a_far, a_near))
    gap_near = diff(a_keep, a_near)   # positive: keeper is inside the near post as seen from the ball
    gap_far = diff(a_far, a_keep)
    print(f"{label:10s} ({bx:5.2f},{by:5.2f})   {math.hypot(bx, by):6.2f}   {math.hypot(bx - NEAR[0], by - NEAR[1]):6.2f}     "
          f"{goal:6.1f}      {a_near:6.1f} | {a_keep:6.1f} | {a_far:6.1f}            {gap_near:6.1f}  {gap_far:6.1f}"
          f"        {diff(head, a_ctr):6.1f} (to centre {a_ctr:5.1f})")
