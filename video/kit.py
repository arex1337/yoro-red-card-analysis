"""The film's kit in look A: the stage (pitch, pieces, measurements) from video/look_matchday.py, and on top of it
the words, cards, charts and still pictures the long video needs. video/film.py arranges these into the film.

The words and cards are laid out for a 1920 x 1080 picture, and nothing is drawn below FLOOR, where a review cut
carries the narration as captions. The stage itself is drawn at the size the Kit is given (video/short.py's is
upright).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from analysis import pitch
from engine import H, W, Canvas, View, arc_points, disc, ease, font, lerp, ramp, ring_points, sector, vignette, wrap
from look_matchday import ACCENT, BAHN, BALL, EYE, GLASS, GOLD, GRASS, INK, LINE, MUTE, RED, RUNOFF, SOFT, WHITE, Matchday
from story import State, Story, clock, kmh, metres

REFEREE = ((62, 68, 80), (24, 27, 33), (166, 174, 188))       # main, shade, light, as the look's pieces have
UNITED = ((182, 188, 196), (118, 124, 134), (230, 234, 238))  # the other United players, a step back
MATE = ((172, 54, 72), (106, 28, 42), (224, 134, 144))        # the other Liverpool player
YELLOW = (255, 212, 58)
CARD = (226, 32, 58)
FLOOR = 1000.0
FAR_END = 101.0   # the other goal line, in metres from the one attacked (what analysis/pitch.py's markings assume)
CROP = (0.0, 176.0, 1920.0, 1080.0)      # the part of a broadcast frame shown: below the broadcaster's own graphics
BIG = (100.0, 64.0, 1820.0, 874.0)       # where a frame held on its own sits on the screen
# What Law 12 has the referee weigh, in the order the narration takes them, and how each reads here
LAW_TILES = ("Distance to goal", "Direction of play", "Defenders and attackers", "Likely control of the ball")
LAW_VALUES = ("21 m", "Towards goal, at an angle", "Only the goalkeeper ahead", None)
# The video's title as it stands on YouTube, in its two sentences. The long video's title card and the Short's end
# card show it, so a change of title is made here and nowhere else.
TITLE = ("Would Isak have reached the ball?", "I measured the Yoro red card")


def on(t: float, start: float, end: float | None = None, fade: float = 0.3) -> float:
    """How strongly something shows that comes in at `start` and, if `end` is given, is gone by then."""
    k = ramp(t, start, start + fade)
    if end is not None:
        k *= 1.0 - ramp(t, end - fade, end)
    return k


def tint(colour, k: float, back=GLASS[:3]) -> tuple:
    """A colour at strength k over the dark glass, as a solid colour. Words and shapes on a sheet fade this way: a
    see-through colour drawn on a sheet would cut a hole in the panel under it."""
    k = min(1.0, max(0.0, k))
    return (*(int(round(b + (c - b) * k)) for b, c in zip(back, colour[:3])), 255)


def dense(shape, step: float = 1.0) -> np.ndarray:
    """A closed outline with a point at least every `step` metres, so that a lens's bend follows it."""
    shape = np.asarray(shape, dtype=float)
    out = []
    for a, b in zip(shape, np.roll(shape, -1, axis=0)):
        n = max(1, int(math.ceil(float(np.hypot(*(b - a))) / step)))
        out.extend(a + (b - a) * (i / n) for i in range(n))
    return np.array(out)


class Chart:
    """A plot inside a box on the canvas: values in, pixels out."""

    def __init__(self, c: Canvas, box, xr, yr):
        self.c, self.box, self.xr, self.yr = c, box, xr, yr

    def x(self, value: float) -> float:
        x0, _, x1, _ = self.box
        return x0 + (value - self.xr[0]) / (self.xr[1] - self.xr[0]) * (x1 - x0)

    def y(self, value: float) -> float:
        _, y0, _, y1 = self.box
        return y1 - (value - self.yr[0]) / (self.yr[1] - self.yr[0]) * (y1 - y0)

    def at(self, x: float, y: float) -> tuple[float, float]:
        return self.x(x), self.y(y)

    def grid(self, xticks, yticks, xfmt, yfmt, face, opacity: float = 1.0):
        """The axes, for a chart on a sheet of dark glass (so in solid colours: see tint)."""
        x0, y0, x1, y1 = self.box
        for value in yticks:
            y = self.y(value)
            self.c.line([(x0, y), (x1, y)], fill=tint((255, 255, 255), 0.13 * opacity), width=1.2, round_caps=False)
            self.c.text((x0 - 14, y), yfmt(value), face, tint(MUTE, opacity), anchor="rm")
        for value in xticks:
            x = self.x(value)
            self.c.line([(x, y1), (x, y1 + 8)], fill=tint((255, 255, 255), 0.47 * opacity), width=1.6, round_caps=False)
            self.c.text((x, y1 + 16), xfmt(value), face, tint(MUTE, opacity), anchor="ma")
        self.c.line([(x0, y1), (x1, y1)], fill=tint((255, 255, 255), 0.6 * opacity), width=1.8, round_caps=False)


class Kit:
    def __init__(self, story: Story, look: Matchday, frames=None, cams: dict | None = None, footage: bool = True,
                 size=(W, H)):
        self.story, self.look, self.tl = story, look, story.tl
        self.size = tuple(size)
        if self.size != (W, H):
            look.shade = vignette(self.size[0] * 2, self.size[1] * 2, strength=0.55, inner=0.25)
        self.frames = Path(frames) if frames else None
        self.footage = bool(footage and self.frames is not None and self.frames.exists())
        self.cams = cams or {}
        self._grounds: dict = {}
        self._pictures: dict = {}
        self._insets: dict = {}
        self._backdrops: dict = {}
        look.f_value = font(BAHN, 30, "Bold SemiCondensed")       # the figures on the grass, a size up for phones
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
        keys = look.keys
        self.wide, self.medium, self.held, self.close = keys[0][1], keys[1][1], keys[2][1], keys[3][1]

    # ---- the measured scene at a moment of the reference clock
    def state(self, ref: float) -> State:
        story = self.story
        ref = float(min(max(ref, self.tl.t[0] + 1e-6), story.touch))
        last = ref >= story.touch - 1e-6
        return story._state(0.0, "touch" if last else "run", 0.0, 1.0, ref, 1.0)

    def velocity(self, name: str, t: float, span: float = 0.08) -> np.ndarray:
        first, last = self.tl.span[name]
        a, b = max(t - span / 2, first), min(t + span / 2, last)
        return (self.tl.at(name, b)[:2] - self.tl.at(name, a)[:2]) / max(b - a, 1e-6)

    # ---- cameras
    def shot(self, a, b=None, k: float = 0.0) -> View:
        """The made-up camera looking as `a` says (a target on the grass and a focal length), or part of the way
        from `a` to `b`."""
        if b is None or k <= 0.0:
            target, focal = a
        else:
            k = ease(k)
            target, focal = lerp(a[0], b[0], k), a[1] * (b[1] / a[1]) ** k
        return View.look(EYE, target, focal)

    @staticmethod
    def fit(points, box, most: float | None = None, eye=EYE):
        return View.fit(eye, points, box, most=most)

    @staticmethod
    def tall(place, height: float = 1.85):
        return [(place[0], place[1], 0.0), (place[0], place[1], height)]

    # ---- the ground
    def ground(self, v: View, keep: bool = False, true: bool = False) -> Canvas:
        """The pitch through a view, on a fresh canvas. `keep` remembers it for a camera that stands still; `true`
        follows the lens's bend, which a fitted broadcast camera has and the made-up one has not."""
        key = (tuple(np.round(v.cam, 5)), true)
        if key in self._grounds:
            return Canvas(*self.size, image=self._grounds[key].copy())
        c = Canvas(*self.size, background=RUNOFF)
        if true:
            self._ground_true(c, v)
        else:
            self.look.ground(c, v)
        if keep:
            if len(self._grounds) >= 3:
                self._grounds.pop(next(iter(self._grounds)))
            self._grounds[key] = c.image.copy()
        return c

    def _ground_true(self, c: Canvas, v: View):
        """The whole pitch, both halves, with every outline followed closely enough to bend as the lens bends it."""
        def mirror(shape):
            shape = np.asarray(shape, dtype=float).copy()
            shape[:, 0] = FAR_END - shape[:, 0]
            return shape

        for band in range(19):
            x0, x1 = band * 5.5, min(FAR_END, (band + 1) * 5.5)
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

    def backdrop(self, key, build, dim: float = 0.40, blur: float = 6.0) -> Canvas:
        """A picture stepped back behind a card: darker and out of focus. Built once, then copied."""
        if key not in self._backdrops:
            image = build().image.filter(ImageFilter.GaussianBlur(blur * 2))
            self._backdrops[key] = ImageEnhance.Brightness(image).enhance(dim)
        return Canvas(*self.size, image=self._backdrops[key].copy())

    # ---- pieces
    def pieces(self, c: Canvas, v: View, s: State, fade: float = 1.0, ghost: float = 0.0, keeper: float = 1.0,
               others: float = 0.0, only=None, yoro: float | None = None) -> dict:
        """The rings, then the pieces from the far side of the pitch to the near. Returns the tops of their heads.
        `fade` is how strongly the real Isak and Yoro stand; `yoro` gives Yoro a strength of his own."""
        look, items = self.look, []

        def add(who, place, colours, opacity, dashed=False):
            if opacity <= 0.01 or (only is not None and who not in only):
                return
            look.footprint(c, v, place, colours, opacity=opacity, dashed=dashed)
            items.append((v.depth((place[0], place[1], 0.0)), who, place, colours, opacity, dashed))

        if others > 0.01:
            for who, place in self.story.scene["others_at_foul"].items():
                colours = REFEREE if who == "referee" else (MATE if who.startswith("liverpool") else UNITED)
                add(who, place, colours, others)
        add("keeper", s.keeper, GOLD, keeper)
        add("yoro", s.yoro, WHITE, fade if yoro is None else yoro)
        add("isak", s.isak, RED, fade)
        if ghost > 0.01 and s.ghost is not None:
            add("ghost", s.ghost[:2], RED, ghost, dashed=True)
        tops = {}
        for _, who, place, colours, opacity, dashed in sorted(items, key=lambda item: -item[0]):
            if dashed:
                tops[who] = look.piece(c, v, place, colours, opacity=0.94 * opacity, rim=(255, 255, 255, 255))
            else:
                tops[who] = look.piece(c, v, place, colours, opacity=opacity)
        return tops

    def names(self, c: Canvas, tops: dict, fade: float = 1.0, happened: float = 0.0, ghost_name: str = "ISAK, NOT FOULED",
              ghost: float = 1.0):
        look = self.look
        if "keeper" in tops:
            look.tag(c, tops["keeper"], "1", "LAMMENS", GOLD)
        if "ghost" in tops:
            look.tag(c, tops["ghost"], "9", ghost_name, RED, opacity=ghost, hollow=True)
        real = fade * (1.0 - happened) if "ghost" not in tops else fade * (1.0 - ghost)
        if real > 0.02:
            pair = {who: tops[who] for who in ("yoro", "isak") if who in tops}
            if len(pair) == 2:
                # two names that would cover each other: the one further up the screen moves clear of the other
                upper, other = sorted(pair, key=lambda who: pair[who][1])
                wide = {"yoro": self._tag_width("15", "YORO"), "isak": self._tag_width("9", "ISAK")}
                high = 38 * look.tag_scale
                if abs(pair[upper][0] - pair[other][0]) < (wide[upper] + wide[other]) / 2 + 6 and pair[other][1] - pair[upper][1] < high:
                    pair[upper] = (pair[upper][0], pair[other][1] - high)
            if "yoro" in pair:
                look.tag(c, pair["yoro"], "15", "YORO", WHITE, opacity=real)
            if "isak" in pair:
                look.tag(c, pair["isak"], "9", "ISAK", RED, opacity=real)
        if happened > 0.02 and "isak" in tops and "yoro" in tops:
            top = min(tops["isak"], tops["yoro"], key=lambda p: p[1])
            c.plate((top[0], top[1] - 12), "WHAT HAPPENED", look.f_name, fill=(255, 255, 255, int(255 * happened)),
                    back=(9, 13, 19, int(190 * happened)), pad=(11, 6), anchor="mb", radius=6)

    def _tag_width(self, shirt: str, name: str) -> float:
        k = self.look.tag_scale
        return self.look.f_shirt.getlength(shirt) / 2 + 18 * k + self.look.f_name.getlength(name) / 2 + 22 * k

    def scene(self, v: View, s: State, *, fade: float = 1.0, ghost: float = 0.0, keeper: float = 1.0, others: float = 0.0,
              trail: float = 1.1, since: float | None = None, bounces: bool = True, halo: float = 0.0, under=None,
              tags: bool = True, happened: float = 0.0, keep: bool = False, ball: bool = True, only=None,
              ghost_name: str = "ISAK, NOT FOULED", true: bool = False, yoro: float | None = None):
        """One picture of the stage. `under(c, v)` draws on the grass before the pieces stand on it and returns the
        jobs that write its figures over them. Returns the canvas and the tops of the pieces' heads."""
        look, tl = self.look, self.tl
        c = self.ground(v, keep, true)
        jobs = []
        if trail > 0 or since is not None:
            start = max(tl.span["ball"][0], s.t - trail) if since is None else since
            look.trail(c, v, tl.trail("ball", start, s.t), BALL, 3.0, 190)
        if bounces:
            for bounce in tl.events["bounces_after"]:
                if s.t >= bounce:
                    spot = tl.at("ball", bounce)
                    c.line(v.many(ring_points(spot[:2], 0.22, 28)), fill=(255, 255, 255, 120), width=1.6, round_caps=False)
        if under is not None:
            jobs += under(c, v) or []
        tops = self.pieces(c, v, s, fade=fade, ghost=ghost, keeper=keeper, others=others, only=only, yoro=yoro)
        if ball:
            look.ball(c, v, s.ball, halo=halo)
        for job in jobs:
            job()
        if tags:
            self.names(c, tops, fade=fade, happened=happened, ghost_name=ghost_name, ghost=min(1.0, ghost))
        return c, tops

    # ---- drawn on the grass
    def path(self, c: Canvas, v: View, points, colour, width: float = 3.0, opacity: float = 1.0, dash: float | None = 12.0,
             gap: float = 9.0, upto: float = 1.0):
        """A path on the grass, drawn as far as `upto` of its length."""
        points = np.asarray(points, dtype=float)[:, :2]
        if len(points) < 2 or opacity <= 0.01 or upto <= 0.0:
            return
        if upto < 1.0:
            steps = np.hypot(*np.diff(points, axis=0).T)
            along = np.concatenate([[0.0], np.cumsum(steps)])
            cut = along[-1] * upto
            keep = along < cut
            end = np.array([np.interp(cut, along, points[:, 0]), np.interp(cut, along, points[:, 1])])
            points = np.vstack([points[keep], end])
            if len(points) < 2:
                return
        pixels = v.many(points)
        fill = (*colour, int(255 * opacity))
        if dash:
            c.dashed(pixels, fill=fill, width=width, dash=dash, gap=gap)
        else:
            c.line(pixels, fill=fill, width=width, round_caps=False)

    def spot(self, c: Canvas, v: View, place, colour, radius: float = 0.45, opacity: float = 1.0, width: float = 3.0):
        c.line(v.many(ring_points(place, radius, 48)), fill=(*colour, int(255 * opacity)), width=width, round_caps=False)

    def reach(self, c: Canvas, v: View, centre, heading: float, show: float, labels: bool = True, half: float = math.radians(42.0),
              slide: float = 1.0):
        """How far the what-if Isak can stretch towards the ball. Each band runs between the least and the most the
        model allows him: in stride, and (as strongly as `slide` says) with a full slide."""
        cases = self.story.race["cases"]
        (s0, s1), (d0, d1) = cases["stride"]["reach"], cases["slide"]["reach"]
        far = show * slide
        c.polygon(v.polygon(sector(centre, 0.0, s0, heading, half)), fill=(*RED[0], int(60 * show)))
        c.polygon(v.polygon(sector(centre, s0, s1, heading, half)), fill=(*RED[0], int(150 * show)))
        c.polygon(v.polygon(sector(centre, d0, d1, heading, half)), fill=(*RED[0], int(84 * far)))
        for radius, strength, width in ((s0, 150 * show, 2.0), (s1, 250 * show, 3.0), (d0, 110 * far, 1.8), (d1, 190 * far, 2.4)):
            c.line(v.many(arc_points(centre, radius, heading, half, 48)), fill=(255, 255, 255, int(strength)), width=width,
                   round_caps=False)
        if not labels:
            return []
        ahead = (centre[0] + math.cos(heading), centre[1] + math.sin(heading))
        towards = 1.0 if v.to(ahead)[0] >= v.to(centre)[0] else -1.0
        jobs = []
        for radius, text, way, k in ((s1, f"STRETCHED LEG  {s0:g} TO {s1:g} m", -towards, show),
                                     (d1, f"FULL SLIDE  {d0:g} TO {d1:g} m", towards, far)):
            if k <= 0.01:
                continue
            ends = [v.to(p) for p in arc_points(centre, radius, heading, half, 2)]
            tip = max(ends, key=lambda p: p[1])
            place, anchor = (tip[0] + way * 14, tip[1] + 14), ("lm" if way > 0 else "rm")
            jobs.append(lambda place=place, anchor=anchor, text=text, k=k: c.plate(
                place, text, self.f_small, fill=(255, 255, 255, int(255 * k)), back=(9, 13, 19, int(222 * k)), pad=(10, 6),
                anchor=anchor, radius=5))
        return jobs

    def dimension(self, c: Canvas, a, b, colour, label: str, opacity: float = 1.0, offset=(0.0, -30.0)):
        """A measuring line between two points of the screen, with its figure beside the middle of it."""
        a, b = np.array(a, dtype=float), np.array(b, dtype=float)
        alpha = int(255 * opacity)
        c.line([a, b], fill=(*INK, int(150 * opacity)), width=6.0)
        c.line([a, b], fill=(*colour, alpha), width=3.0)
        for p in (a, b):
            c.circle(p, 5.5, fill=(*colour, alpha), outline=(*INK, alpha), width=1.2)
        c.plate((a + b) / 2 + np.array(offset), label, self.look.f_value, fill=(*INK, alpha), back=(*colour, alpha), pad=(12, 6),
                anchor="mm", radius=7)

    # ---- words on the glass
    def sheet(self, c: Canvas, box):
        return c.layer((box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2))

    def lower(self, c: Canvas, kicker: str, title: str, sub: str | None = None, show: float = 1.0, accent=ACCENT,
              y0: float = 786.0, x0: float = 56.0):
        """The lower third: a small heading, a line in capitals, and a plain sentence under it."""
        if show <= 0.01:
            return
        width = max(self.f_title.getlength(title.upper()) / 2, self.f_sub.getlength(sub) / 2 if sub else 0.0,
                    self.f_kicker.getlength(kicker) / 2 + 3.5 * len(kicker)) + 34 + 44
        high = 196.0 if sub else 152.0
        box = (x0, y0, x0 + width, y0 + high)
        sheet = self.sheet(c, box)
        self.look.panel(sheet, box)
        sheet.rect((x0, y0, x0 + 6, y0 + high), fill=(*accent, 255))
        slide = (1.0 - show) * 16
        sheet.spaced((x0 + 34, y0 + 44), kicker, self.f_kicker, (*accent, 255), tracking=3.5)
        sheet.text((x0 + 31 + slide, y0 + 124), title.upper(), self.f_title, (255, 255, 255, 255), anchor="ls")
        if sub:
            sheet.text((x0 + 34 + slide, y0 + 170), sub, self.f_sub, (*SOFT, 255), anchor="ls")
        c.stamp(sheet, show)

    def strap(self, c: Canvas, first: str, second: str | None = None, show: float = 1.0, xy=(56.0, 36.0), accent=ACCENT):
        """A small two-line label in a corner."""
        if show <= 0.01:
            return
        width = max(self.f_row.getlength(first) / 2, self.f_small.getlength(second) / 2 if second else 0.0) + 26 + 30
        high = 84.0 if second else 54.0
        box = (xy[0], xy[1], xy[0] + width, xy[1] + high)
        sheet = self.sheet(c, box)
        self.look.panel(sheet, box, cut=14, corner="br")
        sheet.rect((box[0], box[1], box[0] + 6, box[3]), fill=(*accent, 255))
        sheet.text((box[0] + 26, box[1] + 36), first, self.f_row, (255, 255, 255, 255), anchor="ls")
        if second:
            sheet.text((box[0] + 26, box[1] + 66), second, self.f_small, (*MUTE, 255), anchor="ls")
        c.stamp(sheet, show)

    def card(self, c: Canvas, box, kicker: str | None = None, accent=ACCENT, corner: str = "tr", fill=GLASS, cut: float = 22.0):
        """A dark panel with a coloured edge and, if asked, a small heading. Draw it on a sheet to fade it."""
        self.look.panel(c, box, cut=cut, corner=corner, fill=fill)
        c.rect((box[0], box[1], box[0] + 6, box[3]), fill=(*accent, 255))
        if kicker:
            c.spaced((box[0] + 34, box[1] + 46), kicker, self.f_kicker, (*accent, 255), tracking=3.5)

    def lines(self, c: Canvas, xy, string: str, face, fill, width: float, leading: float, anchor: str = "ls") -> float:
        """Words broken to a width, one line under another. Returns the y of the line after the last."""
        y = xy[1]
        for line in wrap(string, face, width):
            c.text((xy[0], y), line, face, fill, anchor=anchor)
            y += leading
        return y

    def chip(self, c: Canvas, xy, string: str, colour=ACCENT, show: float = 1.0, anchor: str = "lm", face=None, solid: bool = True):
        if show <= 0.01:
            return None
        a = int(255 * show)
        if solid:
            return c.plate(xy, string, face or self.f_label, fill=(*INK, a), back=(*colour, a), pad=(13, 8), anchor=anchor, radius=6)
        return c.plate(xy, string, face or self.f_label, fill=(*colour, a), back=(9, 13, 19, int(215 * show)), pad=(13, 8),
                       anchor=anchor, outline=(*colour, a), width=1.6, radius=6)

    def tile(self, c: Canvas, box, number: str, heading: str, show: float = 1.0, lit: float = 1.0, value: str | None = None,
             value_show: float = 0.0, mark: str | None = None, mark_colour=ACCENT, mark_show: float = 0.0, query: float = 0.0):
        """One of the four things Law 12 has the referee weigh."""
        if show <= 0.01:
            return
        x0, y0, x1, y1 = box
        sheet = self.sheet(c, box)
        self.look.panel(sheet, box, cut=18)
        edge = tuple(int(round(m + (a - m) * lit)) for m, a in zip((70, 78, 88), ACCENT))
        sheet.rect((x0, y0, x1 - 18, y0 + 5), fill=(*edge, 255))
        sheet.text((x0 + 24, y0 + 76), number, self.f_big, (*edge, 255), anchor="ls")
        ink = tuple(int(round(150 + (255 - 150) * lit)) for _ in range(3))
        y = self.lines(sheet, (x0 + 66, y0 + 54), heading.upper(), self.f_mid, (*ink, 255), x1 - x0 - 66 - 22, 40.0)
        if value and value_show > 0.01:
            self.lines(sheet, (x0 + 26, y0 + 172), value, self.f_bold, tint(ACCENT, value_show), x1 - x0 - 48, 36.0)
        if query > 0.01:
            sheet.text((x1 - 34, y1 - 24), "?", self.f_head, tint(YELLOW, query), anchor="rs")
        if mark and mark_show > 0.01:
            sheet.plate((x1 - 22, y1 - 22), mark, self.f_label, fill=tint(INK, mark_show, GLASS[:3]), back=tint(mark_colour, mark_show),
                        pad=(13, 8), anchor="rb", radius=6)
        c.stamp(sheet, show)

    def claim(self, c: Canvas, box, kicker: str, statement: str, source: str, show: float = 1.0, verdict: str | None = None,
              verdict_colour=ACCENT, verdict_show: float = 0.0, result: str | None = None, result_show: float = 0.0,
              dim: float = 0.0):
        """What somebody said would have happened, with where it was reported, and later what the measurements say."""
        if show <= 0.01:
            return
        x0, y0, x1, y1 = box
        sheet = self.sheet(c, box)
        self.card(sheet, box, kicker)
        ink = tint((255, 255, 255), 1.0 - 0.45 * dim)
        y = self.lines(sheet, (x0 + 32, y0 + 126), statement.upper(), self.f_big, ink, x1 - x0 - 70, 62.0)
        if result and result_show > 0.01:
            self.lines(sheet, (x0 + 34, y + 2), result, self.f_bold, tint(verdict_colour, result_show), x1 - x0 - 70, 38.0)
        sheet.text((x0 + 36, y1 - 34), source, self.f_note, (*MUTE, 255), anchor="ls")
        if verdict and verdict_show > 0.01:
            sheet.plate((x1 - 26, y1 - 22), verdict, self.f_label, fill=tint(INK, verdict_show), back=tint(verdict_colour, verdict_show),
                        pad=(14, 9), anchor="rb", radius=6)
        c.stamp(sheet, show)

    @staticmethod
    def tile_box(index: int) -> tuple:
        x0 = 56.0 + index * 458.0
        return x0, 752.0, x0 + 434.0, 976.0

    def readout(self, c: Canvas, s: State, pace: str, show: float = 1.0, who: str | None = "ISAK", last: bool = False,
                rows: bool = True):
        """The clock from the contact, with the distances and speeds of that moment. Without `who` only the
        goalkeeper's and the ball's are given: after the contact the State's runner is the what-if Isak, and the
        real one is on his way down."""
        if show <= 0.01:
            return
        x0, y0, width = 56.0, 36.0, 400.0
        x1 = x0 + width
        high = (258.0 if who else 195.0) if rows else 112.0
        box = (x0, y0, x1, y0 + high)
        sheet = self.sheet(c, box)
        self.look.panel(sheet, box, corner="br")
        sheet.rect((x0, y0, x0 + 6, y0 + 100), fill=(*ACCENT, 255))
        sheet.spaced((x0 + 26, y0 + 36), "FROM THE CONTACT", self.f_small, (*ACCENT, 255), tracking=2.0)
        sheet.text((x0 + 24, y0 + 92), clock(s.since, minus="–"), self.f_clock, (255, 255, 255, 255), anchor="ls")
        sheet.plate((x1 - 20, y0 + 68), pace, self.f_small, fill=(240, 242, 244, 255), back=tint((255, 255, 255), 0.16), pad=(10, 6), anchor="rm", radius=4)
        if rows:
            sheet.line([(x0 + 22, y0 + 110), (x1 - 20, y0 + 110)], fill=tint((255, 255, 255), 0.18), width=1.2, round_caps=False)
            y = y0 + 146
            if who:
                sheet.text((x0 + 26, y), f"{who} TO BALL", self.f_row, (*RED[2], 255), anchor="ls")
                sheet.text((x1 - 22, y), metres(s.gap), self.f_num, (255, 255, 255, 255), anchor="rs")
                y += 34
            sheet.text((x0 + 26, y), "LAMMENS TO BALL", self.f_row, (*GOLD[0], 255), anchor="ls")
            sheet.text((x1 - 22, y), "TOUCH" if last else metres(s.keeper_gap), self.f_num, (*GOLD[2], 255) if last else (255, 255, 255, 255), anchor="rs")
            y += 38
            speeds = [("BALL", f"{kmh(s.ball_speed)} km/h")]
            if who:
                speeds.insert(0, (who, f"{kmh(s.isak_speed)} km/h" if s.isak_speed else ""))
            for label, value in speeds:
                sheet.text((x0 + 26, y), label, self.f_row, (*MUTE, 255), anchor="ls")
                sheet.text((x1 - 22, y), value, self.f_row, (*SOFT, 255), anchor="rs")
                y += 29
        c.stamp(sheet, show)

    # ---- the broadcast's pictures, and the same pictures traced
    def picture(self, n: int, real: bool) -> Image.Image:
        """Frame n of the live shot at the canvas's inner size: the broadcast's own picture, or our drawing of the
        same moment through the camera fitted to it, which holds none of the broadcast's pixels."""
        key = (n, real)
        if key not in self._pictures:
            if real:
                image = Image.open(self.frames / f"f_{n:06d}.png").convert("RGB").resize((W * 2, H * 2), Image.BICUBIC)
            else:
                v = View(self.cams[n])
                c, _ = self.scene(v, self.state(n / 50.0), trail=0.0, bounces=False, tags=False, true=True)
                image = c.image
            self._pictures[key] = image
        return self._pictures[key]

    def inset(self, c: Canvas, n: int, box, crop=(0.0, 0.0, float(W), float(H)), real: bool | None = None, opacity: float = 1.0,
              credit: str | None = "bl", frame: bool = True, image: Image.Image | None = None):
        """Frame n, or the part of it in `crop`, shown in `box`. Returns the map from a pixel of the frame to the
        screen, for drawing on it."""
        real = self.footage if real is None else bool(real and self.footage)
        x0, y0, x1, y1 = box
        size = (int(round((x1 - x0) * 2)), int(round((y1 - y0) * 2)))
        if image is not None:        # a picture made for this moment only (at the canvas's inner size): not remembered
            real, shown = False, image.crop(tuple(int(round(k * 2)) for k in crop)).resize(size, Image.BILINEAR).convert("RGBA")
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
            words = f"PICTURE: LIVERPOOL FC, OFFICIAL HIGHLIGHTS · FRAME {n}" if real else f"OUR DRAWING OF FRAME {n} · NO BROADCAST PICTURE"
            at, anchor = ((x0 + 12, y1 - 12), "lb") if credit == "bl" else ((x0 + 12, y0 + 12), "lt")
            c.plate(at, words, self.f_small, fill=(255, 255, 255, int(235 * opacity)), back=(7, 11, 17, int(190 * opacity)),
                    pad=(10, 6), anchor=anchor, radius=4)
        sx, sy = (x1 - x0) / (crop[2] - crop[0]), (y1 - y0) / (crop[3] - crop[1])
        return lambda p: (x0 + (p[0] - crop[0]) * sx, y0 + (p[1] - crop[1]) * sy)

    def window(self, n: int, places, box, width: float) -> tuple:
        """The part of frame n to show in `box`: `width` of the frame's pixels wide, shaped like the box, around the
        places given (pitch metres, X Y Z), and kept below the broadcaster's own graphics."""
        pixels = np.array(View(self.cams[n]).many(places))
        cx, cy = (pixels.min(axis=0) + pixels.max(axis=0)) / 2.0
        high = width * (box[3] - box[1]) / (box[2] - box[0])
        x0 = min(max(cx - width / 2, CROP[0]), CROP[2] - width)
        y0 = min(max(cy - high / 2, CROP[1]), CROP[3] - high)
        return (float(x0), float(y0), float(x0 + width), float(y0 + high))

    def through(self, n: int, to):
        """From a place on the pitch to the screen, by way of frame n shown as an inset (`to` is what inset gave)."""
        v = View(self.cams[n])
        return lambda place: np.array(to(v.to(place)))

    def markings(self, v: View, step: float = 0.5, near: float | None = None) -> list[np.ndarray]:
        """The middle of every painted line as a path of screen points through a view. With `near`, only the
        stretches at least that many metres in front of the camera: one that stands over the pitch has lines
        behind it."""
        lines = []
        for (x0, y0), (x1, y1) in pitch.segments().values():
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
            lines.append([(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)])
        for cx, cy, radius, a0, a1 in pitch.arcs().values():
            angles = np.linspace(a0, a1, max(24, int(abs(a1 - a0) * radius / step)))
            lines.append([(cx + radius * math.cos(a), cy + radius * math.sin(a)) for a in angles])
        if near is None:
            return [np.array(v.many(line)) for line in lines]
        paths = []
        for line in lines:
            run = []
            for place in [*line, None]:
                if place is not None and v.depth(place) >= near:
                    run.append(place)
                    continue
                if len(run) > 1:
                    paths.append(np.array(v.many(run)))
                run = []
        return paths

    # ---- the narration as captions, for a review cut without sound
    def caption(self, frame: np.ndarray, sentence: str | None) -> np.ndarray:
        strip = Canvas(W, int(H - FLOOR), background=(5, 8, 12))
        if sentence:
            rows = wrap(sentence, self.f_caption, W - 160)
            y = (H - FLOOR) / 2 - (len(rows) - 1) * 17
            for row in rows:
                strip.text((W / 2, y), row, self.f_caption, (238, 242, 246), anchor="mm")
                y += 34
        out = frame.copy()
        out[int(FLOOR):] = strip.finish()
        return out
