"""Camera pan per frame from three separate background windows (phase correlation), and the ball's motion
against each: the turn must show the same way whichever window measures the pan.
Usage: python pan_check.py <frames_dir> <ball.json> <first> <last>"""
import json, sys
import cv2
import numpy as np
fd, bj, first, last = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
ball = json.load(open(bj))
wins = {"top-left": (0, 200, 0, 640), "top-mid": (0, 200, 640, 1280), "top-right": (0, 200, 1280, 1920)}
def load(n):
    return cv2.imread(f"{fd}/f_{n:06d}.png", cv2.IMREAD_GRAYSCALE).astype(np.float32)
prev = load(first)
hann = {k: cv2.createHanningWindow((x1 - x0, y1 - y0), cv2.CV_32F) for k, (y0, y1, x0, x1) in wins.items()}
print("frame  " + "  ".join(f"{k:>14s}" for k in wins) + "   ball_dx  rel(each)")
for n in range(first + 1, last + 1):
    cur = load(n)
    shifts = []
    for k, (y0, y1, x0, x1) in wins.items():
        (dx, dy), r = cv2.phaseCorrelate(prev[y0:y1, x0:x1], cur[y0:y1, x0:x1], hann[k])
        shifts.append((dx, r))
    a, b = ball.get(str(n - 1), {}), ball.get(str(n), {})
    bdx = b["x"] - a["x"] if a.get("found") and b.get("found") else float("nan")
    print(f"{n:5d}  " + "  ".join(f"{dx:8.1f} ({r:.2f})" for dx, r in shifts) + f"   {bdx:7.1f}  " + " ".join(f"{bdx - dx:6.1f}" for dx, _ in shifts))
    prev = cur
