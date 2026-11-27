"""Look A, "Matchday": the pitch through a made-up camera high on the TV side that pushes in as the race is run,
floodlit greens, playing pieces that stand on the grass, and broadcast panels in a condensed face."""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import CubicSpline

from analysis import pitch
from engine import (H, W, Canvas, View, arc_points, disc, ease, font, lerp, pitch_arcs, pitch_quads, ramp, ring_points,
                    sector, vignette)
from story import State, Story, clock, kmh, metres

RUNOFF = (19, 62, 40)
GRASS = ((31, 106, 61), (27, 96, 55))
LINE = (232, 240, 234)
RED = ((226, 32, 58), (148, 14, 36), (255, 132, 142))      # main, shade, light
WHITE = ((238, 240, 238), (160, 168, 178), (255, 255, 255))
GOLD = ((255, 178, 32), (180, 114, 6), (255, 226, 144))
BALL = (255, 238, 110)
INK = (8, 12, 16)
GLASS = (7, 11, 17, 234)
ACCENT = (70, 232, 178)
SOFT = (216, 224, 230)
MUTE = (150, 161, 172)
BAHN = "bahnschrift.ttf"
EYE = (21.5, -27.0, 21.0)                 # where the made-up camera stands (X, Y, Z in metres)
SAFE = (170.0, 215.0, 1750.0, 715.0)      # the part of the screen the action is held in: the wide shot,
MEDIUM = (530.0, 250.0, 1690.0, 700.0)    # the contact,
CLOSE = (530.0, 215.0, 1650.0, 668.0)     # and the result (both clear of the readout in the top left corner)
TIGHTEST = 118.0                          # pixels to a metre in the closest shot
ARROW = 0.2                               # seconds of travel a speed arrow shows
RING = 0.66                               # radius of the ring around a piece's feet (m); a marker, not a measurement
FAN = math.radians(42.0)                  # half the opening of the reach fan; for show only


class Matchday:
    key, title = "a", "MATCHDAY"

    def __init__(self, story: Story):
        self.story = story
        self.shade = vignette(W * 2, H * 2, strength=0.55, inner=0.25)
        self.quads, self.arcs = pitch_quads(), pitch_arcs()
        self.f_tag = font(BAHN, 19, "SemiBold")
        self.f_name = font(BAHN, 22, "SemiBold Condensed")
        self.f_shirt = font(BAHN, 22, "Bold Condensed")
        self.f_value = font(BAHN, 27, "Bold SemiCondensed")
        self.f_small = font(BAHN, 17, "SemiBold")
        self.f_row = font(BAHN, 23, "SemiBold SemiCondensed")
        self.f_num = font(BAHN, 30, "Bold SemiCondensed")
        self.f_clock = font(BAHN, 58, "Bold Condensed")
        self.f_kicker = font(BAHN, 22, "SemiBold")
        self.f_title = font(BAHN, 72, "Bold Condensed")
        self.f_sub = font(BAHN, 30, "SemiLight")
        self.f_odds = font(BAHN, 30, "SemiBold")
        self.tag_scale = 1.0                  # the size of a name tag's plate; raised with its typefaces for a phone
        words = story.words
        widest = [self.f_odds.getlength(words["odds"]) / 2]
        for _, title, sub in words["lines"].values():
            widest += [self.f_title.getlength(title.upper()) / 2, self.f_sub.getlength(sub) / 2]
        self.caption_width = max(widest) + 34 + 44
        self.keys = self._keys()

    # ---- camera: wide while they run, pushing in on the race, close for the result
    def _keys(self):
        story = self.story
        goal = [(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]

        def tall(place, height=1.85):
            return [(place[0], place[1], 0.0), (place[0], place[1], height)]

        first, contact, last = story.at(0.0), story.at(story.start_of("contact") + 0.01), story.at(story.length)
        wide = View.fit(EYE, goal + tall(first.keeper) + tall(first.isak) + tall(first.yoro), SAFE)
        ball_on = contact.ball[:2] + self.ball_velocity(contact) * ARROW
        medium = View.fit(EYE, tall(contact.keeper) + tall(contact.isak) + tall(contact.yoro) + [(*ball_on, 0.0)], MEDIUM)
        heading = math.atan2(last.ball[1] - last.ghost[1], last.ball[0] - last.ghost[0])
        slide = story.race["cases"]["slide"]["reach"][1]
        fan = [(*p, 0.0) for p in arc_points(last.ghost[:2], slide, heading, FAN, 2)]
        close = View.fit(EYE, tall(last.keeper) + tall(last.ghost) + tall(last.isak) + tall(last.yoro) + fan + [(*last.ball[:2], 0.0)],
                         CLOSE, most=TIGHTEST)
        t1, t2, t3 = (story.start_of(part) for part in ("contact", "race", "touch"))
        # Through the race the camera is fitted to the pieces at seven moments and moves smoothly between them
        held = (medium[0], medium[1] * 1.03)
        loosest = held[1] / float(np.linalg.norm(held[0] - np.array(EYE)))
        steps, rows = np.linspace(0.0, 1.0, 7), []
        for u in steps:
            if u == 0.0:
                target, focal = held
            elif u == 1.0:
                target, focal = close
            else:
                s = story.at(t2 + u * (t3 - t2))
                target, focal = View.fit(EYE, tall(s.keeper) + tall(s.ghost) + tall(s.isak) + tall(s.yoro) + [(*s.ball[:2], 0.0)],
                                         lerp(MEDIUM, CLOSE, u), most=float(lerp(loosest, TIGHTEST, u)))
            rows.append([target[0], target[1], math.log(focal)])
        self.race_path = CubicSpline(steps, np.array(rows), bc_type="clamped")
        # (screen time, (target, focal length), whether the move that starts here eases in and out)
        return [(0.0, wide, True), (t1, medium, False), (t2, held, True), (t3, close, False),
                (story.length, (close[0], close[1] * 1.03), False)]

    def ball_velocity(self, s: State) -> np.ndarray:
        tl = self.story.tl
        return (tl.at("ball", s.t + 0.04)[:2] - tl.at("ball", s.t)[:2]) / 0.04

    def view(self, s: State) -> View:
        if s.part == "race":
            x, y, log_focal = self.race_path(s.into / (s.into + s.left))
            return View.look(EYE, (x, y, 0.0), math.exp(log_focal))
        keys = self.keys
        for (ta, (pa, fa), eased), (tb, (pb, fb), _) in zip(keys[:-1], keys[1:]):
            if s.screen <= tb or tb == keys[-1][0]:
                k = min(1.0, max(0.0, (s.screen - ta) / (tb - ta)))
                k = ease(k) if eased else k
                return View.look(EYE, lerp(pa, pb, k), fa * (fb / fa) ** k)
        raise RuntimeError("no camera")

    # ---- the ground
    def ground(self, c: Canvas, v: View):
        for band in range(12):
            x0, x1 = band * 5.5, (band + 1) * 5.5
            c.polygon(v.polygon([(x0, -34), (x0, 34), (x1, 34), (x1, -34)]), fill=GRASS[band % 2])
        for quad in self.quads:
            c.polygon(v.polygon(quad), fill=LINE)
        for strip in self.arcs:
            c.polygon(v.polygon(strip), fill=LINE)
        c.polygon(v.polygon(disc((pitch.PEN_MARK, 0.0), 0.12, 16)), fill=LINE)
        self.goal(c, v)
        c.multiply(self.shade)

    def goal(self, c: Canvas, v: View):
        half, high, deep = pitch.GOAL_HALF, pitch.GOAL_HEIGHT, 2.0
        net = (236, 242, 238, 70)
        for y in np.linspace(-half, half, 9):  # the net: roof and back
            c.line(v.many([(0, y, high), (-deep * 0.45, y, high), (-deep, y, 0)]), fill=net, width=1.2, round_caps=False)
        for z in (0.0, 0.8, 1.6):
            back = -deep + (deep * 0.55) * (z / high)
            c.line(v.many([(back, -half, z), (back, half, z)]), fill=net, width=1.2, round_caps=False)
        for y in (-half, half):
            c.line(v.many([(0, y, high), (-deep * 0.45, y, high), (-deep, y, 0)]), fill=(236, 242, 238, 120), width=1.6, round_caps=False)
        width = max(3.0, v.metres(0.12, (0, 0, 1.2)))
        for y in (half, -half):
            c.line(v.many([(0, y, 0), (0, y, high)]), fill=(250, 252, 250), width=width)
        c.line(v.many([(0, -half, high), (0, half, high)]), fill=(250, 252, 250), width=width)

    # ---- pieces
    def footprint(self, c: Canvas, v: View, place, colours, opacity: float = 1.0, dashed: bool = False):
        """The ring a piece stands in; dashed for the what-if."""
        main = colours[0]
        c.polygon(v.polygon(disc(place, RING)), fill=(*main, int((54 if dashed else 64) * opacity)))
        if dashed:
            c.dashed(v.many(ring_points(place, RING, 96)), fill=(255, 255, 255, int(245 * opacity)), width=3.0, dash=12, gap=8)
        else:
            c.line(v.many(ring_points(place, RING)), fill=(*main, int(255 * opacity)), width=3.0, round_caps=False)

    def piece(self, c: Canvas, v: View, place, colours, opacity: float = 1.0, rim=None):
        """A playing piece standing on the grass at (X, Y). Returns the top of its head on screen."""
        main, dark, light = colours
        ground = (place[0], place[1], 0.0)
        foot, neck, head = (np.array(v.to((place[0], place[1], z))) for z in (0.0, 1.38, 1.63))
        ppm, lean = v.metres(1.0, (place[0], place[1], 0.9)), v.lean(ground)
        r0, r1, rh = 0.30 * ppm, 0.20 * ppm, 0.165 * ppm
        shadow = v.to((place[0] + 0.34, place[1] - 0.16, 0.0))
        c.ellipse(shadow, 0.36 * ppm, 0.36 * ppm * lean, fill=(0, 0, 0, int(78 * opacity)))

        def trunk(k: float, dx: float):
            lower = [(foot[0] + dx * r0 + k * r0 * math.cos(a), foot[1] + k * r0 * lean * math.sin(a)) for a in np.linspace(0, math.pi, 18)]
            upper = [(neck[0] + dx * r1 + k * r1 * math.cos(a), neck[1] - k * r1 * lean * math.sin(a)) for a in np.linspace(math.pi, 0, 14)]
            return lower + upper

        box = (foot[0] - r0 - 8, head[1] - rh - 8, foot[0] + r0 + 8, foot[1] + r0 * lean + 8)
        sheet = c.layer(box)
        if rim is not None:
            grow = 3.0
            sheet.polygon([(x + (grow if x > foot[0] else -grow), y) for x, y in trunk(1.0, 0.0)], fill=rim)
            sheet.ellipse(foot, r0 + grow, r0 * lean + grow, fill=rim)
            sheet.circle(head, rh + grow, fill=rim)
        sheet.polygon(trunk(1.0, 0.0), fill=dark)
        sheet.polygon(trunk(0.80, -0.18), fill=main)
        sheet.line([lerp(foot, neck, 0.16) + np.array([-0.58 * r0, 0.0]), lerp(foot, neck, 0.88) + np.array([-0.52 * r1, 0.0])],
                   fill=light, width=max(1.6, 0.05 * ppm))
        sheet.circle(head, rh, fill=dark)
        sheet.circle(head + np.array([-0.12 * rh, -0.10 * rh]), rh * 0.86, fill=main)
        sheet.circle(head + np.array([-0.38 * rh, -0.36 * rh]), rh * 0.30, fill=light)
        c.stamp(sheet, opacity)
        return float(head[0]), float(head[1] - rh)

    def tag(self, c: Canvas, top, shirt: str, name: str, colours, opacity: float = 1.0, hollow: bool = False):
        """A name over a piece's head: the shirt number on a dark chip, then the name. Hollow for the what-if."""
        a, k = int(255 * opacity), self.tag_scale
        chip, body, high = self.f_shirt.getlength(shirt) / 2 + 18 * k, self.f_name.getlength(name) / 2 + 22 * k, 32.0 * k
        x0, y1 = top[0] - (chip + body) / 2, top[1] - 12 * k
        y0 = y1 - high
        if hollow:
            c.rect((x0, y0, x0 + chip + body, y1), fill=(9, 13, 19, int(205 * opacity)), outline=(255, 255, 255, a), width=1.6, radius=6 * k)
            c.line([(x0 + chip, y0 + 6 * k), (x0 + chip, y1 - 6 * k)], fill=(255, 255, 255, int(120 * opacity)), width=1.2, round_caps=False)
            shirt_ink, name_ink = (*colours[2], a), (255, 255, 255, a)
        else:
            c.rect((x0, y0, x0 + chip + body, y1), fill=(*colours[0], int(240 * opacity)), radius=6 * k)
            c.rect((x0, y0, x0 + chip, y1), fill=(*INK, int(240 * opacity)), radius=6 * k)
            c.rect((x0 + chip - 6 * k, y0, x0 + chip, y1), fill=(*INK, int(240 * opacity)))
            shirt_ink, name_ink = (*colours[2], a), (*INK, a)
        c.text((x0 + chip / 2, y0 + high / 2 - 1), shirt, self.f_shirt, shirt_ink, anchor="mm")
        c.text((x0 + chip + body / 2, y0 + high / 2 - 1), name, self.f_name, name_ink, anchor="mm")

    def ball(self, c: Canvas, v: View, ball, halo: float = 0.0):
        ground, centre = v.to((ball[0], ball[1], 0.0)), v.to(ball)
        lean = v.lean((ball[0], ball[1], 0.0))
        r = max(8.0, 0.11 * v.metres(1.0, ball) * 1.9)
        c.ellipse(ground, r * 1.05, r * 1.05 * lean, fill=(0, 0, 0, 105))
        if halo > 0:
            c.circle(centre, r + 9 + 22 * (1 - halo), outline=(255, 255, 255, int(235 * halo)), width=2.6)
        c.circle(centre, r + 2.2, fill=(10, 14, 18))
        c.circle(centre, r, fill=BALL)
        c.circle((centre[0] - r * 0.30, centre[1] - r * 0.32), r * 0.36, fill=(255, 255, 236))

    def trail(self, c: Canvas, v: View, points, colour, width: float, strength: int = 210):
        if len(points) < 2:
            return
        pixels = v.many(points[:, :2])
        count = len(pixels) - 1
        for i in range(count):
            alpha = int(strength * ((i + 1) / count) ** 1.5)
            c.line([pixels[i], pixels[i + 1]], fill=(*colour, alpha), width=width, round_caps=False)

    # ---- measurements drawn on the grass, and their figures written over the pieces afterwards
    def measure(self, c: Canvas, v: View, a, b, colour, label: str, side: float = -1.0, opacity: float = 1.0, lift: float = 32.0):
        """A line on the grass from a to b. Returns the job that writes its figure, to be run once the pieces are drawn."""
        pa, pb = np.array(v.to((a[0], a[1], 0.0))), np.array(v.to((b[0], b[1], 0.0)))
        alpha = int(255 * opacity)
        c.line([pa, pb], fill=(*INK, int(150 * opacity)), width=6.0)
        c.line([pa, pb], fill=(*colour, alpha), width=3.0)
        for p in (pa, pb):
            c.circle(p, 5.5, fill=(*colour, alpha), outline=(*INK, alpha), width=1.2)
        along = (pb - pa) / max(1e-6, float(np.linalg.norm(pb - pa)))
        across = np.array([-along[1], along[0]])
        if across[1] * side < 0:  # the figure goes on the asked-for side of the line (side -1: above it on screen)
            across = -across
        mid = (pa + pb) / 2 + across * lift
        return lambda: c.plate(mid, label, self.f_value, fill=(*INK, alpha), back=(*colour, alpha), pad=(12, 6), anchor="mm", radius=7)

    def arrow(self, c: Canvas, v: View, start, velocity, colour, label: str, opacity: float, beside: float = 0.0):
        """Where something would be ARROW seconds from now at its present velocity, as an arrow on the grass. The
        figure goes beyond the tip, or beside the shaft (`beside` +1 below it on screen, -1 above)."""
        end = (start[0] + velocity[0] * ARROW, start[1] + velocity[1] * ARROW)
        pa, pb = np.array(v.to((start[0], start[1], 0.0))), np.array(v.to((end[0], end[1], 0.0)))
        alpha = int(255 * opacity)
        c.arrow(pa, pb, fill=(*INK, int(150 * opacity)), width=8.0, head=24)
        c.arrow(pa, pb, fill=(*colour, alpha), width=4.5, head=20)
        along = (pb - pa) / max(1e-6, float(np.linalg.norm(pb - pa)))
        half = (self.f_value.getlength(label) / 4 + 12, 20.0)
        if beside:
            across = np.array([-along[1], along[0]])
            across = across if across[1] * beside > 0 else -across
            spot = pa + (pb - pa) * 0.62 + across * (abs(across[0]) * half[0] + abs(across[1]) * half[1] + 12)
        else:
            spot = pb + along * (abs(along[0]) * half[0] + abs(along[1]) * half[1] + 10)
        return lambda: c.plate(spot, label, self.f_value, fill=(*INK, alpha), back=(*colour, alpha), pad=(12, 6), anchor="mm", radius=7)

    def reach(self, c: Canvas, v: View, s: State, show: float):
        """How far the what-if Isak can stretch towards the ball: in stride, and with a full slide."""
        heading = math.atan2(s.ball[1] - s.ghost[1], s.ball[0] - s.ghost[0])
        stride, slide = (self.story.race["cases"][k]["reach"][1] for k in ("stride", "slide"))
        centre = s.ghost[:2]
        c.polygon(v.polygon(sector(centre, 0.0, stride, heading, FAN)), fill=(*RED[0], int(112 * show)))
        c.polygon(v.polygon(sector(centre, stride, slide, heading, FAN)), fill=(*RED[0], int(52 * show)))
        c.line(v.many(arc_points(centre, stride, heading, FAN)), fill=(255, 255, 255, int(245 * show)), width=3.0, round_caps=False)
        c.line(v.many(arc_points(centre, slide, heading, FAN, 48)), fill=(255, 255, 255, int(170 * show)), width=2.2, round_caps=False)
        towards = 1.0 if v.to(s.ball)[0] >= v.to(centre)[0] else -1.0
        jobs = []
        for radius, text, way in ((stride, f"STRETCHED LEG {stride:g} m", -towards), (slide, f"FULL SLIDE {slide:g} m", towards)):
            ends = [v.to(p) for p in arc_points(centre, radius, heading, FAN, 2)]
            tip = max(ends, key=lambda p: p[1])  # the end of the arc nearer the camera, where the grass is empty
            spot, anchor = (tip[0] + way * 14, tip[1] + 12), ("lm" if way > 0 else "rm")
            jobs.append(lambda spot=spot, anchor=anchor, text=text: c.plate(
                spot, text, self.f_small, fill=(255, 255, 255, int(255 * show)), back=(9, 13, 19, int(215 * show)), pad=(9, 5),
                anchor=anchor, radius=5))
        return jobs

    # ---- one frame
    def frame(self, s: State) -> np.ndarray:
        story, tl = self.story, self.story.tl
        c = Canvas(background=RUNOFF)
        v = self.view(s)
        self.ground(c, v)
        racing, last = s.part in ("race", "touch"), s.part == "touch"
        over = []  # what is written over the pieces once they stand

        # where the ball has been, and where it bounced
        self.trail(c, v, tl.trail("ball", max(story.parts[0][1], s.t - 1.1), s.t), BALL, 3.0, 190)
        for bounce in tl.events["bounces_after"]:
            if s.t >= bounce:
                spot = tl.at("ball", bounce)
                c.line(v.many(ring_points(spot[:2], 0.22, 28)), fill=(255, 255, 255, 120), width=1.6, round_caps=False)

        if last:
            over += self.reach(c, v, s, ramp(s.into, 0.5, 1.1))

        # the measured distances
        if s.part == "contact":
            shown = ramp(s.into, 0.5, 0.9) * (1 - ramp(s.into, 1.5, 1.9))
            if shown > 0.01:
                over.append(self.measure(c, v, s.isak, s.ball, WHITE[0], metres(s.gap), opacity=shown))
        if racing:
            near = 1.0 if not last else 0.0
            keeper_line = near * ramp(s.keeper_gap, 1.7, 2.6)
            if keeper_line > 0.02:
                over.append(self.measure(c, v, s.keeper, s.ball, GOLD[0], metres(s.keeper_gap), side=1.0, opacity=keeper_line))
            over.append(self.measure(c, v, s.ghost, s.ball, WHITE[0], metres(s.gap)))

        # speeds at the contact, as arrows a fifth of a second long
        if s.part == "contact":
            show = ramp(s.into, 1.7, 2.1) * (1 - ramp(s.into, 2.85, 3.15))
            if show > 0.01:
                running = np.array(story.race["isak"]["heading"]) * story.race["isak"]["speed"]
                over.append(self.arrow(c, v, s.ball, self.ball_velocity(s), BALL, f"{kmh(s.ball_speed)} km/h", show))
                over.append(self.arrow(c, v, s.isak, running, RED[2], f"{kmh(story.race['isak']['speed'])} km/h", show, beside=1.0))

        # rings first, then the pieces from the far side of the pitch to the near. Once the what-if runs on, the
        # two who really went down step back.
        fade = 1.0 - 0.55 * ramp(s.into, 0.0, 0.8) if s.part == "race" else (0.45 if last else 1.0)
        self.footprint(c, v, s.keeper, GOLD)
        self.footprint(c, v, s.yoro, WHITE, opacity=fade)
        self.footprint(c, v, s.isak, RED, opacity=fade)
        pieces = [(v.depth(s.keeper), "keeper", s.keeper), (v.depth(s.yoro), "yoro", s.yoro), (v.depth(s.isak), "isak", s.isak)]
        if racing:
            self.footprint(c, v, s.ghost[:2], RED, dashed=True)
            pieces.append((v.depth(s.ghost), "ghost", s.ghost[:2]))
        tops = {}
        for _, who, place in sorted(pieces, key=lambda item: -item[0]):
            if who == "keeper":
                tops[who] = self.piece(c, v, place, GOLD)
            elif who == "yoro":
                tops[who] = self.piece(c, v, place, WHITE, opacity=fade)
            elif who == "isak":
                tops[who] = self.piece(c, v, place, RED, opacity=fade)
            else:
                tops[who] = self.piece(c, v, place, RED, opacity=0.94, rim=(255, 255, 255, 255))

        self.ball(c, v, s.ball, halo=self.flash(s))
        for job in over:
            job()

        # names over the pieces
        self.tag(c, tops["keeper"], "1", "LAMMENS", GOLD)
        if not racing:
            self.tag(c, tops["yoro"], "15", "YORO", WHITE)
            self.tag(c, tops["isak"], "9", "ISAK", RED)
        else:
            apart = float(np.hypot(*(s.ghost[:2] - s.isak)))
            self.tag(c, tops["ghost"], "9", "ISAK, NOT FOULED", RED, hollow=True)
            shown = 0.8 if last else 0.8 * ramp(apart, 1.6, 2.2)
            if shown > 0.02:
                top = min(tops["isak"], tops["yoro"], key=lambda p: p[1])
                c.plate((top[0], top[1] - 12), "WHAT HAPPENED", self.f_name, fill=(255, 255, 255, int(255 * shown)),
                        back=(9, 13, 19, int(190 * shown)), pad=(11, 6), anchor="mb", radius=6)

        self.words(c, s)
        self.readout(c, s)
        return c.finish()

    def flash(self, s: State) -> float:
        """A ring that opens around the ball at Isak's touch and at the keeper's."""
        if s.part == "run":
            since = (s.t - self.story.his_touch) / s.rate
            return max(0.0, 1.0 - since / 0.5) if since >= 0 else 0.0
        if s.part == "touch":
            return max(0.0, 1.0 - s.into / 0.7)
        return 0.0

    # ---- words on the glass
    @staticmethod
    def panel(c: Canvas, box, cut: float = 20.0, corner: str = "tr", fill=GLASS):
        """A dark panel with one corner cut off."""
        x0, y0, x1, y1 = box
        if corner == "tr":
            c.polygon([(x0, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1), (x0, y1)], fill=fill)
        else:
            c.polygon([(x0, y0), (x1, y0), (x1, y1 - cut), (x1 - cut, y1), (x0, y1)], fill=fill)

    def words(self, c: Canvas, s: State):
        kicker, title, sub = self.story.words["lines"][s.part]
        last = s.part == "touch"
        later = ramp(s.into, 2.2, 2.7) if last else 0.0
        x0, y0 = 56.0, 792.0
        self.panel(c, (x0, y0, x0 + self.caption_width, y0 + 200 + 44 * later))
        c.rect((x0, y0, x0 + 6, y0 + 200 + 44 * later), fill=ACCENT)
        show = ramp(s.into, 0.0, 0.35) * (1.0 if last else 1 - ramp(-s.left, -0.22, 0.0))
        a, x, slide = int(255 * show), x0 + 34, (1 - show) * 14
        c.spaced((x, y0 + 44), kicker, self.f_kicker, (*ACCENT, a), tracking=3.5)
        c.text((x - 3 + slide, y0 + 124), title.upper(), self.f_title, (255, 255, 255, a), anchor="ls")
        c.text((x + slide, y0 + 170), sub, self.f_sub, (*SOFT, a), anchor="ls")
        if later > 0:
            c.text((x, y0 + 214), self.story.words["odds"], self.f_odds, (*ACCENT, int(255 * later)), anchor="ls")

    def readout(self, c: Canvas, s: State):
        c.plate((W - 48, 50), f"STYLE TEST A  ·  {self.title}", self.f_tag, fill=(255, 255, 255, 240), back=(7, 11, 17, 150),
                pad=(14, 8), anchor="rm", radius=4)
        last, racing = s.part == "touch", s.part in ("race", "touch")
        grown = ramp(s.into, 0.5, 1.0) if last else 0.0
        x0, y0, width = 56.0, 36.0, 388.0
        x1 = x0 + width
        self.panel(c, (x0, y0, x1, y0 + 254 + 28 * grown), corner="br")
        c.rect((x0, y0, x0 + 6, y0 + 100), fill=ACCENT)
        c.spaced((x0 + 26, y0 + 36), "FROM THE CONTACT", self.f_small, (*ACCENT, 255), tracking=2.0)
        c.text((x0 + 24, y0 + 90), clock(s.since, minus="–"), self.f_clock, (255, 255, 255), anchor="ls")
        pace = "PAUSED" if s.rate == 0 else f"{s.rate * 100:.0f}% SPEED"
        c.plate((x1 - 20, y0 + 66), pace, self.f_small, fill=(255, 255, 255, 235), back=(255, 255, 255, 38), pad=(10, 6), anchor="rm", radius=4)
        c.line([(x0 + 22, y0 + 108), (x1 - 20, y0 + 108)], fill=(255, 255, 255, 46), width=1.2, round_caps=False)
        who = "WHAT-IF ISAK" if racing else "ISAK"
        y = y0 + 142
        c.text((x0 + 26, y), f"{who} TO BALL", self.f_row, (*RED[2], 255), anchor="ls")
        c.text((x1 - 22, y), metres(s.gap), self.f_num, (255, 255, 255), anchor="rs")
        if grown > 0:
            c.text((x0 + 26, y + 26), self.story.words["spread"], self.f_small, (*MUTE, int(255 * grown)), anchor="ls")
        y += 32 + 28 * grown
        c.text((x0 + 26, y), "LAMMENS TO BALL", self.f_row, (*GOLD[0], 255), anchor="ls")
        c.text((x1 - 22, y), "TOUCH" if last else metres(s.keeper_gap), self.f_num, (*GOLD[2], 255) if last else (255, 255, 255), anchor="rs")
        y += 36
        for label, value in ((who, f"{kmh(s.isak_speed)} km/h"), ("BALL", f"{kmh(s.ball_speed)} km/h")):
            c.text((x0 + 26, y), label, self.f_row, (*MUTE, 255), anchor="ls")
            c.text((x1 - 22, y), value, self.f_row, (*SOFT, 255), anchor="rs")
            y += 27
