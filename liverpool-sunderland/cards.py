"""What the film's parts share: the ball at the line drawn to true scale, from straight above (Top) and across the
line from the side (Side); the main camera's picture of the ball blown up until its pixels show; the low camera's
rulers; and cards of words. The parts are partN.py, the Short is vertical.py and the driver is cut.py."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from engine import Canvas, ease, wrap
from kit import Chart, on, tint  # noqa: F401
from lvs.drawing import (ACCENT, BALL, CARD, DARK, FILM_BOX, FURTHEST, GLASS, GRASS, INK, LINE, LINE_CM, MAIN, MUTE,
                         SOFT, THRESHOLD, YELLOW, Drawing)

PITCH_GRASS, OUT_GRASS = (34, 112, 64), (29, 100, 57)
SOIL = (52, 40, 28)
DIM = (70, 78, 88)
OUT_WORD, IN_WORD = YELLOW, ACCENT


def white(k: float) -> tuple:
    return (255, 255, 255, int(255 * max(0.0, min(1.0, k))))


def alpha(colour, k: float) -> tuple:
    return (*colour[:3], int(255 * max(0.0, min(1.0, k))))


def shared(cut):
    """The backdrop more than one part uses, made once and kept on the cut: frame 379 stepped back."""
    if getattr(cut, "dark", None) is not None:
        return
    K = cut.K
    cut.dark = lambda: K.backdrop("dark", lambda: K.live(FURTHEST, credit=False), dim=0.32)


def mix(a, b, w: float) -> tuple:
    return tuple(int(round(a[i] + (b[i] - a[i]) * w)) for i in range(3))


def clip(points, box) -> list[list]:
    """The parts of a path inside a box, as paths (Liang and Barsky's clipping, stretch by stretch)."""
    x0, y0, x1, y1 = box
    out, run = [], []
    pts = [np.asarray(p, float) for p in points]
    for a, b in zip(pts, pts[1:]):
        d = b - a
        t0, t1, keep = 0.0, 1.0, True
        for p, q in ((-d[0], a[0] - x0), (d[0], x1 - a[0]), (-d[1], a[1] - y0), (d[1], y1 - a[1])):
            if abs(p) < 1e-12:
                if q < 0:
                    keep = False
                    break
                continue
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
        if not keep or t0 > t1:
            if len(run) > 1:
                out.append(run)
            run = []
            continue
        start, end = a + d * t0, a + d * t1
        if not run:
            run = [start]
        elif np.linalg.norm(run[-1] - start) > 1e-6:
            if len(run) > 1:
                out.append(run)
            run = [start]
        run.append(end)
        if t1 < 1.0:
            out.append(run)
            run = []
    if len(run) > 1:
        out.append(run)
    return out


def line_in(c: Canvas, points, box, fill, width: float = 2.0, dashed: bool = False, dash: float = 14.0, gap: float = 9.0):
    """A path drawn only inside a box."""
    for part in clip(points, box):
        if dashed:
            c.dashed(part, fill=fill, width=width, dash=dash, gap=gap)
        else:
            c.line(part, fill=fill, width=width, round_caps=False)


def dimension(c: Canvas, a, b, label: str, colour, face, k: float = 1.0, side: float = -1.0, lift: float = 30.0,
              ticks: float = 14.0, width: float = 3.0):
    """A measured stretch between two points on the screen: a line with end ticks and its figure on a plate."""
    if k <= 0.01:
        return None
    a, b = np.asarray(a, float), np.asarray(b, float)
    along = (b - a) / max(1e-6, float(np.linalg.norm(b - a)))
    across = np.array([-along[1], along[0]])
    if across[1] * side < 0:
        across = -across
    c.line([a, b], fill=alpha(colour, k), width=width, round_caps=False)
    for p in (a, b):
        c.line([p - across * ticks / 2, p + across * ticks / 2], fill=alpha(colour, k), width=width, round_caps=False)
    if label:
        mid = (a + b) / 2 + across * lift
        return c.plate(mid, label, face, fill=alpha(INK, k), back=alpha(colour, k), pad=(12, 6), anchor="mm", radius=6)
    return None


# ---- straight down on the line, to true scale
class Top:
    """Straight down on the touchline: x across the line in cm (0 at its outer edge, OUT to the right), y along it."""

    def __init__(self, edge_x: float, mid_y: float, scale: float):
        self.edge_x, self.mid_y, self.scale = edge_x, mid_y, scale

    def x(self, cm: float) -> float:
        return self.edge_x + cm * self.scale

    def to(self, cm_x: float, cm_y: float = 0.0) -> tuple[float, float]:
        return self.edge_x + cm_x * self.scale, self.mid_y - cm_y * self.scale


def top_view(K: Drawing, c: Canvas, T: Top, box, ball_cm: float | None, *, size: float = THRESHOLD, line_cm: float = LINE_CM,
             words: float = 1.0, edge: float = 0.0, rule: float = 0.0, radius: float = 0.0, gap: float = 0.0,
             gap_label: str | None = None, verdict: str | None = None, verdict_show: float = 0.0, ball_show: float = 1.0,
             show: float = 1.0, width_label: float = 0.0, ball_y: float = 0.0, rule_left: bool = False):
    """The ball and the line seen from straight above, to true scale, inside `box`. `rule_left` puts the 11.14 cm
    line's label on its left, clear of a phone's buttons on the right."""
    if show <= 0.01:
        return
    x0, y0, x1, y1 = box
    sheet = c.layer(box)                               # the grass, line and ball: solid colours only on a layer
    inner, outer = T.x(-line_cm), T.x(0.0)
    sheet.rect((x0 - 2, y0 - 2, inner, y1 + 2), fill=(*PITCH_GRASS, 255))
    sheet.rect((outer, y0 - 2, x1 + 2, y1 + 2), fill=(*OUT_GRASS, 255))
    for k in range(-8, 9):                             # mown grass, faint, across the line
        y = T.mid_y + k * 12.0 * T.scale
        sheet.rect((x0 - 2, y, inner, y + 6.0 * T.scale), fill=(*mix(PITCH_GRASS, (255, 255, 255), 0.04), 255))
        sheet.rect((outer, y, x1 + 2, y + 6.0 * T.scale), fill=(*mix(OUT_GRASS, (255, 255, 255), 0.04), 255))
    sheet.rect((inner, y0 - 2, outer, y1 + 2), fill=(*LINE, 255))
    if ball_cm is not None:
        centre = np.array(T.to(ball_cm, ball_y))
        r = size * T.scale
        shadow = centre + np.array([0.10 * r, 0.14 * r])
        sheet.circle(shadow, r * 1.02, fill=(*mix(PITCH_GRASS, (0, 0, 0), 0.38), 255))
    c.stamp(sheet, show)
    if ball_cm is not None and ball_show > 0.01:
        k = ball_show * show
        c.circle(centre, r + 2.5, fill=alpha(INK, k))
        c.circle(centre, r, fill=alpha(BALL, k))
        c.circle(centre, r * 0.62, outline=(196, 170, 40, int(150 * k)), width=2.0)
        c.circle(centre - np.array([0.30 * r, 0.32 * r]), r * 0.30, fill=(255, 255, 236, int(200 * k)))
        s = 9.0
        c.line([centre - (s, 0), centre + (s, 0)], fill=alpha(INK, k), width=2.4, round_caps=False)
        c.line([centre - (0, s), centre + (0, s)], fill=alpha(INK, k), width=2.4, round_caps=False)
    w = words * show
    if w > 0.01:
        c.spaced(((x0 + inner) / 2, y0 + 64), "PITCH", K.f_kicker, white(0.85 * w), tracking=6.0, anchor="m")
        c.spaced(((outer + x1) / 2, y0 + 64), "OUT", K.f_kicker, white(0.85 * w), tracking=6.0, anchor="m")
    if width_label > 0.01:
        dimension(c, (inner, y1 - 70), (outer, y1 - 70), f"THE LINE: {line_cm:g} CM", SOFT, K.f_small, width_label * show,
                  side=-1.0, lift=26.0)
    if edge > 0.01:
        c.dashed([(outer, y0), (outer, y1)], fill=alpha(ACCENT, edge * show), width=3.0, dash=14, gap=9)
    if rule > 0.01:
        rx = T.x(THRESHOLD)
        c.dashed([(rx, y0), (rx, y1)], fill=alpha(YELLOW, rule * show), width=3.0, dash=14, gap=9)
        c.plate((rx - 12 if rule_left else rx + 12, y1 - 120), f"THE CENTRE MUST PASS {THRESHOLD:.2f} CM", K.f_small,
                fill=alpha(INK, rule * show), back=alpha(YELLOW, rule * show), pad=(10, 6), anchor="rm" if rule_left else "lm",
                radius=5)
    if edge > 0.01:                                    # after the 11.14 cm line, which would otherwise cross the label
        c.plate((outer + 12, y0 + 112), "THE LINE'S OUTER EDGE", K.f_small, fill=alpha(INK, edge * show),
                back=alpha(ACCENT, edge * show), pad=(10, 6), anchor="lm", radius=5)
    if ball_cm is not None and ball_show > 0.01:
        k = ball_show * show
        if radius > 0.01:
            dimension(c, centre - np.array([r, 0.0]), centre, f"{size:.2f} CM", YELLOW, K.f_small, radius * k, side=-1.0,
                      lift=24.0, ticks=10.0)
        if gap > 0.01:
            near = T.x(ball_cm - size)
            y = centre[1] + 0.55 * r
            lift = 34.0 if ball_cm >= size else 0.45 * r + 44.0      # a ball over the paint: the figure below it
            dimension(c, (outer, y), (near, y), gap_label or f"{ball_cm - size:.1f} CM", YELLOW, K.f_label, gap * k,
                      side=1.0, lift=lift)
        if verdict and verdict_show > 0.01:
            colour = OUT_WORD if verdict == "OUT" else IN_WORD
            c.plate((centre[0], centre[1] - r - 40), verdict, K.f_mid, fill=alpha(INK, verdict_show * k),
                    back=alpha(colour, verdict_show * k), pad=(18, 8), anchor="mm", radius=8)


# ---- across the line from the side, to true scale
class Side:
    """Across the touchline from the side: x across the line in cm (0 at its outer edge, OUT to the right), z up in
    cm from the grass tips, where the paint lies."""

    def __init__(self, edge_x: float, ground_y: float, scale: float):
        self.edge_x, self.ground_y, self.scale = edge_x, ground_y, scale

    def to(self, cm_x: float, cm_z: float = 0.0) -> tuple[float, float]:
        return self.edge_x + cm_x * self.scale, self.ground_y - cm_z * self.scale


def side_view(K: Drawing, c: Canvas, S: Side, box, centre_cm: float, *, radius: float = 11.0, sink: float = 0.0,
              sight: float = 0.0, slope: float = 0.0, landing: float = 0.0, measure: float = 0.0, shift: float = 0.0,
              edge: float = 1.0, words: float = 1.0, show: float = 1.0, camera_label: str | None = None,
              under_label: str | None = None, seen_label: str | None = None, overhang: float = 0.0,
              ball_show: float = 1.0):
    """The ball and the line seen from the side, to true scale. `slope` is the camera's rise over its run across the
    line; the sight line through the ball's centre lands on the grass where the centre appears to be."""
    if show <= 0.01:
        return
    x0, y0, x1, y1 = box
    g = S.ground_y
    tip, root, paint = g, S.to(0, -3.2)[1], S.to(0, 0.45)[1]
    centre = np.array(S.to(centre_cm, radius - sink))
    r = radius * S.scale
    sheet = c.layer(box)                               # sky, soil, grass, paint and ball: solid colours on a layer

    def blades(left, right, seed):
        for i, x in enumerate(np.arange(left, right, 7.0)):
            h = (0.55 + 0.45 * ((i * seed) % 11) / 10.0) * (root - tip)
            sheet.line([(x, root), (x + 2.5, root - h)], fill=(46, 140, 74, 255), width=2.2, round_caps=False)

    sheet.rect((x0 - 2, y0 - 2, x1 + 2, g), fill=(9, 14, 21, 255))
    sheet.rect((x0 - 2, g, x1 + 2, y1 + 2), fill=(*SOIL, 255))
    sheet.rect((x0 - 2, tip, x1 + 2, root), fill=(24, 84, 46, 255))
    blades(x0, x1, 37)
    sheet.rect((S.to(-LINE_CM)[0], paint, S.to(0)[0], tip), fill=(*LINE, 255))
    if ball_show > 0.01:
        sheet.circle(centre, r + 2.5, fill=(10, 14, 18, 255))
        sheet.circle(centre, r, fill=(*mix((9, 14, 21), BALL, ball_show), 255))
        sheet.circle(centre - np.array([0.32 * r, 0.34 * r]), 0.30 * r, fill=(*mix((9, 14, 21), (255, 255, 236), ball_show), 255))
        sheet.circle(centre, 6.0, fill=(*INK, 255))
        if sink > 0.01:                                # blades in front of a ball that sits down in the grass
            blades(centre[0] - r, centre[0] + r, 53)
    c.stamp(sheet, show)
    w = words * show
    if w > 0.01:
        c.spaced((max(x0 + 110, S.to(-48)[0]), y0 + 64), "PITCH", K.f_kicker, white(0.85 * w), tracking=6.0, anchor="m")
        c.spaced((min(x1 - 120, S.to(48)[0]), y0 + 64), "OUT", K.f_kicker, white(0.85 * w), tracking=6.0, anchor="m")
        c.plate((S.to(-6)[0], g + 64), "THE LINE", K.f_small, fill=white(w), back=(9, 13, 19, int(200 * w)), pad=(10, 6),
                anchor="mm", radius=5)
    if edge > 0.01:
        ex = S.to(0)[0]
        c.dashed([(ex, y0 + 96), (ex, g + 30)], fill=alpha(ACCENT, edge * show), width=2.6, dash=12, gap=8)
        c.plate((ex, y0 + 96), "OUTER EDGE", K.f_small, fill=alpha(INK, edge * show), back=alpha(ACCENT, edge * show),
                pad=(10, 6), anchor="mb", radius=5)
    land = np.array(S.to(centre_cm - (radius - sink) / slope, 0.0)) if slope > 0 else None
    if sight > 0.01 and land is not None:
        reach = 1.0 + 9.0 * ease(min(1.0, sight * 1.4))
        line_in(c, [land, land + (centre - land) * reach], box, alpha(YELLOW, sight * show), width=2.6)
        if camera_label and sight > 0.5:
            k = (sight - 0.5) * 2 * show
            far = land + (centre - land) * 4.2
            c.plate((min(x1 - 30, far[0]), max(y0 + 150, far[1]) - 26), camera_label, K.f_small, fill=alpha(INK, k),
                    back=alpha(YELLOW, k), pad=(10, 6), anchor="rb", radius=5)
    if overhang > 0.01:
        left, k = centre[0] - r, overhang * show
        c.dashed([(left, centre[1]), (left, paint - 2)], fill=alpha(ACCENT, k), width=2.6, dash=10, gap=7)
        dimension(c, (left, paint - 24), (S.to(0)[0], paint - 24), "OVER THE LINE", ACCENT, K.f_small, k, side=-1.0,
                  lift=26.0, ticks=10.0)
    if landing > 0.01 and land is not None:
        k = landing * show
        c.circle(land, 9.0, fill=alpha(YELLOW, k), outline=alpha(INK, k), width=2.0)
        if seen_label:
            c.plate((land[0] - 14, land[1] - 30), seen_label, K.f_small, fill=alpha(INK, k), back=alpha(YELLOW, k),
                    pad=(10, 6), anchor="rb", radius=5)
    if measure > 0.01:
        k, under, y = measure * show, S.to(centre_cm, 0.0), g + 120
        c.line([centre, (centre[0], y)], fill=alpha(SOFT, 0.6 * k), width=1.6, round_caps=False)
        c.line([(S.to(0)[0], g + 30), (S.to(0)[0], y)], fill=alpha(SOFT, 0.6 * k), width=1.6, round_caps=False)
        dimension(c, (S.to(0)[0], y), (under[0], y), under_label or f"{centre_cm:.1f} CM OUT", ACCENT, K.f_label, k,
                  side=1.0, lift=30.0)
    if shift > 0.01 and land is not None:
        k, y = shift * show, g + 200
        c.line([land, (land[0], y)], fill=alpha(SOFT, 0.6 * k), width=1.6, round_caps=False)
        c.line([(centre[0], g + 120), (centre[0], y)], fill=alpha(SOFT, 0.6 * k), width=1.6, round_caps=False)
        dimension(c, (land[0], y), (centre[0], y), f"{(radius - sink) / slope:.0f} CM FURTHER IN", YELLOW, K.f_label, k,
                  side=1.0, lift=30.0)


# ---- the main camera's picture of the ball, blown up
def close_view(K: Drawing, c: Canvas, n: int, box, crop, real: bool | None = None, show: float = 1.0, grid: float = 0.0,
               credit: bool = True):
    """The part `crop` of main-camera frame n (its pixels) in `box`: the broadcast's own pixels, each a square, or our
    drawing of the same moment from the fitted camera and the measured ball. Returns the map to the screen."""
    real = K.footage if real is None else bool(real and K.footage)
    x0, y0, x1, y1 = box
    sx, sy = (x1 - x0) / (crop[2] - crop[0]), (y1 - y0) / (crop[3] - crop[1])
    to = lambda p: (x0 + (p[0] - crop[0]) * sx, y0 + (p[1] - crop[1]) * sy)  # noqa: E731
    sheet = c.layer(box)
    if real:
        image = Image.open(MAIN / f"f_{n:06d}.png").convert("RGB").crop(tuple(int(round(v)) for v in crop))
        sheet.paste(image.resize(sheet.image.size, Image.NEAREST).convert("RGBA"), (sheet.ox, sheet.oy))
    else:
        v, b = K.view(n), K.balls[n]
        sheet.rect((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=(*PITCH_GRASS, 255))
        xs = np.linspace(b["world"][0] - 4.0, b["world"][0] + 4.0, 24)
        e, w = b["edge_y"], b["line_cm"] / 100.0
        stripe = [(x, e, 0.0) for x in xs] + [(x, e + w, 0.0) for x in xs[::-1]]
        sheet.polygon([to(p) for p in v.many(stripe)], fill=(*LINE, 255))
        sheet.polygon([to(p) for p in v.many([(x, e - 3.0, 0.0) for x in xs] + [(x, e, 0.0) for x in xs[::-1]])],
                      fill=(*OUT_GRASS, 255))
        centre, r = to(b["px"]), b["model_r_px"] * sx
        sheet.circle(centre, r + 2.0, fill=(*INK, 255))
        sheet.circle(centre, r, fill=(*BALL, 255))
        sheet.circle((centre[0] - 0.3 * r, centre[1] - 0.32 * r), 0.32 * r, fill=(255, 255, 236, 255))
    if grid > 0.01:
        for x in range(int(math.ceil(crop[0])), int(crop[2]) + 1):
            sheet.line([to((x, crop[1])), to((x, crop[3]))], fill=(0, 0, 0, int(70 * grid)), width=1.0, round_caps=False)
        for y in range(int(math.ceil(crop[1])), int(crop[3]) + 1):
            sheet.line([to((crop[0], y)), to((crop[2], y))], fill=(0, 0, 0, int(70 * grid)), width=1.0, round_caps=False)
    c.stamp(sheet, show)
    c.rect(box, outline=white(0.47 * show), width=2.0)
    if credit and show > 0.3:
        words = (f"PICTURE: LIVERPOOL FC, HIGHLIGHTS · FRAME {n}, ENLARGED" if real
                 else f"OUR DRAWING OF FRAME {n}, ENLARGED · NO BROADCAST PICTURE")
        K.credit(c, box, words, "bl", show)
    return to


def ball_crop(K: Drawing, n: int, width: float, aspect: float, at=(0.5, 0.5)) -> tuple:
    """A crop of main-camera frame n around the ball: `width` pixels wide, `aspect` wide over high, the ball at `at`."""
    cx, cy = K.balls[n]["px"]
    high = width / aspect
    return (cx - width * at[0], cy - high * at[1], cx + width * (1 - at[0]), cy + high * (1 - at[1]))


def edge_lines(K: Drawing, n: int, to, show_edge: float = 1.0, show_rule: float = 0.0, words: float = 1.0, labels=True):
    """On a picture of main-camera frame n (pixels mapped to the screen by `to`): the line's outer edge as measured,
    and the line the ball's centre had to cross for the whole ball to be out (11.14 cm past it, at the height of the
    ball's centre)."""
    v, b = K.view(n), K.balls[n]
    xs = np.linspace(b["world"][0] - 3.0, b["world"][0] + 3.0, 30)
    edge =[to(p) for p in v.many([(x, b["edge_y"], 0.0) for x in xs])]
    rule = [to(p) for p in v.many([(x, b["edge_y"] - THRESHOLD / 100.0, 0.11) for x in xs])]
    return edge, rule


def rays(c: Canvas, centre, r: float, dropped, show: float = 1.0, skip=(30.0, 150.0), step: float = 6.0):
    """The rays the ball's outline is read along: used (green), left out because the ball's underside is in its own
    shadow (grey), and dropped by the fit (red). Angles in the picture, 0 to the right, 90 straight down."""
    if show <= 0.01:
        return
    for deg in np.arange(0.0, 360.0, step):
        a = math.radians(deg)
        unit = np.array([math.cos(a), math.sin(a)])
        start, end = np.asarray(centre) + unit * r * 0.45, np.asarray(centre) + unit * r * 1.55
        if skip[0] < deg < skip[1]:
            c.dashed([start, end], fill=(150, 160, 170, int(170 * show)), width=1.6, dash=5, gap=4)
        elif any(abs(((deg - d) + 180) % 360 - 180) < 3.1 for d in dropped):
            c.line([start, end], fill=(*CARD, int(230 * show)), width=2.2, round_caps=False)
        else:
            c.line([start, end], fill=(*ACCENT, int(230 * show)), width=2.2, round_caps=False)


# ---- cards of words
def card(K: Drawing, c: Canvas, box, kicker: str | None, title: str | None, body: str | None = None, source: str | None = None,
         show: float = 1.0, accent=ACCENT, title_face=None, body_show: float = 1.0, plate: str | None = None,
         plate_colour=ACCENT, plate_show: float = 0.0, slide: bool = True):
    """A dark card: a small heading, a line in capitals, a plain sentence or two, and where it comes from."""
    if show <= 0.01:
        return None
    x0, y0, x1, y1 = box
    sheet = K.sheet(c, box)
    K.card(sheet, box, kicker, accent=accent)
    dx = (1.0 - show) * 16 if slide else 0.0
    y = y0 + (104 if kicker else 70)
    if title:
        face = title_face or K.f_big
        y = K.lines(sheet, (x0 + 34 + dx, y), title.upper(), face, (255, 255, 255, 255), x1 - x0 - 76, face.size / 2 * 1.08)
    if body and body_show > 0.01:
        y = K.lines(sheet, (x0 + 36 + dx, y + 10), body, K.f_body, tint(SOFT, body_show), x1 - x0 - 76, 40.0)
    if source:
        sheet.text((x0 + 36, y1 - 30), source, K.f_note, (*MUTE, 255), anchor="ls")
    if plate and plate_show > 0.01:
        sheet.plate((x1 - 24, y1 - 22), plate, K.f_label, fill=tint(INK, plate_show), back=tint(plate_colour, plate_show),
                    pad=(14, 9), anchor="rb", radius=6)
    c.stamp(sheet, show)
    return y


def quote(K: Drawing, c: Canvas, box, who: str, role: str, said: str, source: str, show: float = 1.0, accent=ACCENT):
    """What somebody said: the words in quotation marks, large, with who said it and where it was reported."""
    if show <= 0.01:
        return
    x0, y0, x1, y1 = box
    sheet = K.sheet(c, box)
    K.card(sheet, box, role.upper(), accent=accent)
    dx = (1.0 - show) * 16
    sheet.text((x0 + 34 + dx, y0 + 112), who, K.f_mid, (255, 255, 255, 255), anchor="ls")
    K.lines(sheet, (x0 + 34 + dx, y0 + 184), said, K.f_big, tint(accent, 1.0), x1 - x0 - 76, 62.0)
    sheet.text((x0 + 36, y1 - 30), source, K.f_note, (*MUTE, 255), anchor="ls")
    c.stamp(sheet, show)


def stamp_title(K: Drawing, c: Canvas, words: str, k: float, y: float = 540.0, face=None, colour=(255, 255, 255)):
    """Words in large capitals across the middle of the screen."""
    if k <= 0.01:
        return
    face = face or K.f_head
    lines = wrap(words.upper(), face, K.size[0] - 240)
    y -= (len(lines) - 1) * face.size / 4
    for line in lines:
        c.text((K.size[0] / 2, y), line, face, (*colour, int(255 * k)), anchor="mm")
        y += face.size / 2 * 1.02


def chart_box(c: Canvas, box) -> None:
    """The glass a chart sits on."""
    x0, y0, x1, y1 = box
    c.rect(box, fill=GLASS, radius=10)


__all__ = ["Top", "Side", "top_view", "side_view", "close_view", "ball_crop", "edge_lines", "rays", "card", "quote",
           "stamp_title", "dimension", "shared", "white", "alpha", "on", "tint", "Chart", "FILM_BOX", "DARK", "DIM"]
