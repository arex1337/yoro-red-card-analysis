"""Look C, "Editorial": a newspaper graphic on paper. A plan of the pitch on the left; on the right the one figure
that decides it, Isak's distance to the ball, drawn against time and against how near he must be to play it."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from analysis import pitch
from engine import W, Canvas, Plan, arc_points, ease, font, lerp, ramp, sector, wrap
from story import RUN_FROM, State, Story, clock, kmh, metres

PAPER = (246, 243, 236)
INK = (26, 28, 33)
TEXT = (62, 66, 74)
GREY = (112, 116, 124)
RED = (200, 16, 46)
DEEP = (150, 14, 38)                       # the red, darkened for small words
NEAR, FAR = (239, 207, 206), (242, 225, 221)   # the chart's two reach bands as they come out on the paper
GRASS = (219, 232, 214)
RUNOFF = (229, 238, 224)
MOSS = (96, 124, 98)
CHALK = (255, 255, 255)
OCHRE = (176, 124, 0)
UMBER = (128, 90, 0)
YELLOW = (250, 204, 36)
BALL = (255, 224, 60)
STEEL = (120, 126, 136)
SERIF, SANS, SEMI, BOLD = "georgiab.ttf", "segoeui.ttf", "seguisb.ttf", "segoeuib.ttf"
CARD = (72, 304, 1090, 994)                # the plan's frame on the page
GENERAL = ((13.0, 3.4), (581.0, 649.0), 34.5)   # the whole run: the place at the screen point, pixels to a metre
DETAIL = ((10.2, -3.0), (581.0, 649.0), 100.0)  # the result
COLUMN = (1130.0, 1848.0)                  # the right-hand column
PLOT = (1178.0, 566.0, 1700.0, 934.0)      # left, top, right and bottom of the chart's plotting area
SPAN = (-0.6, 1.6)                         # seconds from the contact across the chart
TOP = 4.4                                  # metres at its top
FAN = math.radians(42.0)                   # half the opening of the reach fan; for show only
ARROW = 0.2                                # seconds of travel a speed arrow shows


class Editorial:
    key, title = "c", "EDITORIAL"

    def __init__(self, story: Story):
        self.story = story
        self.f_nav, self.f_nav_on = font(SEMI, 15), font(BOLD, 15)
        self.f_head = font(SERIF, 60)
        self.f_deck, self.f_odds = font(SANS, 27), font(SEMI, 27)
        self.f_cap = font(SEMI, 15)
        self.f_big = font(SERIF, 100)
        self.f_clock = font(SERIF, 44)
        self.f_small = font(SANS, 19)
        self.f_value = font(SEMI, 23)
        self.f_tick = font(SANS, 16)
        self.f_note = font(SEMI, 16)
        self.f_end = font(SERIF, 30)
        self.f_name = font(SEMI, 18)
        self.f_foot = font(SANS, 16)
        tl = story.tl
        # Isak's distance to the ball: measured up to the contact, the "what if" after it with where 95% of runs lie
        times = np.append(np.arange(RUN_FROM, story.foul, 0.01), story.foul)
        self.before = np.array([[t - story.foul, float(np.hypot(*(tl.at("ball", float(t))[:2] - tl.hold("isak", float(t))[:2])))]
                                for t in times])
        since, gaps = story.gap_curve(0.01)
        gaps[-1] = story.race["gap"]["median"]
        spreads = np.array([story._spread(float(v)) for v in since])
        self.after = np.column_stack([since, gaps, np.maximum(gaps - spreads[:, 0], 0.0), gaps + spreads[:, 1]])
        # the keeper's distance to it, from where it comes onto the chart
        times = np.append(np.arange(RUN_FROM, story.touch, 0.01), story.touch)
        rows = [[t - story.foul, float(np.hypot(*(tl.at("ball", float(t))[:2] - tl.hold("lammens", float(t))[:2])))] for t in times]
        rows[-1][1] = float(np.hypot(*(np.array(story.race["spot"]) - tl.hold("lammens", story.touch)[:2])))
        rows = np.array(rows)
        first = int(np.argmax(rows[:, 1] <= TOP))
        if first > 0:  # start exactly on the chart's top edge
            a, b = rows[first - 1], rows[first]
            w = (a[1] - TOP) / (a[1] - b[1])
            rows = np.vstack([[a[0] + (b[0] - a[0]) * w, TOP], rows[first:]])
        self.keeper = rows
        x0, y0, x1, y1 = CARD
        self.mask = Image.new("L", ((x1 - x0) * 2, (y1 - y0) * 2), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle((0, 0, (x1 - x0) * 2 - 1, (y1 - y0) * 2 - 1), radius=20, fill=255)
        self.segments, self.arcs = list(pitch.segments().values()), list(pitch.arcs().values())

    def frame(self, s: State) -> np.ndarray:
        c = Canvas(background=PAPER)
        self.header(c, s)
        self.card(c, s)
        self.figures(c, s)
        self.chart(c, s)
        c.text((72, 1042), "Places measured frame by frame from the broadcast pictures. After the contact, Isak is a model of his run; "
                           "the shaded band holds 95% of 200,000 runs.", self.f_foot, (*GREY, 255), anchor="ls")
        return c.finish()

    # ---- the page's words
    def header(self, c: Canvas, s: State):
        story = self.story
        last = s.part == "touch"
        c.line([(72, 38), (W - 72, 38)], fill=(*INK, 70), width=1.0, round_caps=False)
        x = 72.0
        for part, *_ in story.parts:
            on = part == s.part
            width = c.spaced((x, 68), story.words["lines"][part][0], self.f_nav_on if on else self.f_nav, (*(RED if on else GREY), 255),
                             tracking=2.0)
            if on:
                c.rect((x, 36, x + width, 41), fill=RED)
            x += width + 36
        c.plate((W - 72, 63), f"STYLE TEST C  ·  {self.title}", self.f_nav, fill=(*INK, 255), back=PAPER, pad=(12, 7), anchor="rm",
                radius=4, outline=(*INK, 90), width=1.0)
        _, title, sub = story.words["lines"][s.part]
        show = ramp(s.into, 0.0, 0.35) * (1.0 if last else 1 - ramp(-s.left, -0.22, 0.0))
        a = int(255 * show)
        c.text((69, 152), title, self.f_head, (*INK, a), anchor="ls")
        c.text((72, 202), sub, self.f_deck, (*TEXT, a), anchor="ls")
        if last:
            c.text((72, 244), story.words["odds"], self.f_odds, (*RED, int(255 * ramp(s.into, 2.4, 2.9))), anchor="ls")
        c.line([(72, 276), (W - 72, 276)], fill=(*INK, 46), width=1.0, round_caps=False)

    def figures(self, c: Canvas, s: State):
        x0, x1 = COLUMN
        last, racing = s.part == "touch", s.part in ("race", "touch")
        who = "WHAT-IF ISAK" if racing else "ISAK"
        c.spaced((x0, 332), f"{who} TO THE BALL", self.f_cap, (*GREY, 255), tracking=2.0)
        c.text((x0 - 5, 440), metres(s.gap), self.f_big, INK, anchor="ls")
        pace = "Paused" if s.rate == 0 else f"{s.rate * 100:.0f}% speed"
        c.plate((x1, 327), pace, self.f_cap, fill=(*TEXT, 255), back=PAPER, pad=(10, 6), anchor="rm", radius=4, outline=(*INK, 80), width=1.0)
        c.text((x1, 408), clock(s.since), self.f_clock, INK, anchor="rs")
        c.text((x1, 440), "from the contact", self.f_small, (*GREY, 255), anchor="rs")
        speed = "–" if s.isak_speed is None else f"{kmh(s.isak_speed)} km/h"
        rows = (("LAMMENS TO THE BALL", "Touch" if last else metres(s.keeper_gap)), (who, speed), ("BALL", f"{kmh(s.ball_speed)} km/h"))
        for x, (label, value) in zip((x0, x0 + 262, x0 + 500), rows):
            c.spaced((x, 486), label, self.f_cap, (*GREY, 255), tracking=1.6)
            c.text((x, 516), value, self.f_value, INK, anchor="ls")

    # ---- the chart
    def tx(self, since: float) -> float:
        return PLOT[0] + (since - SPAN[0]) / (SPAN[1] - SPAN[0]) * (PLOT[2] - PLOT[0])

    def ty(self, distance: float) -> float:
        return PLOT[3] - distance / TOP * (PLOT[3] - PLOT[1])

    def chart(self, c: Canvas, s: State):
        story = self.story
        x0, y0, x1, y1 = PLOT
        last = s.part == "touch"
        now = s.since
        stride, slide = (story.race["cases"][k]["reach"][1] for k in ("stride", "slide"))
        # how near he must be: the reach of a stretched leg, and of a full slide
        c.rect((x0, self.ty(stride), x1, y1), fill=(*RED, 40))
        c.rect((x0, self.ty(slide), x1, self.ty(stride)), fill=(*RED, 20))
        c.text((self.tx(0.07), (self.ty(stride) + y1) / 2), f"A stretched leg reaches {stride:g} m", self.f_note, (*DEEP, 255), anchor="lm")
        c.text((self.tx(0.07), (self.ty(slide) + self.ty(stride)) / 2 - 1), f"A full slide reaches {slide:g} m", self.f_note, (*DEEP, 255),
               anchor="lm")
        for metre in range(0, 5):
            y = self.ty(metre)
            c.line([(x0, y), (x1, y)], fill=(*INK, 150 if metre == 0 else 26), width=1.0, round_caps=False)
            c.text((x0 - 10, y), f"{metre} m" if metre == 4 else f"{metre}", self.f_tick, (*GREY, 255), anchor="rm")
        for tick in (-0.5, 0.5, 1.0, 1.5):
            x = self.tx(tick)
            c.line([(x, y1), (x, y1 + 6)], fill=(*INK, 150), width=1.0, round_caps=False)
            c.text((x, y1 + 12), f"{tick:+.1f} s".replace("-", "−"), self.f_tick, (*GREY, 255), anchor="ma")
        x = self.tx(0.0)
        c.dashed([(x, y0), (x, y1 + 6)], fill=(*INK, 150), width=1.2, dash=5, gap=5)
        c.text((x, y1 + 11), "Contact", self.f_note, (*INK, 255), anchor="ma")
        if last:
            x = self.tx(story.touch - story.foul)
            c.line([(x, y0), (x, y1 + 6)], fill=(*OCHRE, 255), width=2.0, round_caps=False)
            c.text((x1, y1 + 36), "Lammens touches the ball", self.f_note, (*UMBER, 255), anchor="ra")
        # which line is which
        x, y = x0, y0 - 17.0
        for words, colour, dashes in (("Isak, measured", RED, False), ("Isak, not fouled", RED, True), ("Lammens", OCHRE, False)):
            if dashes:
                c.dashed([(x, y), (x + 30, y)], fill=colour, width=4.0, dash=9, gap=5)
            else:
                c.line([(x, y), (x + 30, y)], fill=colour, width=4.0, round_caps=False)
            c.text((x + 38, y - 1), words, self.f_note, (*TEXT, 255), anchor="lm")
            x += 38 + self.f_note.getlength(words) / 2 + 28
        # the band of 95% of the runs, then the lines themselves up to this moment
        shown = self.after[self.after[:, 0] <= now + 1e-6]
        if len(shown) >= 2:
            upper = [(self.tx(t), self.ty(high)) for t, _, _, high in shown]
            lower = [(self.tx(t), self.ty(low)) for t, _, low, _ in shown]
            c.polygon(upper + lower[::-1], fill=(*RED, 46))
        keeper = self.keeper[self.keeper[:, 0] <= now + 1e-6]
        if len(keeper) >= 2:
            c.line([(self.tx(t), self.ty(gap)) for t, gap in keeper], fill=OCHRE, width=3.4, round_caps=False)
            c.circle((self.tx(keeper[-1, 0]), self.ty(keeper[-1, 1])), 7.5, fill=PAPER)
            c.circle((self.tx(keeper[-1, 0]), self.ty(keeper[-1, 1])), 5.0, fill=OCHRE)
        measured = self.before[self.before[:, 0] <= now + 1e-6]
        if len(measured) >= 2:
            c.line([(self.tx(t), self.ty(gap)) for t, gap in measured], fill=RED, width=4.0)
        if len(shown) >= 2:
            c.dashed([(self.tx(t), self.ty(gap)) for t, gap, _, _ in shown], fill=RED, width=4.0, dash=11, gap=5)
        touched = story.his_touch - story.foul
        if now >= touched:
            dip = float(np.interp(touched, self.before[:, 0], self.before[:, 1]))
            c.circle((self.tx(touched), self.ty(dip)), 5.5, fill=PAPER, outline=RED, width=2.2)
            c.text((self.tx(touched), self.ty(dip) + 13), "Isak's touch", self.f_note, (*TEXT, 255), anchor="ma")
        x, y = self.tx(now), self.ty(s.gap)
        if not last:
            c.line([(x, y0), (x, y1)], fill=(*INK, 70), width=1.0, round_caps=False)
        c.circle((x, y), 8.5, fill=PAPER)
        c.circle((x, y), 6.0, fill=RED)
        if last:  # the end of the line, with its range, written out beside it
            ahead, behind = s.spread
            alpha = int(255 * ramp(s.into, 0.9, 1.25))
            bar = x + 13
            c.line([(bar, self.ty(s.gap + behind)), (bar, self.ty(s.gap - ahead))], fill=(*INK, alpha), width=1.6, round_caps=False)
            for end in (s.gap + behind, s.gap - ahead):
                c.line([(bar - 5, self.ty(end)), (bar + 5, self.ty(end))], fill=(*INK, alpha), width=1.6, round_caps=False)
            c.text((x1 + 16, y - 2), metres(s.gap), self.f_end, (*INK, alpha), anchor="lm")
            for index, line in enumerate(wrap(story.words["spread"], self.f_tick, COLUMN[1] - x1 - 16)):
                c.text((x1 + 16, y + 36 + 21 * index), line, self.f_tick, (*TEXT, alpha), anchor="ls")

    # ---- the plan
    def plan(self, s: State) -> Plan:
        k = ease(s.into / 1.2) if s.part == "touch" else 0.0
        (wa, pa, sa), (wb, pb, sb) = GENERAL, DETAIL
        return Plan(lerp(wa, wb, k), lerp(pa, pb, k), sa * (sb / sa) ** k)

    def path(self, k: Canvas, p: Plan, points, colour, alpha: int, width: float, dashed: bool = False):
        if len(points) < 2:
            return
        pixels = p.many(points[:, :2])
        if dashed:
            k.dashed(pixels, fill=(*colour, alpha), width=width, dash=9, gap=7)
        else:
            k.line(pixels, fill=(*colour, alpha), width=width, round_caps=False)

    def mark(self, k: Canvas, p: Plan, place, fill, ink, shirt: str, opacity: float = 1.0, hollow: bool = False, rim=None) -> tuple:
        centre, r = p.to(place), max(17.0, 0.28 * p.scale)
        a = int(255 * opacity)
        face = font(BOLD, round(r * 1.02))
        if hollow:
            k.circle(centre, r, fill=(252, 253, 250, a))
            k.dashed([(centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64)],
                     fill=(*RED, a), width=2.8, dash=8, gap=6)
            k.text((centre[0], centre[1] - r * 0.08), shirt, face, (*RED, a), anchor="mm")
        else:
            k.circle(centre, r, fill=(*fill, a), outline=(*rim, a) if rim else None, width=2.0)
            k.text((centre[0], centre[1] - r * 0.08), shirt, face, (*ink, a), anchor="mm")
        return centre, r

    def tag(self, k: Canvas, xy, string: str, anchor: str, colour=INK, opacity: float = 1.0):
        k.plate(xy, string, self.f_name, fill=(*colour, int(255 * opacity)), back=(*GRASS, int(225 * opacity)), pad=(7, 4), anchor=anchor,
                radius=5)

    def card(self, c: Canvas, s: State):
        story, tl = self.story, self.story.tl
        x0, y0, x1, y1 = CARD
        k = Canvas(x1 - x0, y1 - y0, 2, background=RUNOFF, origin=(x0, y0))
        p = self.plan(s)
        racing, last = s.part in ("race", "touch"), s.part == "touch"
        foul = story.foul
        fade = 1.0 - 0.7 * ramp(s.into, 0.0, 0.6) if s.part == "race" else (0.3 if last else 1.0)
        reveal = ramp(s.into, 0.9, 1.25) if last else 0.0
        stride, slide = (story.race["cases"][name]["reach"][1] for name in ("stride", "slide"))

        # the pitch
        chalk = max(2.6, pitch.LINE * p.scale)
        k.polygon(p.many([(0, -34), (0, 34), (pitch.LENGTH, 34), (pitch.LENGTH, -34)]), fill=GRASS)
        for a, b in self.segments:
            k.line([p.to(a), p.to(b)], fill=CHALK, width=chalk, round_caps=False)
        for cx, cy, radius, a0, a1 in self.arcs:
            k.line([p.to((cx + radius * math.cos(a), cy + radius * math.sin(a))) for a in np.linspace(a0, a1, 90)], fill=CHALK, width=chalk,
                   round_caps=False)
        k.circle(p.to((pitch.PEN_MARK, 0.0)), max(3.0, pitch.LINE * p.scale), fill=CHALK)
        half, deep = pitch.GOAL_HALF, 2.0
        net = p.many([(0, half), (-deep, half), (-deep, -half), (0, -half)])
        k.polygon(net, fill=(255, 255, 255, 130))
        k.line(net, fill=(*STEEL, 210), width=1.4, round_caps=False)
        k.line(p.many([(0, -half), (0, half)]), fill=INK, width=chalk + 1.4)
        k.spaced(p.to((0.7, half + 0.55)), "GOAL", self.f_cap, (*MOSS, 255), tracking=2.0)

        # where each has been
        self.path(k, p, tl.trail("lammens", RUN_FROM, s.t), OCHRE, 220, 2.4)
        self.path(k, p, tl.trail("yoro", RUN_FROM, min(s.t, foul)), STEEL, 210, 2.4)
        self.path(k, p, tl.trail("ball", RUN_FROM, s.t), INK, 130, 1.8)
        self.path(k, p, tl.trail("isak", RUN_FROM, min(s.t, foul)), RED, 255, 3.2)
        if racing:
            self.path(k, p, tl.trail("isak", foul, s.t), RED, 70, 2.2)
            self.path(k, p, tl.trail("yoro", foul, s.t), STEEL, 70, 2.0)
            self.path(k, p, tl.trail("ghost_middle", foul, s.t), RED, 255, 3.0, dashed=True)

        # the result: how far he can reach, and the distance left
        if reveal > 0.01:
            heading = math.atan2(s.ball[1] - s.ghost[1], s.ball[0] - s.ghost[0])
            centre = s.ghost[:2]
            k.polygon(p.many(sector(centre, 0.0, stride, heading, FAN)), fill=(*NEAR, int(235 * reveal)))
            k.polygon(p.many(sector(centre, stride, slide, heading, FAN)), fill=(*FAR, int(235 * reveal)))
            k.line(p.many(arc_points(centre, stride, heading, FAN, 48)), fill=(*RED, int(255 * reveal)), width=2.6, round_caps=False)
            k.dashed(p.many(arc_points(centre, slide, heading, FAN, 64)), fill=(*RED, int(255 * reveal)), width=2.4, dash=9, gap=6)
            low = min((heading - FAN, heading + FAN), key=math.sin)  # the edge of the fan lower on the page
            for radius in (stride, slide):
                tip = p.to(centre + radius * np.array([math.cos(low), math.sin(low)]))
                k.text((tip[0] + 10, tip[1] + 1), f"{radius:g} m", self.f_note, (*DEEP, int(255 * reveal)), anchor="lm")
        runner, ball = np.array(p.to(s.runner)), np.array(p.to(s.ball))
        k.line([runner, ball], fill=(*INK, 215 if last else 120), width=2.4 if last else 1.6, round_caps=False)

        # speeds at the contact
        if s.part == "contact":
            show = ramp(s.into, 1.7, 2.1) * (1 - ramp(s.into, 2.85, 3.15))
            if show > 0.01:
                speed = story.race["isak"]["speed"]
                running = np.array(story.race["isak"]["heading"]) * speed
                rolling = (tl.at("ball", s.t + 0.04)[:2] - tl.at("ball", s.t)[:2]) / 0.04
                for start, velocity, colour, words, shift, anchor in (
                        (s.isak, running, RED, f"Isak {kmh(speed)} km/h", (-12, -12), "rb"),
                        (s.ball[:2], rolling, INK, f"Ball {kmh(s.ball_speed)} km/h", (-10, 12), "rt")):
                    a, b = np.array(p.to(start)), np.array(p.to(np.array(start) + velocity * ARROW))
                    k.arrow(a, b, fill=(*colour, int(255 * show)), width=3.4, head=15)
                    k.plate((a + b) / 2 + np.array(shift), words, self.f_name, fill=(*colour, int(255 * show)),
                            back=(252, 253, 250, int(235 * show)), pad=(8, 5), anchor=anchor, radius=5)

        # the marks, the ball and their names
        keeper = self.mark(k, p, s.keeper, YELLOW, INK, "1", rim=INK)
        yoro = self.mark(k, p, s.yoro, CHALK, INK, "15", opacity=fade, rim=INK)
        isak = self.mark(k, p, s.isak, RED, CHALK, "9", opacity=fade)
        ghost = self.mark(k, p, s.ghost[:2], RED, RED, "9", hollow=True) if racing else None
        ball_r = max(6.5, pitch.BALL_RADIUS * p.scale * 1.5)
        pulse = self.flash(s)
        if pulse > 0:
            k.circle(ball, ball_r + 6 + 24 * (1 - pulse), outline=(*INK, int(210 * pulse)), width=2.0)
        k.circle(ball, ball_r, fill=BALL, outline=INK, width=1.6)
        self.tag(k, (keeper[0][0] - keeper[1] - 7, keeper[0][1]), "Lammens", "rm")
        if not racing:
            self.tag(k, (isak[0][0] + isak[1] + 7, isak[0][1] - 8), "Isak", "lm")
            self.tag(k, (yoro[0][0], yoro[0][1] + yoro[1] + 6), "Yoro", "mt")
        else:
            self.tag(k, (ghost[0][0] + ghost[1] + 8, ghost[0][1] + 6), "Isak, not fouled", "lm", colour=DEEP)
            apart = float(np.hypot(*(s.ghost[:2] - s.isak)))
            shown = 1.0 if last else ramp(apart, 1.6, 2.2)
            if shown > 0.02:
                self.tag(k, (isak[0][0] - isak[1] - 6, isak[0][1] + isak[1] + 2), "What happened", "rt", colour=GREY, opacity=shown)

        # the distance, written on the plan at the two pauses
        across = np.array([ball[1] - runner[1], runner[0] - ball[0]])
        across = across / max(1e-9, float(np.hypot(*across)))
        across = across if across[1] < 0 else -across          # the side that is up the page
        shown = ramp(s.into, 0.5, 0.9) * (1 - ramp(s.into, 1.5, 1.9)) if s.part == "contact" else reveal
        if shown > 0.01:
            k.plate((runner + ball) / 2 + across * (34 if last else 54), metres(s.gap), self.f_value, fill=(*INK, int(255 * shown)),
                    back=(252, 253, 250, int(240 * shown)), pad=(9, 5), anchor="mm", radius=5)

        # a scale bar, then onto the page
        length = next(m for m in (5, 2, 1) if m * p.scale <= 210)
        bx, by = x0 + 24.0, y1 - 26.0
        k.line([(bx, by), (bx + length * p.scale, by)], fill=INK, width=1.6, round_caps=False)
        for end in (bx, bx + length * p.scale):
            k.line([(end, by - 6), (end, by)], fill=INK, width=1.6, round_caps=False)
        k.text((bx + length * p.scale + 9, by - 2), f"{length} m", self.f_tick, (*TEXT, 255), anchor="lm")
        c.image.paste(k.image, (x0 * 2, y0 * 2), self.mask)
        c.rect(CARD, outline=(*INK, 60), width=1.2, radius=10)

    def flash(self, s: State) -> float:
        if s.part == "run":
            since = (s.t - self.story.his_touch) / s.rate
            return max(0.0, 1.0 - since / 0.5) if since >= 0 else 0.0
        if s.part == "touch":
            return max(0.0, 1.0 - s.into / 0.7)
        return 0.0
