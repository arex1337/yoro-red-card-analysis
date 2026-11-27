"""Time the goalkeeper's first touch of the ball, and say where the ball was then.

Usage:
    python -I scripts/time_gather.py <main_frames> <main_cams.json> <second_frames> <second_cams.json>
                                     <second_ball.json> <ball_path.json> <out.json>
                                     --main 344:353 --second 5022:5027 [--fit-main 349] [--fit-second 5024]
                                     [--threshold 195] [--seed 345,609.5,589.6]

The ball and the keeper's kit are both yellow, so the ordinary ball tracker loses the ball when the two meet in the
picture. The ball is brighter than the kit, and a stricter threshold keeps them apart; this script follows the ball
that way through the frames given by --main.

After its last bounce the ball flies freely until something touches it. The flight is fitted to the main camera's
frames up to --fit-main and the second camera's frames up to --fit-second. The second camera's replay is slowed by
an unknown amount here, so the moment each of its frames shows is an unknown of the fit: the ball's place along
its path in that picture gives it. Every later frame of either camera is then compared with where free flight
would have put the ball. The first frame that departs from free flight brackets the keeper's first touch.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from scipy.optimize import least_squares, minimize_scalar  # noqa: E402

from analysis import ball, camera  # noqa: E402
from analysis.shot import FPS, Shot  # noqa: E402
from track_ball import candidates  # noqa: E402


def span(text: str) -> list[int]:
    first, last = (int(v) for v in text.split(":"))
    return list(range(first, last + 1))


def follow(shot: Shot, numbers: list[int], seed, step, threshold: float, gate: float = 7.0) -> dict[int, list[float]]:
    """The bright ball in each frame: the candidate nearest to where the last two positions point."""
    found: dict[int, list[float]] = {}
    guess, step = np.array(seed, dtype=float), np.array(step, dtype=float)
    for number in numbers:
        best, best_distance = None, gate
        for c in candidates(shot.image(number), threshold):
            distance = float(np.hypot(c["x"] - guess[0], c["y"] - guess[1]))
            if distance < best_distance:
                best, best_distance = c, distance
        if best is None:
            guess = guess + step
            continue
        here = np.array([best["x"], best["y"]])
        if found and number - 1 in found:
            step = here - np.array(found[number - 1][:2])
        found[number] = [float(here[0]), float(here[1]), float(best["long"]), float(best["short"])]
        guess = here + step
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("main_frames")
    parser.add_argument("main_cams")
    parser.add_argument("second_frames")
    parser.add_argument("second_cams")
    parser.add_argument("second_ball")
    parser.add_argument("path")
    parser.add_argument("out")
    parser.add_argument("--main", required=True)
    parser.add_argument("--second", required=True)
    parser.add_argument("--fit-main", type=int, default=None)
    parser.add_argument("--fit-second", type=int, default=None)
    parser.add_argument("--threshold", type=float, default=195.0)
    parser.add_argument("--seed", default=None, help="frame,x,y of the ball in the first --main frame")
    parser.add_argument("--sigma-px", type=float, default=0.5)
    parser.add_argument("--second-sigma-px", type=float, default=1.0)
    parser.add_argument("--cd", type=float, default=0.3)
    parser.add_argument("--g", type=float, default=ball.G)
    parser.add_argument("--heading-sigma-deg", type=float, default=None,
                        help="hold the heading after the bounce to the heading before it, this loosely")
    parser.add_argument("--second-times", default=None,
                        help="fix the moments of second-camera frames, as frame=main_frame,... (whole camera frames)")
    args = parser.parse_args()

    main_shot, second_shot = Shot(args.main_frames, args.main_cams), Shot(args.second_frames, args.second_cams)
    path = json.loads(Path(args.path).read_text(encoding="utf-8"))
    bounce = path["events"][-1]
    t0, p0 = float(bounce["t"]), np.array(bounce["position"], dtype=float)
    before = np.array(bounce["velocity_before"], dtype=float)
    k = ball.drag_factor(args.cd)

    main_numbers, second_numbers = span(args.main), span(args.second)
    if args.seed:
        seed, step = [float(v) for v in args.seed.split(",")][1:], [0.0, 0.0]
    else:  # where the fitted path's last two frames point
        last, earlier = (np.array(path["frames"][str(main_numbers[0] - back)]["pixel"]) for back in (1, 2))
        step = last - earlier
        seed = last + step
    seen = follow(main_shot, main_numbers, seed, step, args.threshold)
    raw = json.loads(Path(args.second_ball).read_text(encoding="utf-8"))
    raw = raw.get("frames", raw)
    seen2 = {n: [raw[str(n)]["x"], raw[str(n)]["y"]] for n in second_numbers if raw.get(str(n), {}).get("found")}

    fit_main = [n for n in main_numbers if n in seen and (args.fit_main is None or n <= args.fit_main)]
    fit_second = [n for n in second_numbers if n in seen2 and (args.fit_second is None or n <= args.fit_second)]

    def place(velocity, t):
        return np.array(ball.advance(tuple(p0), tuple(velocity), t - t0, k, args.g)[0])

    def drawn(cam, velocity, t):
        return camera.project(place(velocity, t)[None, :], cam)[0][0]

    fixed = {}
    if args.second_times:
        fixed = {int(a): float(b) / FPS for a, b in (item.split("=") for item in args.second_times.split(","))}
    free_second = [n for n in fit_second if n not in fixed]
    heading_before = float(np.arctan2(before[1], before[0]))

    def moments(x):
        return {**{n: t for n, t in zip(free_second, x[3:])}, **{n: fixed[n] for n in fit_second if n in fixed}}

    def residuals(x):
        velocity, when = x[:3], moments(x)
        out = []
        for n in fit_main:
            out.extend((drawn(main_shot.cam(n), velocity, n / FPS) - seen[n][:2]) / args.sigma_px)
        for n in fit_second:
            out.extend((drawn(second_shot.cam(n), velocity, when[n]) - seen2[n]) / args.second_sigma_px)
        if args.heading_sigma_deg:
            turn = np.arctan2(velocity[1], velocity[0]) - heading_before
            out.append(np.degrees((turn + np.pi) % (2 * np.pi) - np.pi) / args.heading_sigma_deg)
        return np.array(out)

    start_velocity = [before[0] * 0.87, before[1] * 0.87, -before[2] * 0.9]
    start_times = [t0 + 0.03 + 0.04 * i for i in range(len(free_second))]
    result = least_squares(residuals, np.array(start_velocity + start_times), x_scale="jac")
    velocity = result.x[:3]
    when = moments(result.x)
    times = [when[n] for n in fit_second]
    jac = result.jac
    cov = np.linalg.inv(jac.T @ jac) * max(1.0, float(result.fun @ result.fun) / max(len(result.fun) - len(result.x), 1))
    sigma_all = np.sqrt(np.diag(cov))
    sigma = np.concatenate([sigma_all[:3], [sigma_all[3 + free_second.index(n)] if n in free_second else 0.0
                                            for n in fit_second]])

    speed = float(np.hypot(velocity[0], velocity[1]))
    print(f"bounce at frame {bounce['frame']:.2f} ({t0:.3f} s), place ({p0[0]:.2f}, {p0[1]:.2f})")
    print(f"speed over the grass before it {np.hypot(before[0], before[1]):.2f} m/s, after it {speed:.2f} m/s "
          f"(+-{np.hypot(sigma[0], sigma[1]):.2f}); upward {velocity[2]:.2f} m/s (+-{sigma[2]:.2f}); heading "
          f"({velocity[0] / speed:+.3f}, {velocity[1] / speed:+.3f}), before ({before[0] / np.hypot(*before[:2]):+.3f}, "
          f"{before[1] / np.hypot(*before[:2]):+.3f})")
    print(f"fitted on main frames {fit_main[0]}-{fit_main[-1]} and second-camera frames {fit_second[0]}-{fit_second[-1]}; "
          f"rms {np.sqrt(np.mean(result.fun ** 2)):.2f} sigma")

    print("\nmain camera: frame, seen pixel, blob long/short, free-flight pixel, difference (px)")
    rows_main = {}
    for n in main_numbers:
        if n not in seen:
            print(f"  r{n}: ball not found")
            continue
        free = drawn(main_shot.cam(n), velocity, n / FPS)
        diff = np.array(seen[n][:2]) - free
        rows_main[n] = {"pixel": seen[n][:2], "free": [float(free[0]), float(free[1])], "diff": [float(diff[0]), float(diff[1])],
                        "pos": [float(c) for c in place(velocity, n / FPS)]}
        mark = "fit" if n in fit_main else ""
        print(f"  r{n} {n / FPS:.2f}s  ({seen[n][0]:7.2f},{seen[n][1]:7.2f})  {seen[n][2]:4.1f}/{seen[n][3]:3.1f}  "
              f"({free[0]:7.2f},{free[1]:7.2f})  ({diff[0]:+5.2f},{diff[1]:+5.2f})  {mark}")

    print("\nsecond camera: frame, seen pixel, the moment it shows (main frames), nearest free-flight pixel, miss (px)")
    rows_second = {}
    fitted = dict(zip(fit_second, times))
    for n in second_numbers:
        if n not in seen2:
            print(f"  f{n}: ball not found")
            continue
        cam = second_shot.cam(n)
        if n in fitted:
            when, index = float(fitted[n]), fit_second.index(n)
            spread = float(sigma[3 + index]) * FPS
        else:  # the moment on the free path that comes nearest to what this frame shows
            best = minimize_scalar(lambda t: float(np.sum((drawn(cam, velocity, t) - seen2[n]) ** 2)),
                                   bounds=(t0, t0 + 0.6), method="bounded")
            when, spread = float(best.x), float("nan")
        free = drawn(cam, velocity, when)
        miss = float(np.hypot(*(np.array(seen2[n]) - free)))
        rows_second[n] = {"pixel": seen2[n], "main_frame": when * FPS, "miss_px": miss,
                          "pos": [float(c) for c in place(velocity, when)]}
        mark = f"fit, +-{spread:.2f}" if n in fitted else "nearest"
        print(f"  f{n}  ({seen2[n][0]:7.2f},{seen2[n][1]:7.2f})  r{when * FPS:7.2f}  ({free[0]:7.2f},{free[1]:7.2f})  {miss:5.2f}  {mark}")

    print("\nfree flight after the bounce: frame, time, place, height of the ball's centre, speed over the grass")
    table = {}
    for n in np.arange(main_numbers[0], main_numbers[-1] + 0.01, 0.5):
        p, v = ball.advance(tuple(p0), tuple(velocity), n / FPS - t0, k, args.g)
        table[f"{n:.1f}"] = {"t": n / FPS, "pos": [float(c) for c in p], "speed": float(np.hypot(v[0], v[1]))}
        if float(n).is_integer():
            print(f"  r{n:.0f} {n / FPS:.2f}s  ({p[0]:6.2f},{p[1]:6.2f})  {p[2]:.2f} m  {np.hypot(v[0], v[1]):.2f} m/s")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({
        "bounce": {"t": t0, "position": [float(c) for c in p0]},
        "velocity_after": [float(c) for c in velocity], "velocity_sigma": [float(c) for c in sigma[:3]],
        "g": args.g, "cd": args.cd, "fit_main": fit_main, "fit_second": fit_second,
        "main": {str(n): v for n, v in rows_main.items()}, "second": {str(n): v for n, v in rows_second.items()},
        "free_flight": table}, indent=0), encoding="utf-8")
    print(f"\nwritten to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
