"""Look A for this incident: the first video's look (`video/look_matchday.py`) and kit (`video/kit.py`), reused
unchanged where they can be and set up here for Old Trafford, this match's kits and this incident's scene.

What changes from the first video:
- the pitch is Old Trafford's (`schade/ground.py`, 105 m), and the attacked goal is on the right of the main
  camera's picture, so the made-up camera stands on the main camera's side, which is +Y here;
- the pieces: Schade (7) in a blue that stands for Brentford's navy away kit (navy itself vanishes on the grass),
  the United 15 in United's red, the goalkeeper (1) in gold as before;
- the scene is `schade/stage.py`'s, on the main camera's clock (frame n is n / 50 s);
- two sources of pictures: the broadcast's main camera (Brentford FC's extended highlights, frames in
  `frames/schade_live`, fitted cameras in `schade/data/cams/pass2.json`) and the club's own low camera (Inside
  Brentford, frames in `frames/schade_pitch`), which has no fitted camera.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _path in (ROOT, ROOT / "video"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from schade import ground  # noqa: E402

ground.install()

import json  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from analysis import pitch  # noqa: E402
from engine import H, W, Canvas, View, disc, font, pitch_arcs, pitch_quads, ring_points, vignette, wrap  # noqa: E402
from kit import CROP, FLOOR, Kit, dense, on, tint  # noqa: E402,F401
from look_matchday import (ACCENT, BAHN, BALL, GLASS, GOLD, GRASS, INK, LINE, MUTE, RED, RUNOFF, SOFT,  # noqa: E402,F401
                           WHITE, Matchday)
from schade.stage import (CLEAR, CONTACT, FALL, FIRST, FOOT, HOLD, LAST, LINE as OUT, OTHERS, PUSH, TURN,  # noqa: E402,F401
                          Stage, seconds)

BLUE = ((58, 104, 214), (26, 52, 128), (160, 190, 250))     # Schade: main, shade, light, as the look's pieces have
UNITED = ((176, 182, 190), (112, 118, 128), (226, 230, 234))   # the other United players, a step back
YELLOW = (255, 212, 58)
CARD = (226, 32, 58)
EYE = (21.5, 27.0, 21.0)       # the made-up camera: high on the main camera's side, which is +Y at this ground
FAR_END = ground.LENGTH
LIVE = ROOT / "frames" / "schade_live"
CLUB = ROOT / "frames" / "schade_pitch"
CAMS = ROOT / "schade" / "data" / "cams" / "pass2.json"
TITLE = ("Should Yoro have been sent off again?", "I measured it")
GRAPHIC_TOP = 160.0            # the broadcast's score bug sits above this in the main camera's frames


def cams(path: Path = CAMS) -> dict:
    frames = json.loads(Path(path).read_text(encoding="utf-8"))["frames"]
    return {int(number): np.array(entry["cam"], dtype=float) for number, entry in frames.items()}


class State:
    """Where everyone is at a moment of the main camera's clock."""

    def __init__(self, stage: Stage, t: float):
        self.t = t
        self.frame = t * 50.0
        self.ball = stage.at("ball", t)
        self.schade = stage.at("schade", t)
        self.yoro = stage.at("yoro", t)
        self.keeper = stage.at("keeper", t)
        self.ball_speed = stage.speed("ball", t)
        self.since = t - seconds(CONTACT)


class Look(Matchday):
    """Look A without the first video's story: its ground, pieces, tags, ball, trails and panels."""

    def __init__(self):     # noqa: super().__init__ needs the first video's story; everything it sets up is here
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
        self.f_odds = font(BAHN, 30, "SemiBold")
        self.tag_scale = 1.0

    def ground(self, c: Canvas, v: View):
        for band in range(13):
            x0, x1 = band * 5.5, (band + 1) * 5.5
            c.polygon(v.polygon([(x0, -34), (x0, 34), (x1, 34), (x1, -34)]), fill=GRASS[band % 2])
        for quad in self.quads:
            c.polygon(v.polygon(quad), fill=LINE)
        for strip in self.arcs:
            c.polygon(v.polygon(strip), fill=LINE)
        c.polygon(v.polygon(disc((pitch.PEN_MARK, 0.0), 0.12, 16)), fill=LINE)
        self.goal(c, v)
        c.multiply(self.shade)


class Drawing(Kit):
    """The first video's kit with this incident's scene, pieces and pictures."""

    def __init__(self, footage: bool = True, size=(W, H)):
        self.stage = Stage()
        self.look = look = Look()
        self.size = tuple(size)
        if self.size != (W, H):
            look.shade = vignette(self.size[0] * 2, self.size[1] * 2, strength=0.55, inner=0.25)
        self.frames = LIVE
        self.footage = bool(footage and LIVE.exists() and CLUB.exists())
        self.cams = cams()
        self._grounds, self._pictures, self._insets, self._backdrops = {}, {}, {}, {}
        look.f_value = font(BAHN, 30, "Bold SemiCondensed")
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
        self.f_clock = font(BAHN, 58, "Bold Condensed")
        self.f_caption = font("seguisb.ttf", 27)

    # ---- the scene
    def state(self, frame: float) -> State:
        """The scene at a main-camera frame (fractions allowed)."""
        return State(self.stage, seconds(frame))

    def velocity(self, name: str, t: float, span: float = 0.08) -> np.ndarray:
        return self.stage.velocity(name, t, span)

    @staticmethod
    def shot_at(target, focal: float, eye=EYE) -> View:
        return View.look(eye, target, focal)

    def shot(self, a, b=None, k: float = 0.0) -> View:
        from engine import ease, lerp
        if b is None or k <= 0.0:
            target, focal = a
        else:
            k = ease(k)
            target, focal = lerp(a[0], b[0], k), a[1] * (b[1] / a[1]) ** k
        return View.look(EYE, target, focal)

    @staticmethod
    def fit(points, box, most: float | None = None, eye=EYE):
        return View.fit(eye, points, box, most=most)

    # ---- the ground
    def _ground_true(self, c: Canvas, v: View):
        """The whole pitch, both halves, each outline followed closely enough to bend as the lens bends it."""
        def mirror(shape):
            shape = np.asarray(shape, dtype=float).copy()
            shape[:, 0] = FAR_END - shape[:, 0]
            return shape

        for band in range(20):
            x0, x1 = band * 5.5, min(FAR_END, (band + 1) * 5.5)
            if x1 > x0:
                c.polygon(v.many(dense([(x0, -34), (x0, 34), (x1, 34), (x1, -34)], 2.0)), fill=GRASS[band % 2])
        for quad in self.look.quads:
            for shape in (quad, mirror(quad)):
                c.polygon(v.many(dense(shape, 1.0)), fill=LINE)
        for strip in self.look.arcs:
            for shape in (strip, mirror(strip)):
                c.polygon(v.many(shape), fill=LINE)
        for mark in (pitch.PEN_MARK, FAR_END - pitch.PEN_MARK):
            c.polygon(v.many(disc((mark, 0.0), 0.12, 16)), fill=LINE)
        self.look.goal(c, v)

    # ---- pieces
    def pieces(self, c: Canvas, v: View, s: State, fade: float = 1.0, keeper: float = 1.0, others: float = 0.0,
               only=None, yoro: float | None = None, schade: float | None = None) -> dict:
        """The rings, then the pieces from the far side of the pitch to the near. Returns the tops of their heads."""
        look, items = self.look, []

        def add(who, place, colours, opacity):
            if opacity <= 0.01 or (only is not None and who not in only):
                return
            look.footprint(c, v, place, colours, opacity=opacity)
            items.append((v.depth((place[0], place[1], 0.0)), who, place, colours, opacity))

        if others > 0.01:
            for who, place in OTHERS.items():
                add(who, place, UNITED, others)
        add("keeper", s.keeper, GOLD, keeper)
        add("yoro", s.yoro, RED, fade if yoro is None else yoro)
        add("schade", s.schade, BLUE, fade if schade is None else schade)
        tops = {}
        for _, who, place, colours, opacity in sorted(items, key=lambda item: -item[0]):
            tops[who] = look.piece(c, v, place, colours, opacity=opacity)
        return tops

    def names(self, c: Canvas, tops: dict, fade: float = 1.0, others: bool = True, keeper: float = 1.0):
        look = self.look
        if "keeper" in tops:
            look.tag(c, tops["keeper"], "1", "GOALKEEPER", GOLD, opacity=min(1.0, keeper))      # fades with its piece
        pair = {who: tops[who] for who in ("yoro", "schade") if who in tops}
        if len(pair) == 2:
            # two names that would cover each other: the one further up the screen moves clear of the other
            upper, other = sorted(pair, key=lambda who: pair[who][1])
            wide = {"yoro": self._tag_width("15", "YORO"), "schade": self._tag_width("7", "SCHADE")}
            high = 38 * look.tag_scale
            if abs(pair[upper][0] - pair[other][0]) < (wide[upper] + wide[other]) / 2 + 6 and pair[other][1] - pair[upper][1] < high:
                pair[upper] = (pair[upper][0], pair[other][1] - high)
        if "yoro" in pair:
            look.tag(c, pair["yoro"], "15", "YORO", RED, opacity=fade)
        if "schade" in pair:
            look.tag(c, pair["schade"], "7", "SCHADE", BLUE, opacity=fade)
        if others:
            for who in OTHERS:
                if who in tops:
                    look.tag(c, tops[who], who.split("_")[1], "UNITED", UNITED, opacity=0.9)

    def scene(self, v: View, s: State, *, fade: float = 1.0, keeper: float = 1.0, others: float = 0.0, trail: float = 1.1,
              since: float | None = None, halo: float = 0.0, under=None, tags: bool = True, keep: bool = False,
              ball: bool = True, only=None, true: bool = False, yoro: float | None = None, schade: float | None = None,
              runs: float = 0.0):
        """One picture of the stage. `under(c, v)` draws on the grass before the pieces stand on it and returns the
        jobs that write its figures over them. `runs` draws the players' own paths behind them, as strongly as it
        says. Returns the canvas and the tops of the pieces' heads."""
        look, stage = self.look, self.stage
        c = self.ground(v, keep, true)
        jobs = []
        if runs > 0.01:
            start = seconds(FIRST)
            for name, colours in (("yoro", RED), ("schade", BLUE)):
                look.trail(c, v, stage.trail(name, start, s.t), colours[2], 2.4, int(150 * runs))
        if trail > 0 or since is not None:
            start = s.t - trail if since is None else since
            look.trail(c, v, stage.trail("ball", start, s.t), BALL, 3.0, 190)
        if under is not None:
            jobs += under(c, v) or []
        tops = self.pieces(c, v, s, fade=fade, keeper=keeper, others=others, only=only, yoro=yoro, schade=schade)
        if ball:
            look.ball(c, v, s.ball, halo=halo)
        for job in jobs:
            job()
        if tags:
            self.names(c, tops, fade=fade, keeper=keeper)
        return c, tops

    # ---- the pictures
    def picture(self, n: int, real: bool) -> Image.Image:
        """Frame n of the main camera at the canvas's inner size: the broadcast's own picture, or our drawing of the
        same moment through the camera fitted to it, which holds none of the broadcast's pixels."""
        key = (n, real)
        if key not in self._pictures:
            if real:
                image = Image.open(LIVE / f"f_{n:06d}.png").convert("RGB").resize((W * 2, H * 2), Image.BICUBIC)
            else:
                v = View(self.cams[n])
                c, _ = self.scene(v, self.state(n), trail=0.0, tags=False, true=True)
                image = c.image
            self._pictures[key] = image
        return self._pictures[key]

    def credit(self, c: Canvas, box, words: str, corner: str = "bl", opacity: float = 1.0):
        x0, y0, x1, y1 = box
        at, anchor = ((x0 + 12, y1 - 12), "lb") if corner == "bl" else ((x0 + 12, y0 + 12), "lt")
        c.plate(at, words, self.f_small, fill=(255, 255, 255, int(235 * opacity)), back=(7, 11, 17, int(190 * opacity)),
                pad=(10, 6), anchor=anchor, radius=4)

    def inset(self, c: Canvas, n: int, box, crop=(0.0, 0.0, float(W), float(H)), real: bool | None = None, opacity: float = 1.0,
              credit: str | None = "bl", frame: bool = True, image: Image.Image | None = None, words: str | None = None):
        """Frame n of the main camera, or the part of it in `crop`, shown in `box`. Returns the map from a pixel of
        the frame to the screen, for drawing on it."""
        real = self.footage if real is None else bool(real and self.footage)
        x0, y0, x1, y1 = box
        size = (int(round((x1 - x0) * 2)), int(round((y1 - y0) * 2)))
        if image is not None:
            shown = image.crop(tuple(int(round(k * 2)) for k in crop)).resize(size, Image.BILINEAR).convert("RGBA")
        else:
            key = (n, real, tuple(crop), size)
            if key not in self._insets:
                source = self.picture(n, real).crop(tuple(int(round(k * 2)) for k in crop))
                self._insets[key] = source.resize(size, Image.LANCZOS).convert("RGBA")
            shown = self._insets[key]
        c.paste(shown, (x0, y0), opacity)
        if frame:
            c.rect(box, outline=(255, 255, 255, int(120 * opacity)), width=2.0)
        if credit and opacity > 0.3:
            if words is None:
                words = (f"PICTURE: BRENTFORD FC, EXTENDED HIGHLIGHTS · FRAME {n}" if real and image is None
                         else f"OUR DRAWING OF FRAME {n} · NO BROADCAST PICTURE")
            self.credit(c, box, words, credit, opacity)
        sx, sy = (x1 - x0) / (crop[2] - crop[0]), (y1 - y0) / (crop[3] - crop[1])
        return lambda p: (x0 + (p[0] - crop[0]) * sx, y0 + (p[1] - crop[1]) * sy)

    def caption(self, frame: np.ndarray, sentence: str | None) -> np.ndarray:
        strip = Canvas(self.size[0], int(self.size[1] - FLOOR * self.size[1] / H), background=(5, 8, 12))
        if sentence:
            rows = wrap(sentence, self.f_caption, self.size[0] - 160)
            y = strip.h / 2 - (len(rows) - 1) * 17
            for row in rows:
                strip.text((self.size[0] / 2, y), row, self.f_caption, (238, 242, 246), anchor="mm")
                y += 34
        out = frame.copy()
        out[out.shape[0] - strip.h:] = strip.finish()
        return out


def goal_lines(place, posts=(pitch.GOAL_HALF, -pitch.GOAL_HALF)):
    """The two lines from a place on the grass to the posts' inner edges (near post first)."""
    return [((place[0], place[1]), (0.0, y)) for y in posts]


def angle_between(a, b) -> float:
    """The angle between two directions on the pitch, in degrees."""
    d = math.degrees(math.atan2(b[1], b[0]) - math.atan2(a[1], a[0]))
    return abs((d + 180.0) % 360.0 - 180.0)


def goal_angle(place) -> float:
    near, far = (np.array((0.0, y)) - np.asarray(place[:2], dtype=float) for y in (pitch.GOAL_HALF, -pitch.GOAL_HALF))
    return angle_between(near, far)


def rings(c: Canvas, v: View, centre, radius: float, colour, opacity: float = 1.0, width: float = 2.4, dash: bool = False):
    points = v.many(ring_points(centre, radius, 96))
    if dash:
        c.dashed(points, fill=(*colour, int(255 * opacity)), width=width, dash=10, gap=7)
    else:
        c.line(points, fill=(*colour, int(255 * opacity)), width=width, round_caps=False)
