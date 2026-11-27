"""Rebuild the ball's path in three dimensions from its pixel track.

Usage:
    python -I scripts/fit_ball.py <frames_dir> <cams.json> <ball_raw.json> <out.json>
                                  --events 180.2:b,236.6:b,265.7:t,277.6:b,296.3:b,314.0:b,329.3:b,343.5:b
                                  [--last 343] [--cd 0.3] [--arc-g 1,4,5,6,7] [--skip 188,189,190,191]
                                  [--second <frames_dir> <cams.json> <ball.json> <two_camera.json>]

Events are frame numbers (fractions allowed) with a kind: b for a bounce on the grass, t for a touch by a player,
f for a free point in the air at exactly that frame (used to start the path in mid-flight), k for a bounce whose
time and place are taken from the kink in the track and then held (used for a first bounce, which has no arc
before it in the fit).
The unknowns are each event's time and place: a bounce is on the grass (the ball's centre one radius up), a touch
is anywhere. Between two events the ball flies under gravity and drag along the one arc that joins them in the
time available. --arc-g frees the downward acceleration of the listed arcs (arc 1 runs from event 1 to event 2):
a ball with topspin is pressed down by the air as well as by gravity, so its arcs can need a little more than 9.81.

--second adds a second camera that filmed the same moments: its frames, cameras and ball track, and the file from
scripts/two_camera.py that says which moment of the main shot each of its frames shows. One path is then fitted to
what both cameras saw, which fixes the ball's distance along either camera's line of sight.
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
from scipy.optimize import least_squares  # noqa: E402

from analysis import ball, camera  # noqa: E402
from analysis.shot import FPS, Shot  # noqa: E402


def kink(track, frame_guess, reach=7):
    """Time (in frames) and place of a bounce, from the track alone.

    The track's "ground" position is where the ball would be if it were on the grass. In the air that is wrong, but
    it changes smoothly; at a bounce it is right. So the curve before the bounce and the curve after it cross at
    the bounce: fit a parabola in time to each side and find where they meet.
    """
    def side(frames):
        t = np.array(frames, dtype=float)
        xy = np.array([track[int(n)]["ground"] for n in frames])
        degree = 2 if len(frames) >= 5 else 1  # a short side (the ball is about to be gathered) gets a straight line
        return [np.polyfit(t - frame_guess, xy[:, i], degree) for i in range(2)]

    centre = int(round(frame_guess))
    before = [n for n in range(centre - reach, centre + 1) if n in track and n < frame_guess - 0.6]
    after = [n for n in range(centre, centre + reach + 1) if n in track and n > frame_guess + 0.6]
    a, b = side(before), side(after)
    offsets = np.linspace(-1.5, 1.5, 3001)
    pa = np.stack([np.polyval(a[i], offsets) for i in range(2)], axis=1)
    pb = np.stack([np.polyval(b[i], offsets) for i in range(2)], axis=1)
    gap = np.hypot(*(pa - pb).T)
    best = int(gap.argmin())
    return frame_guess + offsets[best], 0.5 * (pa[best] + pb[best]), float(gap[best])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("cams")
    parser.add_argument("track")
    parser.add_argument("out")
    parser.add_argument("--events", required=True)
    parser.add_argument("--last", type=int, default=None)
    parser.add_argument("--cd", type=float, default=0.3)
    parser.add_argument("--arc-g", default="", help="arcs whose downward acceleration is fitted, e.g. 1,4,5")
    parser.add_argument("--g", type=float, default=ball.G, help="downward acceleration of the other arcs")
    parser.add_argument("--sigma-px", type=float, default=0.5)
    parser.add_argument("--skip", default="", help="frames to leave out, e.g. 188,189,190")
    parser.add_argument("--touch-height", type=float, default=0.3, help="starting guess for the ball's height at a touch")
    parser.add_argument("--free-height", type=float, default=2.5, help="starting guess for the height of an f point")
    parser.add_argument("--arc-g-fixed", default="", help="fixed downward acceleration for some arcs, e.g. 2:10.3,3:9.81")
    parser.add_argument("--second", nargs=4, default=None, metavar=("FRAMES", "CAMS", "BALL", "TIMES"))
    parser.add_argument("--second-sigma-px", type=float, default=0.5)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    shot = Shot(args.frames_dir, args.cams)
    track = {int(k): v for k, v in json.loads(Path(args.track).read_text(encoding="utf-8")).items() if v["found"]}
    kinds, event_frames = [], []
    for item in args.events.split(","):
        frame, kind = item.split(":")
        event_frames.append(float(frame))
        kinds.append(kind)
    count = len(kinds)
    free_g = [int(v) - 1 for v in args.arc_g.split(",") if v]
    skip = {int(v) for v in args.skip.split(",") if v}
    last = args.last if args.last is not None else int(math.floor(event_frames[-1]))
    frames = [n for n in range(int(math.ceil(event_frames[0])), last + 1) if n in track and n not in skip]
    pixels = np.array([[track[n]["x"], track[n]["y"]] for n in frames])
    times = np.array([n / FPS for n in frames])
    cams = [shot.cam(n) for n in frames]

    frames2, pixels2, times2, cams2 = [], np.zeros((0, 2)), np.zeros(0), []
    if args.second:
        second = Shot(args.second[0], args.second[1])
        seen = json.loads(Path(args.second[2]).read_text(encoding="utf-8"))
        seen = seen.get("frames", seen)
        when = json.loads(Path(args.second[3]).read_text(encoding="utf-8"))["times"]
        for key in sorted(when, key=int):
            at = float(when[key])
            if not (event_frames[0] <= at <= last) or not seen.get(key, {}).get("found") or int(key) not in second.cams:
                continue
            frames2.append(int(key))
            cams2.append(second.cam(int(key)))
        pixels2 = np.array([[seen[str(n)]["x"], seen[str(n)]["y"]] for n in frames2])
        times2 = np.array([float(when[str(n)]) / FPS for n in frames2])

    def at_event(frame, height):
        """Where the ball is at an event, read off the picture at that instant at the given height."""
        low = int(math.floor(frame))
        near = min((n for n in track if abs(n - frame) < 3), key=lambda n: abs(n - frame))
        if low in track and low + 1 in track:
            w = frame - low
            pixel = [(1 - w) * track[low]["x"] + w * track[low + 1]["x"], (1 - w) * track[low]["y"] + w * track[low + 1]["y"]]
        else:
            pixel = [track[near]["x"], track[near]["y"]]
        return shot.world(near, [pixel], height)[0]

    start, held = [], {}
    for index, (frame, kind) in enumerate(zip(event_frames, kinds)):
        if kind in "bk":
            try:
                k_frame, k_spot, k_gap = kink(track, frame)
                if not args.quiet:
                    print(f"kink near frame {frame}: bounce at frame {k_frame:.2f}, ({k_spot[0]:.2f}, {k_spot[1]:.2f}), "
                          f"the two sides meet within {k_gap * 100:.1f} cm")
            except (TypeError, ValueError, np.linalg.LinAlgError):
                k_frame, k_spot = frame, at_event(frame, ball.RADIUS)
            if kind == "k":
                held[index] = (k_frame / FPS, (float(k_spot[0]), float(k_spot[1]), ball.RADIUS))
                continue
            start += [k_frame / FPS, k_spot[0], k_spot[1]]
            continue
        spot = at_event(frame, {"t": args.touch_height, "f": args.free_height}[kind])
        start += {"t": [frame / FPS, spot[0], spot[1], spot[2]], "f": [spot[0], spot[1], spot[2]]}[kind]
    start = np.array(start + [args.g] * len(free_g))
    fixed_g = {int(item.split(":")[0]) - 1: float(item.split(":")[1]) for item in args.arc_g_fixed.split(",") if item}

    def unpack(x):
        cursor, events = 0, []
        for index, (kind, frame) in enumerate(zip(kinds, event_frames)):
            if kind == "k":
                events.append(held[index])
            elif kind == "t":
                events.append((x[cursor], (x[cursor + 1], x[cursor + 2], x[cursor + 3])))
                cursor += 4
            elif kind == "f":
                events.append((frame / FPS, (x[cursor], x[cursor + 1], x[cursor + 2])))
                cursor += 3
            else:
                events.append((x[cursor], (x[cursor + 1], x[cursor + 2], ball.RADIUS)))
                cursor += 3
        pulls = [fixed_g.get(i, args.g) for i in range(count - 1)]
        for index, value in zip(free_g, x[cursor:]):
            pulls[index] = value
        return events, pulls

    all_times = np.concatenate([times, times2])

    def model(x):
        """Events, pulls, the ball's place at every main frame, each arc's end velocities, and its place at every
        second-camera frame."""
        events, pulls = unpack(x)
        positions = np.full((len(all_times), 3), np.nan)
        ends = []
        for index in range(count - 1):
            (ta, pa), (tb, pb) = events[index], events[index + 1]
            first_arc, last_arc = index == 0, index == count - 2
            inside = ((all_times >= ta) | first_arc) & ((all_times < tb) | last_arc)
            if tb - ta < 0.02:
                ends.append((None, None))
                continue
            where = np.flatnonzero(inside)
            # frames outside the arc's own span (before the first event, after the last) extend it in free flight
            order = np.argsort(all_times[where])
            got, v0, v1 = ball.arc(all_times[where][order], ta, pa, tb, pb, args.cd, pulls[index])
            positions[where[order]] = got
            ends.append((v0, v1))
        return events, pulls, positions[:len(times)], ends, positions[len(times):]

    def drawn(positions, cameras):
        positions = np.where(np.isnan(positions), 0.0, positions)
        return np.array([camera.project(positions[i:i + 1], cameras[i])[0][0] for i in range(len(cameras))]).reshape(-1, 2)

    def residuals(x):
        events, _, positions, _, positions2 = model(x)
        gaps = np.diff([e[0] for e in events])
        return np.concatenate([((drawn(positions, cams) - pixels) / args.sigma_px).ravel(),
                               ((drawn(positions2, cams2) - pixels2) / args.second_sigma_px).ravel(),
                               np.clip(0.04 - gaps, 0.0, None) * 1e3])

    result = least_squares(residuals, start, loss="soft_l1", f_scale=2.0, x_scale="jac", max_nfev=200)
    events, pulls, positions, ends, positions2 = model(result.x)
    projected = drawn(positions, cams)
    distance = np.hypot(*(projected - pixels).T)
    distance2 = np.hypot(*(drawn(positions2, cams2) - pixels2).T) if frames2 else np.zeros(0)
    good = distance < 3.0
    rms = float(np.sqrt(np.mean(distance ** 2)))
    # one-sigma uncertainties from the fit's curvature, scaled by the inlier scatter
    jac = result.jac
    try:
        scatter = float(np.sqrt(np.mean((distance[good] / args.sigma_px) ** 2) / 2.0))
        cov = np.linalg.inv(jac.T @ jac) * scatter ** 2
        sigma = np.sqrt(np.clip(np.diag(cov), 0.0, None))
    except np.linalg.LinAlgError:
        sigma = np.full(len(result.x), np.nan)

    summary, cursor = [], 0
    for index, ((t_event, p_event), kind) in enumerate(zip(events, kinds)):
        width = {"t": 4, "b": 3, "f": 3, "k": 0}[kind]
        v_in = ends[index - 1][1] if index > 0 else None
        v_out = ends[index][0] if index < count - 1 else None
        spread = {"f": [0.0] + list(sigma[cursor:cursor + 3]), "k": [0.0, 0.0, 0.0]}.get(kind, list(sigma[cursor:cursor + width]))
        summary.append({"kind": {"b": "bounce", "t": "touch", "f": "free", "k": "bounce"}[kind], "frame": float(t_event * FPS),
                        "t": float(t_event), "position": [float(c) for c in p_event],
                        "sigma": [float(c) for c in spread],
                        "velocity_before": None if v_in is None else [float(c) for c in v_in],
                        "velocity_after": None if v_out is None else [float(c) for c in v_out]})
        cursor += width
    g_text = " ".join(f"{v:.2f}" for v in pulls)
    if args.quiet:
        print(f"rms {rms:.3f} px (inliers {np.sqrt(np.mean(distance[good] ** 2)):.3f}, {good.sum()}/{len(frames)})  g {g_text}")
    else:
        print(f"{len(frames)} frames {frames[0]}-{frames[-1]}, rms {rms:.3f} px, inlier rms "
              f"{np.sqrt(np.mean(distance[good] ** 2)):.3f} px ({good.sum()} frames under 3 px), median "
              f"{np.median(distance):.3f} px; Cd = {args.cd:.2f}; cost {result.cost:.1f}; {result.message}")
        print(f"downward acceleration per arc (m/s^2): {g_text}")
        print("event kind    frame   +-     t(s)     X      +-     Y      +-     Z    horiz. speed in -> out   vertical in -> out")
        for index, row in enumerate(summary):
            vb, va, s = row["velocity_before"], row["velocity_after"], row["sigma"]
            print(f"{index + 1:4d}  {row['kind']:6s} {row['frame']:7.2f} {s[0] * FPS:5.2f} {row['t']:7.3f}  {row['position'][0]:6.2f} "
                  f"{s[1]:5.2f} {row['position'][1]:6.2f} {s[2]:5.2f} {row['position'][2]:5.2f}    "
                  + (f"{math.hypot(vb[0], vb[1]):6.2f}" if vb else "      ") + " -> "
                  + (f"{math.hypot(va[0], va[1]):6.2f}" if va else "      ") + "       "
                  + (f"{vb[2]:6.2f}" if vb else "      ") + " -> " + (f"{va[2]:5.2f}" if va else ""))
        print("largest pixel errors:", ", ".join(f"f{frames[i]}:{distance[i]:.2f}" for i in np.argsort(distance)[-8:][::-1]))
        if frames2:
            print(f"second camera: {len(frames2)} frames {frames2[0]}-{frames2[-1]}, rms {np.sqrt(np.mean(distance2 ** 2)):.3f} px, "
                  f"median {np.median(distance2):.3f} px; largest: "
                  + ", ".join(f"f{frames2[i]}:{distance2[i]:.2f}" for i in np.argsort(distance2)[-6:][::-1]))
    out = {"g": [float(v) for v in pulls], "cd": float(args.cd), "rms_px": rms, "events": summary,
           "frames": {str(n): {"t": n / FPS, "pos": [float(c) for c in positions[i]],
                               "pixel": [float(c) for c in pixels[i]], "error_px": float(distance[i])}
                      for i, n in enumerate(frames)},
           "second": {str(n): {"t": float(times2[i]), "pos": [float(c) for c in positions2[i]],
                               "pixel": [float(c) for c in pixels2[i]], "error_px": float(distance2[i])}
                      for i, n in enumerate(frames2)}}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=0), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
