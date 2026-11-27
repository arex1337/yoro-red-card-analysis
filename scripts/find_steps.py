"""Find a player's planted feet: low points of his outline that stay in one place on the pitch.

Usage:
    python -I scripts/find_steps.py <player_track.json> <out.json> [--radius 0.16] [--min-frames 3]

A swinging foot moves at up to twice the runner's speed, some 0.2 to 0.4 m per frame. A planted foot does not move
at all, although its place in the picture changes every frame as the camera pans. So a chain of low points, one per
consecutive frame, that stay within --radius metres of each other is a planted foot. Each chain gives one step:
its place (the mean over the chain), its first and last frame, and how much the chain scatters.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("track")
    parser.add_argument("out")
    parser.add_argument("--radius", type=float, default=0.16)
    parser.add_argument("--min-frames", type=int, default=3)
    args = parser.parse_args()

    frames = {int(k): v for k, v in json.loads(Path(args.track).read_text(encoding="utf-8"))["frames"].items()
              if v["found"]}
    chains, open_chains = [], []
    for number in sorted(frames):
        feet = frames[number]["feet"]
        taken = set()
        still_open = []
        for chain in open_chains:
            if chain["frames"][-1] < number - 2:  # a gap of more than one frame closes the chain
                chains.append(chain)
                continue
            centre = np.mean(chain["world"][-3:], axis=0)
            best, best_distance = None, args.radius
            for index, foot in enumerate(feet):
                if index in taken:
                    continue
                distance = float(np.hypot(*(np.array(foot["world"]) - centre)))
                if distance < best_distance:
                    best, best_distance = index, distance
            if best is not None:
                taken.add(best)
                chain["frames"].append(number)
                chain["world"].append(feet[best]["world"])
                chain["pixels"].append([feet[best]["x"], feet[best]["y"]])
                still_open.append(chain)
            elif chain["frames"][-1] == number - 1:
                still_open.append(chain)  # allow one missed frame
            else:
                chains.append(chain)
        for index, foot in enumerate(feet):
            if index not in taken:
                still_open.append({"frames": [number], "world": [foot["world"]], "pixels": [[foot["x"], foot["y"]]]})
        open_chains = still_open
    chains += open_chains

    steps = []
    for chain in chains:
        if len(chain["frames"]) < args.min_frames:
            continue
        world = np.array(chain["world"])
        centre = np.median(world, axis=0)
        steps.append({"first": chain["frames"][0], "last": chain["frames"][-1], "frames": chain["frames"],
                      "count": len(chain["frames"]), "position": [float(c) for c in centre],
                      "scatter": [float(c) for c in world.std(axis=0)], "pixels": chain["pixels"]})
    steps.sort(key=lambda s: s["first"])
    Path(args.out).write_text(json.dumps(steps), encoding="utf-8")
    print("first last  n   t_mid     X      Y     sdX   sdY")
    for s in steps:
        print(f"{s['first']:5d} {s['last']:4d} {s['count']:2d}  {(s['first'] + s['last']) / 100:6.3f}  {s['position'][0]:6.2f} "
              f"{s['position'][1]:6.2f}  {s['scatter'][0]:5.2f} {s['scatter'][1]:5.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
