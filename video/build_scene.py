"""Put everything the pictures need on one clock: the ball, the three players and the "what if" Isak.

Usage:
    python -I video/build_scene.py <tracks_dir> <race.json> <out_scene.json> [--first 3.3] [--last 7.5]

The measured tracks scatter by 5 to 20 cm from frame to frame, which would make a drawn player shake. Each
player's X and Y are therefore smoothed with a spline that stays within the measurements' own scatter. The ball
is not smoothed after Isak's touch: there its path is the fitted flight (scripts/fit_ball.py, time_gather.py).
Nothing here adds information; it only makes the measured paths drawable 50 times a second.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import UnivariateSpline

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from player_speed import load as load_track, state as track_state  # noqa: E402

FPS = 50.0
BALL_RADIUS = 0.11


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def smooth(times, values, sigmas, at):
    """A cubic spline through (times, values) that misses each point by about its sigma, evaluated at `at`."""
    order = np.argsort(times)
    times, values, sigmas = np.asarray(times)[order], np.asarray(values)[order], np.asarray(sigmas)[order]
    keep = np.concatenate([[True], np.diff(times) > 1e-6])
    times, values, sigmas = times[keep], values[keep], sigmas[keep]
    spline = UnivariateSpline(times, values, w=1.0 / sigmas, k=3, s=len(times))
    return spline(np.clip(at, times[0], times[-1]))


def player(tracks: Path, name: str, at, two_sigma=0.06, one_sigma=0.30, one_before=True, ground_after=False):
    """A player's place over time. The two-camera track is the measurement. Before it starts, the one-camera
    track fills in (its place assumes a trunk height, fine for an upright runner). After it ends the player is
    down, where that assumption fails by metres; `ground_after` uses the low points of his outline instead
    (scripts/find_steps.py), which are on the grass whatever his pose."""
    two = sorted((r["t"], r["pos"][0], r["pos"][1]) for r in read(tracks / f"{name}_two_camera.json")["frames"].values())
    first, last = two[0][0], two[-1][0]
    rows = [(t, x, y, two_sigma) for t, x, y in two]
    raw = read(tracks / f"{name}_raw.json")["frames"]
    for number, row in raw.items():
        t = int(number) / FPS
        if row.get("found") and row.get("trunk_world") and t < first - 0.05 and one_before:
            rows.append((t, row["trunk_world"][0], row["trunk_world"][1], one_sigma))
    if ground_after:
        for step in read(tracks / f"{name}_steps.json"):
            t = (step["first"] + step["last"]) / 2.0 / FPS
            if t > last + 0.2:
                rows.append((t, step["position"][0], step["position"][1], 0.40))
    rows = np.array(sorted(rows))
    inside = (at >= rows[0, 0] - 1e-9) & (at <= rows[-1, 0] + 1e-9)
    out = np.full((len(at), 2), np.nan)
    out[inside, 0] = smooth(rows[:, 0], rows[:, 1], rows[:, 3], at[inside])
    out[inside, 1] = smooth(rows[:, 0], rows[:, 2], rows[:, 3], at[inside])
    return out, (float(rows[0, 0]), float(rows[-1, 0]))


def ball(tracks: Path, at, keeper, touch_time: float):
    """The ball's centre (X, Y, Z) at every time: triangulated before the fitted path starts, fitted after,
    carried with the keeper once he has it."""
    final = read(tracks / "ball_final.json")
    gather = read(tracks / "gather.json")
    fitted = sorted((v["t"], *v["pos"]) for v in final["frames"].values())
    start = fitted[0][0]
    fitted += sorted((v["t"], *v["pos"]) for v in gather["free_flight"].values() if fitted[-1][0] < v["t"] <= touch_time + 0.011)
    fitted = np.array(fitted)
    two = read(tracks / "ball_two_camera.json")["frames"]
    early = np.array(sorted((r["main_frame"] / FPS, *r["pos"]) for r in two.values() if r["main_frame"] / FPS < start - 1e-6))
    bounces = [3.60, 4.73]  # the two bounces before Isak's touch (frames r180.0 and r236.5)
    out = np.full((len(at), 3), np.nan)
    edges = [early[0, 0] - 1e-6] + bounces + [start]
    for a, b in zip(edges[:-1], edges[1:]):
        inside = (early[:, 0] >= a) & (early[:, 0] <= b)
        want = (at >= a) & (at < b)
        if inside.sum() < 4 or not want.any():
            continue
        t = early[inside, 0]
        for axis in range(3):
            degree = 2 if axis == 2 else 1  # straight over the grass, a parabola in height
            fit = np.polyfit(t, early[inside, 1 + axis], degree)
            out[want, axis] = np.polyval(fit, at[want])
    out[:, 2] = np.where(np.isnan(out[:, 2]), np.nan, np.maximum(out[:, 2], BALL_RADIUS))
    flying = (at >= start - 1e-9) & (at <= touch_time)
    for axis in range(3):
        out[flying, axis] = np.interp(at[flying], fitted[:, 0], fitted[:, 1 + axis])
    # once the keeper has it: it stays where his gloves met it relative to his trunk, sinking to the grass
    held = at > touch_time
    if held.any():
        spot = np.array([np.interp(touch_time, fitted[:, 0], fitted[:, 1 + axis]) for axis in range(3)])
        keeper_then = np.array([np.interp(touch_time, at, keeper[:, 0]), np.interp(touch_time, at, keeper[:, 1])])
        offset = spot[:2] - keeper_then
        ease = np.clip((at[held] - touch_time) / 0.25, 0.0, 1.0)[:, None]
        out[held, :2] = keeper[held] + offset * (1.0 - 0.45 * ease)
        out[held, 2] = spot[2] + (BALL_RADIUS - spot[2]) * ease[:, 0]
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tracks")
    parser.add_argument("race")
    parser.add_argument("out")
    parser.add_argument("--first", type=float, default=3.3)
    parser.add_argument("--last", type=float, default=7.5)
    args = parser.parse_args()

    tracks = Path(args.tracks)
    race = read(args.race)
    at = np.round(np.arange(args.first, args.last + 1e-9, 1.0 / FPS), 4)
    touch_window = race["touch_window"]
    keeper_touch = float(np.mean(touch_window))

    isak, isak_span = player(tracks, "isak", at, ground_after=True)
    yoro, yoro_span = player(tracks, "yoro", at)
    # after his two-camera track ends Yoro stumbles onto Isak: drawn closing on Isak's place on the grass
    after = at > yoro_span[1]
    if after.any():
        last_index = int(np.flatnonzero(~after)[-1])
        offset = yoro[last_index] - isak[last_index]
        ease = np.clip((at[after] - yoro_span[1]) / 0.45, 0.0, 1.0)[:, None]
        yoro[after] = isak[after] + offset * (1.0 - ease) + np.array([0.35, -0.45]) * ease
    lammens, lammens_span = player(tracks, "lammens", at, one_before=False)
    # before and after his two-camera track the keeper is held where it starts and ends
    known = ~np.isnan(lammens[:, 0])
    first_known, last_known = np.flatnonzero(known)[[0, -1]]
    lammens[:first_known] = lammens[first_known]
    lammens[last_known + 1:] = lammens[last_known]

    ghosts = {}
    for label, key in (("keeps", "keeps the speed he had"), ("middle", "middle of the ranges"), ("best", "best of the ranges")):
        rows = np.array(race["fixed"][key]["path"])
        path = np.full((len(at), 3), np.nan)
        inside = (at >= rows[0, 0] - 1e-9) & (at <= rows[-1, 0] + 1e-9)
        for axis in range(3):
            path[inside, axis] = np.interp(at[inside], rows[:, 0], rows[:, 1 + axis])
        ghosts[label] = path

    the_ball = ball(tracks, at, lammens, keeper_touch)
    final = read(tracks / "ball_final.json")
    his_touch = next(e for e in final["events"] if e["kind"] == "touch")
    events = {"isak_touch": his_touch["t"],
              "ball_speed_before_touch": float(np.hypot(*his_touch["velocity_before"][:2])),
              "ball_speed_after_touch": float(np.hypot(*his_touch["velocity_after"][:2])),
              "bounces_after": [e["t"] for e in final["events"] if e["kind"] == "bounce"],
              "bounces_before": [3.60, 4.73], "foul": race["t0"], "keeper_touch": keeper_touch,
              "keeper_touch_window": touch_window, "whistle": [7.65, 8.47]}

    def rows(array):
        return [None if np.isnan(r[0]) else [round(float(c), 4) for c in r] for r in array]

    # Isak's measured speed up to the contact: a line through the 0.3 s before each moment, nothing after it
    measured = load_track(str(tracks / "isak_two_camera.json"), "trunk_world")
    isak_speed = []
    for t in at:
        got = track_state(measured, float(t), 0.30, "before") if t <= race["t0"] + 1e-9 else None
        isak_speed.append(None if got is None else round(got["speed"], 3))

    scene = {"fps": FPS, "t": [float(t) for t in at], "ball": rows(the_ball), "isak": rows(isak), "isak_speed": isak_speed, "yoro": rows(yoro),
             "lammens": rows(lammens), "ghost": {k: rows(v) for k, v in ghosts.items()}, "events": events,
             "spans": {"isak": isak_span, "yoro": yoro_span, "lammens": lammens_span},
             "spot": race["spot"], "race": {**{k: race[k] for k in ("distance", "seconds", "gap", "cases", "isak", "speed_at_touch", "samples")},
                      "fixed": {k: {f: v[f] for f in ("speed0", "vmax", "tau", "gap", "speed_at_touch")}
                                for k, v in race["fixed"].items()}},
             "others_at_foul": {"united_far": [22.7, 18.0], "united_2": [30.6, -6.9], "liverpool_mate": [36.2, -7.8],
                                "referee": [33.9, 7.7]}}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(scene), encoding="utf-8")
    print(f"{len(at)} moments from {at[0]:.2f} to {at[-1]:.2f} s written to {args.out}")
    for name, array in (("ball", the_ball), ("isak", isak), ("yoro", yoro), ("lammens", lammens), ("ghost", ghosts["middle"])):
        have = ~np.isnan(array[:, 0])
        print(f"  {name:8s} {at[have][0]:.2f} to {at[have][-1]:.2f} s")
    for t in (4.9, 5.32, 5.5, 6.0, 6.5, keeper_touch, 7.2):
        i = int(np.argmin(np.abs(at - t)))
        show = lambda a: "   --   " if np.isnan(a[i, 0]) else f"({a[i, 0]:5.2f},{a[i, 1]:6.2f})"  # noqa: E731
        print(f"  t={at[i]:.2f}  ball {show(the_ball)} z={the_ball[i, 2]:.2f}  isak {show(isak)}  ghost {show(ghosts['middle'])}  "
              f"yoro {show(yoro)}  keeper {show(lammens)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
