"""When Schade's fall begins on the main camera: the height of the top of his navy kit and hair, and of the United
15's red shirt, frame by frame.

The top navy row in a window round the two players is Schade's head (his socks are white; the 15's black socks are
low down and never the top row). The top red row is the 15's shoulders or collar. Each top pixel is turned into a
height above the ground at one fixed ground point, from the camera model: the image row of that point at 0 m and at
2 m, and a straight line between them. A ground point a metre off moves every height by about 0.25 m, the same in
every frame, so the heights are good for when they change, not for their exact value.
Usage: python -I fall_main.py <repo> <cams.json> <frames_dir> <first> <last> <x0> <y0> <x1> <y1> <groundX> <groundY>"""
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import camera  # noqa: E402
from schade import ground  # noqa: E402

cams = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["frames"]
frames_dir = Path(sys.argv[3])
first, last = int(sys.argv[4]), int(sys.argv[5])
x0, y0, x1, y1 = (int(v) for v in sys.argv[6:10])
gx, gy = float(sys.argv[10]), float(sys.argv[11])


def red(bgr):
    b, g, r = (bgr[:, :, i].astype(np.int16) for i in range(3))
    return ((r > 110) & (r > 1.6 * g) & (r > 1.6 * b)).astype(np.uint8)


def top_row(mask, min_px=2):
    rows = np.where(mask.sum(axis=1) >= min_px)[0]
    return int(rows[0]) if len(rows) else None


print("frame  navy_top_px height_m  navy_area  navy_centre(x,y)   red_top_px height_m   ground_row  px_per_m")
for n in range(first, last + 1):
    bgr = cv2.imread(str(frames_dir / f"f_{n:06d}.png"))[y0:y1, x0:x1]
    cam = np.array(cams[str(n)]["cam"], dtype=float)
    px, _ = camera.project(np.array([[gx, gy, 0.0], [gx, gy, 2.0]]), cam)
    g0, g2 = px[0][1], px[1][1]
    per_m = (g0 - g2) / 2.0
    navy = ground._navy(bgr)
    navy = cv2.morphologyEx(navy, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    rd = red(bgr)
    rd = cv2.morphologyEx(rd, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    nt, rt = top_row(navy), top_row(rd)
    ys, xs = np.nonzero(navy)
    cen = f"({xs.mean() + x0:6.1f},{ys.mean() + y0:6.1f})" if len(xs) else "      -       "
    nt_s = f"{nt + y0:5d}   {(g0 - (nt + y0)) / per_m:5.2f}" if nt is not None else "    -       - "
    rt_s = f"{rt + y0:5d}   {(g0 - (rt + y0)) / per_m:5.2f}" if rt is not None else "    -       - "
    print(f"{n}   {nt_s}     {int(navy.sum()):5d}   {cen}     {rt_s}      {g0:6.1f}   {per_m:5.1f}")
