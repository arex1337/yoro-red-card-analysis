"""Print the ball's apparent ground track frame by frame: place, step, speed and heading, and the change of step.

A bounce or a touch shows as a sudden change of the step (a kink). Between kinks the ball rolls or flies.
The place is where the line of sight meets the plane at ball-radius height, so a ball in the air shows
further from the camera than it is.

Usage:
    python -I schade/kinks.py <first> <last> <track.json> [<track.json> ...]
Later files fill frames the earlier ones lack.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

first, last = int(sys.argv[1]), int(sys.argv[2])
rows: dict[int, dict] = {}
for name in sys.argv[3:]:
    for key, value in json.loads(Path(name).read_text(encoding="utf-8")).items():
        if value.get("found") and int(key) not in rows:
            rows[int(key)] = value
print("frame  t(s)     px      py    area    X(m)   Y(m)   step(m)  speed(m/s) heading(deg)  |kink|(m)")
for n in range(first, last + 1):
    if n not in rows:
        print(f"{n:6d}  missing")
        continue
    r = rows[n]
    line = f"{n:6d} {n / 50:7.2f} {r['x']:7.1f} {r['y']:7.1f} {r['area']:5d}  {r['ground'][0]:6.2f} {r['ground'][1]:6.2f}"
    if n - 1 in rows:
        d1 = np.array(r["ground"]) - np.array(rows[n - 1]["ground"])
        heading = math.degrees(math.atan2(d1[1], d1[0])) % 360.0
        line += f"   {np.linalg.norm(d1):6.3f}   {50 * np.linalg.norm(d1):7.2f}     {heading:7.1f}"
        if n + 1 in rows:
            d2 = np.array(rows[n + 1]["ground"]) - np.array(r["ground"])
            line += f"      {np.linalg.norm(d2 - d1):6.3f}"
    print(line)
