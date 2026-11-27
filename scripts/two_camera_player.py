"""Find a player's body in three dimensions from the two cameras.

Usage:
    python -I scripts/two_camera_player.py <main_cams.json> <main_player.json> <second_cams.json> <second_player.json>
                                           <two_camera.json> <out.json> [--point trunk|body] [--first R] [--last R]

<two_camera.json> comes from scripts/two_camera.py and says which moment of the main shot each replay frame shows.
For each replay frame the two lines of sight to the centre of the player's kit patch are crossed. The result is
his trunk's place over the grass and its height, with no assumption about how tall he is or how he is leaning.
The two cameras do not see exactly the same patch (an arm or another player covers different parts), so single
frames scatter by 10 to 20 cm; the gap between the two lines of sight shows it.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from analysis import two_view  # noqa: E402


def load_cams(path) -> dict[int, np.ndarray]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))["frames"]
    return {int(k): np.array(v["cam"], dtype=float) for k, v in data.items()}


def load_points(path, key: str) -> dict[int, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))["frames"]
    return {int(k): {"x": v[key][0], "y": v[key][1]} for k, v in data.items() if v.get("found")}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("main_cams")
    parser.add_argument("main_player")
    parser.add_argument("second_cams")
    parser.add_argument("second_player")
    parser.add_argument("times")
    parser.add_argument("out")
    parser.add_argument("--point", default="trunk", choices=["trunk", "body"])
    parser.add_argument("--first", type=float, default=-1e9)
    parser.add_argument("--last", type=float, default=1e9)
    parser.add_argument("--extend", type=int, default=0,
                        help="replay frames after the last timed one to add, two fiftieths each (true speed)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    main_cams, second_cams = load_cams(args.main_cams), load_cams(args.second_cams)
    main_points, second_points = load_points(args.main_player, args.point), load_points(args.second_player, args.point)
    times = {int(k): float(v) for k, v in json.loads(Path(args.times).read_text(encoding="utf-8"))["times"].items()}
    for extra in range(1, args.extend + 1):  # after the ball is gathered the replay runs at true speed
        times[max(times) + 1] = times[max(times)] + 2.0

    rows = {}
    if not args.quiet:
        print("replay  main    t(s)     X      Y      Z     gap")
    for number in sorted(times):
        at = times[number]
        if not (args.first <= at <= args.last) or number not in second_points or number not in second_cams:
            continue
        pixel = two_view.blend_pixel(main_points, at)
        if pixel is None or int(np.floor(at)) not in main_cams:
            continue
        o1, d1 = two_view.ray(two_view.blend_cams(main_cams, at), pixel)
        o2, d2 = two_view.ray(second_cams[number], [second_points[number]["x"], second_points[number]["y"]])
        point, gap, _, _ = two_view.meet(o1, d1, o2, d2)
        rows[number] = {"main_frame": at, "t": at / 50.0, "pos": [float(c) for c in point], "gap": gap}
        if not args.quiet:
            print(f"{number:5d}  {at:6.1f}  {at / 50.0:6.3f}  {point[0]:6.2f} {point[1]:6.2f} {point[2]:5.2f}  {gap:5.2f}")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({"point": args.point, "frames": {str(k): v for k, v in rows.items()}}, indent=0),
                              encoding="utf-8")
    print(f"{len(rows)} frames written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
