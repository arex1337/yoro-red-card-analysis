"""Find the ball in three dimensions from two cameras that filmed the same moment.

Usage:
    python -I scripts/two_camera.py <main_frames> <main_cams.json> <main_ball.json>
                                    <second_frames> <second_cams.json> <second_ball.json> <out.json>
                                    --anchors 4928.54:180.0,4956.74:236.5 --real-time-until 4970
                                    --fit data/tracks/ball_3d.json [--last 5021]

The second camera's replay has no clock of its own, so its frames are first placed on the main shot's clock:
  1. While the replay runs at true speed, one of its frames (25 a second) is two frames of the main shot (50 a
     second). --anchors are the same bounces of the ball seen in both, "replay frame:main frame"; they fix the
     offset.
  2. After --real-time-until the replay is slowed. Its source still has 50 pictures a second, so from one replay
     frame to the next the source moves on by a whole number of fiftieths: one or two. Which, is found from the two
     lines of sight themselves: at the right moment the main camera's line to the ball and the replay's line to
     the ball cross; a fiftieth too early or late they miss by 10 to 30 cm, because the ball has moved. The
     sequence of ones and twos with the smallest total miss is found exactly (dynamic programming). Nothing here
     uses the rebuilt path of the ball, only its two pixel tracks.
Then, frame by frame, the two lines of sight are crossed (analysis/two_view.py). --fit adds the one-camera path
beside the result for comparison.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from analysis import two_view  # noqa: E402
from analysis.shot import Shot  # noqa: E402


def load_track(path) -> dict[int, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    data = data.get("frames", data)
    return {int(k): v for k, v in data.items() if v.get("found")}


def clock(track, second_shot, main_ball, main_shot, anchors, real_time_until: int, last: int) -> dict[int, float]:
    """Main-shot frame number of every second-camera frame."""
    offsets = [main - 2.0 * second for second, main in anchors]
    offset = float(np.mean(offsets))
    print(f"offset from {len(anchors)} bounces: main frame = 2 x replay frame {offset:+.2f} "
          f"(the anchors differ by {np.ptp(offsets):.2f}); rounded to a whole frame for the slowed part")
    times = {n: 2.0 * n + offset for n in sorted(track) if n <= real_time_until}
    slowed = [n for n in sorted(track) if real_time_until < n <= last]
    if not slowed:
        return times
    start = int(round(times[real_time_until]))
    big = 1e12
    main_rays = {r: two_view.ray(main_shot.cam(r), [main_ball[r]["x"], main_ball[r]["y"]])
                 for r in range(start + 1, start + 2 * len(slowed) + 1) if r in main_ball and r in main_shot.cams}

    def miss(n: int, r: int) -> float:
        """How far the two lines of sight miss each other, against 3 cm of measuring error, squared."""
        if r not in main_rays:
            return big
        o2, d2 = two_view.ray(second_shot.cam(n), [track[n]["x"], track[n]["y"]])
        return min((two_view.meet(*main_rays[r], o2, d2)[1] / 0.03) ** 2, 25.0)

    def moved(n: int) -> np.ndarray:
        return np.array(track[n]["ground"]) - np.array(track[n - 1]["ground"])

    def jerk(n: int, step: int, step_before: int) -> float:
        """The ball covers the same ground per fiftieth from one replay frame to the next, except where it is
        struck or bounces (so the penalty is capped)."""
        change = moved(n) / step - moved(n - 1) / step_before
        return min(float(change @ change) / 0.03 ** 2, 9.0)

    # state: (main frame, the step that led to it); the frame before the slowed part was reached by a step of 2
    cost = {(start, 2): 0.0}
    back: list[dict] = []
    for n in slowed:
        new, came = {}, {}
        for (before, step_before), so_far in cost.items():
            for step in (1, 2):
                r = before + step
                total = so_far + miss(n, r) + jerk(n, step, step_before)
                if total < big and total < new.get((r, step), big):
                    new[(r, step)], came[(r, step)] = total, (before, step_before)
        if not new:
            print(f"the main camera's ball track ends before replay frame {n}; the slowed part stops there")
            slowed = slowed[:slowed.index(n)]
            break
        cost = new
        back.append(came)
    state = min(cost, key=cost.get)
    path = []
    for came in reversed(back):
        path.append(state)
        state = came[state]
    path.reverse()
    for n, (r, _) in zip(slowed, path):
        times[n] = float(r)
    print(f"slowed part: {len(slowed)} replay frames, main frames {path[0][0]} to {path[-1][0]}")
    print("slowed part, fiftieths per replay frame:", "".join(str(step) for _, step in path))
    return times


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("main_frames")
    parser.add_argument("main_cams")
    parser.add_argument("main_ball")
    parser.add_argument("second_frames")
    parser.add_argument("second_cams")
    parser.add_argument("second_ball")
    parser.add_argument("out")
    parser.add_argument("--anchors", required=True)
    parser.add_argument("--real-time-until", type=int, required=True)
    parser.add_argument("--last", type=int, default=10 ** 9)
    parser.add_argument("--fit", default=None, help="the one-camera fit of the ball's path")
    args = parser.parse_args()

    main_shot, second_shot = Shot(args.main_frames, args.main_cams), Shot(args.second_frames, args.second_cams)
    main_ball, second_ball = load_track(args.main_ball), load_track(args.second_ball)
    anchors = [tuple(float(v) for v in item.split(":")) for item in args.anchors.split(",")]
    fit = {}
    if args.fit:
        fit = {int(k): np.array(v["pos"]) for k, v in json.loads(Path(args.fit).read_text(encoding="utf-8"))["frames"].items()}
    times = clock(second_ball, second_shot, main_ball, main_shot, anchors, args.real_time_until, args.last)

    rows = {}
    print("replay  main     X      Y      Z     gap   | on the grass: main camera, second camera     | one-camera fit")
    for number in sorted(times):
        at = times[number]
        pixel = two_view.blend_pixel(main_ball, at)
        if pixel is None or int(np.floor(at)) not in main_shot.cams:
            continue
        main_cam = two_view.blend_cams(main_shot.cams, at)
        o1, d1 = two_view.ray(main_cam, pixel)
        o2, d2 = two_view.ray(second_shot.cam(number), [second_ball[number]["x"], second_ball[number]["y"]])
        point, gap, _, _ = two_view.meet(o1, d1, o2, d2)
        grass_main = o1 + d1 * (0.11 - o1[2]) / d1[2]
        grass_second = o2 + d2 * (0.11 - o2[2]) / d2[2]
        rows[number] = {"main_frame": at, "pos": [float(c) for c in point], "gap": gap,
                        "grass_main": [float(c) for c in grass_main[:2]], "grass_second": [float(c) for c in grass_second[:2]]}
        text = (f"{number:5d}  {at:6.1f}  {point[0]:6.2f} {point[1]:6.2f} {point[2]:5.2f}  {gap:5.2f}  | "
                f"({grass_main[0]:6.2f}, {grass_main[1]:6.2f}) ({grass_second[0]:6.2f}, {grass_second[1]:6.2f})")
        low = int(np.floor(at))
        if low in fit and (low + 1 in fit or at == low):
            w = at - low
            p = fit[low] if w == 0 else (1 - w) * fit[low] + w * fit[low + 1]
            rows[number]["fit"] = [float(c) for c in p]
            text += f" | {p[0]:6.2f} {p[1]:6.2f} {p[2]:5.2f}"
        print(text)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({"times": {str(k): v for k, v in times.items()},
                                          "frames": {str(k): v for k, v in rows.items()}}, indent=0), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
