"""The Short: the measurement in under a minute, upright (1080 x 1920), with no broadcast picture in it.

Usage:
    python -I video/film.py <SCRIPT.md> <data_dir> <out> --short [film.py's other options]

The camera rides behind the play and high above it, always looking straight down the pitch: the goal is at the
top of the picture, the goal line stays level, and nobody stands in front of the ball. What matters keeps clear
of what the Shorts player lays over a video: the top 220 pixels, the bottom 360, and the buttons down the
right-hand side of the lower half.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.interpolate import CubicSpline

from analysis import pitch
from engine import H, W, Canvas, View, arc_points, font, lerp, ramp, wrap
from kit import CARD, TITLE, YELLOW, on, tint
from look_matchday import ACCENT, ARROW, BAHN, BALL, GOLD, INK, MUTE, RED, RING, SOFT, WHITE
from story import RACE_RATE, metres

SW, SH = 1080, 1920
DX, DY = W / 2 - SW / 2, H / 2 - SH / 2      # a View draws around the middle of a 1920 x 1080 picture
OFFSET = np.array([36.0, 0.0, 43.0])         # the camera rides this far behind and above the place it looks at (m)
LEFT, RIGHT, HEAD = 56.0, 1024.0, 232.0      # the panel at the top: its sides and its top edge
LOW = (56.0, 1326.0, 936.0, 1544.0)          # the panel for the figures, left of the player's buttons
STAGE = (120.0, 590.0, 830.0, 1280.0)        # where the action is held between the two panels,
OPEN = (120.0, 590.0, 830.0, 1500.0)         # and when only the top one is up
FIRST = 3.9                                  # reference seconds where the run in starts when it is measured,
OPENING = 4.3                                # and in the opening shot, where the two are nearer each other
FAN = math.radians(30.0)                     # half the opening of the reach fan; for show only
TAG = 34.0                                   # the size of the names on the grass: a phone shows this picture small
NOT_FOULED = "ISAK, NOT FOULED"
SCALE = 2.0                                  # the margin card's bars: seconds across its full width


class Tall(View):
    """A View whose pictures land on the upright canvas."""

    def to(self, point):
        x, y = super().to(point)
        return x - DX, y - DY

    def many(self, points):
        return [(x - DX, y - DY) for x, y in super().many(points)]

    def polygon(self, points, near: float = 0.5):
        return [(x - DX, y - DY) for x, y in super().polygon(points, near)]

    def ground(self, pixel):
        return super().ground((pixel[0] + DX, pixel[1] + DY))


def look(target, focal: float) -> Tall:
    target = np.array([target[0], target[1], 0.0])
    return Tall(View.look(target + OFFSET, target, focal).cam)


def fit(points, box, most: float | None = None) -> tuple[np.ndarray, float]:
    """Where the camera should look, and with what focal length, to hold every point (X, Y, Z) inside the box of
    the picture as large as it will go. `most` caps the pixels per metre at the place looked at."""
    points = np.array(points, dtype=float)
    target, focal = np.array([*points[:, :2].mean(axis=0), 0.0]), 2000.0
    middle = np.array([(box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0])
    for _ in range(24):
        pixels = np.array(look(target, focal).many(points))
        low, high = pixels.min(axis=0), pixels.max(axis=0)
        focal *= min((box[2] - box[0]) / max(high[0] - low[0], 1e-6), (box[3] - box[1]) / max(high[1] - low[1], 1e-6))
        if most is not None:
            focal = min(focal, most * float(np.linalg.norm(OFFSET)))
        view = look(target, focal)
        pixels = np.array(view.many(points))
        centre = (pixels.min(axis=0) + pixels.max(axis=0)) / 2.0
        target = np.array([*view.ground((SW / 2 + centre[0] - middle[0], SH / 2 + centre[1] - middle[1])), 0.0])
    return target, float(focal)


def roomy(points, extra, box, most: float | None = None) -> tuple[np.ndarray, float]:
    """A fit that also holds the points `extra` gives once it is told the pixels to a metre: room for words,
    whose size on the screen does not change with the shot."""
    found = fit(points, box, most)
    for _ in range(4):
        found = fit(points + extra(found[1] / float(np.linalg.norm(OFFSET))), box, most)
    return found


def shot(a, b=None, k: float = 0.0) -> Tall:
    """The camera as `a` says (a place to look at and a focal length), or part of the way from `a` to `b`."""
    if b is None or k <= 0.0:
        return look(*a)
    return look(lerp(a[0], b[0], k), a[1] * (b[1] / a[1]) ** k)


def move(keys):
    """A camera move through fitted shots, smooth from the first to the last. `keys` are pairs of a place on the
    move (0 to 1) and a shot. Returns the shot at any place on it."""
    rows = np.array([[target[0], target[1], math.log(focal)] for _, (target, focal) in keys])
    spline = CubicSpline(np.array([u for u, _ in keys]), rows, bc_type="clamped")

    def at(u: float):
        x, y, log_focal = (float(value) for value in spline(min(1.0, max(0.0, u))))
        return np.array([x, y, 0.0]), math.exp(log_focal)

    return at


def card_picture(colour, wide: float, high: float, angle: float, scale: int = 2) -> Image.Image:
    """A referee's card lying at an angle, with its shadow, as a picture to paste."""
    pad = 40
    size = (int((wide + 2 * pad) * scale), int((high + 2 * pad) * scale))
    shadow = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(((pad + 6) * scale, (pad + 12) * scale, (pad + wide + 6) * scale, (pad + high + 12) * scale),
                                             radius=14 * scale, fill=(0, 0, 0, 150))
    picture = shadow.filter(ImageFilter.GaussianBlur(9 * scale))
    ImageDraw.Draw(picture).rounded_rectangle((pad * scale, pad * scale, (pad + wide) * scale, (pad + high) * scale), radius=14 * scale,
                                              fill=(*colour, 255), outline=(255, 255, 255, 255), width=3 * scale)
    return picture.rotate(angle, resample=Image.BICUBIC, expand=True)


def beats(film):
    T, K, L, S, tl = film.T, film.kit, film.look, film.story, film.tl
    race, events, foul, touch, his = S.race, tl.events, S.foul, S.touch, S.his_touch
    spot = np.array(race["spot"])
    L.f_name, L.f_shirt = font(BAHN, TAG, "SemiBold Condensed"), font(BAHN, TAG, "Bold Condensed")
    L.f_value, L.tag_scale = font(BAHN, 44, "Bold SemiCondensed"), TAG / 22
    f_kicker, f_head = font(BAHN, 32, "SemiBold"), font(BAHN, 100, "Bold Condensed")
    f_fig, f_unit = font(BAHN, 124, "Bold Condensed"), font(BAHN, 56, "Bold Condensed")
    f_label, f_mid, f_note = font(BAHN, 34, "SemiBold"), font(BAHN, 48, "Bold SemiCondensed"), font(BAHN, 32, "Regular")
    f_bar, f_bar_unit = font(BAHN, 84, "Bold Condensed"), font(BAHN, 44, "Bold Condensed")
    f_huge = font(BAHN, 150, "Bold Condensed")
    f_caption = font("seguisb.ttf", 38, scale=1)

    contact, result = K.state(foul), K.state(touch)
    posts = [(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
    stride = race["cases"]["stride"]
    ball_kmh, isak_kmh = events["ball_speed_after_touch"] * 3.6, race["isak"]["speed"] * 3.6
    running = np.array(race["isak"]["heading"]) * race["isak"]["speed"]
    away = L.ball_velocity(K.state(his + 0.04))
    away = away / float(np.hypot(*away)) * events["ball_speed_after_touch"]       # the ball as it leaves his foot
    lane = np.array([-running[1], running[0]]) / float(np.hypot(*running)) * 0.45  # his arrow runs beside the ball's,
    lane = lane if lane[0] > 0 else -lane                                          # on the side nearer the camera
    toward = math.atan2(result.ball[1] - result.ghost[1], result.ball[0] - result.ghost[0])

    def flat(place):
        return (float(place[0]), float(place[1]), 0.0)

    def group(s, ghost: bool = False):
        """The points a shot of a moment has to hold."""
        runner = K.tall(s.ghost) if ghost else []
        return runner + K.tall(s.isak) + K.tall(s.yoro) + [flat(s.ball), tuple(float(value) for value in s.ball)]

    # ---- when things are said
    stopping, but = T.when("1.1", "for stopping"), T.when("1.1", "But would")
    caught = stopping + 0.3                                    # the contact lands as the foul is named
    measured, marks, tells, where = T.at("1.2"), T.when("1.2", "The pitch markings"), T.when("1.2", "They tell you"), T.when("1.2", "and then where")
    kicked, sent, fast, ran, said = T.at("1.3"), T.when("1.3", "sent the ball"), T.when("1.3", "52"), T.when("1.3", "He was running"), T.end["1.3"]
    take, go, stretch = T.at("1.4"), T.when("1.4", "let him run on"), T.when("1.4", "A stretched leg")
    length = (touch - foul) / RACE_RATE
    done = go + length
    needed, quarter = T.at("1.5"), T.when("1.5", "a quarter")
    asked, full = T.at("1.6"), T.when("1.6", "The full working")
    rolling, handover = where + 0.3, kicked - 0.2              # the run in starts again; the headline changes

    # ---- the shots
    setting = posts + K.tall(contact.isak) + K.tall(contact.yoro) + K.tall(contact.keeper) + [flat(spot)]
    whole, wide = fit(setting, OPEN), fit(setting, STAGE)

    def following(first: float, box, most: float, room: bool):
        """The camera keeping the two players and the ball in the box from `first` to the contact."""
        keys = []
        for u in np.linspace(0.0, 1.0, 9):
            s = K.state(first + (foul - first) * float(u))
            points = group(s)
            if room and s.t >= his - 0.5:                      # room for the two speed arrows
                points += [flat(s.ball[:2] + away * ARROW), flat(s.isak + lane + running * ARROW)]
            keys.append((float(u), fit(points, box, most=most)))
        return move(keys)

    chase = following(OPENING, (200.0, 660.0, 750.0, 1400.0), 104.0, False)
    follow = following(FIRST, (200.0, 650.0, 750.0, 1260.0), 110.0, True)
    held, near = chase(1.0), follow(1.0)
    name_room = 44.0 + K._tag_width("9", NOT_FOULED) + 12.0
    leg = ("STRETCHED LEG", f"{stride['reach'][0]:g} TO {stride['reach'][1]:g} m")
    leg_room = 10.0 + max(f_label.getlength(row) / 2 for row in leg) + 34.0 + 12.0

    def named(place):
        """Room to the right of the what-if Isak's head for his name."""
        return lambda ppm: [(float(place[0]), float(place[1]) + name_room / ppm, 1.63)]

    start_box, close_box = (120.0, 600.0, 900.0, 1280.0), (130.0, 590.0, 900.0, 1200.0)
    start = roomy(K.tall(contact.keeper) + group(contact) + [flat(spot)], named(contact.isak), start_box)
    close = roomy(K.tall(result.keeper) + group(result, ghost=True)
                  + [flat(p) for p in arc_points(result.ghost[:2], stride["reach"][1], toward, FAN, 9)],
                  lambda ppm: named(result.ghost)(ppm) + [flat((result.ghost[0], result.ghost[1] - RING - leg_room / ppm))],
                  close_box, most=150.0)
    loosest = start[1] / float(np.linalg.norm(OFFSET))
    race_keys = [(0.0, start)]
    for u in np.linspace(0.0, 1.0, 7)[1:-1]:
        s = K.state(foul + (touch - foul) * float(u))
        race_keys.append((float(u), roomy(K.tall(s.keeper) + group(s, ghost=True), named(s.ghost), lerp(start_box, close_box, float(u)),
                                          most=float(lerp(loosest, 150.0, float(u))))))
    race_keys.append((1.0, close))
    chasing = move(race_keys)

    # ---- words on the glass
    def headline(c, *items, show: float = 1.0):
        """The panel at the top: a small heading, and one or two lines in capitals. Each item is a heading, its
        lines and how strongly it shows, so that one headline can take over from another on the same panel."""
        items = [item for item in items if item[2] > 0.01]
        if show <= 0.01 or not items:
            return
        total = sum(k for _, _, k in items)
        box = (LEFT, HEAD, RIGHT, HEAD + sum((90.0 + 100.0 * len(rows)) * k for _, rows, k in items) / total)
        sheet = K.sheet(c, box)
        K.card(sheet, box, cut=26.0)
        for kicker, rows, k in items:
            sheet.spaced((box[0] + 36, box[1] + 58), kicker, f_kicker, tint(ACCENT, k), tracking=3.0)
            for index, row in enumerate(rows):
                sheet.text((box[0] + 33, box[1] + 156 + 100 * index), row, f_head, tint((255, 255, 255), k), anchor="ls")
        c.stamp(sheet, show)

    def low(c, accent=ACCENT, box=LOW):
        """The panel for the figures, as a sheet to draw on and stamp."""
        sheet = K.sheet(c, box)
        K.card(sheet, box, accent=accent, cut=24.0)
        return sheet

    def figure(sheet, x: float, y: float, value: str, unit: str, label: str, colour, k: float = 1.0):
        """A big figure with its unit, and under it what it measures. (x, y) is the left end of its baseline."""
        if k <= 0.01:
            return
        sheet.text((x, y), value, f_fig, tint((255, 255, 255), k), anchor="ls")
        sheet.text((x + f_fig.getlength(value) / 2 + 14, y), unit, f_unit, tint(colour, k), anchor="ls")
        sheet.text((x + 3, y + 54), label, f_label, tint(SOFT, k), anchor="ls")

    def note(c, xy, rows, colour, show: float):
        """A few short lines on a dark plate whose top right corner is at xy; the first in the plate's colour."""
        if show <= 0.01:
            return
        across = max(f_label.getlength(row) / 2 for row in rows) + 34
        box = (xy[0] - across, xy[1], xy[0], xy[1] + 46 * len(rows) + 20)
        sheet = K.sheet(c, box)
        sheet.rect(box, fill=(9, 13, 19, 232), outline=(*colour, 255), width=1.8, radius=8)
        for index, row in enumerate(rows):
            sheet.text((box[0] + 17, box[1] + 33 + 46 * index), row, f_label, (*(colour if index == 0 else (255, 255, 255)), 255), anchor="lm")
        c.stamp(sheet, show)

    # ---- names on the grass
    def below(v, place, rows: int = 2) -> float:
        """How strongly a piece stands that the camera may put behind the headline of so many lines: not at all
        until its head is out below the panel, so that it never looks out over the panel's edge."""
        floor = HEAD + 90.0 + 100.0 * rows
        return ramp(v.to(K.tall(place)[1])[1], floor + 10.0, floor + 70.0)

    def keeper_tag(c, tops, show: float = 1.0, rows: int = 2):
        """The goalkeeper's name, once it is clear of the headline of so many lines."""
        if "keeper" in tops:
            floor = HEAD + 90.0 + 100.0 * rows
            k = show * ramp(tops["keeper"][1], floor + 70.0, floor + 104.0)
            if k > 0.02:
                L.tag(c, tops["keeper"], "1", "LAMMENS", GOLD, opacity=k)

    def beside(top, across: float, side: float):
        """Where a name tag goes to sit level with a piece's head, on one side of it."""
        return (top[0] + side * (across / 2 + 44), top[1] + 28 * L.tag_scale + 16)

    def pair_tags(c, tops, show: float = 1.0, yoro: float = 1.0, card: float = 0.0):
        """Yoro's and Isak's names: over their heads while the two are apart, out to either side once they stand
        together, so that a name covers neither the other piece nor the ball. `card` shows Yoro the red one."""
        if "isak" not in tops or "yoro" not in tops:
            return
        a, b = np.array(tops["yoro"]), np.array(tops["isak"])
        out = 1.0 - ramp(float(np.hypot(*(a - b))), 170.0, 340.0)
        for top, shirt, name, colours, side, k in ((a, "15", "YORO", WHITE, -1.0, show * yoro), (b, "9", "ISAK", RED, 1.0, show)):
            if k <= 0.02:
                continue
            across = K._tag_width(shirt, name)
            place = lerp(top, beside(top, across, side), out)
            L.tag(c, place, shirt, name, colours, opacity=k)
            if card > 0.01 and shirt == "15":
                x, y = place[0] - across / 2 - 38, place[1] - 28 * L.tag_scale
                c.rect((x - 21 * card, y - 30 * card, x + 21 * card, y + 30 * card), fill=(*CARD, int(255 * k)),
                       outline=(255, 255, 255, int(255 * k)), width=2.6, radius=6)

    def ghost_tag(c, tops, show: float):
        """The what-if Isak's name, to his right: the ball is ahead of him and the goalkeeper ends up behind him."""
        if show > 0.02 and "ghost" in tops:
            L.tag(c, beside(tops["ghost"], K._tag_width("9", NOT_FOULED), 1.0), "9", NOT_FOULED, RED, opacity=show, hollow=True)

    def happened(c, tops, show: float):
        if show > 0.02 and "isak" in tops and "yoro" in tops:
            top = min(tops["isak"], tops["yoro"], key=lambda p: p[1])
            c.plate((top[0], top[1] - 14), "WHAT HAPPENED", L.f_name, fill=(255, 255, 255, int(255 * show)),
                    back=(9, 13, 19, int(190 * show)), pad=(12, 7), anchor="mb", radius=6)

    # ---- drawn on the grass
    def lines(c, v, strength: float, grow: float = 1.0):
        """The painted lines as the measurement found them, drawn over the paint."""
        if strength <= 0.01:
            return
        for path in K.markings(v, near=3.0):
            c.line(path[:max(2, int(round(len(path) * grow)))], fill=(*ACCENT, int(255 * strength)), width=5.0, round_caps=False)

    tracks = {name: [(float(moment), tl.at(name, float(moment))) for moment in tl.t if FIRST - 1e-9 <= moment <= foul + 1e-9]
              for name in ("lammens", "yoro", "isak", "ball")}

    def beads(c, v, s, show: float = 1.0, yoro: float = 1.0, keeper: float = 1.0):
        """A dot where each of them was in every television picture so far: the older, the fainter."""
        if show <= 0.01:
            return
        radius = min(4.6, max(2.4, 0.042 * v.metres(1.0, flat(s.isak))))
        for name, colour, k in (("lammens", GOLD[0], keeper), ("yoro", WHITE[0], yoro), ("isak", RED[2], 1.0), ("ball", BALL, 1.0)):
            past = [(moment, place) for moment, place in tracks[name] if place is not None and moment <= s.t + 1e-9]
            if not past or k <= 0.01:
                continue
            for (moment, _), pixel in zip(past, v.many([place for _, place in past])):
                strength = show * k * (0.42 + 0.58 * max(0.0, 1.0 - (s.t - moment) / 0.9))
                c.circle(pixel, radius, fill=(*colour, int(240 * strength)))

    def to_ball(c, v, a, b, label: str, opacity: float = 1.0):
        """The what-if Isak's distance to the ball as a line on the grass. Its figure goes beyond the ball, clear
        of what lies between the two. Returns the job that writes it."""
        pa, pb = np.array(v.to(flat(a))), np.array(v.to(flat(b)))
        alpha = int(255 * opacity)
        c.line([pa, pb], fill=(*INK, int(150 * opacity)), width=6.0)
        c.line([pa, pb], fill=(*WHITE[0], alpha), width=3.0)
        for p in (pa, pb):
            c.circle(p, 5.5, fill=(*WHITE[0], alpha), outline=(*INK, alpha), width=1.2)
        along = (pb - pa) / max(1e-6, float(np.linalg.norm(pb - pa)))
        half = (L.f_value.getlength(label) / 4 + 12, 26.0)
        place = pb + along * (abs(along[0]) * half[0] + abs(along[1]) * half[1] + 34)
        return lambda: c.plate(place, label, L.f_value, fill=(*INK, alpha), back=(*WHITE[0], alpha), pad=(12, 6), anchor="mm", radius=7)

    # ---- 1. the question
    def hook(t):
        u = min(1.0, t / caught)
        s = K.state(OPENING + (foul - OPENING) * u)
        back = ramp(t, but - 0.3, but + 1.3)
        v = shot(chase(u)) if back <= 0.0 else shot(held, whole, back)
        ask = on(t, but)

        def under(c, v):
            pulse = (t - caught) / 0.6
            if 0.0 <= pulse < 1.0:
                K.spot(c, v, (contact.isak + contact.yoro) / 2, (255, 255, 255), 0.5 + 1.4 * pulse, 1.0 - pulse, width=4.0)
            if ask <= 0.01:
                return []
            K.path(c, v, tl.trail("ball", foul, touch), BALL, 4.0, 0.95 * ask, dash=14.0, gap=10.0, upto=ramp(t, but + 0.2, but + 1.6))
            ring = ask * ramp(t, but + 1.4, but + 1.8)
            if ring <= 0.01:
                return []
            K.spot(c, v, spot, (255, 255, 255), 0.7, ring, width=4.0)
            at = v.to(spot)
            return [lambda: K.chip(c, (at[0] + 34, at[1] + 4), "WHO GETS HERE FIRST?", show=ring, anchor="lm", face=f_label)]

        c, tops = K.scene(v, s, under=under, tags=False, keeper=below(v, s.keeper))
        pair_tags(c, tops, card=ramp(t, caught + 0.2, caught + 0.45) * (1.0 - ramp(back, 0.4, 0.9)))
        keeper_tag(c, tops)
        headline(c, ("YORO SENT OFF · ANFIELD · 22 NOVEMBER 2026", ("WOULD ISAK HAVE", "REACHED THE BALL?"), 1.0))
        return c.finish()

    # ---- 2. the method: the lines, their sizes, and where the camera must be
    tv = np.array(film.cams[275][:3])           # where the fitted television camera stands
    sights = []
    for place in ((pitch.PEN_MARK, 0.0), (pitch.SIX_DEPTH, -pitch.SIX_HALF), (pitch.SIX_DEPTH, pitch.SIX_HALF), (0.0, -pitch.GOAL_HALF),
                  (0.0, pitch.GOAL_HALF), (pitch.PEN_DEPTH, -4.0), (pitch.PEN_DEPTH, 8.0)):
        mark, v = np.array([*place, 0.0]), shot(wide)
        steps = np.linspace(0.0, 1.0, 240)
        inside = [w for w, pixel in zip(steps, v.many([mark + (tv - mark) * w for w in steps])) if pixel[0] > -30.0]
        sights.append(v.many([mark + (tv - mark) * w for w in np.linspace(0.0, max(inside), 48)]))   # from the mark to the picture's edge
    rulers = (((0.0, -pitch.GOAL_HALF), (0.0, pitch.GOAL_HALF), "7.32 m", 1.0, 0.0),
              ((0.0, 0.0), (pitch.PEN_MARK, 0.0), "11 m", -1.0, 0.5),
              ((pitch.PEN_MARK, 0.0), (pitch.PEN_MARK + pitch.CIRCLE_R, 0.0), "9.15 m", -1.0, 1.0),
              ((0.0, pitch.SIX_HALF), (pitch.SIX_DEPTH, pitch.SIX_HALF), "5.5 m", -1.0, 1.5))
    RULER = ("MEASURED FROM THE TELEVISION PICTURES", ("THE PITCH MARKINGS", "ARE A RULER"))

    def ruler(t):
        v = shot(whole, wide, ramp(t, measured + 0.3, measured + 1.3))
        glow, grow = on(t, measured + 0.1), ramp(t, measured + 0.2, marks + 0.2)
        sizes, sight = on(t, marks, tells + 0.2), on(t, tells)

        def under(c, v):
            jobs = []
            lines(c, v, glow, grow)
            if sizes > 0.01:
                for (a, b, label, side, wait) in rulers:
                    k = sizes * ramp(t, marks + wait * 0.45, marks + wait * 0.45 + 0.3)
                    if k > 0.01:
                        jobs.append(L.measure(c, v, a, b, WHITE[0], label, side=side, opacity=k, lift=50.0))
            if sight > 0.01:
                far = ramp(t, tells + 0.1, tells + 1.2)        # each line of sight comes in from the camera's side
                for pixels in sights:
                    c.dashed(pixels[int(round((len(pixels) - 1) * (1.0 - far))):], fill=(255, 255, 255, int(225 * sight)), width=3.0,
                             dash=13.0, gap=9.0)
                    if far > 0.97:
                        c.circle(pixels[0], 8.0, fill=(255, 255, 255, int(255 * sight)), outline=(*INK, int(255 * sight)), width=1.6)
            return jobs

        c, tops = K.scene(v, contact, under=under, fade=0.4, keeper=0.4, trail=0.0, bounces=False, tags=False, ball=False)
        headline(c, (*RULER, 1.0))
        if sight > 0.01:
            sheet = low(c)
            sheet.spaced((LOW[0] + 36, LOW[1] + 54), "SO THE TELEVISION CAMERA MUST BE", f_kicker, (*ACCENT, 255), tracking=3.0)
            figure(sheet, LOW[0] + 34, LOW[1] + 152, f"{tv[2]:.0f}", "m", "above the pitch", ACCENT)
            figure(sheet, LOW[0] + 404, LOW[1] + 152, f"{-tv[1] - pitch.WIDTH / 2:.0f}", "m", "behind the touchline", ACCENT)
            c.stamp(sheet, sight)
        return c.finish()

    # ---- 3. the run in again, a dot for every picture, to his last touch and the two speeds
    def run(t):
        ref = float(np.interp(t, [rolling, sent, ran, said - 0.4], [FIRST, his, his + 0.09, foul]))
        s = K.state(ref)
        v = shot(follow((ref - FIRST) / (foul - FIRST)))
        change = ramp(t, handover, handover + 0.4)
        ball_show, isak_show = on(t, sent + 0.15), on(t, ran)
        quiet = 1.0 - 0.65 * on(t, sent - 0.2)                 # Yoro steps back while the two speeds are read
        goalkeeper = below(v, s.keeper)

        def under(c, v):
            lines(c, v, 0.45 * (1.0 - ramp(t, handover, handover + 0.6)))
            beads(c, v, s, yoro=quiet, keeper=goalkeeper)
            if isak_show > 0.01:
                L.arrow(c, v, s.isak + lane, running, RED[2], "", isak_show)
            if ball_show > 0.01:
                return [L.arrow(c, v, s.ball, away, BALL, f"{ball_kmh:.0f} km/h", ball_show)]
            return []

        halo = max(0.0, 1.0 - (t - sent) / 0.6) if t >= sent else 0.0
        c, tops = K.scene(v, s, under=under, yoro=quiet, halo=halo, trail=0.0, tags=False, keeper=goalkeeper)
        pair_tags(c, tops, yoro=1.0 - on(t, sent - 0.2))
        keeper_tag(c, tops)
        headline(c, (*RULER, 1.0 - change), ("ISAK'S LAST TOUCH", ("THE BALL IS FASTER", "THAN HE IS"), change))
        sheet, speeds = low(c), on(t, fast - 0.3)
        figure(sheet, LOW[0] + 34, LOW[1] + 134, "50", "TIMES A SECOND", "One dot for each television picture", ACCENT, 1.0 - speeds)
        if speeds > 0.01:
            x0, widest = LOW[0] + 214, 400.0
            for index, (label, colour, speed, since) in enumerate((("THE BALL", BALL, ball_kmh, fast - 0.3), ("ISAK", RED[2], isak_kmh, ran))):
                k, y = speeds * on(t, since), LOW[1] + 62 + 96 * index
                if k <= 0.01:
                    continue
                end = x0 + widest * speed / ball_kmh * ramp(t, since, since + 0.6)
                sheet.text((LOW[0] + 36, y), label, f_label, tint(SOFT, k), anchor="lm")
                sheet.rect((x0, y - 15, max(x0 + 2, end), y + 15), fill=tint(colour, k), radius=4)
                sheet.text((end + 18, y - 3), f"{speed:.0f}", f_bar, tint((255, 255, 255), k), anchor="lm")
                sheet.text((end + 30 + f_bar.getlength(f"{speed:.0f}") / 2, y + 9), "km/h", f_bar_unit, tint(colour, k), anchor="lm")
        c.stamp(sheet, 1.0)
        return c.finish()

    # ---- 4. the race he never ran
    def chase_ball(t):
        u = min(1.0, max(0.0, (t - go) / length))
        s = K.state(foul + (touch - foul) * u)
        g = on(t, take + 0.1, fade=0.5)
        v = shot(near, start, ramp(t, take + 0.2, go - 0.1)) if t < go else shot(chasing(u))
        goalkeeper = below(v, s.keeper, rows=1)

        def under(c, v):
            beads(c, v, contact, show=1.0 - ramp(t, take - 0.2, take + 0.5), yoro=0.35, keeper=below(v, contact.keeper))
            if g <= 0.01:
                return []
            jobs = []
            near_keeper = ramp(s.keeper_gap, 1.7, 2.6) * on(t, go - 0.4) * goalkeeper
            if near_keeper > 0.02:
                jobs.append(L.measure(c, v, s.keeper, s.ball, GOLD[0], metres(s.keeper_gap), side=-1.0, opacity=near_keeper, lift=50.0))
            jobs.append(to_ball(c, v, s.ghost, s.ball, metres(s.gap), g))
            return jobs

        c, tops = K.scene(v, s, ghost=g, fade=1.0 - 0.55 * g, yoro=0.35 + 0.10 * g, under=under, tags=False, bounces=False,
                          keeper=goalkeeper)
        pair_tags(c, tops, show=1.0 - g, yoro=0.0)
        ghost_tag(c, tops, g)
        keeper_tag(c, tops, rows=1)
        headline(c, ("THE WHAT-IF", ("TAKE AWAY THE FOUL",), 1.0))
        sheet = low(c)
        figure(sheet, LOW[0] + 34, LOW[1] + 134, f"{s.gap:.1f}", "m", "Isak to the ball", WHITE[0])
        sheet.spaced((LOW[0] + 484, LOW[1] + 62), "FROM THE CONTACT", f_kicker, (*ACCENT, 255), tracking=3.0)
        sheet.text((LOW[0] + 482, LOW[1] + 130), f"+{max(0.0, s.since):.2f} s", f_mid, (255, 255, 255, 255), anchor="ls")
        sheet.plate((LOW[0] + 484, LOW[1] + 172), "PAUSED" if t < go else f"{RACE_RATE * 100:.0f}% SPEED", f_kicker, fill=(240, 242, 244, 255),
                    back=tint((255, 255, 255), 0.16), pad=(12, 7), anchor="lm", radius=5)
        c.stamp(sheet, 1.0)
        return c.finish()

    # ---- 5. the result, held: his reach in stride, and how far short it is
    def finish(fan: float = 1.0, halo: float = 0.0, named_pair: float = 1.0):
        """The result as the race leaves it. Returns the canvas."""
        def under(c, v):
            if fan > 0.01:
                K.reach(c, v, result.ghost[:2], toward, fan, labels=False, half=FAN, slide=0.0)
            return [to_ball(c, v, result.ghost, result.ball, metres(result.gap))]

        v = shot(close)
        c, tops = K.scene(v, result, ghost=1.0, fade=0.45, under=under, halo=halo, tags=False, keep=True, bounces=False)
        ghost_tag(c, tops, 1.0)
        happened(c, tops, 0.8 * named_pair)
        keeper_tag(c, tops)
        if fan > 0.01:
            tip = max((v.to(p) for p in arc_points(result.ghost[:2], stride["reach"][1], toward, FAN, 2)), key=lambda p: p[1])
            feet = v.to(result.ghost[:2])
            note(c, (feet[0] - v.metres(RING, flat(result.ghost)) - 10, tip[1] + 14), leg, RED[2], fan)
        return c

    def outcome(t):
        c = finish(on(t, stretch), max(0.0, 1.0 - (t - done) / 0.7), on(t, done + 0.3))
        headline(c, ("THE RESULT", ("LAMMENS GETS", "THERE FIRST"), 1.0))
        sheet = low(c)
        figure(sheet, LOW[0] + 34, LOW[1] + 134, f"{result.gap:.1f}", "m", "Isak to the ball, as the gloves reach it", WHITE[0])
        c.stamp(sheet, 1.0)
        return c.finish()

    # ---- 6. the margin: two bars from the contact
    margin, gloves = stride["margin"], race["seconds"]

    def late(t):
        c = finish()
        headline(c, ("HOW CLOSE WAS IT?", ("A QUARTER OF A SECOND",), 1.0))
        box = (LOW[0], 1240.0, LOW[2], LOW[3])
        sheet = low(c, box=box)
        x0, x1, ya, yb = box[0] + 36, box[2] - 36, box[1] + 112, box[1] + 186

        def at(seconds: float) -> float:
            return x0 + seconds / SCALE * (x1 - x0)

        sheet.spaced((x0, box[1] + 54), "TIME FROM THE CONTACT", f_kicker, (*ACCENT, 255), tracking=3.0)
        first = ramp(t, needed, needed + 0.5)
        end = at(gloves * first)
        sheet.rect((x0, ya - 28, max(x0 + 2, end), ya + 28), fill=tint(GOLD[0], 1.0), radius=5)
        if first > 0.6:
            k = ramp(first, 0.6, 1.0)
            sheet.text((x0 + 16, ya), "LAMMENS' GLOVES", f_label, tint(INK, k, GOLD[0]), anchor="lm")
            sheet.text((end - 16, ya), f"{gloves:.2f} s", f_mid, tint(INK, k, GOLD[0]), anchor="rm")
        second = ramp(t, needed + 0.4, needed + 1.0)
        his_bar = tint(RED[0], 0.62)
        arrives = gloves + margin["median"]
        end = at(arrives * second)
        over = on(t, needed + 1.1)                             # the part of his bar past the goalkeeper's
        sheet.rect((x0, yb - 28, max(x0 + 2, end), yb + 28), fill=his_bar, radius=5)
        if second > 0.6:
            sheet.text((x0 + 16, yb), "ISAK'S STRETCHED FOOT", f_label, tint((255, 255, 255), ramp(second, 0.6, 1.0), his_bar[:3]), anchor="lm")
        if over > 0.01:
            sheet.rect((at(gloves), yb - 28, at(arrives), yb + 28), fill=tint(RED[0], 0.62 + 0.38 * over), radius=5)
            sheet.dashed([(at(gloves), ya + 28), (at(gloves), yb + 44)], fill=tint((255, 255, 255), 0.8 * over), width=2.4, dash=7.0, gap=5.0)
            y = yb + 46
            sheet.line([(at(gloves), y - 8), (at(gloves), y), (at(arrives), y), (at(arrives), y - 8)], fill=tint((255, 255, 255), over), width=2.6,
                       round_caps=False)
            sheet.text(((at(gloves) + at(arrives)) / 2, yb + 88), f"{margin['median']:.2f} s LATER", f_mid, tint((255, 255, 255), over), anchor="ms")
        spread = on(t, needed + 1.6)
        if spread > 0.01:                                      # how far either way 95 runs in 100 put it
            a, b = at(gloves + margin["low95"]), at(gloves + margin["high95"])
            sheet.line([(a, yb), (b, yb)], fill=tint((255, 255, 255), spread), width=3.0, round_caps=False)
            for x in (a, b):
                sheet.line([(x, yb - 11), (x, yb + 11)], fill=tint((255, 255, 255), spread), width=3.0, round_caps=False)
            sheet.text((x0, yb + 88), f"95% range: {margin['low95']:.2f} to {margin['high95']:.2f} s", f_note, tint(MUTE, spread), anchor="ls")
        slower = ramp(t, quarter, quarter + 1.2)               # what the goalkeeper would have had to lose
        if slower > 0.0:
            sheet.rect((at(gloves) - 2, ya - 28, at(gloves + margin["median"] * slower), ya + 28), fill=tint(GOLD[0], 0.30),
                       outline=tint(GOLD[2], 1.0), width=2.6, radius=5)
        c.stamp(sheet, on(t, needed - 0.1))
        return c.finish()

    # ---- 7. the question back to the viewer, and the long video by its title
    cards = [card_picture(colour, 184.0, 264.0, angle) for colour, angle in ((CARD, 7.0), (YELLOW, -7.0))]
    named = [sentence.upper() for sentence in TITLE]
    f_named = font(BAHN, 64, "Bold Condensed")
    widest = max(f_named.getlength(row) / 2 for row in named)
    if widest > 806.0:                                         # a longer title is set smaller, to stay on the card
        f_named = font(BAHN, int(64 * 806.0 / widest), "Bold Condensed")

    def end(t):
        c = K.backdrop("result", finish, dim=0.30)
        k = on(t, asked - 0.1)
        for index, picture in enumerate(cards):
            show = ramp(t, asked + 0.15 * index, asked + 0.15 * index + 0.35)
            x, y = 540.0 + (index * 2 - 1) * 128.0, 770.0 + 36.0 * (1.0 - show)
            c.paste(picture, (x - picture.width / 4, y - picture.height / 4), show)
        c.text((540.0, 1100.0), "RED OR YELLOW?", f_huge, (255, 255, 255, int(255 * k)), anchor="ms")
        show = on(t, full - 0.1)
        if show > 0.01:
            box = (LEFT, 1196.0, LOW[2], 1342.0 + 70.0 * len(named))
            sheet = K.sheet(c, box)
            K.card(sheet, box, cut=24.0)
            sheet.spaced((box[0] + 36, box[1] + 58), "THE FULL WORKING IS IN THE LONG VIDEO", f_kicker, (*ACCENT, 255), tracking=3.0)
            for index, row in enumerate(named):
                sheet.text((box[0] + 34, box[1] + 138 + 70 * index), row, f_named, (255, 255, 255, 255), anchor="ls")
            sheet.text((box[0] + 36, box[3] - 30), "On this channel.", f_note, (*SOFT, 255), anchor="ls")
            c.stamp(sheet, show)
        return c.finish()

    # ---- the narration as captions, for a review cut without sound: where the player's own words will lie
    def caption(frame: np.ndarray, sentence: str | None) -> np.ndarray:
        if not sentence:
            return frame
        top, rows = 1590, wrap(sentence, f_caption, 900.0, scale=1)
        high = 44 * len(rows) + 36
        strip = Canvas(SW, high, scale=1, image=Image.fromarray(frame[top:top + high]))
        strip.rect((40.0, 0.0, SW - 40.0, float(high)), fill=(5, 8, 12, 215), radius=14)
        for index, row in enumerate(rows):
            strip.text((SW / 2, 18 + 22 + 44 * index), row, f_caption, (238, 242, 246), anchor="mm")
        out = frame.copy()
        out[top:top + high] = np.asarray(strip.image)
        return out

    film.caption = caption
    return [(T.parts[1][0], hook, 0.0), (measured - 0.2, ruler, 0.5), (where - 0.2, run, 0.5), (take - 0.2, chase_ball, 0.4),
            (done, outcome, 0.4), (needed - 0.2, late, 0.4), (asked - 0.2, end, 0.5)]
