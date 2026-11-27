"""Would Isak have reached the ball before the goalkeeper if he had not been fouled?

Usage:
    python -I scripts/race_model.py <ball_path.json> <gather.json> <isak_two_camera.json> <out.json>
                                    [--t0 5.50] [--window 0.30] [--side before] [--touch 349.7,350.8]
                                    [--samples 200000] [--seed 20261122] [--vmax 9.2,9.8] [--tau 0.8,1.4]
                                    [--lateral 3.0,6.0] [--stride 1.0,1.25] [--slide 1.35,1.6]
                                    [--speed-sigma 0.15] [--place-sigma 0.15] [--ball-sigma 0.05]

What is measured (from the film, by the other scripts):
  * the ball's path after Isak's touch, and the moment and place of the goalkeeper's first touch (<gather.json>);
  * Isak's place and speed at the last moment before Yoro's arm reaches him (--t0, seconds on the reference
    clock), from a straight line through his positions in the --window seconds up to that moment. Nothing after
    it is used (--side before): once the two bodies meet, his measured position jumps.

What is assumed, because it never happened:
  * from --t0 Isak runs on, turning onto the line to the ball, and speeds up towards a top speed --vmax (m/s,
    a range) the way sprinters do: the closer to top speed, the slower the gain. His speed v follows
    dv/dt = (vmax - v) / tau, with the time constant --tau (seconds, a range);
  * he can play the ball when his body's centre is within reach of the ball's centre, measured along the grass:
    --stride for a foot stretched out while running, --slide for a full-length slide (metres, ranges);
  * the goalkeeper does exactly what he did.

Every uncertain input is drawn at random many times (a Monte Carlo run): measurement errors from their measured
spread, assumptions evenly from their ranges. What comes out:
  * how far Isak's body would have been from the ball when the goalkeeper touched it;
  * how often his reach would have got to the ball before the goalkeeper;
  * the goalkeeper's margin: how much later he could have touched the ball and still been first. For this the
    ball is carried on past his touch as if nobody had touched it, bouncing the way it had been, and Isak
    chases it for another AFTER seconds.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from analysis import ball as flight  # noqa: E402
from player_speed import load as load_track, state as track_state  # noqa: E402

FPS = 50.0
AFTER = 0.6          # seconds past the keeper's touch that the what-if is followed
KEEP, REBOUND = 0.93, 0.85   # a bounce after the measured ones: share of speed kept over the grass, and upwards


def pair(text: str) -> tuple[float, float]:
    low, high = (float(v) for v in text.split(","))
    return low, high


def ball_track(path: dict, gather: dict, until: float, step: float = 0.004):
    """Times and places (t, X, Y, Z) of the ball from Isak's touch: the fitted path up to its last bounce, then
    free flight from that bounce, carried on to `until` as if the keeper had not been there. The bounces after
    the last measured one keep KEEP of the speed over the grass and REBOUND of the speed upwards (the four
    measured bounces before it kept 0.87 to 0.89 and 0.80 to 0.97; the last one kept more over the grass)."""
    bounce = gather["bounce"]
    rows = sorted((v["t"], *v["pos"]) for v in path["frames"].values() if v["t"] < bounce["t"] - 1e-9)
    k = flight.drag_factor(gather["cd"])
    t, p, v = float(bounce["t"]), tuple(bounce["position"]), tuple(gather["velocity_after"])
    rows.append((t, *p))
    while t < until:
        p, v = flight.advance(p, v, step, k, gather["g"])
        t += step
        if p[2] < flight.RADIUS and v[2] < 0:
            p = (p[0], p[1], 2 * flight.RADIUS - p[2])
            v = (v[0] * KEEP, v[1] * KEEP, -v[2] * REBOUND)
        rows.append((t, *p))
    return np.array(rows)


def start_state(args, t0: float) -> dict:
    isak = track_state(load_track(args.isak, "trunk_world"), t0, args.window, args.side)
    if isak is None:
        raise SystemExit(f"no track for Isak around {t0} s")
    return isak


def run(args, t0: float, samples: int, rng) -> dict:
    path = json.loads(Path(args.ball_path).read_text(encoding="utf-8"))
    gather = json.loads(Path(args.gather).read_text(encoding="utf-8"))
    first, last = (v / FPS for v in pair(args.touch))
    ball = ball_track(path, gather, last + AFTER + 0.1)
    touch = next(e for e in path["events"] if e["kind"] == "touch")
    isak = start_state(args, t0)

    def ball_at(t):
        return np.column_stack([np.interp(t, ball[:, 0], ball[:, 1]), np.interp(t, ball[:, 0], ball[:, 2])])

    n = samples
    t_touch = rng.uniform(first, last, n)
    # the ball's heading near the keeper's touch, for shifting it along its path by its measurement error
    heading_ball = ball_at(np.array([last])) - ball_at(np.array([last - 0.1]))
    heading_ball = (heading_ball / np.linalg.norm(heading_ball))[0]
    ball_shift = rng.normal(0.0, args.ball_sigma, n)[:, None] * heading_ball[None, :]
    spot = ball_at(t_touch) + ball_shift

    velocity = np.array(isak["velocity"])
    along = velocity / np.linalg.norm(velocity)
    place = np.array(isak["pos"])[None, :] + rng.normal(0.0, args.place_sigma, n)[:, None] * along[None, :]
    speed0 = np.clip(rng.normal(isak["speed"], np.hypot(isak["speed_error"], args.speed_sigma), n), 6.0, None)
    vmax = np.maximum(rng.uniform(*pair(args.vmax), n), speed0)
    tau = rng.uniform(*pair(args.tau), n)
    lateral = rng.uniform(*pair(args.lateral), n)
    reach = {"stride": rng.uniform(*pair(args.stride), n), "slide": rng.uniform(*pair(args.slide), n)}

    # run on in two dimensions: turn towards the aim no harder than the sideways acceleration allows
    state = {"p": place.copy(), "v": speed0.copy(), "h": np.full(n, np.arctan2(along[1], along[0])), "now": np.full(n, t0),
             "travelled": np.zeros(n)}
    caught = {name: np.full(n, np.inf) for name in reach}
    # at the start the ball has only just left his foot and is still within reach while it runs away from him;
    # catching it means getting back within reach after it has been out of reach
    been_out = {name: np.zeros(n, dtype=bool) for name in reach}

    def step(dt, aim):
        p, v, h = state["p"], state["v"], state["h"]
        want = np.arctan2(aim[:, 1] - p[:, 1], aim[:, 0] - p[:, 0])
        turn = (want - h + np.pi) % (2 * np.pi) - np.pi
        limit = lateral / v * dt
        h = h + np.clip(turn, -limit, limit)
        v = v + (vmax - v) / tau * dt
        p = p + (v * dt)[:, None] * np.column_stack([np.cos(h), np.sin(h)])
        state.update(p=p, v=v, h=h, now=state["now"] + dt, travelled=state["travelled"] + v * dt)
        gap_now = np.linalg.norm(ball_at(state["now"]) + ball_shift - p, axis=1)
        for name in reach:
            been_out[name] |= gap_now > reach[name]
            hit = (gap_now <= reach[name]) & been_out[name] & np.isinf(caught[name])
            caught[name][hit] = state["now"][hit]

    steps = 400
    dt = (t_touch - t0) / steps
    for _ in range(steps):  # up to the keeper's touch he runs at the spot where the ball will be then
        step(dt, spot)
    gap = np.linalg.norm(spot - state["p"], axis=1)
    speed_at_touch, travelled = state["v"].copy(), state["travelled"].copy()
    distance = np.linalg.norm(spot - place, axis=1)
    dt = np.full(n, 0.004)
    for _ in range(int(round(AFTER / 0.004))):  # after it, he chases the ball as if the keeper were not there
        step(dt, ball_at(state["now"]) + ball_shift)

    out = {"t0": t0, "samples": n, "isak": isak, "touch_window": [first, last],
           "spot": [float(c) for c in ball_at(np.array([(first + last) / 2]))[0]],
           "distance": float(np.median(distance)), "seconds": float(np.median(t_touch) - t0),
           "gap": summary(gap), "travelled": summary(travelled), "speed_at_touch": summary(speed_at_touch), "cases": {}}
    out["draws"] = {"gap": gap, "vmax": vmax, "tau": tau, "speed0": speed0, "t_touch": t_touch, "distance": distance}
    for name in reach:
        margin = caught[name] - t_touch  # positive: the keeper was first by this long; infinite: never caught
        out["cases"][name] = {"reach": pair(getattr(args, name)), "short": summary(gap - reach[name]),
                              "isak_first": float(np.mean(margin < 0)), "margin": summary(np.minimum(margin, AFTER)),
                              "uncaught": float(np.mean(np.isinf(margin))),
                              "needed_mean_speed": summary((distance - reach[name]) / (t_touch - t0))}
        out["draws"][name] = reach[name]
        out["draws"][f"margin_{name}"] = margin
    out["touch_event"] = {"t": touch["t"], "position": touch["position"]}
    return out


def summary(values) -> dict:
    low, q1, mid, q3, high = np.percentile(values, [2.5, 16, 50, 84, 97.5])
    return {"median": float(mid), "low68": float(q1), "high68": float(q3), "low95": float(low), "high95": float(high),
            "mean": float(np.mean(values)), "sd": float(np.std(values))}


def one(args, t0: float, speed0: float, vmax: float, tau: float, place_shift: float = 0.0) -> dict:
    """One run with every input fixed (no random draws): the distance left and the path Isak would have run."""
    path = json.loads(Path(args.ball_path).read_text(encoding="utf-8"))
    gather = json.loads(Path(args.gather).read_text(encoding="utf-8"))
    first, last = (v / FPS for v in pair(args.touch))
    ball = ball_track(path, gather, last + AFTER + 0.1)
    isak = start_state(args, t0)
    t_touch = (first + last) / 2
    spot = np.array([np.interp(t_touch, ball[:, 0], ball[:, 1]), np.interp(t_touch, ball[:, 0], ball[:, 2])])
    velocity = np.array(isak["velocity"])
    along = velocity / np.linalg.norm(velocity)
    p, v, h = np.array(isak["pos"]) + place_shift * along, speed0, float(np.arctan2(along[1], along[0]))
    lateral = float(np.mean(pair(args.lateral)))
    dt, dense = 0.001, []
    for index in range(int(round((t_touch + AFTER - t0) / dt)) + 1):
        dense.append((t0 + index * dt, float(p[0]), float(p[1]), float(v)))
        want = np.arctan2(spot[1] - p[1], spot[0] - p[0])
        turn = (want - h + np.pi) % (2 * np.pi) - np.pi
        h += float(np.clip(turn, -lateral / v * dt, lateral / v * dt))
        v += (vmax - v) / tau * dt
        if np.linalg.norm(spot - p) > 0.02:  # the drawn path stops at the spot rather than running through it
            p = p + v * dt * np.array([np.cos(h), np.sin(h)])
    dense = np.array(dense)

    def at(when):
        return [float(np.interp(when, dense[:, 0], dense[:, k])) for k in (1, 2, 3)]

    x, y, speed = at(t_touch)
    times = np.arange(np.ceil(t0 * FPS - 1e-6), np.floor((t_touch + AFTER) * FPS + 1e-6) + 1) / FPS
    return {"speed0": speed0, "vmax": vmax, "tau": tau, "t_touch": t_touch, "spot": [float(spot[0]), float(spot[1])],
            "gap": float(np.hypot(spot[0] - x, spot[1] - y)), "speed_at_touch": speed,
            "path": [[round(float(t), 3), *at(float(t))] for t in times]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("ball_path")
    parser.add_argument("gather")
    parser.add_argument("isak")
    parser.add_argument("out")
    parser.add_argument("--t0", type=float, default=5.50)
    parser.add_argument("--window", type=float, default=0.30)
    parser.add_argument("--side", choices=("before", "both"), default="before",
                        help="before: only his positions up to --t0 give his start; both: a window centred on it")
    parser.add_argument("--touch", default="349.7,350.8", help="the keeper's first touch, in main-camera frames")
    parser.add_argument("--samples", type=int, default=200000)
    parser.add_argument("--seed", type=int, default=20261122)
    parser.add_argument("--vmax", default="9.2,9.8")
    parser.add_argument("--tau", default="0.8,1.4")
    parser.add_argument("--lateral", default="3.0,6.0", help="sideways acceleration while turning, m/s^2")
    parser.add_argument("--stride", default="1.0,1.25")
    parser.add_argument("--slide", default="1.35,1.6")
    parser.add_argument("--speed-sigma", type=float, default=0.15)
    parser.add_argument("--place-sigma", type=float, default=0.15)
    parser.add_argument("--ball-sigma", type=float, default=0.05)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    result = run(args, args.t0, args.samples, rng)
    isak, draws = result["isak"], result.pop("draws")
    seconds = result["seconds"]

    print(f"Isak at {args.t0:.2f} s: ({isak['pos'][0]:.2f}, {isak['pos'][1]:.2f}), {isak['speed']:.2f} +-{isak['speed_error']:.2f} m/s "
          f"({isak['speed'] * 3.6:.1f} km/h), heading ({isak['heading'][0]:+.2f}, {isak['heading'][1]:+.2f}); "
          f"{isak['n']} positions, window {args.window:.2f} s, side {args.side}")
    print(f"keeper's first touch: {result['touch_window'][0]:.3f} to {result['touch_window'][1]:.3f} s, ball at "
          f"({result['spot'][0]:.2f}, {result['spot'][1]:.2f}); that is {result['distance']:.2f} m from Isak, {seconds:.3f} s later")
    print(f"to have his body's centre AT the ball then he would have had to average {result['distance'] / seconds:.2f} m/s "
          f"({result['distance'] / seconds * 3.6:.1f} km/h)")

    print("\nfixed cases: start speed, top speed, time constant -> distance from his body's centre to the ball at the keeper's touch")
    sigma0 = float(np.hypot(isak["speed_error"], args.speed_sigma))
    cases = [("keeps the speed he had", isak["speed"], isak["speed"], 1.0),
             ("middle of the ranges", isak["speed"], float(np.mean(pair(args.vmax))), float(np.mean(pair(args.tau)))),
             ("best of the ranges", isak["speed"] + sigma0, pair(args.vmax)[1], pair(args.tau)[0]),
             ("league-record pace at once", 10.38, 10.38, 1.0)]
    fixed = {}
    for label, speed0, vmax, tau in cases:
        got = one(args, args.t0, speed0, max(vmax, speed0), tau)
        fixed[label] = got
        print(f"  {label:28s} {speed0:5.2f} -> {max(vmax, speed0):5.2f} m/s, tau {tau:.1f} s:  {got['gap']:.2f} m "
              f"(his speed then {got['speed_at_touch']:.2f} m/s)")

    def show(got):
        g = got["gap"]
        text = f"distance left {g['median']:.2f} m (68% {g['low68']:.2f} to {g['high68']:.2f}; 95% {g['low95']:.2f} to {g['high95']:.2f})"
        for name, case in got["cases"].items():
            m = case["margin"]
            text += (f"; {name}: Isak first {case['isak_first'] * 100:.1f}%, keeper's margin {m['median']:.3f} s "
                     f"(95% {m['low95']:.3f} to {m['high95']:.3f})")
        return text

    g = result["gap"]
    print(f"\nMonte Carlo, {result['samples']} draws")
    print(f"  distance from his body's centre to the ball when the keeper touches it: {g['median']:.2f} m "
          f"(68% {g['low68']:.2f} to {g['high68']:.2f}; 95% {g['low95']:.2f} to {g['high95']:.2f})")
    s = result["speed_at_touch"]
    print(f"  his speed by then: {s['median']:.2f} m/s ({s['median'] * 3.6:.1f} km/h; 95% {s['low95'] * 3.6:.1f} to {s['high95'] * 3.6:.1f})")
    for name, case in result["cases"].items():
        sh, m, ne = case["short"], case["margin"], case["needed_mean_speed"]
        print(f"  {name} (reach {case['reach'][0]:.2f} to {case['reach'][1]:.2f} m): short by {sh['median']:.2f} m "
              f"(68% {sh['low68']:.2f} to {sh['high68']:.2f}; 95% {sh['low95']:.2f} to {sh['high95']:.2f}); "
              f"Isak first in {case['isak_first'] * 100:.1f}% of draws; the keeper could have been {m['median']:.3f} s later "
              f"and still first (68% {m['low68']:.3f} to {m['high68']:.3f}; 95% {m['low95']:.3f} to {m['high95']:.3f}; "
              f"never caught within {AFTER} s: {case['uncaught'] * 100:.1f}%); needed average {ne['median']:.2f} m/s ({ne['median'] * 3.6:.1f} km/h)")

    # how much each input moves the answer: the correlation of each draw with the distance left
    print("\nwhat moves the distance left (correlation with it, and the change from the input's low to high tenth):")
    swings = {}
    for name in ("vmax", "tau", "speed0", "t_touch", "distance"):
        values = draws[name]
        low, high = np.percentile(values, [10, 90])
        change = float(np.mean(draws["gap"][values >= high]) - np.mean(draws["gap"][values <= low]))
        swings[name] = {"correlation": float(np.corrcoef(values, draws["gap"])[0, 1]), "swing": change}
        print(f"  {name:9s} {swings[name]['correlation']:+.2f}   {change:+.2f} m")

    # the chance of being first for any reach, and for any delay of the keeper
    reaches = np.round(np.arange(0.6, 2.41, 0.05), 2)
    chance = [float(np.mean(draws["gap"] <= r)) for r in reaches]
    print("\nreach (m) -> share of draws in which the ball is within that reach when the keeper touches it:")
    print("  " + ", ".join(f"{r:.1f}: {c * 100:.0f}%" for r, c in zip(reaches, chance) if abs(r * 10 - round(r * 10)) < 1e-6))
    delays = np.round(np.arange(-0.10, 0.401, 0.02), 2)
    delay_curve = {name: [float(np.mean(draws[f"margin_{name}"] < d)) for d in delays] for name in ("stride", "slide")}
    print("\nif the keeper had touched the ball this much later (s) -> share of draws in which Isak is first (stride / slide):")
    print("  " + ", ".join(f"{d:+.2f}: {a * 100:.0f}/{b * 100:.0f}%" for d, a, b in zip(delays, delay_curve["stride"], delay_curve["slide"])
                           if abs(d * 20 - round(d * 20)) < 1e-6))

    # the same run with one assumption changed at a time
    print("\none thing changed at a time (50,000 draws each):")
    changes = [("as modelled", {}),
               ("he holds his speed, no speeding up", {"vmax": "0,0"}),
               ("top speed 9.0 to 9.5 m/s", {"vmax": "9.0,9.5"}),
               ("top speed 9.5 to 10.0 m/s", {"vmax": "9.5,10.0"}),
               ("start speed from a window centred on the contact", {"side": "both"}),
               ("no allowance for where his body's centre is", {"place_sigma": 0.02}),
               ("speed error 0.40 m/s", {"speed_sigma": 0.40}),
               ("keeper's touch at 7.008 to 7.018 s", {"touch": "350.4,350.9"})]
    scenarios = []
    for index, (label, change) in enumerate(changes):
        got = run(argparse.Namespace(**{**vars(args), **change}), args.t0, 50000, np.random.default_rng(args.seed + 1000 + index))
        got.pop("draws")
        scenarios.append({"label": label, "change": change, "start_speed": got["isak"]["speed"], "gap": got["gap"],
                          "stride": got["cases"]["stride"]["isak_first"], "slide": got["cases"]["slide"]["isak_first"],
                          "margin_stride": got["cases"]["stride"]["margin"]["median"],
                          "margin_slide": got["cases"]["slide"]["margin"]["median"]})
        print(f"  {label:50s} {show(got)}")

    # other starting moments
    others = {}
    for other in (5.40, 5.60):
        if abs(other - args.t0) < 1e-6:
            continue
        got = run(args, other, 50000, np.random.default_rng(args.seed + int(other * 100)))
        got.pop("draws")
        others[f"{other:.2f}"] = got
        print(f"\nstarting the what-if at {other:.2f} s instead: Isak ({got['isak']['pos'][0]:.2f}, {got['isak']['pos'][1]:.2f}) at "
              f"{got['isak']['speed']:.2f} m/s; {show(got)}")

    histogram, edges = np.histogram(draws["gap"], bins=np.arange(0.0, 3.6, 0.05))
    result.update({"fixed": fixed, "swings": swings, "reach_curve": {"reach": reaches.tolist(), "isak_first": chance},
                   "keeper_delay": {"delay": delays.tolist(), **delay_curve}, "scenarios": scenarios,
                   "gap_histogram": {"edges": edges.tolist(), "counts": histogram.tolist()}, "other_starts": others,
                   "inputs": {**{k: getattr(args, k) for k in ("vmax", "tau", "lateral", "stride", "slide", "speed_sigma",
                                                                "place_sigma", "ball_sigma", "touch", "window", "side", "seed")},
                              "after": AFTER, "bounce_keep": KEEP, "bounce_rebound": REBOUND}})
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=0), encoding="utf-8")
    print(f"\nwritten to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
