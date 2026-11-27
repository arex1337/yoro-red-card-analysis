"""The pivotal scene, told the same way whatever it looks like.

Four parts: the run in (slowed), a pause at the contact, the race for the ball at quarter speed with the
"what if" Isak running on, and a pause at the goalkeeper's first touch. Every look draws from the State this
gives for a moment on screen, and takes its words from `Story.words`, which are filled in from the measurements.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from engine import Timeline

RUN_FROM = 4.90      # scene seconds where the clip starts
RUN_RATE = 0.30      # playback speed of the run in
RACE_RATE = 0.25     # playback speed of the race
PAUSE_CONTACT = 3.2  # seconds on screen
PAUSE_TOUCH = 5.0


@dataclass
class State:
    screen: float            # seconds since the clip's start
    part: str                # "run", "contact", "race" or "touch"
    into: float              # seconds into this part, on screen
    left: float              # seconds of this part still to come, on screen
    t: float                 # scene seconds (the reference clock)
    since: float             # scene seconds since the contact
    rate: float              # playback speed; 0 while paused
    ball: np.ndarray         # X, Y, Z
    isak: np.ndarray         # the real Isak: X, Y
    yoro: np.ndarray
    keeper: np.ndarray
    ghost: np.ndarray | None       # the "what if" Isak: X, Y, speed (middle of the ranges); None before the contact
    ghost_slow: np.ndarray | None  # the same if he only keeps his speed
    ghost_fast: np.ndarray | None  # the same at the best of the ranges
    runner: np.ndarray       # whoever "Isak to the ball" is measured from: the real one before the contact
    gap: float               # runner's body centre to the ball's centre, along the grass (m)
    keeper_gap: float        # the keeper's trunk to the ball (m)
    isak_speed: float | None  # m/s: measured before the contact, modelled after it
    ball_speed: float | None  # m/s over the grass
    heading: np.ndarray | None = None  # the "what if" Isak's direction of travel (unit X, Y)
    spread: tuple | None = None        # how far ahead of and behind the drawn "what if" Isak 95% of the runs put him (m)


class Story:
    def __init__(self, scene_path, race_path):
        self.tl = Timeline(scene_path)
        self.scene = self.tl.data
        self.race = json.loads(Path(race_path).read_text(encoding="utf-8"))
        events = self.tl.events
        self.foul, self.touch, self.his_touch = events["foul"], events["keeper_touch"], events["isak_touch"]
        self.parts = [("run", RUN_FROM, self.foul, (self.foul - RUN_FROM) / RUN_RATE, RUN_RATE),
                      ("contact", self.foul, self.foul, PAUSE_CONTACT, 0.0),
                      ("race", self.foul, self.touch, (self.touch - self.foul) / RACE_RATE, RACE_RATE),
                      ("touch", self.touch, self.touch, PAUSE_TOUCH, 0.0)]
        self.length = sum(p[3] for p in self.parts)
        self.words = self._words()

    def start_of(self, part: str) -> float:
        start = 0.0
        for name, _, _, seconds, _ in self.parts:
            if name == part:
                return start
            start += seconds
        raise KeyError(part)

    def at(self, screen: float) -> State:
        screen = min(max(screen, 0.0), self.length - 1e-6)
        start = 0.0
        for name, t0, t1, seconds, rate in self.parts:
            if screen < start + seconds:
                into = screen - start
                return self._state(screen, name, into, seconds - into, t0 + (t1 - t0) * into / seconds, rate)
            start += seconds
        raise RuntimeError("past the end")

    def _state(self, screen, part, into, left, t, rate) -> State:
        tl = self.tl
        ball = tl.at("ball", t)
        isak, yoro, keeper = tl.hold("isak", t), tl.hold("yoro", t), tl.hold("lammens", t)
        after = t >= self.foul - 1e-9
        ghost = tl.at("ghost_middle", t) if after else None
        if part == "touch":
            # the scene's fiftieths straddle the touch; the model's own figure for the ball's place is exact
            ball = np.array([*self.race["spot"], ball[2]])
        runner = ghost[:2] if ghost is not None else isak[:2]
        heading = spread = None
        if ghost is not None:
            ahead = tl.at("ghost_middle", min(t + 0.04, self.touch + 0.02))
            behind = tl.at("ghost_middle", max(t - 0.04, self.foul))
            step = ahead[:2] - behind[:2]
            heading = step / max(1e-9, float(np.hypot(*step)))
            spread = self._spread(t - self.foul)
        if ghost is not None:
            speed = float(ghost[2])
        else:
            measured = tl.at("isak_speed", t)
            speed = None if measured is None else float(measured[0])
        return State(screen=screen, part=part, into=into, left=left, t=t, since=t - self.foul, rate=rate, ball=ball,
                     isak=isak[:2], yoro=yoro[:2], keeper=keeper[:2], ghost=ghost,
                     ghost_slow=tl.at("ghost_keeps", t) if after else None,
                     ghost_fast=tl.at("ghost_best", t) if after else None, runner=runner,
                     gap=float(np.hypot(*(ball[:2] - runner))), keeper_gap=float(np.hypot(*(ball[:2] - keeper[:2]))),
                     isak_speed=speed, ball_speed=tl.speed("ball", min(t, self.touch - 0.025), 0.04), heading=heading,
                     spread=spread)

    def _spread(self, since: float) -> tuple[float, float]:
        """How far ahead of and behind the middle "what if" Isak 95% of the runs are, `since` seconds after the
        contact. At the keeper's touch these are the model's own figures; before it they are joined to the allowance
        for where he started, growing with time as a speed error does."""
        gap = self.race["gap"]
        start = 1.96 * float(self.race["inputs"]["place_sigma"])
        out = []
        for end in (gap["median"] - gap["low95"], gap["high95"] - gap["median"]):
            rate = np.sqrt(max(end ** 2 - start ** 2, 0.0)) / self.race["seconds"]
            out.append(float(np.hypot(start, rate * max(since, 0.0))))
        return out[0], out[1]

    def gap_curve(self, step: float = 0.01):
        """Seconds since the contact, and the "what if" Isak's distance to the ball, up to the keeper's touch."""
        times = np.append(np.arange(self.foul, self.touch, step), self.touch)
        gaps = []
        for t in times:
            ghost, ball = self.tl.at("ghost_middle", float(t)), self.tl.at("ball", float(t))
            gaps.append(float(np.hypot(*(ball[:2] - ghost[:2]))))
        return times - self.foul, np.array(gaps)

    def _words(self) -> dict:
        race, events = self.race, self.tl.events
        isak = race["isak"]
        at_touch = self.tl.at("isak_speed", self.his_touch)
        start = self.at(self.start_of("contact") + 0.01)
        stride, slide = race["cases"]["stride"], race["cases"]["slide"]
        figures = {
            "isak_touch_kmh": float(at_touch[0]) * 3.6,
            "isak_kmh": isak["speed"] * 3.6,
            "ball_after_kmh": events["ball_speed_after_touch"] * 3.6,
            "goal_m": float(np.hypot(*isak["pos"])),
            "gap_start": start.gap,
            "end_kmh": race["speed_at_touch"]["median"] * 3.6,
            "gap": race["gap"]["median"], "gap_low": race["gap"]["low95"], "gap_high": race["gap"]["high95"],
            "stride_reach": stride["reach"][1], "slide_reach": slide["reach"][1],
            "stride_first": stride["isak_first"], "slide_first": slide["isak_first"],
            "slide_one_in": round(1.0 / slide["isak_first"]),
            "margin_stride": stride["margin"]["median"], "margin_slide": slide["margin"]["median"],
            "runs": race["samples"], "race_seconds": race["seconds"],
            "ball_lead_kmh": (start.ball_speed - isak["speed"]) * 3.6,
        }
        f = figures
        lines = {
            "run": ("8TH MINUTE", "Isak's touch",
                    f"He slows to {f['isak_touch_kmh']:.0f} km/h to take it. The ball leaves his foot at {f['ball_after_kmh']:.0f}."),
            "contact": ("THE CONTACT", "Yoro's arm reaches Isak",
                        f"{f['goal_m']:.0f} m from goal. The ball is {f['gap_start']:.1f} m ahead of him and pulling away."),
            "race": ("THE WHAT-IF", "What if Isak runs on?",
                     f"Same line and speed as before the contact, then speeding up to {f['end_kmh']:.0f} km/h."),
            "touch": ("THE RESULT", "Lammens gets there first",
                      f"Isak is {f['gap']:.1f} m from the ball. A stretched leg reaches {f['stride_reach']:g} m at most, "
                      f"a full slide {f['slide_reach']:g} m."),
        }
        odds = f"First to the ball: almost never in stride, about 1 run in {f['slide_one_in']} with a full slide."
        spread = f"95% of {f['runs']:,} runs: {f['gap_low']:.1f} to {f['gap_high']:.1f} m"
        return {"figures": figures, "lines": lines, "odds": odds, "spread": spread}


def kmh(speed: float | None) -> str:
    return "" if speed is None else f"{speed * 3.6:.0f}"


def clock(since: float, minus: str = "−") -> str:
    """Seconds from the contact with a sign. `minus` is for typefaces that lack the real minus sign."""
    sign = "+" if since >= -0.004 else minus
    return f"{sign}{abs(since):.2f} s"


def metres(value: float) -> str:
    """A distance to the tenth of a metre, which is as well as any of these is known."""
    return f"{value:.1f} m"
