"""Liverpool v Sunderland, the opener, in look A: what every picture of the film shares.

  Look     look A (video/look_matchday.py) without the first film's story, its goal at the right-hand end;
  Drawing  the first film's kit (video/kit.py) with this clip's frames, cameras, ball and players: the main
           camera's frames, broadcast or traced; the low camera's held picture, broadcast or traced; and the
           captions of a review cut.

The views of the ball at the line drawn to true scale, the charts and the cards are in cards.py. The pitch is
analysis/pitch.py's with its end markings turned to the right-hand goal (ground.py). The data are in data/, each file
saying where it comes from. The broadcast's frames come from work/liverpool-sunderland/frames/, which git ignores;
without them, or with footage off, every picture is drawn.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from lvs import ground

ground.install()

from analysis import pitch  # noqa: E402
from engine import H, W, Canvas, View, font, pitch_arcs, pitch_quads, vignette, wrap  # noqa: E402
from kit import FLOOR, Kit, on, tint  # noqa: E402,F401
from look_matchday import (ACCENT, BAHN, BALL, GLASS, GRASS, INK, LINE, MUTE, RED, RUNOFF, SOFT,  # noqa: E402,F401
                           WHITE, Matchday)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
FRAMES = ROOT / "work" / "liverpool-sunderland" / "frames"
MAIN, INSET, VAR = FRAMES / "main", FRAMES / "inset_all", FRAMES / "var"

YELLOW = (255, 212, 58)
CARD = (226, 32, 58)
BLUE = ((58, 110, 236), (26, 54, 150), (160, 192, 255))   # Sunderland's navy away kit, lifted to read on the grass
DARK = (5, 8, 12)
# The video's title in its two sentences: the long video's title card and the Short's end card show it
TITLE = ("Did the ball go out?", "I measured Liverpool's opener against Sunderland")
FURTHEST, PUSH = 379, 334   # main-camera frames: the ball furthest out, and Liverpool's 8 pushing it on
THRESHOLD = 11.14           # cm: the largest radius Law 2 allows (70 cm round)
LINE_CM = 12.0              # the widest line Law 1 allows; only its outer edge counts
CHECK, CHECK_ERROR = 15.4, 0.9   # the independent measurement of frame 379 (its own code, 3 December), cm
FULL = (0.0, 0.0, float(W), float(H))
FILM_BOX = (64.0, 0.0, 1856.0, 1008.0)   # a whole frame in the film: 16:9, clear of the captions' strip
CREDIT = "PICTURE: LIVERPOOL FC, HIGHLIGHTS"
PEOPLE = (("other", BLUE, ""), ("27", BLUE, "SUNDERLAND"), ("8", RED, "SZOBOSZLAI"))


def read(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class Look(Matchday):
    """Look A without the first film's story; its goal stands at the right-hand end."""

    def __init__(self):
        self.shade = vignette(W * 2, H * 2, strength=0.55, inner=0.25)
        self.quads, self.arcs = pitch_quads(), pitch_arcs()
        self.f_tag = font(BAHN, 19, "SemiBold")
        self.f_name = font(BAHN, 22, "SemiBold Condensed")
        self.f_shirt = font(BAHN, 22, "Bold Condensed")
        self.f_value = font(BAHN, 30, "Bold SemiCondensed")
        self.f_small = font(BAHN, 17, "SemiBold")
        self.f_row = font(BAHN, 23, "SemiBold SemiCondensed")
        self.f_num = font(BAHN, 30, "Bold SemiCondensed")
        self.f_clock = font(BAHN, 58, "Bold Condensed")
        self.f_kicker = font(BAHN, 22, "SemiBold")
        self.f_title = font(BAHN, 72, "Bold Condensed")
        self.f_sub = font(BAHN, 30, "SemiLight")
        self.tag_scale = 1.0

    def goal(self, c: Canvas, v: View):
        """The goal on the right-hand goal line, its net behind it."""
        end, half, high, deep = pitch.LENGTH, pitch.GOAL_HALF, pitch.GOAL_HEIGHT, 2.0
        net = (236, 242, 238, 70)
        for y in np.linspace(-half, half, 9):
            c.line(v.many([(end, y, high), (end + deep * 0.45, y, high), (end + deep, y, 0)]), fill=net, width=1.2,
                   round_caps=False)
        for z in (0.0, 0.8, 1.6):
            back = end + deep - deep * 0.55 * (z / high)
            c.line(v.many([(back, -half, z), (back, half, z)]), fill=net, width=1.2, round_caps=False)
        width = max(3.0, v.metres(0.12, (end, 0, 1.2)))
        for y in (half, -half):
            c.line(v.many([(end, y, 0), (end, y, high)]), fill=(250, 252, 250), width=width)
        c.line(v.many([(end, -half, high), (end, half, high)]), fill=(250, 252, 250), width=width)


class Drawing(Kit):
    """The first video's kit with this clip's frames, cameras, ball and players."""

    def __init__(self, footage: bool = True, size=(W, H)):
        self.look = look = Look()
        self.size = tuple(size)
        if self.size != (W, H):
            look.shade = vignette(self.size[0] * 2, self.size[1] * 2, strength=0.55, inner=0.25)
        self.footage = bool(footage and MAIN.exists() and INSET.exists())
        self.cams = {int(k): np.array(v, dtype=float) for k, v in read("cams.json")["frames"].items()}
        self.balls = {int(k): v for k, v in read("ball.json")["frames"].items()}
        self.low = read("low_camera.json")
        players = read("players.json")
        self.keys = {who: {int(n): self.view(int(n)).ground(px) for n, px in players[who].items()}
                     for who, _, _ in PEOPLE}
        self._grounds, self._pictures, self._insets, self._backdrops = {}, {}, {}, {}
        self.f_kicker = font(BAHN, 22, "SemiBold")
        self.f_title = font(BAHN, 72, "Bold Condensed")
        self.f_sub = font(BAHN, 30, "SemiLight")
        self.f_head = font(BAHN, 104, "Bold Condensed")
        self.f_huge = font(BAHN, 168, "Bold Condensed")
        self.f_big = font(BAHN, 58, "Bold Condensed")
        self.f_mid = font(BAHN, 38, "Bold SemiCondensed")
        self.f_body = font(BAHN, 31, "Regular")
        self.f_bold = font(BAHN, 31, "SemiBold")
        self.f_label = font(BAHN, 24, "SemiBold")
        self.f_note = font(BAHN, 22, "Regular")
        self.f_axis = font(BAHN, 22, "SemiBold SemiCondensed")
        self.f_small = font(BAHN, 20, "SemiBold")
        self.f_row = font(BAHN, 24, "SemiBold SemiCondensed")
        self.f_num = font(BAHN, 31, "Bold SemiCondensed")
        self.f_caption = font("seguisb.ttf", 27)
        # The figures every part draws, read from the data so that a picture follows its measurement
        furthest, cam = self.balls[FURTHEST], self.cams[FURTHEST]
        self.past = furthest["past_cm"]                                   # 15.26: the centre past the outer edge
        held = self.low["held"]
        self.low_past, self.low_cap = held["past_outer_edge_cm"], held["past_bound_from_ball_size_cm"]
        self.back = furthest["edge_y"] - cam[1]                            # 31.0 m from the camera to the line
        self.high = cam[2]                                                 # 14.8 m up
        across, up = furthest["world"][1] - cam[1], cam[2] - furthest["world"][2]
        self.shift = 11.0 * across / up                                    # 23.1 cm: where the centre appears
        self.seen = self.past - self.shift                                 # -7.8 cm: inside the edge, on the paint
        self.down = math.degrees(math.atan2(up, math.hypot(furthest["world"][0] - cam[0], across)))   # 18.7 degrees

    # ---- the clip, at any moment between its frames
    def cam(self, n: float) -> np.ndarray:
        first, last = min(self.cams), max(self.cams)
        n = min(max(n, first), last)
        lo = min(int(math.floor(n)), last - 1)
        return self.cams[lo] + (self.cams[lo + 1] - self.cams[lo]) * (n - lo)

    def view(self, n: float) -> View:
        return View(self.cam(n))

    def ball(self, n: float) -> np.ndarray:
        """The ball's centre on the pitch (metres) at a main-camera frame, fractions allowed."""
        first, last = min(self.balls), max(self.balls)
        n = min(max(n, first), last)
        lo = min(int(math.floor(n)), last - 1)
        a, b = np.array(self.balls[lo]["world"]), np.array(self.balls[lo + 1]["world"])
        return a + (b - a) * (n - lo)

    def path(self, a: float, b: float, step: float = 0.25) -> np.ndarray:
        steps = np.arange(a, b, step)
        return np.array([self.ball(n) for n in [*steps, b]])

    def place(self, who: str, n: float) -> np.ndarray:
        """Where a player stood (X, Y), joined straight between the frames his place was read on."""
        keys = self.keys[who]
        frames = sorted(keys)
        n = min(max(n, frames[0]), frames[-1])
        for a, b in zip(frames, frames[1:]):
            if n <= b:
                return keys[a] + (keys[b] - keys[a]) * ((n - a) / (b - a))
        return keys[frames[-1]]

    # ---- the main camera's pictures
    def traced(self, n: float, *, tags: bool = True, since: float | None = None, players: bool = True,
               ball: bool = True) -> Canvas:
        """Our drawing of main-camera frame n through the camera fitted to it: the pitch, the players near the ball
        as pieces, and the ball where it was measured, with its path from frame `since` if asked."""
        v, look = self.view(n), self.look
        c = self.ground(v, true=True)
        if since is not None and n > since:
            look.trail(c, v, self.path(since, n), BALL, 3.0, 220)
        tops = {}
        if players:
            for who, colours, _ in PEOPLE:
                look.footprint(c, v, self.place(who, n), colours, opacity=0.55 if who == "other" else 1.0)
            for who, colours, _ in sorted(PEOPLE, key=lambda p: -v.depth((*self.place(p[0], n), 0.0))):
                tops[who] = look.piece(c, v, self.place(who, n), colours, opacity=0.7 if who == "other" else 1.0)
        if ball:
            look.ball(c, v, self.ball(n))
        if tags:
            shown = [(who, colours, name) for who, colours, name in PEOPLE if name and who in tops]
            spots = {who: tops[who] for who, _, _ in shown}
            if len(spots) == 2:      # two names that would cover each other: the higher one moves clear above
                upper, lower = sorted(spots, key=lambda w: spots[w][1])
                wide = {who: self._tag_width(who, name) for who, _, name in shown}
                high = 38 * look.tag_scale
                if (abs(spots[upper][0] - spots[lower][0]) < (wide[upper] + wide[lower]) / 2 + 6
                        and spots[lower][1] - spots[upper][1] < high):
                    spots[upper] = (spots[upper][0], spots[lower][1] - high)
            for who, colours, name in shown:
                look.tag(c, spots[who], who, name, colours)
        return c

    def picture(self, n: int, real: bool) -> Image.Image:
        """Frame n of the main camera at the canvas's inner size: the broadcast's own picture, or our drawing of the
        same moment, which holds none of the broadcast's pixels."""
        key = (n, real)
        if key not in self._pictures:
            if real:
                image = Image.open(MAIN / f"f_{n:06d}.png").convert("RGB").resize((W * 2, H * 2), Image.BICUBIC)
            else:
                image = self.traced(n, tags=False).image
            if len(self._pictures) >= 6:
                self._pictures.pop(next(iter(self._pictures)))
            self._pictures[key] = image
        return self._pictures[key]

    def credit(self, c: Canvas, box, words: str, corner: str = "bl", opacity: float = 1.0):
        x0, y0, x1, y1 = box
        at, anchor = ((x0 + 12, y1 - 12), "lb") if corner == "bl" else ((x0 + 12, y0 + 12), "lt")
        c.plate(at, words, self.f_small, fill=(255, 255, 255, int(235 * opacity)), back=(7, 11, 17, int(190 * opacity)),
                pad=(10, 6), anchor=anchor, radius=4)

    def inset(self, c: Canvas, n: int, box, crop=FULL, real: bool | None = None, opacity: float = 1.0,
              credit: str | None = "bl", frame: bool = True, words: str | None = None, image: Image.Image | None = None):
        """Main-camera frame n, or the part of it in `crop`, shown in `box`. Returns the map from a pixel of the frame
        to the screen, for drawing on it."""
        real = self.footage if real is None else bool(real and self.footage)
        x0, y0, x1, y1 = box
        size = (int(round((x1 - x0) * 2)), int(round((y1 - y0) * 2)))
        if image is not None:
            shown = image.crop(tuple(int(round(k * 2)) for k in crop)).resize(size, Image.BILINEAR).convert("RGBA")
        else:
            key = (n, real, tuple(crop), size)
            if key not in self._insets:
                if len(self._insets) >= 8:
                    self._insets.pop(next(iter(self._insets)))
                source = self.picture(n, real).crop(tuple(int(round(k * 2)) for k in crop))
                self._insets[key] = source.resize(size, Image.LANCZOS).convert("RGBA")
            shown = self._insets[key]
        c.paste(shown, (x0, y0), opacity)
        if frame:
            c.rect(box, outline=(255, 255, 255, int(120 * opacity)), width=2.0)
        if credit and opacity > 0.3:
            if words is None:
                words = f"{CREDIT} · FRAME {n}" if real and image is None else f"OUR DRAWING OF FRAME {n} · NO BROADCAST PICTURE"
            self.credit(c, box, words, credit, opacity)
        sx, sy = (x1 - x0) / (crop[2] - crop[0]), (y1 - y0) / (crop[3] - crop[1])
        return lambda p: (x0 + (p[0] - crop[0]) * sx, y0 + (p[1] - crop[1]) * sy)

    def live(self, n: float, real: bool | None = None, since: float | None = None, box=FILM_BOX, credit: bool = True) -> Canvas:
        """A whole main-camera frame on a dark screen: the broadcast's own frame, or the drawing of it (with the
        ball's path from `since`). Between whole frames the broadcast shows the nearer one."""
        real = self.footage if real is None else bool(real and self.footage)
        c = Canvas(*self.size, background=DARK)
        frame = int(round(n))
        if real:
            self.inset(c, frame, box, real=True, credit="bl" if credit else None)
        else:
            drawn = self.traced(n, since=since).image
            self.inset(c, frame, box, image=drawn, credit="bl" if credit else None,
                       words=f"OUR DRAWING OF FRAME {frame} · NO BROADCAST PICTURE")
        return c

    def to_screen(self, n: float, box=FILM_BOX):
        """From a place on the pitch (X, Y, Z) to the screen, through frame n shown whole in `box`."""
        v = self.view(n)
        sx, sy = (box[2] - box[0]) / W, (box[3] - box[1]) / H
        return lambda place: np.array([box[0] + v.to(place)[0] * sx, box[1] + v.to(place)[1] * sy])

    # ---- the low camera's held picture: the VAR graphic's inset, in its own pixels
    def low_fit(self, n: int) -> dict:
        if n == 1700:
            return self.low["held"]
        for step in self.low["steps"]:
            if step["shown"] == n:
                return step["fit"]
        raise KeyError(n)

    def low_shot(self, c: Canvas, n: int, box, crop, real: bool | None = None, opacity: float = 1.0,
                 credit: str | None = "bl"):
        """The low camera's picture n (an upload frame inside the check's graphic), the part `crop` of it in `box`:
        the broadcast's pixels, or our drawing from the fitted lines and ball. Returns the map to the screen."""
        real = self.footage if real is None else bool(real and self.footage)
        x0, y0, x1, y1 = box
        sx, sy = (x1 - x0) / (crop[2] - crop[0]), (y1 - y0) / (crop[3] - crop[1])
        to = lambda p: (x0 + (p[0] - crop[0]) * sx, y0 + (p[1] - crop[1]) * sy)  # noqa: E731
        sheet = c.layer(box)
        if real:
            image = Image.open(INSET / f"f_{n:06d}.png").convert("RGB")
            part = image.crop(tuple(int(round(k)) for k in crop))
            sheet.paste(part.resize(sheet.image.size, Image.BICUBIC).convert("RGBA"), (sheet.ox, sheet.oy))
        else:
            fit = self.low_fit(n)
            sheet.rect((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=(*GRASS[0], 255))
            boards = to((0, 293))[1]
            sheet.rect((x0 - 2, y0 - 2, x1 + 2, boards), fill=(14, 22, 30, 255))
            sheet.rect((x0 - 2, boards - 26 * sy, x1 + 2, boards), fill=(24, 92, 104, 255))
            (ao, bo), (ai, bi) = fit["outer_edge"][:2], fit["inner_edge"][:2]
            ys = (293.0, 640.0)
            sheet.polygon([to((ao + bo * y, y)) for y in ys] + [to((ai + bi * y, y)) for y in ys[::-1]], fill=(*LINE, 255))
            post = self.low["post"]
            sheet.line([to(post[0]), to(post[1])], fill=(250, 252, 250, 255), width=max(2.0, 4.0 * sx), round_caps=False)
            (cx, cy), r = fit["ball"]["centre"], fit["ball"]["radius_px"]
            under = to((cx, cy + r))
            shade = tuple(int(v * 0.62) for v in GRASS[0])
            sheet.ellipse((under[0] + 4 * sx, under[1] - 2 * sy), r * 0.95 * sx, r * 0.22 * sy, fill=(*shade, 255))
            sheet.circle(to((cx, cy)), r * sx + 2.0, fill=(*INK, 255))
            sheet.circle(to((cx, cy)), r * sx, fill=(*BALL, 255))
            sheet.circle(to((cx - 0.3 * r, cy - 0.32 * r)), 0.36 * r * sx, fill=(255, 255, 236, 255))
        c.stamp(sheet, opacity)
        c.rect(box, outline=(255, 255, 255, int(120 * opacity)), width=2.0)
        if credit and opacity > 0.3:
            words = (f"{CREDIT}, THE CHECK'S REPLAY · FRAME {n}" if real
                     else f"OUR DRAWING OF THE CHECK'S REPLAY, FRAME {n} · NO BROADCAST PICTURE")
            self.credit(c, box, words, credit, opacity)
        return to

    def check_screen(self, c: Canvas, box, real: bool | None = None, opacity: float = 1.0):
        """The check as the upload shows it: its caption and the low camera's replay (upload frame 1700, cut to the
        replay's own box; the broadcast's graphics around it are left out)."""
        real = self.footage if real is None else bool(real and self.footage)
        x0, y0, x1, y1 = box
        if real:
            image = Image.open(VAR / "f_001700.png").convert("RGB").crop((68, 225, 1256, 896))
            sheet = c.layer(box)
            sheet.paste(image.resize(sheet.image.size, Image.BICUBIC).convert("RGBA"), (sheet.ox, sheet.oy))
            c.stamp(sheet, opacity)
            c.rect(box, outline=(255, 255, 255, int(120 * opacity)), width=2.0)
            if opacity > 0.3:
                self.credit(c, box, f"{CREDIT}, DURING THE CHECK · FRAME 1700", "bl", opacity)
            return
        top = y0 + (y1 - y0) * 37.0 / 671.0
        self.low_shot(c, 1700, (x0, top, x1, y1), (0.0, 0.0, 1188.0, 634.0), real=False, opacity=opacity)
        a = int(255 * opacity)
        c.rect((x0, y0, x1, top), fill=(244, 246, 248, a))
        c.text((x0 + 24, (y0 + top) / 2), "CHECKING GOAL: POSSIBLE BALL OUT OF PLAY", self.f_label, (*INK, a), anchor="lm")

    # ---- the narration as captions, for a review cut without sound
    def caption(self, frame: np.ndarray, sentence: str | None) -> np.ndarray:
        strip = Canvas(self.size[0], int(self.size[1] - FLOOR * self.size[1] / H), background=DARK)
        if sentence:
            rows = wrap(sentence, self.f_caption, self.size[0] - 160)
            y = strip.h / 2 - (len(rows) - 1) * 17
            for row in rows:
                strip.text((self.size[0] / 2, y), row, self.f_caption, (238, 242, 246), anchor="mm")
                y += 34
        out = frame.copy()
        out[out.shape[0] - strip.h:] = strip.finish()
        return out
