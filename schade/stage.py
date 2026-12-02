"""This incident's measured scene on one clock, for the drawings: the ball, Schade (7), the United 15 and the
goalkeeper (1), readable at any moment.

The clock is the main camera's: frame n of the highlights is n / 50 seconds (so 26190, the leg contact, is
523.80 s). Every place is in this incident's pitch frame (`schade/ground.py`): X from the attacked goal line, Y
across, 0 at the goal's centre and positive towards the main camera, in metres.

Where each track comes from (`schade/README.md` has the measurements):
- the ball: `schade/data/tracks/ball_merged.json`, smoothed. Legs hide it from 26144 to 26187; there it runs on a
  smooth curve through the partial readings to the turn at Schade's touch (26184), where the line before the touch
  (heading about 219 degrees) meets the clean roll after it (from 26188).
- Schade: his trunk on the main camera (`schade_main.json`), smoothed, to 26190; after that he is falling, so the
  drawing carries him on along his line for 0.3 s and holds him there.
- the 15: his trunk the same way (`yoro_main.json`, tracked by his red kit, 239 of 241 frames, 25960 to 26200), to
  26200; then on at his last speed for 0.1 s, and held. The places after 26200 (the 15) and 26190 (Schade) are
  drawn, not measured: within about half a metre.
- Each trunk is the centre of a kit-coloured patch, placed on the pitch at that patch's own height (TRUNK_HEIGHT),
  found from the player's feet read at four frames (FEET_READ): the height at which the patch's line of sight
  passes over the middle of his feet. Schade's navy shirt and navy shorts make one patch centred at his hips,
  0.87 m (0.79 to 0.95); the 15's red shirt over white shorts one at his chest, 1.16 m (1.05 to 1.27). The tracker
  placed both at 1.1 m, which put Schade about 0.9 m too near the main camera and drew him in front of the 15 at
  the leg contact, where the broadcast shows him behind (corrected 1 December 2026).
- the goalkeeper: his feet read at seven frames from 26140 to 26225, joined straight and held outside them.
- United's 5, 2 and 23 at the leg contact (26190), read the same way.

Usage (prints the places at a few moments; --heights prints each trunk's height at the frames read; --run prints
Schade's straight run from FIRST to LAST, and where that line points from his place at AT, LAST if not given):
    python -I schade/stage.py [--heights | --run FIRST LAST [AT]]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analysis import camera, pitch  # noqa: E402

TRACKS = ROOT / "schade" / "data" / "tracks"
CAMS = ROOT / "schade" / "data" / "cams" / "pass2.json"
FPS = 50.0

# Moments, in main-camera frames (`schade/README.md`, "The order of events")
FIRST = 25960        # the first frame both players are tracked: Schade near halfway
PUSH = 26141         # Schade's push: the ball bends in towards the goal
HOLD = (26168, 26185)   # the 15's right hand on Schade's left arm
TURN = 26184         # Schade's boot on the ball turns it away from goal (26183 to 26186)
CLEAR = 26188        # the first frame with grass between the ball and every boot and leg
CONTACT = 26190      # the leg contact: the frame the chance is read at
FOOT = 26198         # Schade's right foot comes down over the 15's shin (26197 to 26199)
FALL = 26201         # his fall begins (26199 to 26205 on the main camera)
LINE = 26246         # the ball crosses the goal line (26245 to 26247)
LAST = 26262         # the last frame the drawings use

KEEPER = {26140: (4.25, 4.41), 26155: (3.42, 4.26), 26170: (2.60, 4.22), 26185: (2.29, 4.25), 26190: (1.94, 4.25),
          26205: (1.68, 4.33), 26225: (1.55, 4.67)}
OTHERS = {"united_5": (21.3, 13.1), "united_2": (23.1, -0.5), "united_23": (28.7, 20.8)}
YORO_BOOT = (6.86, 10.71)    # a dark boot, probably the 15's, at 26190
SCHADE_BOOT = (6.65, 10.99)  # Schade's right boot at 26190
BALL_Z = 0.11
YORO_LAST = 26200            # the last frame of the 15's track

# The middle of each player's feet on the main camera (pixels, read by eye on 3x crops; at 26190 Schade's planted
# right boot and the 15's front boot), and the height of each tracked kit patch found from them (`--heights`)
FEET_READ = {"yoro": {26120: (1283.0, 575.0), 26150: (1364.7, 561.3), 26176: (1386.7, 532.7), 26190: (1428.0, 522.0)},
             "schade": {26120: (1375.0, 567.0), 26150: (1473.7, 558.0), 26176: (1477.5, 522.0),
                        26190: (1456.0, 508.0)}}
TRUNK_HEIGHT = {"yoro": 1.16, "schade": 0.87}


def seconds(frame: float) -> float:
    return frame / FPS


def frame_of(t: float) -> float:
    return t * FPS


def _smooth(frames: np.ndarray, values: np.ndarray, width: int) -> np.ndarray:
    """A moving average over `width` frames, on a track already filled at every frame. The ends are padded by
    reflecting the track through its end points, so a steady run keeps its end place (a mirror pad would pull the
    last place back towards the earlier ones)."""
    if width <= 1:
        return values
    half = width // 2
    padded = np.concatenate([2.0 * values[0] - values[half:0:-1], values,
                             2.0 * values[-1] - values[-2:-half - 2:-1]])
    kernel = np.ones(width) / width
    return np.array([np.convolve(padded[:, k], kernel, mode="valid") for k in range(values.shape[1])]).T


def _filled(rows: dict[int, tuple], first: int, last: int) -> tuple[np.ndarray, np.ndarray]:
    frames = np.arange(first, last + 1)
    known = sorted(n for n in rows if first <= n <= last)
    xs = np.array([rows[n][0] for n in known])
    ys = np.array([rows[n][1] for n in known])
    return frames, np.column_stack([np.interp(frames, known, xs), np.interp(frames, known, ys)])


def _fit_line(rows: dict[int, tuple], first: int, last: int) -> tuple[np.ndarray, np.ndarray]:
    """A straight line through a stretch of a track: (place at `first`, velocity a frame)."""
    known = [n for n in range(first, last + 1) if n in rows]
    t = np.array(known, dtype=float) - first
    places = np.array([rows[n] for n in known])
    design = np.column_stack([np.ones_like(t), t])
    solution, *_ = np.linalg.lstsq(design, places, rcond=None)
    return solution[0], solution[1]


class Stage:
    def __init__(self, tracks: Path = TRACKS):
        self.frames = np.arange(FIRST, LAST + 1)
        self.t = self.frames / FPS
        self.cams = json.loads(CAMS.read_text(encoding="utf-8"))["frames"]
        self.tracks = {"ball": self._ball(tracks), "schade": self._schade(tracks), "yoro": self._yoro(tracks),
                       "keeper": self._keeper()}

    # ---- the tracks, one place a frame from FIRST to LAST
    def _ball(self, tracks: Path) -> np.ndarray:
        raw = json.loads((tracks / "ball_merged.json").read_text(encoding="utf-8"))
        rows = {int(n): tuple(v["ground"]) for n, v in raw.items() if v.get("found") and "ground" in v}
        # the dribble, smoothed, to the push
        frames, early = _filled({n: rows[n] for n in rows if n <= PUSH}, FIRST, PUSH)
        early = _smooth(frames, early, 9)
        # the clean roll after the touch: a smooth curve (a quadratic in time on each axis) through 26188 to LAST
        late_frames = [n for n in range(CLEAR, LAST + 1) if n in rows]
        tt = np.array(late_frames, dtype=float) - CLEAR
        late_xy = np.array([rows[n] for n in late_frames])
        coefficients = [np.polyfit(tt, late_xy[:, k], 3) for k in range(2)]

        def late(n):
            return np.array([np.polyval(coefficients[k], n - CLEAR) for k in range(2)])

        # the turn: the line before the touch (the partial readings 26176 to 26183) meets the roll after it
        start, step = _fit_line(rows, 26176, 26183)
        before_at_turn = start + step * (TURN - 26176)
        after_velocity = (late(CLEAR + 1) - late(CLEAR - 1)) / 2.0
        after_at_turn = late(CLEAR) - after_velocity * (CLEAR - TURN)
        turn = (before_at_turn + after_at_turn) / 2.0
        self.turn_place = turn
        self.before_velocity = step * FPS            # m/s, the ball's line into the touch
        self.after_velocity = after_velocity * FPS   # m/s, its line out of it
        # hidden by legs from the push to the touch: a smooth curve through the partial readings, ending on the
        # line before the touch
        keys = {PUSH: early[-1], 26151: rows[26151], 26154: rows[26154], 26156: rows[26156],
                26176: start, TURN: turn}
        key_frames = sorted(keys)
        key_xy = np.array([keys[n] for n in key_frames])
        hidden = np.arange(PUSH, TURN + 1)
        from scipy.interpolate import PchipInterpolator
        middle = np.column_stack([PchipInterpolator(key_frames, key_xy[:, k])(hidden) for k in range(2)])
        # from the touch to the first clear frame, straight
        bridge = np.array([turn + (late(CLEAR) - turn) * (n - TURN) / (CLEAR - TURN) for n in range(TURN, CLEAR + 1)])
        tail = np.array([late(n) for n in range(CLEAR, LAST + 1)])
        xy = np.vstack([early[:-1], middle[:-1], bridge[:-1], tail])
        return np.column_stack([xy, np.full(len(xy), BALL_Z)])

    def _trunk(self, name: str, tracks: Path, last: int, width: int) -> dict[int, tuple]:
        """A player's trunk on the main camera to `last`, placed at his kit patch's own height, filled and
        smoothed."""
        frames = json.loads((tracks / f"{name}_main.json").read_text(encoding="utf-8"))["frames"]
        rows = {}
        for n, v in frames.items():
            if v.get("found") and v.get("trunk") and n in self.cams and int(n) <= last:
                cam = np.array(self.cams[n]["cam"], dtype=float)
                rows[int(n)] = tuple(camera.backproject([v["trunk"]], cam, TRUNK_HEIGHT[name])[0, :2])
        f, xy = _filled(rows, FIRST, last)
        xy = _smooth(f, xy, width)
        return {int(n): tuple(p) for n, p in zip(f, xy)}

    def _carry(self, rows: dict[int, tuple], keys: dict[int, tuple]) -> np.ndarray:
        """A track measured to its last frame, then drawn on through `keys` (eased between them) and held."""
        last_measured = max(rows)
        out = []
        points = {last_measured: np.array(rows[last_measured]), **{n: np.array(p) for n, p in keys.items()}}
        marks = sorted(points)
        for n in self.frames:
            if n <= last_measured:
                out.append(rows[int(n)])
                continue
            if n >= marks[-1]:
                out.append(tuple(points[marks[-1]]))
                continue
            i = max(k for k in range(len(marks) - 1) if marks[k] <= n)
            a, b = marks[i], marks[i + 1]
            u = (n - a) / (b - a)
            u = u * u * (3 - 2 * u) if i > 0 else u     # leave the measured track at its own speed
            out.append(tuple(points[a] + (points[b] - points[a]) * u))
        return np.array(out)

    def _schade(self, tracks: Path) -> np.ndarray:
        rows = self._trunk("schade", tracks, CONTACT, 7)
        at = np.array(rows[CONTACT])
        heading = math.radians(211.0)        # his line over 26150 to 26185
        ahead = at + 1.6 * np.array([math.cos(heading), math.sin(heading)])
        return self._carry(rows, {FALL + 4: tuple(ahead)})

    def _yoro(self, tracks: Path) -> np.ndarray:
        rows = self._trunk("yoro", tracks, YORO_LAST, 7)
        last = np.array(rows[YORO_LAST])
        step = (last - np.array(rows[YORO_LAST - 4])) / 4.0     # a frame, at the end of his track
        return self._carry(rows, {YORO_LAST + 5: tuple(last + 5 * step)})

    def _keeper(self) -> np.ndarray:
        marks = sorted(KEEPER)
        xs = np.interp(self.frames, marks, [KEEPER[n][0] for n in marks])
        ys = np.interp(self.frames, marks, [KEEPER[n][1] for n in marks])
        return np.column_stack([xs, ys])

    # ---- reading them
    def at(self, name: str, t: float) -> np.ndarray:
        """The place at a moment (seconds on the main camera's clock), joined straight between frames and held
        outside the drawn stretch."""
        track = self.tracks[name]
        n = min(max(frame_of(t), FIRST), LAST)
        i = min(int(n - FIRST), len(track) - 2)
        w = n - FIRST - i
        return track[i] + (track[i + 1] - track[i]) * w

    def trail(self, name: str, t0: float, t1: float) -> np.ndarray:
        """The path between two moments, starting exactly at t0 and ending exactly at t1."""
        t0, t1 = max(t0, self.t[0]), min(t1, self.t[-1])
        if t1 <= t0:
            return np.empty((0, self.tracks[name].shape[1]))
        inside = (self.t > t0 + 1e-9) & (self.t < t1 - 1e-9)
        return np.vstack([self.at(name, t0), self.tracks[name][inside], self.at(name, t1)])

    def velocity(self, name: str, t: float, span: float = 0.08) -> np.ndarray:
        a, b = self.at(name, t - span / 2), self.at(name, t + span / 2)
        return (b[:2] - a[:2]) / span

    def speed(self, name: str, t: float, span: float = 0.08) -> float:
        return float(np.hypot(*self.velocity(name, t, span)))


def heading(vector) -> float:
    """A direction on the pitch in degrees, as the log gives them: 180 runs straight at the goal line, more than
    180 turns in towards the goal's centre from this side."""
    return math.degrees(math.atan2(vector[1], vector[0])) % 360.0


def crossing(place, velocity) -> float | None:
    """Where a straight line from `place` along `velocity` meets the goal line (its Y), if it does."""
    if velocity[0] >= 0:
        return None
    s = -place[0] / velocity[0]
    return float(place[1] + velocity[1] * s)


def trunk_heights(tracks: Path = TRACKS) -> dict[str, dict[int, float]]:
    """At each frame in FEET_READ, the height at which a player's tracked patch stands: where its line of sight
    passes over the middle of his feet (measured along the line towards the camera; a place on that line is
    straight in the height, so two heights give it exactly)."""
    cams = json.loads(CAMS.read_text(encoding="utf-8"))["frames"]
    out: dict[str, dict[int, float]] = {}
    for name, feet in FEET_READ.items():
        frames = json.loads((tracks / f"{name}_main.json").read_text(encoding="utf-8"))["frames"]
        out[name] = {}
        for n, px in feet.items():
            cam = np.array(cams[str(n)]["cam"], dtype=float)
            ground = camera.backproject([px], cam, 0.0)[0, :2]
            low, high = (camera.backproject([frames[str(n)]["trunk"]], cam, h)[0, :2] for h in (0.0, 2.0))
            toward = (cam[:2] - ground) / np.linalg.norm(cam[:2] - ground)
            out[name][n] = 2.0 * float(np.dot(ground - low, toward)) / float(np.dot(high - low, toward))
    return out


def main() -> int:
    if "--heights" in sys.argv[1:]:
        for name, rows in trunk_heights().items():
            values = list(rows.values())
            print(f"{name}: " + ", ".join(f"{n} {h:.2f} m" for n, h in rows.items())
                  + f"; mean {np.mean(values):.2f} m (used {TRUNK_HEIGHT[name]:.2f})")
        return 0
    stage = Stage()
    if "--run" in sys.argv[1:]:
        frames = [int(a) for a in sys.argv[sys.argv.index("--run") + 1:]]
        first, last, at = frames[0], frames[1], frames[2] if len(frames) > 2 else frames[1]
        a, b, p = (stage.at("schade", seconds(n)) for n in (first, last, at))
        run = (b[0] - a[0], b[1] - a[1])
        dist, dt = math.hypot(*run), (last - first) / FPS
        print(f"Schade {first} to {last}: {dist:.2f} m in {dt:.2f} s, {dist / dt:.2f} m/s ({dist / dt * 3.6:.1f} km/h), "
              f"heading {heading(run):.1f}")
        post, centre = heading((-p[0], pitch.GOAL_HALF - p[1])), heading((-p[0], -p[1]))
        y = crossing(p, run)
        meets = "never" if y is None else f"{y - pitch.GOAL_HALF:.2f} m outside the near post"
        print(f"from his place at {at}, ({p[0]:.2f}, {p[1]:.2f}): {post - heading(run):.1f} degrees outside the line to "
              f"the near post ({post:.1f}), {centre - heading(run):.1f} outside the line to the goal's centre "
              f"({centre:.1f}); it meets the goal line {meets}")
        return 0
    for n in (FIRST, 26100, PUSH, 26170, TURN, CLEAR, CONTACT, FOOT, FALL, 26225, LINE):
        t = seconds(n)
        b, s, y, k = (stage.at(name, t) for name in ("ball", "schade", "yoro", "keeper"))
        print(f"{n}: ball ({b[0]:6.2f}, {b[1]:6.2f})  schade ({s[0]:6.2f}, {s[1]:6.2f})  15 ({y[0]:6.2f}, {y[1]:6.2f})"
              f"  keeper ({k[0]:5.2f}, {k[1]:5.2f})  ball {stage.speed('ball', t):4.1f} m/s")
    before, after = stage.before_velocity, stage.after_velocity
    print(f"turn at ({stage.turn_place[0]:.2f}, {stage.turn_place[1]:.2f}); before {np.hypot(*before):.1f} m/s heading "
          f"{heading(before):.0f}, crossing the goal line at Y {crossing(stage.turn_place, before):.2f}; after "
          f"{np.hypot(*after):.1f} m/s heading {heading(after):.0f}, straight on would cross at Y "
          f"{crossing(stage.turn_place, after):.2f}")
    b = stage.at("ball", seconds(LINE))
    print(f"the drawn ball at {LINE}: ({b[0]:.2f}, {b[1]:.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
