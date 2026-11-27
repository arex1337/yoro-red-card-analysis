"""A player's speed and heading through a shot, from his tracked positions.

Usage:
    python -I scripts/player_speed.py <track.json> [--window 0.30] [--step 0.10] [--key trunk_world]
                                      [--first T] [--last T] [--side both|before] [--out speeds.json]

<track.json> is either a two-camera track (scripts/two_camera_player.py: each row has "t" and "pos") or a
one-camera track (scripts/track_player.py: each row is a frame of the 50-per-second shot with a place on the
grass under --key).

Single positions scatter by 5 to 20 cm, far too much to difference frame by frame (20 cm in a fiftieth of a
second is 10 m/s). So a straight line is fitted to the positions inside a window of time, separately for X and Y;
its slope is the velocity at the window's middle and the scatter about it gives the slope's standard error.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

FPS = 50.0


def load(path: str, key: str):
    frames = json.loads(Path(path).read_text(encoding="utf-8"))["frames"]
    rows = []
    for number, row in frames.items():
        if "pos" in row:
            rows.append((float(row["t"]), row["pos"][0], row["pos"][1]))
        elif row.get("found") and row.get(key):
            rows.append((int(number) / FPS, row[key][0], row[key][1]))
    return np.array(sorted(rows))


def line(times, values, at):
    """Value and slope at `at` of the straight line through (times, values), with their standard errors."""
    design = np.column_stack([np.ones_like(times), times - at])
    solution, *_ = np.linalg.lstsq(design, values, rcond=None)
    left = values - design @ solution
    spread = float(np.sqrt(left @ left / max(len(times) - 2, 1)))
    errors = spread * np.sqrt(np.diag(np.linalg.inv(design.T @ design)))
    return solution[0], solution[1], errors[0], errors[1], spread


def state(rows, at, window, side="both"):
    """Place and velocity at `at` from a straight line through the positions in a window of time. With side
    "both" the window is centred on `at`. With "before" it ends at `at`, so nothing later is used: the way to
    read a player's run at the last moment before something (a foul) changes it."""
    if side == "before":
        inside = (rows[:, 0] >= at - window - 1e-9) & (rows[:, 0] <= at + 1e-9)
    else:
        inside = np.abs(rows[:, 0] - at) <= window / 2 + 1e-9
    if inside.sum() < 4 or np.ptp(rows[inside, 0]) < 0.5 * window:
        return None
    t = rows[inside, 0]
    x, vx, ex, evx, sx = line(t, rows[inside, 1], at)
    y, vy, ey, evy, sy = line(t, rows[inside, 2], at)
    speed = float(np.hypot(vx, vy))
    return {"t": at, "n": int(inside.sum()), "pos": [float(x), float(y)], "velocity": [float(vx), float(vy)],
            "speed": speed, "speed_error": float(np.hypot(vx * evx, vy * evy) / max(speed, 1e-9)),
            "heading": [float(vx / speed), float(vy / speed)], "scatter": [sx, sy], "pos_error": [float(ex), float(ey)]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("track")
    parser.add_argument("--window", type=float, default=0.30)
    parser.add_argument("--step", type=float, default=0.10)
    parser.add_argument("--key", default="trunk_world")
    parser.add_argument("--first", type=float, default=None)
    parser.add_argument("--last", type=float, default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--side", choices=("both", "before"), default="both",
                        help="both: the window is centred on each time; before: it ends there")
    args = parser.parse_args()

    rows = load(args.track, args.key)
    first = args.first if args.first is not None else float(np.ceil(rows[0, 0] / args.step) * args.step)
    last = args.last if args.last is not None else float(rows[-1, 0])
    print(f"{len(rows)} positions from {rows[0, 0]:.2f} to {rows[-1, 0]:.2f} s; window {args.window:.2f} s, side {args.side}")
    print("  t(s)   n     X      Y    speed  +-   km/h   heading          scatter X/Y (cm)")
    out = []
    for at in np.arange(first, last + 1e-9, args.step):
        got = state(rows, float(at), args.window, args.side)
        if got is None:
            continue
        out.append(got)
        print(f"  {at:5.2f}  {got['n']:2d}  {got['pos'][0]:6.2f} {got['pos'][1]:6.2f}  {got['speed']:5.2f} {got['speed_error']:4.2f}  "
              f"{got['speed'] * 3.6:5.1f}  ({got['heading'][0]:+.2f},{got['heading'][1]:+.2f})   "
              f"{got['scatter'][0] * 100:4.1f}/{got['scatter'][1] * 100:4.1f}")
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=0), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
