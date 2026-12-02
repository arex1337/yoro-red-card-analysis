"""The five stills of the Schade video, each drawn two ways: over the broadcast's or the club's own frame, and
traced (our pitch, pieces, lines and outlines, none of the frame's pixels), so that a cut with no outside picture is
ready.

  1  broadcast 26200   the penalty area, with our fitted lines over the painted ones
  2  club 743          Schade's boot against the ball's goal side, with the ball's path before and after the touch
  3  broadcast 26188 and 26190   the ball just clear of Schade's boot: the grass between the ball and every boot
  4  club 757          Schade's right foot coming down over the 15's right shin, and the frame count to the fall
  5  broadcast 26190   the leg contact: the ball's line off the line to goal, the goal it can see, the distances

The club's camera has no fitted camera model. Still 2 is traced as our drawing from behind the goal line, where the
club's camera stood, with the pieces and the ball where the main camera measured them. Still 4 is traced by hand:
the shin and the foot are shapes read off enlarged crops of club frames 754 to 762 (made with `schade/crops.py`),
not measured places.

The film (`schade/cut.py`) draws the stills into its parts, each mark coming in on the narration. Run on its own,
this writes each still at 1920 x 1080 with every mark shown, and a sheet of all ten:
    python -I schade/stills.py <out_dir>
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
from PIL import Image  # noqa: E402

from schade.drawing import (ACCENT, BALL, CLUB, CONTACT, FOOT, GOLD, GRASS, INK, LIVE, RED, ROOT, RUNOFF, TURN,  # noqa: E402
                            WHITE, Drawing, angle_between, goal_angle, seconds)
from look_matchday import MUTE  # noqa: E402
from engine import H, W, Canvas, View, arc_points  # noqa: E402
from analysis import pitch  # noqa: E402

FULL = (0.0, 0.0, float(W), float(H))
CLUB_PATH = ROOT / "schade" / "data" / "tracks" / "club_path_743.json"
BALL_TRACK = ROOT / "schade" / "data" / "tracks" / "ball_merged.json"
# The ball's clean roll after the touch, 26188 to 26198, and its ground place at the leg contact
# (`schade/README.md`, "The ball (main camera)", "The chance, seen from the ball")
ROLL = np.array([-7.69, -1.20])
BALL_AT_CONTACT = np.array([6.51, 11.38])
# Still 3's figures as the log's table gives them ("The graze check"); the outlines drawn here are measured again
# and must agree with them to within a centimetre
GAPS_CM = {26188: (7, 36), 26190: (19, 48)}
PINK, DARK_BLUE = (255, 80, 220), (110, 160, 255)
HALF_W, ABOVE, BELOW, MIN_PX = 60, 15, 25, 6     # `schade/clearance.py`'s window round the ball and smallest speck
M_PER_PX = 0.0146                                # 1 px at the ball, across the main camera's picture
# Still 4: club frame 757, read on enlarged crops. The part enlarged, Schade's right boot (its light-blue toe pointing
# down), and the 15's right lower leg from his ankle to the red band under his knee
SOURCE_757 = (0.0, 772.0, 364.0, 977.0)
FOOT_757 = ((237.0, 887.0), 25.0, 31.0)
SHIN_757 = ((48.0, 963.0), (192.0, 884.0), 17.0)
# Our tracing of the same part of 757: (kind, points or centre, size, fill)
TRACING_757 = [
    ("capsule", ((300.0, 780.0), (364.0, 700.0)), 21.0, (236, 239, 236)),     # Schade's left sock, behind
    ("capsule", ((192.0, 884.0), (286.0, 788.0)), 19.0, (92, 52, 46)),        # the 15's knee and thigh
    ("capsule", ((112.0, 928.0), (166.0, 898.0)), 16.0, (20, 22, 28)),        # the 15's sock
    ("capsule", ((166.0, 898.0), (192.0, 884.0)), 16.5, (206, 34, 50)),       # its red band
    ("capsule", ((48.0, 963.0), (112.0, 928.0)), 15.0, (214, 218, 220)),      # his grip sock
    ("ellipse", (24.0, 977.0), (25.0, 15.0, -32.0), (34, 46, 52)),            # his boot
    ("capsule", ((254.0, 862.0), (322.0, 774.0)), 20.0, (236, 239, 236)),     # Schade's right sock
    ("ellipse", (237.0, 887.0), (21.0, 30.0, 22.0), (244, 246, 244)),         # Schade's right boot
    ("ellipse", (231.0, 899.0), (11.0, 16.0, 22.0), (150, 200, 235)),         # its light-blue toe
]
# A stand-in for the club's camera: low behind the goal line, about where its picture puts it
# (`schade/README.md`, "The pitchside camera")
CLUB_EYE = (-3.5, 9.0, 1.7)
FOOT_FRAMES, FALL_FRAMES = (756, 758), (758, 760)  # club camera ("The order of events")


def keep_big(mask):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    big = [k for k in range(1, count) if stats[k, cv2.CC_STAT_AREA] >= MIN_PX]
    return np.isin(labels, big).astype(np.uint8)


def outlines(n: int, track: dict) -> dict:
    """`schade/clearance.py`'s reading of one frame: the ball, the white things (boots, Schade's socks) and the dark
    things (the 15's socks) in the window round the ball, as outlines in the frame's pixels, and for the white and the
    dark the shortest line from the ball's outline to them (its two ends in the frame's pixels, and its length)."""
    t = track[str(n)]
    cx, cy = int(round(t["x"])), int(round(t["y"]))
    img = cv2.imread(str(LIVE / f"f_{n:06d}.png"))
    x0, x1, y0, y1 = cx - HALF_W, cx + HALF_W + 1, cy - ABOVE, cy + BELOW + 1
    sub = img[y0:y1, x0:x1]
    b, g, r = (sub[:, :, i].astype(np.int16) for i in range(3))
    score = np.minimum(r, g) - b
    ball = (score > float(np.median(score)) + 45).astype(np.uint8)
    count, labels = cv2.connectedComponents(ball, connectivity=8)
    ic, jc = cy - y0, cx - x0
    ids = [v for v in np.unique(labels[max(ic - 3, 0):ic + 4, max(jc - 3, 0):jc + 4]) if v > 0]
    ball = np.isin(labels, ids).astype(np.uint8) if ids else ball
    bright = np.maximum(np.maximum(r, g), b)
    chroma = bright - np.minimum(np.minimum(r, g), b)
    white = keep_big((((b > 0.6 * g) & (g > 140)) & (ball == 0)).astype(np.uint8))
    dark = keep_big((((bright < 0.8 * float(np.median(bright))) & (chroma < 0.7 * float(np.median(chroma))))
                     & (ball == 0)).astype(np.uint8))
    out = {"window": (x0 - 0.5, y0 - 0.5, x1 - 0.5, y1 - 0.5)}
    up = 8      # outlines traced on a mask enlarged 8 times, so that they come out smooth

    def contours(mask):
        big = cv2.resize(mask, None, fx=up, fy=up, interpolation=cv2.INTER_NEAREST)
        big = cv2.GaussianBlur(big.astype(np.float32), (0, 0), up * 0.45)
        found = cv2.findContours((big > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        return [np.array([(x0 + (p[0][0] + 0.5) / up - 0.5, y0 + (p[0][1] + 0.5) / up - 0.5) for p in c]) for c in found
                if len(c) >= 3]

    out["ball"], out["white"], out["dark"] = contours(ball), contours(white), contours(dark)
    dist_ball = cv2.distanceTransform(1 - ball, cv2.DIST_L2, 5)
    for name, mask in (("white", white), ("dark", dark)):
        if not mask.any():
            out[name + "_gap"] = None
            continue
        d = np.where(mask > 0, dist_ball, np.inf)
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        d2 = np.where(ball > 0, cv2.distanceTransform(1 - mask, cv2.DIST_L2, 5), np.inf)
        bi, bj = np.unravel_index(int(np.argmin(d2)), d2.shape)
        out[name + "_gap"] = ((x0 + bj, y0 + bi), (x0 + j, y0 + i), float(d[i, j]))
    return out


def capsule_outline(a, b, r: float, count: int = 14) -> list:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    heading = math.atan2(b[1] - a[1], b[0] - a[0])
    points = [b + r * np.array([math.cos(heading + t), math.sin(heading + t)]) for t in np.linspace(-math.pi / 2, math.pi / 2, count)]
    points += [a + r * np.array([math.cos(heading + t), math.sin(heading + t)]) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, count)]
    return points


def ellipse_outline(centre, rx: float, ry: float, angle: float, count: int = 40) -> list:
    t = math.radians(angle)
    rot = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    return [np.asarray(centre) + rot @ np.array([rx * math.cos(a), ry * math.sin(a)]) for a in np.linspace(0, 2 * math.pi, count, endpoint=False)]


class Stills:
    """The five stills, drawn into any box of a canvas, each mark as strong as its argument says."""

    def __init__(self, K: Drawing):
        self.K = K
        self.track = json.loads(BALL_TRACK.read_text(encoding="utf-8"))
        self.club = {int(n): v for n, v in json.loads(CLUB_PATH.read_text(encoding="utf-8"))["frames"].items()}
        self.gaps = {n: outlines(n, self.track) for n in GAPS_CM}
        for n, (white, dark) in GAPS_CM.items():
            for name, figure in (("white", white), ("dark", dark)):
                measured = self.gaps[n][name + "_gap"][2] * M_PER_PX * 100
                assert abs(measured - figure) < 1.0, (n, name, measured, figure)
        self._club_pictures, self._shown = {}, {}

    # ---- helpers
    def label(self, c: Canvas, box, xy, words: str, colour=ACCENT, show: float = 1.0, anchor: str = "lm",
              solid: bool = True, margin: float = 12.0):
        """A chip moved just enough to sit inside the box."""
        if show <= 0.01:
            return None
        face = self.K.f_label
        w = face.getlength(words) / c.s + 26
        ascent, descent = face.getmetrics()
        h = (ascent + descent) / c.s * 0.74 + 16
        x = xy[0] - {"l": 0.0, "m": w / 2, "r": w}[anchor[0]]
        y = xy[1] - {"t": 0.0, "m": h / 2, "b": h}[anchor[1]]
        x = min(max(x, box[0] + margin), box[2] - margin - w)
        y = min(max(y, box[1] + margin), box[3] - margin - h)
        return self.K.chip(c, (x, y), words, colour=colour, show=show, anchor="lt", solid=solid)

    def club_picture(self, n: int) -> Image.Image:
        if n not in self._club_pictures:
            self._club_pictures[n] = Image.open(CLUB / f"f_{n:06d}.png").convert("RGB").resize((W * 2, H * 2), Image.BICUBIC)
        return self._club_pictures[n]

    def show(self, c: Canvas, n: int, box, crop=FULL, opacity: float = 1.0):
        """Club frame n, or the part of it in `crop`, in `box`. Returns the map from a pixel of the frame to the
        screen."""
        x0, y0, x1, y1 = box
        size = (int(round((x1 - x0) * 2)), int(round((y1 - y0) * 2)))
        key = (n, tuple(crop), size)
        if key not in self._shown:
            self._shown[key] = self.club_picture(n).crop(tuple(int(round(k * 2)) for k in crop)).resize(size, Image.LANCZOS).convert("RGBA")
        c.paste(self._shown[key], (x0, y0), opacity)
        sx, sy = (x1 - x0) / (crop[2] - crop[0]), (y1 - y0) / (crop[3] - crop[1])
        return lambda p: (x0 + (p[0] - crop[0]) * sx, y0 + (p[1] - crop[1]) * sy)

    @staticmethod
    def low(points, box) -> View:
        """The stand-in for the club's camera, aimed to hold the points (pitch metres) in the screen box."""
        target, focal = View.fit(CLUB_EYE, points, box)
        return View.look(CLUB_EYE, target, focal)

    def traced_low(self, c: Canvas, box, n: float, words: str | None = None, opacity: float = 1.0):
        """Our drawing of main-camera frame n from behind the goal line, where the club's camera stood, in `box`:
        the stand-in for a club frame in a cut with no club picture. Returns the view and the map from the drawing's
        pixels to the screen."""
        K = self.K
        x0, y0, x1, y1 = box
        s = K.state(n)
        v = self.low([(s.ball[0], s.ball[1], 0.11), *K.tall(s.schade), *K.tall(s.yoro)], (0.16 * W, 0.15 * H, 0.84 * W, 0.88 * H))
        drawn, _ = K.scene(v, s, trail=0.0, keeper=0.0, under=lambda cc, vv: [lambda: self.ball(cc, vv, s.ball)], ball=False,
                           tags=True, true=False)
        image = drawn.image if tuple(box) == FULL else drawn.image.resize((int(round((x1 - x0) * 2)), int(round((y1 - y0) * 2))),
                                                                          Image.LANCZOS)
        c.paste(image.convert("RGBA"), (x0, y0), opacity)
        if words and opacity > 0.3:
            K.credit(c, box, words, "bl", opacity)
        return v, (lambda p: (x0 + p[0] * (x1 - x0) / W, y0 + p[1] * (y1 - y0) / H))

    @staticmethod
    def ball(c: Canvas, v: View, place, scale: float = 1.3):
        """The look's ball, a little larger than life (the look draws it at 1.9 times, too big this close)."""
        ground, centre = v.to((place[0], place[1], 0.0)), v.to((place[0], place[1], 0.11))
        lean = v.lean((place[0], place[1], 0.0))
        r = max(7.0, 0.11 * v.metres(1.0, (place[0], place[1], 0.11)) * scale)
        c.ellipse(ground, r * 1.05, r * 1.05 * lean, fill=(0, 0, 0, 105))
        c.circle(centre, r + 2.2, fill=(10, 14, 18))
        c.circle(centre, r, fill=BALL)
        c.circle((centre[0] - r * 0.30, centre[1] - r * 0.32), r * 0.36, fill=(255, 255, 236))

    @staticmethod
    def dots(c: Canvas, before: list, after: list, show_before: float, show_after: float, radius: float = 7.0):
        """The ball's path, one dot a frame: before the touch in the ball's yellow, after it in the accent."""
        for points, colour, k in ((before, BALL, show_before), (after, ACCENT, show_after)):
            if k <= 0.01 or len(points) < 2:
                continue
            c.line(points, fill=(*colour, int(170 * k)), width=2.0, round_caps=False)
            for p in points:
                c.circle(p, radius, fill=(*colour, int(255 * k)), outline=(*INK, int(255 * k)), width=1.6)

    def window_mark(self, c: Canvas, to, window, show: float = 1.0):
        """The part of the frame the outlines were read in, so that their flat tops read as its edge."""
        if show <= 0.01:
            return
        x0, y0, x1, y1 = window
        corners = [to((x0, y0)), to((x1, y0)), to((x1, y1)), to((x0, y1)), to((x0, y0))]
        c.dashed(corners, fill=(255, 255, 255, int(200 * show)), width=1.8, dash=9, gap=7)
        x, y = to((x0, y0))
        c.plate((x + 2, y - 6), "PIXELS READ", self.K.f_small, fill=(255, 255, 255, int(235 * show)),
                back=(7, 11, 17, int(170 * show)), pad=(8, 4), anchor="lb", radius=4)

    # ---- 1: the fitted lines
    def one(self, c: Canvas, box=FULL, crop=FULL, real: bool = True, lines: float = 1.0, chip: float = 1.0,
            credit: str | None = "tl"):
        K, n = self.K, 26200
        real = real and K.footage
        to = K.inset(c, n, box, crop, real=real, credit=credit, frame=box != FULL)
        if lines > 0.0:
            sheet = c.layer(box)
            for path in K.markings(View(K.cams[n]), step=1.0):
                count = max(2, int(len(path) * lines))
                sheet.line([to(p) for p in path[:count]], fill=(*ACCENT, 235), width=2.2, round_caps=False)
            c.stamp(sheet)
        words = "OUR LINES, FITTED TO THE PAINTED ONES" if real else "OUR PITCH, DRAWN THROUGH THE FITTED CAMERA"
        self.label(c, box, (box[2] - 16, box[1] + 16), words, show=chip, anchor="rt")
        return to

    # ---- 2: the touch, from the club's camera
    def two(self, c: Canvas, box=FULL, real: bool = True, before: float = 1.0, after: float = 1.0, boot: float = 1.0,
            credit: str | None = "bl"):
        K = self.K
        x0, y0, x1, y1 = box
        if real and K.footage:
            to = self.show(c, 743, box)
            if box != FULL:
                c.rect(box, outline=(255, 255, 255, 120), width=2.0)
            scale = (x1 - x0) / W
            if boot > 0.01:      # drawn first: the dots after the touch run over it
                centre = np.array(to((1262.0, 1016.0)))
                c.ellipse(centre, 52 * scale, 34 * scale, outline=(255, 255, 255, int(255 * boot)), width=3.0)
                self.label(c, box, (centre[0] + 60 * scale, centre[1] - 40 * scale), "SCHADE'S BOOT, ON THE BALL'S GOAL SIDE",
                           colour=WHITE[0], show=boot, anchor="lb")
            path = self.club
            dot = {n: to((path[n]["x"], path[n]["y"])) for n in range(733, 753) if n in path}
            self.dots(c, [dot[n] for n in sorted(dot) if n <= 743], [dot[n] for n in sorted(dot) if n >= 743], before, after,
                      radius=7.0 * max(scale, 0.6))
            ring = {n: path[n]["d"] / 2 * scale for n in dot}
            self.label(c, box, (dot[737][0], dot[737][1] - ring[737] - 22 * scale), "BEFORE HIS TOUCH: ONE DOT A FRAME",
                       colour=BALL, show=before, anchor="mb")
            self.label(c, box, (dot[750][0], dot[750][1] - ring[750] - 18 * scale), "AFTER IT", colour=ACCENT, show=after,
                       anchor="mb")
            if credit:
                K.credit(c, box, "PICTURE: BRENTFORD FC, INSIDE BRENTFORD · CLUB CAMERA FRAME 743", credit)
            return to
        # traced: our drawing from behind the goal line, at the same moment (main camera 26184 on the clock)
        stage, s = K.stage, K.state(TURN)
        path_before = [stage.at("ball", seconds(f)) for f in range(TURN - 10, TURN + 1)]
        path_after = [stage.at("ball", seconds(f)) for f in range(TURN, TURN + 11)]
        points = [(p[0], p[1], 0.11) for p in path_before + path_after] + [*K.tall(s.schade), *K.tall(s.yoro)]
        v = self.low(points, (0.16 * W, 0.15 * H, 0.84 * W, 0.88 * H))
        boot_place = (s.ball[0], s.ball[1] - 0.24, 0.07)        # the ball's goal side is -Y, image right here

        def under(cc, vv):
            def marks():
                self.dots(cc, [vv.to((p[0], p[1], 0.11)) for p in path_before], [vv.to((p[0], p[1], 0.11)) for p in path_after],
                          before, after, radius=7.0)
                self.ball(cc, vv, s.ball)
                if boot > 0.01:
                    ppm = vv.metres(1.0, boot_place)
                    cc.ellipse(vv.to(boot_place), 0.15 * ppm, 0.065 * ppm, fill=(*WHITE[0], int(255 * boot)),
                               outline=(*INK, int(255 * boot)), width=1.6)
            return [marks]

        # true=False: the made-up camera has no lens bend, and only the plain ground cuts shapes behind the camera
        drawn, _ = K.scene(v, s, trail=0.0, keeper=0.0, under=under, ball=False, tags=True, true=False)
        image = drawn.image if box == FULL else drawn.image.resize((int(round((x1 - x0) * 2)), int(round((y1 - y0) * 2))), Image.LANCZOS)
        c.paste(image.convert("RGBA"), (x0, y0))
        if box != FULL:
            c.rect(box, outline=(255, 255, 255, 120), width=2.0)
        to = lambda p: (x0 + p[0] * (x1 - x0) / W, y0 + p[1] * (y1 - y0) / H)
        mid_before = to(v.to((*path_before[3][:2], 0.11)))
        end_after = to(v.to((*path_after[-1][:2], 0.11)))
        boot_at = to(v.to(boot_place))
        self.label(c, box, (mid_before[0], mid_before[1] - 30), "BEFORE HIS TOUCH: ONE DOT A FRAME", colour=BALL, show=before,
                   anchor="mb")
        self.label(c, box, (end_after[0], end_after[1] + 26), "AFTER IT", colour=ACCENT, show=after, anchor="mt")
        self.label(c, box, (boot_at[0] + 40, boot_at[1] - 34), "SCHADE'S BOOT, ON THE BALL'S GOAL SIDE", colour=WHITE[0],
                   show=boot, anchor="lb")
        if credit:
            K.credit(c, box, "OUR DRAWING FROM BEHIND THE GOAL LINE · CLUB FRAME 743 · NO CLUB PICTURE", credit)
        return None

    # ---- 3: the grass between the ball and every boot
    def three(self, c: Canvas, boxes, real: bool = True, outline: float = 1.0, gaps: float = 1.0, socks: float = 1.0,
              legend: float = 1.0, window: float = 1.0, credit: bool = True):
        """Two frames side by side (26188 and 26190), enlarged round the ball."""
        K = self.K
        real = real and K.footage
        for n, box in zip(GAPS_CM, boxes):
            g = self.gaps[n]
            x0, y0, x1, y1 = g["window"]
            cxw, cyw = (x0 + x1) / 2, (y0 + y1) / 2 + 2
            wide = (x1 - x0) * 1.12
            high = wide * (box[3] - box[1]) / (box[2] - box[0])
            crop = (cxw - wide / 2, cyw - high / 2, cxw + wide / 2, cyw + high / 2)
            sx = (box[2] - box[0]) / (crop[2] - crop[0])
            to = lambda p, crop=crop, box=box, sx=sx: (box[0] + (p[0] - crop[0]) * sx, box[1] + (p[1] - crop[1]) * sx)
            if real:
                K.inset(c, n, box, crop, real=True, credit=None, frame=False)
            else:
                c.rect(box, fill=(*GRASS[0], 255))
            sheet = c.layer(box)
            for name, colour, fill in (("white", PINK, (236, 239, 236)), ("dark", DARK_BLUE, (22, 30, 52)), ("ball", BALL, BALL)):
                for contour in g[name]:
                    points = [to(p) for p in contour]
                    if not real:
                        sheet.polygon(points, fill=(*fill, 255))
                    if outline > 0.01:
                        sheet.line(points + points[:1], fill=(*colour, int(255 * outline)), width=3.0, round_caps=False)
            c.stamp(sheet)
            self.window_mark(c, to, g["window"], window)
            white_cm, dark_cm = GAPS_CM[n]
            for name, k, colour, words, side in (("white", gaps, ACCENT, f"{white_cm} cm OF GRASS", 1),
                                                 ("dark", socks, DARK_BLUE, f"{dark_cm} cm TO THE 15'S SOCK", -1)):
                if k <= 0.01 or not g[name + "_gap"]:
                    continue
                a, b, _ = g[name + "_gap"]
                pa, pb = np.array(to(a)), np.array(to(b))
                c.line([pa, pb], fill=(*INK, int(200 * k)), width=8.0)
                c.line([pa, pb], fill=(*colour, int(255 * k)), width=4.5)
                if side > 0:
                    self.label(c, box, ((pa[0] + pb[0]) / 2, max(pa[1], pb[1]) + 26), words, colour=colour, show=k, anchor="mt")
                else:
                    self.label(c, box, (min(pa[0], pb[0]) - 14, max(pa[1], pb[1]) + 26), words, colour=colour, show=k, anchor="rt")
            K.chip(c, (box[0] + 16, box[1] + 16), f"FRAME {n}", colour=WHITE[0], show=1.0, anchor="lt")
            if credit:
                K.credit(c, box, "PICTURE: BRENTFORD FC, EXTENDED HIGHLIGHTS" if real else "OUR TRACING · NO BROADCAST PICTURE", "bl")
            c.rect(box, outline=(255, 255, 255, 120), width=2.0)
        if legend > 0.01:
            y = max(b[3] for b in boxes) + 22
            x = boxes[0][0] + 4
            for words, colour in (("THE BALL", BALL), ("WHITE: BOOTS AND SOCKS", PINK), ("DARK: THE 15'S SOCKS", DARK_BLUE)):
                rect = K.chip(c, (x, y), words, colour=colour, show=legend, anchor="lt")
                x = rect[2] + 14

    # ---- 4: the foot over the shin, from the club's camera
    def strip(self, c: Canvas, box, now: float | None = 757, foot: float = 1.0, fall: float = 1.0, show: float = 1.0,
              first: int = 750, last: int = 766):
        """The club camera's frames, with the foot over the shin and the start of the fall marked."""
        if show <= 0.01:
            return
        K = self.K
        x0, y0, x1, y1 = box
        sheet = K.sheet(c, box)
        K.look.panel(sheet, box, cut=14)
        left, right = x0 + 132, x1 - 34
        step = (right - left) / (last - first)
        X = lambda f: left + (f - first) * step
        base = y1 - 40
        sheet.text((x0 + 22, base + 28), "FRAME", K.f_small, (*MUTE, 255), anchor="ls")
        sheet.line([(left, base), (right, base)], fill=(255, 255, 255, 120), width=1.4, round_caps=False)
        for f in range(first, last + 1):
            tall = 7 if f % 2 == 0 else 4
            sheet.line([(X(f), base - tall), (X(f), base + tall)], fill=(255, 255, 255, 150), width=1.2, round_caps=False)
            if f % 2 == 0:
                sheet.text((X(f), base + 28), str(f), K.f_small, (*MUTE, 255), anchor="ms")
        rows = ((FOOT_FRAMES, "SCHADE'S FOOT OVER THE SHIN", WHITE[0], foot, base - 44, "r"),
                (FALL_FRAMES, "HIS FALL BEGINS: WITHIN 4 FRAMES", ACCENT, fall, base - 20, "l"))
        for (a, b), words, colour, k, y, side in rows:
            if k <= 0.01:
                continue
            xa, xb = X(a) - step * 0.3, X(b) + step * 0.3
            sheet.rect((xa, y - 7, xb, y + 7), fill=(*colour, int(255 * k)), radius=4)
            at = (xa - 12, y) if side == "r" else (xb + 12, y)
            sheet.text(at, words, K.f_small, (*colour, int(255 * k)), anchor="rm" if side == "r" else "lm")
        if now is not None:
            sheet.polygon([(X(now), base + 3), (X(now) - 7, base + 13), (X(now) + 7, base + 13)], fill=(255, 255, 255, 255))
            sheet.text((X(now), base + 28), str(int(round(now))), K.f_small, (255, 255, 255, 255), anchor="ms")
        c.stamp(sheet, show)

    def four(self, c: Canvas, box=FULL, real: bool = True, foot: float = 1.0, shin: float = 1.0, zoom: float = 1.0,
             frames: float = 1.0, fall: float = 1.0, credit: str | None = "tl"):
        """Club frame 757 with its foot-and-shin corner enlarged. Traced: our drawing of the same moment from behind
        the goal line (main camera 26198 on the clock), with our hand tracing of that corner in the same magnifier."""
        K = self.K
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        sx0, sy0, sx1, sy1 = SOURCE_757
        whole = lambda p: (x0 + p[0] * w / W, y0 + p[1] * h / H)
        mag_x0, mag_y0, mag_x1 = x0 + 0.52 * w, y0 + 0.10 * h, x0 + 0.975 * w
        mag = (mag_x0, mag_y0, mag_x1, mag_y0 + (mag_x1 - mag_x0) * (sy1 - sy0) / (sx1 - sx0))
        scale = (mag[2] - mag[0]) / (sx1 - sx0)
        real = real and K.footage
        if real:
            self.show(c, 757, box)
            a, b = whole((sx0, sy0)), whole((sx1, sy1))
            source = (a[0] + 2, a[1], b[0], b[1])
        else:
            s = K.state(FOOT)
            v = self.low([*K.tall(s.schade), *K.tall(s.yoro)], (0.08 * W, 0.18 * H, 0.46 * W, 0.80 * H))
            drawn, _ = K.scene(v, s, trail=0.0, keeper=0.0, under=lambda cc, vv: [lambda: self.ball(cc, vv, s.ball)],
                               ball=False, tags=True, true=False)
            image = drawn.image if box == FULL else drawn.image.resize((int(round(w * 2)), int(round(h * 2))), Image.LANCZOS)
            c.paste(image.convert("RGBA"), (x0, y0))
            feet = np.array([whole(v.to((p[0], p[1], 0.0))) for p in (s.schade, s.yoro)])
            source = (feet[:, 0].min() - 0.06 * w, feet[:, 1].min() - 0.14 * h, feet[:, 0].max() + 0.06 * w,
                      feet[:, 1].max() + 0.04 * h)
        if box != FULL:
            c.rect(box, outline=(255, 255, 255, 120), width=2.0)
        if zoom > 0.01:
            c.rect(source, outline=(255, 255, 255, int(220 * zoom)), width=2.0)
            c.line([(source[2], source[1]), (mag[0], mag[3])], fill=(255, 255, 255, int(150 * zoom)), width=1.6,
                   round_caps=False)
            if real:
                to = self.show(c, 757, mag, SOURCE_757, opacity=zoom)
            else:     # our tracing of the corner, by hand from the crops
                to = lambda p: (mag[0] + (p[0] - sx0) * scale, mag[1] + (p[1] - sy0) * scale)
                sheet = c.layer(mag)
                sheet.rect(mag, fill=(*GRASS[0], 255))
                for kind, where, size, fill in TRACING_757:
                    shape = capsule_outline(where[0], where[1], size) if kind == "capsule" else ellipse_outline(where, *size)
                    points = [to(p) for p in shape]
                    sheet.polygon(points, fill=(*fill, 255))
                    sheet.line(points + points[:1], fill=(*INK, 200), width=2.0, round_caps=False)
                c.stamp(sheet, zoom)
            c.rect(mag, outline=(255, 255, 255, int(230 * zoom)), width=2.4)
            self._foot_and_shin(c, mag, to, scale, foot * zoom, shin * zoom)
            if not real:
                K.credit(c, mag, "OUR TRACING OF THE CLUB'S FRAME 757, ENLARGED", "tl", zoom)
        if credit:
            words = ("PICTURE: BRENTFORD FC, INSIDE BRENTFORD · CLUB CAMERA FRAME 757" if real
                     else "OUR DRAWING FROM BEHIND THE GOAL LINE · CLUB FRAME 757 · NO CLUB PICTURE")
            K.credit(c, box, words, credit)
        self.strip(c, (x0 + 0.365 * w, y0 + 0.875 * h, x0 + 0.98 * w, y0 + 0.98 * h), foot=frames, fall=fall, show=frames)
        return None

    def _foot_and_shin(self, c: Canvas, box, to, scale: float, foot: float, shin: float):
        """The shin's and the foot's outlines, kept inside the magnifier, and their labels."""
        (a, b, r), (centre, rx, ry) = SHIN_757, FOOT_757
        sheet = c.layer(box)
        if shin > 0.01:
            points = [to(p) for p in capsule_outline(a, b, r + 3)]
            sheet.line(points + points[:1], fill=(*RED[2], int(255 * shin)), width=3.0, round_caps=False)
        if foot > 0.01:
            sheet.ellipse(np.array(to(centre)), rx * scale, ry * scale, outline=(255, 255, 255, int(255 * foot)), width=3.0)
        c.stamp(sheet)
        if shin > 0.01:
            spot = np.array(to(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + r + 4)))
            self.label(c, box, (spot[0], spot[1] + 14), "THE 15'S RIGHT SHIN", colour=RED[2], show=shin, anchor="mt")
        if foot > 0.01:
            at = np.array(to(centre))
            self.label(c, box, (at[0] + rx * scale + 12, at[1] - ry * scale), "SCHADE'S RIGHT FOOT", colour=WHITE[0], show=foot,
                       anchor="lb")

    # ---- 5: the leg contact, and what the ball could see of the goal
    CROP_5 = (900.0, 120.0, 1920.0, 694.0)

    def five(self, c: Canvas, box=FULL, crop=CROP_5, real: bool = True, heading: float = 1.0, wedge: float = 1.0,
             distances: float = 1.0, keeper: float = 1.0, credit: str | None = "tl"):
        K, n = self.K, CONTACT
        real = real and K.footage
        to = K.inset(c, n, box, crop, real=real, credit=credit, frame=box != FULL)
        v = View(K.cams[n])
        s = K.state(n)
        ball = BALL_AT_CONTACT
        on_screen = lambda p, z=0.0: np.array(to(v.to((p[0], p[1], z))))
        k_px = (box[2] - box[0]) / (crop[2] - crop[0])
        sheet = c.layer(box)
        posts = [np.array((0.0, y)) for y in (pitch.GOAL_HALF, -pitch.GOAL_HALF)]
        if wedge > 0.01:
            points = [on_screen(ball)] + [on_screen(p) for p in posts]
            sheet.polygon(points, fill=(*ACCENT, int(70 * wedge)))
            for p in posts:
                sheet.line([on_screen(ball), on_screen(p)], fill=(*ACCENT, int(230 * wedge)), width=2.4, round_caps=False)
        if heading > 0.01:
            sheet.dashed([on_screen(ball), on_screen((0.0, 0.0))], fill=(255, 255, 255, int(220 * heading)), width=2.4, dash=10, gap=8)
            ahead = ball + ROLL / np.linalg.norm(ROLL) * 6.0
            sheet.arrow(on_screen(ball), on_screen(ahead), fill=(*BALL, int(255 * heading)), width=4.0, head=16.0)
            a0, a1 = math.atan2(ROLL[1], ROLL[0]), math.atan2(-ball[1], -ball[0])
            arc = [on_screen(p) for p in arc_points(ball, 2.2, (a0 + a1) / 2, abs(a1 - a0) / 2, 24)]
            sheet.line(arc, fill=(255, 255, 255, int(255 * heading)), width=2.6, round_caps=False)
        c.stamp(sheet)
        if keeper > 0.01:
            spot = on_screen(s.keeper)
            c.ellipse(spot, 30 * k_px, 12 * k_px, outline=(*GOLD[0], int(255 * keeper)), width=3.0)
            self.label(c, box, (spot[0] + 46 * k_px, spot[1] - 30 * k_px), "GOALKEEPER, SET ON HIS NEAR POST", colour=GOLD[0],
                       show=keeper, anchor="lb")
        at = on_screen(ball)
        if wedge > 0.01:
            mid = (at + on_screen(posts[1])) / 2
            self.label(c, box, (mid[0] - 14, mid[1] + 18), f"{goal_angle(ball):.0f}° OF GOAL TO AIM AT", show=wedge, anchor="rt")
        if heading > 0.01:
            angle = angle_between(ROLL, -ball)
            self.label(c, box, (at[0] + 50 * k_px, at[1] + 34 * k_px), f"THE BALL'S LINE: {angle:.0f}° OFF THE LINE TO GOAL",
                       colour=BALL, show=heading, anchor="lt")
        if distances > 0.01:
            near = np.hypot(ball[0], ball[1] - pitch.GOAL_HALF)
            rows = [f"{np.hypot(*ball):.1f} m TO THE GOAL'S CENTRE", f"{near:.1f} m TO THE NEAR POST", f"{ball[0]:.1f} m FROM THE GOAL LINE"]
            y = box[3] - 24 - 48 * len(rows)
            for i, words in enumerate(rows):
                self.label(c, box, (box[0] + 24, y + i * 48), words, colour=WHITE[0], show=distances, anchor="lt")
        return to


def write_all(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    K = Drawing()
    S = Stills(K)
    written = []
    halves = ((0.0, 250.0, 954.0, 790.0), (966.0, 250.0, 1920.0, 790.0))
    for real in (True, False):
        kind = "broadcast" if real else "traced"
        for number, name, draw in ((1, "lines", lambda c: S.one(c, real=real)),
                                   (2, "touch", lambda c: S.two(c, real=real)),
                                   (3, "grass", lambda c: S.three(c, halves, real=real)),
                                   (4, "foot", lambda c: S.four(c, real=real)),
                                   (5, "chance", lambda c: S.five(c, real=real))):
            c = Canvas(background=(5, 8, 12) if number == 3 else RUNOFF)
            draw(c)
            target = out / f"still{number}_{name}_{kind}.jpg"
            Image.fromarray(c.finish()).save(target, quality=92)
            written.append(target)
            print(target)
    # a sheet of all ten, the broadcast row above the traced one
    tiles = [Image.open(p).resize((480, 270), Image.LANCZOS) for p in written]
    sheet = Image.new("RGB", (480 * 5 + 6 * 4, 270 * 2 + 6), (20, 20, 20))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % 5) * 486, (i // 5) * 276))
    target = out / "compare.jpg"
    sheet.save(target, quality=90)
    print(target)
    return written


def main() -> int:
    write_all(Path(sys.argv[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
