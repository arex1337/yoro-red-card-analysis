"""The club camera's ball held still against the far crowd: its place in one reference frame's pixels through the
whip pan, which `schade/stills.py` draws as the ball's path at Schade's touch.

Usage, from the repository root:
    python -I schade/club_path.py <frames_dir> <ball.json> <first> <last> <ref> <out.json>

The camera's step from frame to frame comes from three strips of crowd along the top of the picture, by phase
correlation; a strip whose sideways step is more than 20 px from the last frame's is left out, so that an arm or a
graphic crossing it does not count (`schade/stab_crops.py` holds crops still the same way). The steps are chained
from the reference frame both ways, and each frame's ball (found by `schade/pitch_ball.py`) is moved back by its
frame's offset. The published path, `schade/data/tracks/club_path_743.json`, is
    python -I schade/club_path.py frames/schade_pitch schade/data/tracks/pitch_ball_640.json 725 760 743 <out.json>
"""
import json
import sys

import cv2
import numpy as np

STRIPS = ((0, 200, 0, 640), (0, 200, 640, 1280), (0, 200, 1280, 1920))   # rows, then columns, of each crowd strip


def main() -> int:
    frames_dir, ball = sys.argv[1], json.load(open(sys.argv[2]))
    lo, hi, ref = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])

    def gray(n):
        return cv2.imread(f"{frames_dir}/f_{n:06d}.png", cv2.IMREAD_GRAYSCALE).astype(np.float32)

    hann = [cv2.createHanningWindow((c1 - c0, r1 - r0), cv2.CV_32F) for r0, r1, c0, c1 in STRIPS]
    step, prev, last_dx = {}, gray(lo), None
    for n in range(lo + 1, hi + 1):
        cur = gray(n)
        shifts = [cv2.phaseCorrelate(prev[r0:r1, c0:c1], cur[r0:r1, c0:c1], h)[0] for (r0, r1, c0, c1), h in zip(STRIPS, hann)]
        kept = [s for s in shifts if last_dx is None or abs(s[0] - last_dx) <= 20] or shifts
        step[n] = (float(np.median([s[0] for s in kept])), float(np.median([s[1] for s in kept])))
        last_dx, prev = step[n][0], cur
    off = {ref: (0.0, 0.0)}
    for n in range(ref + 1, hi + 1):
        off[n] = (off[n - 1][0] + step[n][0], off[n - 1][1] + step[n][1])
    for n in range(ref - 1, lo - 1, -1):
        off[n] = (off[n + 1][0] - step[n + 1][0], off[n + 1][1] - step[n + 1][1])
    out = {}
    for n in range(lo, hi + 1):
        b = ball.get(str(n))
        if b and b.get("found"):
            x, y = b["x"] - off[n][0], b["y"] - off[n][1]
            out[n] = {"x": x, "y": y, "d": b["diameter"], "off": off[n], "raw": (b["x"], b["y"])}
            print(n, f"ball in {ref}'s pixels ({x:7.1f}, {y:6.1f})  diameter {b['diameter']:5.1f}  "
                     f"raw ({b['x']:6.1f}, {b['y']:6.1f})  offset ({off[n][0]:7.1f}, {off[n][1]:5.1f})")
    json.dump({"ref": ref, "frames": out}, open(sys.argv[6], "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
