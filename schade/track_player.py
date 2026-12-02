"""The first video's `scripts/track_player.py` for this incident: Old Trafford's grass and Brentford's navy kit
(`schade/ground.py`), with "navy" added to the kits. Usage as there, run from the repository root:
    python -I schade/track_player.py <frames_dir> <cams.json> <out.json> --kit navy|red|white|yellow ...

Follow one player through a shot by the colour of his kit, and list where his feet could be on the grass.

Usage:
    python -I scripts/track_player.py <frames_dir> <cams.json> <out.json> --kit red|white|yellow
                                      --seed frame,x,y --first A --last B [--trunk-height 1.1]

Per frame it records:
  trunk   the centre, in pixels, of the kit-coloured patch nearest to where the player is expected (shirt and
          shorts), and on the pitch at --trunk-height metres above the grass;
  body    the centre of his whole outline;
  feet    up to three low points of the outline (pixels, and on the grass). A low point is a true position only
          while that foot is planted; scripts/find_steps.py finds the planted ones, which are those that stay put
          on the pitch from frame to frame while the camera and the player move.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from analysis import figure  # noqa: E402
from analysis.shot import Shot  # noqa: E402
from schade import ground  # noqa: E402

ground.install()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("cams")
    parser.add_argument("out")
    parser.add_argument("--kit", required=True, choices=["navy", "red", "white", "yellow"])
    parser.add_argument("--seed", required=True)
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--trunk-height", type=float, default=1.1)
    parser.add_argument("--gate", type=float, default=60.0)
    parser.add_argument("--min-area", type=int, default=120)
    parser.add_argument("--by-kit", action="store_true",
                        help="the whole outfit is one colour (the goalkeeper): join the kit-coloured pieces first")
    parser.add_argument("--foot-height", type=float, default=0.0, help="height of the low points above the grass")
    parser.add_argument("--ball", default=None, help="ball track: the ball is left out of the kit colour")
    args = parser.parse_args()

    shot = Shot(args.frames_dir, args.cams)
    ball = json.loads(Path(args.ball).read_text(encoding="utf-8")) if args.ball else {}
    ball = ball.get("frames", ball)
    seed_frame, seed_x, seed_y = (float(v) for v in args.seed.split(","))
    seed_frame = int(seed_frame)
    results: dict[int, dict] = {}

    def run(order):
        last_world, velocity, misses = None, np.zeros(2), 0
        step = 1 if len(order) > 1 and order[1] > order[0] else -1
        for number in order:
            if number not in shot.cams:
                break
            if last_world is None:
                guess = (seed_x, seed_y)
            else:
                ahead = last_world + velocity * (misses + 1) * step
                guess = tuple(shot.pixels(number, [[ahead[0], ahead[1], args.trunk_height]])[0])
            seen = ball.get(str(number))
            blank = (seen["x"], seen["y"], 16) if seen and seen.get("found") else None
            found = figure.find(shot.image(number), shot.cam(number), args.kit, guess,
                                gate=args.gate * (1 + 0.3 * misses), min_area=args.min_area, whole=args.by_kit,
                                blank=blank)
            if found is None:
                misses += 1
                results[number] = {"found": False}
                if misses > 8:
                    print(f"lost the player at frame {number}")
                    break
                continue
            trunk_world = shot.world(number, [found["trunk"]], args.trunk_height)[0, :2]
            found["body_world"] = [float(c) for c in shot.world(number, [found["body"]], args.trunk_height)[0, :2]]
            for foot in found["feet"]:
                foot["world"] = [float(c) for c in shot.world(number, [[foot["x"], foot["y"]]], args.foot_height)[0, :2]]
            if last_world is not None:
                velocity = 0.5 * velocity + 0.5 * (trunk_world - last_world) / ((misses + 1) * step)
                speed = float(np.hypot(*velocity))
                if speed > 0.26:  # no player moves 13 m/s; a jump of the patch must not carry the search away
                    velocity *= 0.26 / speed
            last_world, misses = trunk_world, 0
            results[number] = {"found": True, **found, "trunk_world": [float(c) for c in trunk_world]}

    run(list(range(seed_frame, args.last + 1)))
    forward = dict(results)
    results.clear()
    run(list(range(seed_frame, args.first - 1, -1)))
    results.update(forward)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({"kit": args.kit, "trunk_height": args.trunk_height,
                                          "frames": {str(k): results[k] for k in sorted(results)}}), encoding="utf-8")
    found = [k for k in sorted(results) if results[k]["found"]]
    print(f"{args.kit}: {len(found)} of {len(results)} frames, {min(results)} to {max(results)}; "
          f"missing {[k for k in sorted(results) if not results[k]['found']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
