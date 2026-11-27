"""Write a follow file for crop_sheet.py from way-points on the pitch.

Usage:
    python -I tools/follow_world.py <frames_dir> <cams.json> <out.json> --points "256:22.3,9.5,0.9;290:19.0,5.0,0.9"

Each way-point is frame:X,Y,Z in pitch metres. Between way-points the place is interpolated in a straight line, and
each frame's place is turned into picture coordinates with that frame's camera, so the window stays on one spot of
the pitch (or travels with a player) whatever the camera does.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from analysis.shot import Shot  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("cams")
    parser.add_argument("out")
    parser.add_argument("--points", required=True)
    args = parser.parse_args()

    shot = Shot(args.frames_dir, args.cams)
    way = []
    for part in args.points.split(";"):
        frame, place = part.split(":")
        way.append((int(frame), [float(v) for v in place.split(",")]))
    way.sort()
    frames = np.array([w[0] for w in way], dtype=float)
    places = np.array([w[1] for w in way], dtype=float)
    follow = {}
    for number in range(int(frames[0]), int(frames[-1]) + 1):
        if number not in shot.cams:
            continue
        place = [float(np.interp(number, frames, places[:, i])) for i in range(3)]
        x, y = shot.pixels(number, [place])[0]
        follow[str(number)] = [float(x), float(y)]
    Path(args.out).write_text(json.dumps(follow), encoding="utf-8")
    print(len(follow), "frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
