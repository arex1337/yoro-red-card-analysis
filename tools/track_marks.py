"""Write the follow and marks files that crop_sheet.py reads, from a player track (and its steps, if given).

Usage:
    python -I tools/track_marks.py <player_track.json> <out_prefix> [steps.json]
Writes <out_prefix>_follow.json (the window centre per frame) and <out_prefix>_marks.json: the trunk centre as a
magenta cross, every low point as a cyan ring, and a low point that belongs to a planted foot as a yellow diamond.
"""
import json
import sys
from pathlib import Path

track = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["frames"]
steps = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")) if len(sys.argv) > 3 else []
planted: dict[str, list] = {}
for step in steps:
    for number, pixel in zip(step["frames"], step["pixels"]):
        planted.setdefault(str(number), []).append(pixel)
follow, marks = {}, {}
for number, row in track.items():
    if not row["found"]:
        continue
    box = row["box"]
    follow[number] = [box[0] + box[2] / 2, box[1] + box[3] / 2 + 28]
    marks[number] = [[row["trunk"][0], row["trunk"][1], 0]]
    marks[number] += [[foot["x"], foot["y"], 1] for foot in row["feet"]]
    marks[number] += [[x, y, 2] for x, y in planted.get(number, [])]
Path(sys.argv[2] + "_follow.json").write_text(json.dumps(follow), encoding="utf-8")
Path(sys.argv[2] + "_marks.json").write_text(json.dumps(marks), encoding="utf-8")
print(len(follow), "frames")
