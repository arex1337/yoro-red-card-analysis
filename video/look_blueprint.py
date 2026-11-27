"""Look B, "Blueprint": the pitch from straight above, drawn like an engineer's plan. Everything is to scale, the
places every tenth of a second stay on the sheet, and the result is a detail drawing with its dimensions."""
from __future__ import annotations

import math

import numpy as np

from analysis import pitch
from engine import H, W, Canvas, Plan, arc_points, ease, font, lerp, ramp, sector, wrap
from story import RUN_FROM, State, Story, clock, kmh, metres

BG = (7, 20, 40)
FIELD = (10, 27, 52)
LINE = (132, 184, 236)
INK = (230, 240, 252)
MUTE = (132, 162, 198)
SOFT = (178, 200, 228)
CYAN = (118, 216, 255)
RED = (255, 104, 104)
WHITE = (242, 246, 250)
GOLD = (255, 198, 74)
BALL = (255, 238, 110)
DARK = (5, 13, 27)
MONO, BAHN = "CascadiaMono.ttf", "bahnschrift.ttf"
GENERAL = ((14.2, 3.5), (960.0, 540.0), 60.0)   # the whole run: the place at the screen point, pixels to a metre
DETAIL = ((9.9, -3.4), (820.0, 470.0), 130.0)   # the result
BODY = 0.36                                      # radius of a player's mark (m): about a pair of shoulders
FAN = math.radians(42.0)                         # half the opening of the reach fan; for show only
ARROW = 0.2                                      # seconds of travel a speed arrow shows
STACK = (1.28, 1.66, 2.04)                       # metres to the side of his line for the three result dimensions


class Blueprint:
    key, title = "b", "BLUEPRINT"

    def __init__(self, story: Story):
        self.story = story
        self.f_tag = font(MONO, 17, "SemiBold")
        self.f_tiny = font(MONO, 15, "Regular")
        self.f_note = font(MONO, 17, "Regular")
        self.f_label = font(MONO, 19, "SemiBold")
        self.f_dim = font(MONO, 23, "Bold")
        self.f_row = font(MONO, 19, "Regular")
        self.f_num = font(MONO, 22, "Bold")
        self.f_clock = font(MONO, 50, "Bold")
        self.f_kicker = font(MONO, 17, "SemiBold")
        self.f_title = font(BAHN, 50, "Light SemiCondensed")
        self.f_sub = font(BAHN, 25, "Regular")
        self.f_odds = font(BAHN, 25, "SemiBold")
        self.segments, self.arcs = list(pitch.segments().values()), list(pitch.arcs().values())
        self.figure = {name: index + 1 for index, (name, *_) in enumerate(story.parts)}

    # ---- the sheet
    def plan(self, s: State) -> Plan:
        k = ease(s.into / 1.2) if s.part == "touch" else 0.0
        (wa, pa, sa), (wb, pb, sb) = GENERAL, DETAIL
        return Plan(lerp(wa, wb, k), lerp(pa, pb, k), sa * (sb / sa) ** k)

    def sheet(self, c: Canvas, p: Plan):
        left, right = p.cw[0] - p.cp[0] / p.scale, p.cw[0] + (W - p.cp[0]) / p.scale
        bottom, top = p.cw[1] - (H - p.cp[1]) / p.scale, p.cw[1] + p.cp[1] / p.scale
        c.polygon(p.many([(0, -34), (0, 34), (pitch.LENGTH, 34), (pitch.LENGTH, -34)]), fill=FIELD)
        for step, alpha in ((0.5, int(9 * ramp(p.scale, 80.0, 120.0))), (1.0, 13), (5.0, 30)):
            if alpha <= 0:
                continue
            for x in np.arange(math.floor(left / step) * step, right + step, step):
                if step == 5.0 or abs(x / 5.0 - round(x / 5.0)) > 1e-6:
                    c.line([p.to((x, bottom)), p.to((x, top))], fill=(255, 255, 255, alpha), width=1.0, round_caps=False)
            for y in np.arange(math.floor(bottom / step) * step, top + step, step):
                if step == 5.0 or abs(y / 5.0 - round(y / 5.0)) > 1e-6:
                    c.line([p.to((left, y)), p.to((right, y))], fill=(255, 255, 255, alpha), width=1.0, round_caps=False)
        for a, b in self.segments:
            c.line([p.to(a), p.to(b)], fill=LINE, width=2.4, round_caps=False)
        for cx, cy, radius, a0, a1 in self.arcs:
            angles = np.linspace(a0, a1, 90)
            c.line([p.to((cx + radius * math.cos(a), cy + radius * math.sin(a))) for a in angles], fill=LINE, width=2.4, round_caps=False)
        c.circle(p.to((pitch.PEN_MARK, 0.0)), pitch.LINE * p.scale, fill=(*LINE, 215))
        # the goal: posts, and the net as hatching behind the line
        half, deep = pitch.GOAL_HALF, 2.0
        c.line(p.many([(0, half), (-deep, half), (-deep, -half), (0, -half)]), fill=(*LINE, 190), width=1.6, round_caps=False)
        for start in np.arange(-half + 0.5, half + deep, 0.5):  # strokes running down and back from the goal line
            a = np.array([0.0, start]) if start <= half else np.array([half - start, half])
            b = np.array([-deep, start - deep]) if start - deep >= -half else np.array([-(start + half), -half])
            c.line([p.to(a), p.to(b)], fill=(*LINE, 70), width=1.0, round_caps=False)
        for y in (-half, half):
            post = p.to((0.0, y))
            c.rect((post[0] - 5, post[1] - 5, post[0] + 5, post[1] + 5), fill=WHITE)
        c.spaced(p.to((1.0, half + 0.55)), "GOAL", self.f_tiny, (*LINE, 210), tracking=2.2)
        c.spaced(p.to((11.0, 11.72)), "PENALTY AREA", self.f_tiny, (*LINE, 170), tracking=2.2, anchor="m")

    def ruler(self, c: Canvas, p: Plan):
        """A scale bar in the bottom left corner."""
        length = next(m for m in (5, 2, 1) if m * p.scale <= 330)
        x0, y = 60.0, H - 56.0
        x1 = x0 + length * p.scale
        c.line([(x0, y), (x1, y)], fill=INK, width=1.6, round_caps=False)
        for metre in range(length + 1):
            x = x0 + metre * p.scale
            c.line([(x, y - (9 if metre in (0, length) else 5)), (x, y)], fill=INK, width=1.6, round_caps=False)
        c.text((x0, y + 8), "0", self.f_tiny, (*MUTE, 255), anchor="ma")
        c.text((x1, y + 8), f"{length} m", self.f_tiny, (*MUTE, 255), anchor="ma")

    # ---- marks
    def mark(self, c: Canvas, p: Plan, place, colour, shirt: str, opacity: float = 1.0, hollow: bool = False) -> tuple:
        centre, r = p.to(place), max(17.0, BODY * p.scale)
        a = int(255 * opacity)
        face = font(BAHN, round(r * 0.98), "Bold Condensed")
        if hollow:
            c.circle(centre, r, fill=(*BG, a))
            c.circle(centre, r, fill=(*colour, int(46 * opacity)))
            c.dashed([(centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64)],
                     fill=(*colour, a), width=2.6, dash=9, gap=6)
            c.text((centre[0], centre[1] - r * 0.03), shirt, face, (*colour, a), anchor="mm")
        else:
            c.circle(centre, r + 2.0, fill=(*DARK, a))
            c.circle(centre, r, fill=(*colour, a))
            c.text((centre[0], centre[1] - r * 0.03), shirt, face, (*DARK, a), anchor="mm")
        return centre, r

    def leader(self, c: Canvas, centre, r: float, way, string: str, colour, opacity: float = 1.0, reach: float = 24.0, face=None):
        """Words on a shelf, joined to their mark by a thin line. `way` is where the line leaves (screen x, y)."""
        way = np.array(way, dtype=float) / np.hypot(*way)
        a, face = int(255 * opacity), face or self.f_label
        start, elbow = np.array(centre) + way * (r + 4), np.array(centre) + way * (r + 4 + reach)
        width = face.getlength(string) / 2 + 2.0 * (len(string) - 1)
        side = 1.0 if way[0] >= 0 else -1.0
        end = elbow + np.array([side * (width + 10), 0.0])
        c.line([start, elbow, end], fill=(*colour, int(210 * opacity)), width=1.4, round_caps=False)
        c.spaced((elbow[0] + side * 7, elbow[1] - 8), string, face, (*colour, a), tracking=2.0, anchor="l" if side > 0 else "r")

    def dot(self, c: Canvas, p: Plan, place, colour, radius: float, opacity: float = 1.0, hollow: bool = False):
        centre = p.to(place)
        if hollow:
            c.circle(centre, radius, fill=(*BG, int(255 * opacity)), outline=(*colour, int(255 * opacity)), width=1.8)
        else:
            c.circle(centre, radius, fill=(*colour, int(255 * opacity)))

    def path(self, c: Canvas, p: Plan, points, colour, alpha: int = 150, dashed: bool = False, width: float = 1.8):
        if len(points) < 2:
            return
        pixels = p.many(points[:, :2])
        if dashed:
            c.dashed(pixels, fill=(*colour, alpha), width=width, dash=8, gap=6)
        else:
            c.line(pixels, fill=(*colour, alpha), width=width, round_caps=False)

    def flag(self, c: Canvas, p: Plan, place, way, string: str, colour, opacity: float = 1.0):
        """A time written beside a place on a path, on a short tick."""
        way = np.array(way, dtype=float) / np.hypot(*way)
        a = int(255 * opacity)
        centre = np.array(p.to(place))
        c.line([centre + way * 8, centre + way * 26], fill=(*colour, int(210 * opacity)), width=1.4, round_caps=False)
        spot = centre + way * 31
        c.text(spot, string, self.f_note, (*colour, a), anchor=("l" if way[0] >= 0 else "r") + ("a" if way[1] >= 0 else "s"))

    def heads(self, c: Canvas, pa, pb, colour, alpha: int):
        """Arrow heads at both ends of a dimension line, pointing outwards."""
        way = (pb - pa) / max(1e-9, float(np.hypot(*(pb - pa))))
        for end, sign in ((pa, 1.0), (pb, -1.0)):
            back, side = end + way * sign * 13, np.array([-way[1], way[0]]) * 4.5
            c.polygon([end, back + side, back - side], fill=(*colour, alpha))

    def figure_patch(self, c: Canvas, mid, string: str, face, colour, opacity: float):
        width = face.getlength(string) / 2 + 16
        c.rect((mid[0] - width / 2, mid[1] - 15, mid[0] + width / 2, mid[1] + 15), fill=(*BG, int(240 * opacity)))
        c.text((mid[0], mid[1] - 1), string, face, (*colour, int(255 * opacity)), anchor="mm")

    def dimension(self, c: Canvas, p: Plan, a, b, offset: float, string: str, colour, opacity: float = 1.0, face=None):
        """A dimension line between two places, drawn `offset` metres to one side with witness lines, its figure
        on a patch in the middle."""
        a, b = np.array(a[:2], dtype=float), np.array(b[:2], dtype=float)
        along = (b - a) / max(1e-9, float(np.hypot(*(b - a))))
        across = np.array([-along[1], along[0]])
        alpha = int(255 * opacity)
        pa, pb = np.array(p.to(a + across * offset)), np.array(p.to(b + across * offset))
        if abs(offset) > 1e-6:
            for place in (a, b):
                reach = offset + math.copysign(0.14, offset)
                c.line([p.to(place), p.to(place + across * reach)], fill=(*colour, int(130 * opacity)), width=1.2, round_caps=False)
        c.line([pa, pb], fill=(*colour, alpha), width=1.8, round_caps=False)
        self.heads(c, pa, pb, colour, alpha)
        self.figure_patch(c, (pa + pb) / 2, string, face or self.f_dim, colour, opacity)

    def stack(self, c: Canvas, p: Plan, origin, along, rows, clear: float):
        """Lengths measured from one place along one line, as dimension lines stacked to one side with the shortest
        nearest. A row is (metres, metres to the side, figure, its face, name, colour, dashed, pixels between the
        measured line and the start of the row's far witness line, opacity). The shared witness line starts `clear`
        pixels from the place."""
        origin, along = np.array(origin[:2], dtype=float), np.array(along, dtype=float)
        across = np.array([-along[1], along[0]])
        reached = clear / p.scale
        for length, offset, figure, face, name, colour, dashed, gap, opacity in rows:
            if opacity <= 0.01:
                continue
            soft, full = int(125 * opacity), int(255 * opacity)
            c.line([p.to(origin + across * reached), p.to(origin + across * (offset + 0.14))], fill=(*INK, soft), width=1.2,
                   round_caps=False)
            reached = offset + 0.14
            foot = origin + along * length
            c.line([p.to(foot + across * (gap / p.scale)), p.to(foot + across * (offset + 0.14))], fill=(*colour, soft), width=1.2,
                   round_caps=False)
            pa, pb = np.array(p.to(origin + across * offset)), np.array(p.to(foot + across * offset))
            if dashed:
                c.dashed([pa, pb], fill=(*colour, full), width=2.0, dash=9, gap=6)
            else:
                c.line([pa, pb], fill=(*colour, full), width=2.0, round_caps=False)
            self.heads(c, pa, pb, colour, full)
            self.figure_patch(c, (pa + pb) / 2, figure, face, colour, opacity)
            c.spaced((pa[0] + 13, pa[1] - 5), name, self.f_note, (*colour, full), tracking=1.6)

    def vector(self, c: Canvas, p: Plan, start, velocity, colour, string: str, opacity: float, shift, anchor: str):
        """A velocity as an arrow ARROW seconds long. Its figure sits `shift` pixels from the arrow's middle, joined
        to it by a thin line."""
        end = (start[0] + velocity[0] * ARROW, start[1] + velocity[1] * ARROW)
        pa, pb = np.array(p.to(start)), np.array(p.to(end))
        alpha = int(255 * opacity)
        c.arrow(pa, pb, fill=(*colour, alpha), width=2.8, head=16)
        mid = (pa + pb) / 2
        spot = mid + np.array(shift, dtype=float)
        c.line([mid, spot], fill=(*colour, int(170 * opacity)), width=1.2, round_caps=False)
        c.plate(spot, string, self.f_note, fill=(*colour, alpha), back=(*BG, int(240 * opacity)), pad=(9, 6), anchor=anchor, radius=2,
                outline=(*colour, int(120 * opacity)), width=1.0)

    # ---- one frame
    def frame(self, s: State) -> np.ndarray:
        story, tl = self.story, self.story.tl
        c = Canvas(background=BG)
        p = self.plan(s)
        self.sheet(c, p)
        racing, last = s.part in ("race", "touch"), s.part == "touch"
        foul = story.foul
        fade = 1.0 - 0.7 * ramp(s.into, 0.0, 0.6) if s.part == "race" else (0.3 if last else 1.0)
        fan = ramp(s.into, 0.9, 1.25) if last else 0.0
        stride, slide = (story.race["cases"][k]["reach"][1] for k in ("stride", "slide"))

        # the record: where each was, every tenth of a second
        self.path(c, p, tl.trail("ball", RUN_FROM, s.t), BALL, 150)
        self.path(c, p, tl.trail("lammens", RUN_FROM, s.t), GOLD, 130)
        self.path(c, p, tl.trail("isak", RUN_FROM, min(s.t, foul)), RED, 150)
        self.path(c, p, tl.trail("yoro", RUN_FROM, min(s.t, foul)), WHITE, 110)
        if racing:
            self.path(c, p, tl.trail("isak", foul, s.t), RED, 60)
            self.path(c, p, tl.trail("ghost_middle", foul, s.t), RED, 220, dashed=True, width=2.0)
        for tenth in range(int(round((RUN_FROM - foul) * 10)), 16):
            t = foul + tenth / 10.0
            if t > s.t + 1e-6:
                break
            self.dot(c, p, tl.at("ball", t), BALL, 4.2)
            self.dot(c, p, tl.hold("lammens", t), GOLD, 3.8)
            if tenth <= 0:
                self.dot(c, p, tl.hold("isak", t), RED, 4.2)
                self.dot(c, p, tl.hold("yoro", t), WHITE, 3.6, opacity=0.8)
            else:
                self.dot(c, p, tl.at("ghost_middle", t), RED, 5.6, hollow=True)
            if tenth in (5, 10):
                self.flag(c, p, tl.at("ball", t), (-0.72, -0.69), f"+{tenth / 10:.1f} s", BALL)
                self.flag(c, p, tl.at("ghost_middle", t), (0.72, 0.69), f"+{tenth / 10:.1f} s", RED)

        # the result: how far he can reach
        if fan > 0.01:
            heading = math.atan2(s.ball[1] - s.ghost[1], s.ball[0] - s.ghost[0])
            centre = s.ghost[:2]
            c.polygon(p.many(sector(centre, 0.0, stride, heading, FAN)), fill=(*RED, int(46 * fan)))
            c.polygon(p.many(sector(centre, stride, slide, heading, FAN)), fill=(*RED, int(22 * fan)))
            c.line(p.many(arc_points(centre, stride, heading, FAN, 48)), fill=(*RED, int(255 * fan)), width=2.4, round_caps=False)
            c.dashed(p.many(arc_points(centre, slide, heading, FAN, 64)), fill=(*RED, int(255 * fan)), width=2.2, dash=9, gap=6)
            for end in (heading - FAN, heading + FAN):
                c.line(p.many([centre, centre + slide * np.array([math.cos(end), math.sin(end)])]), fill=(*RED, int(80 * fan)),
                       width=1.0, round_caps=False)

        # the live distances
        if s.part == "contact":
            shown = ramp(s.into, 0.5, 0.9) * (1 - ramp(s.into, 1.5, 1.9))
            if shown > 0.01:
                self.dimension(c, p, s.isak, s.ball, -0.9, metres(s.gap), INK, shown)
        if racing:
            shown = 1.0 - ramp(s.into, 0.0, 0.35) if last else 1.0
            if shown > 0.01:
                self.dimension(c, p, s.ghost, s.ball, 0.9, metres(s.gap), INK, shown)
            near = 0.0 if last else ramp(s.keeper_gap, 1.6, 2.6)
            if near > 0.02:
                self.dimension(c, p, s.keeper, s.ball, 0.0, metres(s.keeper_gap), GOLD, near, face=self.f_label)

        # speeds at the contact
        if s.part == "contact":
            show = ramp(s.into, 1.7, 2.1) * (1 - ramp(s.into, 2.85, 3.15))
            if show > 0.01:
                speed = story.race["isak"]["speed"]
                running = np.array(story.race["isak"]["heading"]) * speed
                ball_velocity = (tl.at("ball", s.t + 0.04)[:2] - tl.at("ball", s.t)[:2]) / 0.04
                self.vector(c, p, s.ball, ball_velocity, BALL, f"BALL  {s.ball_speed:.1f} m/s = {kmh(s.ball_speed)} km/h", show, (-46, 40), "rt")
                self.vector(c, p, s.isak, running, RED, f"ISAK  {speed:.1f} m/s = {kmh(speed)} km/h", show, (-84, -18), "rm")

        # the marks themselves
        keeper = self.mark(c, p, s.keeper, GOLD, "1")
        yoro = self.mark(c, p, s.yoro, WHITE, "15", opacity=fade)
        isak = self.mark(c, p, s.isak, RED, "9", opacity=fade)
        ghost = self.mark(c, p, s.ghost[:2], RED, "9", hollow=True) if racing else None
        ball = p.to(s.ball)
        ball_r = max(8.0, pitch.BALL_RADIUS * p.scale * 1.5)
        pulse = self.flash(s)
        if pulse > 0:
            c.circle(ball, ball_r + 8 + 26 * (1 - pulse), outline=(*INK, int(230 * pulse)), width=1.8)
        c.circle(ball, ball_r + 2.0, fill=DARK)
        c.circle(ball, ball_r, fill=BALL)

        # names
        self.leader(c, *keeper, (-0.75, -0.66), "LAMMENS", GOLD)
        if not racing:
            self.leader(c, *isak, (0.95, -0.3), "ISAK", RED)
            self.leader(c, *yoro, (0.9, 0.44), "YORO", WHITE)
        else:
            self.leader(c, *ghost, (0.95, 0.3), "ISAK, NOT FOULED", RED)
            apart = float(np.hypot(*(s.ghost[:2] - s.isak)))
            shown = 0.9 if last else 0.9 * ramp(apart, 1.6, 2.2)
            if shown > 0.02:
                self.leader(c, *isak, (-0.7, 0.71), "WHAT HAPPENED", SOFT, opacity=shown)

        # the result's dimensions: his two reaches and the distance to the ball, all from where he is
        if last and s.into > 0.85:
            origin, to_ball = s.ghost[:2], s.ball[:2] - s.ghost[:2]
            along = to_ball / float(np.hypot(*to_ball))
            across = np.array([-along[1], along[0]])
            ahead, behind = s.spread
            band = ramp(s.into, 1.95, 2.25)
            if band > 0.01:  # where 95% of the runs put the end of the last dimension
                base = origin + across * STACK[2]
                a, b = np.array(p.to(base + along * (s.gap - ahead))), np.array(p.to(base + along * (s.gap + behind)))
                normal = np.array(p.to(base + across)) - np.array(p.to(base))
                normal = normal / float(np.hypot(*normal)) * 9.0
                c.line([a, b], fill=(*INK, int(58 * band)), width=10.0, round_caps=False)
                for end in (a, b):
                    c.line([end - normal, end + normal], fill=(*INK, int(215 * band)), width=1.6, round_caps=False)
                note = story.words["spread"].upper().replace(" M", " m")
                c.text((b[0] - 18, b[1] + 3), note, self.f_tiny, (*INK, int(240 * band)), anchor="rm")
            self.stack(c, p, origin, along, [
                (stride, STACK[0], f"{stride:g} m", self.f_label, "STRETCHED LEG", RED, False, 8.0, ramp(s.into, 1.15, 1.4)),
                (slide, STACK[1], f"{slide:g} m", self.f_label, "FULL SLIDE", RED, True, 8.0, ramp(s.into, 1.35, 1.6)),
                (s.gap, STACK[2], metres(s.gap), self.f_dim, "TO THE BALL", INK, False, ball_r + 7.0, ramp(s.into, 1.55, 1.8)),
            ], clear=ghost[1] + 7.0)
            self.leader(c, ball, ball_r, (-0.5, 0.86), "KEEPER'S TOUCH", GOLD, opacity=ramp(s.into, 0.9, 1.25), reach=30.0)

        self.title_block(c, s)
        self.readout(c, s)
        self.ruler(c, p)
        return c.finish()

    def flash(self, s: State) -> float:
        if s.part == "run":
            since = (s.t - self.story.his_touch) / s.rate
            return max(0.0, 1.0 - since / 0.5) if since >= 0 else 0.0
        if s.part == "touch":
            return max(0.0, 1.0 - s.into / 0.7)
        return 0.0

    # ---- the sheet's own words
    def box(self, c: Canvas, box):
        c.rect(box, fill=DARK, outline=(*LINE, 150), width=1.3)

    def title_block(self, c: Canvas, s: State):
        kicker, title, sub = self.story.words["lines"][s.part]
        last = s.part == "touch"
        x0, x1, y1 = 1188.0, W - 48.0, H - 48.0
        lines = wrap(sub, self.f_sub, x1 - x0 - 52)
        odds = wrap(self.story.words["odds"], self.f_odds, x1 - x0 - 52)
        later = ease(ramp(s.into, 2.4, 2.9)) if last else 0.0   # the block grows upwards to take the odds
        y0 = y1 - 217 - (10 + 33 * len(odds)) * later
        self.box(c, (x0, y0, x1, y1))
        c.line([(x0, y0 + 46), (x1, y0 + 46)], fill=(*LINE, 110), width=1.0, round_caps=False)
        show = ramp(s.into, 0.0, 0.35) * (1.0 if last else 1 - ramp(-s.left, -0.22, 0.0))
        a, x = int(255 * show), x0 + 26
        c.spaced((x, y0 + 31), kicker, self.f_kicker, (*CYAN, a), tracking=3.0)
        c.spaced((x1 - 24, y0 + 31), f"FIG. {self.figure[s.part]} OF {len(self.figure)}", self.f_tiny, (*MUTE, 255), tracking=2.2, anchor="r")
        c.spaced((x, y0 + 108), title.upper(), self.f_title, (*INK, a), tracking=1.6)
        y = y0 + 150
        for line in lines:
            c.text((x, y), line, self.f_sub, (*SOFT, a), anchor="ls")
            y += 33
        y = y0 + 150 + 33 * 2 + 10
        for line in odds:
            c.text((x, y), line, self.f_odds, (*CYAN, int(255 * ramp(later, 0.7, 1.0))), anchor="ls")
            y += 33

    def readout(self, c: Canvas, s: State):
        c.plate((W - 48, 46), f"STYLE TEST B  ·  {self.title}", self.f_tag, fill=(*INK, 255), back=(*DARK, 238), pad=(14, 9), anchor="rm",
                radius=0, outline=(*LINE, 150), width=1.3)
        last, racing = s.part == "touch", s.part in ("race", "touch")
        grown = ease(ramp(s.into, 1.95, 2.25)) if last else 0.0
        x0, y0, x1 = 48.0, 40.0, 470.0
        self.box(c, (x0, y0, x1, y0 + 284 + 26 * grown))
        c.spaced((x0 + 24, y0 + 36), "FROM THE CONTACT", self.f_tiny, (*CYAN, 255), tracking=2.6)
        c.text((x0 + 22, y0 + 92), clock(s.since), self.f_clock, INK, anchor="ls")
        pace = "PAUSED" if s.rate == 0 else f"× {s.rate:.2f}"
        c.plate((x1 - 22, y0 + 34), pace, self.f_tiny, fill=(*INK, 255), back=(*BG, 255), pad=(9, 6), anchor="rm", radius=0,
                outline=(*LINE, 150), width=1.0)
        c.line([(x0, y0 + 116), (x1, y0 + 116)], fill=(*LINE, 110), width=1.0, round_caps=False)
        who = "WHAT-IF ISAK" if racing else "ISAK"
        y = y0 + 152
        c.text((x0 + 24, y), f"{who} → BALL", self.f_row, (*RED, 255), anchor="ls")
        c.text((x1 - 24, y), metres(s.gap), self.f_num, (*INK, 255), anchor="rs")
        if grown > 0:
            c.text((x0 + 24, y + 25), self.story.words["spread"], self.f_tiny, (*MUTE, int(255 * ramp(grown, 0.5, 1.0))), anchor="ls")
        y += 36 + 26 * grown
        c.text((x0 + 24, y), "LAMMENS → BALL", self.f_row, (*GOLD, 255), anchor="ls")
        c.text((x1 - 24, y), "TOUCH" if last else metres(s.keeper_gap), self.f_num, (*INK, 255), anchor="rs")
        y += 38
        for label, value in ((who, f"{kmh(s.isak_speed)} km/h"), ("BALL", f"{kmh(s.ball_speed)} km/h")):
            c.text((x0 + 24, y), label, self.f_row, (*MUTE, 255), anchor="ls")
            c.text((x1 - 24, y), value, self.f_row, (*INK, 255), anchor="rs")
            y += 30
