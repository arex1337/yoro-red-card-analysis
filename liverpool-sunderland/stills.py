"""The film's four stills, each over its frame and traced (our drawing of the same moment, with no broadcast pixel).

  one    main-camera frame 379, the wide shot, with the pitch's lines as the fitted camera sees them;
  two    frame 379 enlarged: the ball at its furthest, its outline read on the upper part, the line's outer edge and
         the line the ball's centre had to cross;
  three  the check's replay (the low camera), held: the line's width and the ball's size as rulers;
  four   frame 334: Liverpool's 8 pushes the ball on, and its path to the line and back.

The parts draw them with their own timings; `write_all` saves each both ways for the owner's review.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from engine import Canvas
from lvs.cards import alpha, ball_crop, clip, close_view, dimension, edge_lines, line_in, rays, white
from lvs.drawing import (ACCENT, BLUE, DARK, FILM_BOX, FURTHEST, INK, PUSH, RED, SOFT, THRESHOLD, YELLOW, Drawing)

TWO_BOX = (160.0, 70.0, 1760.0, 970.0)
THREE_BOX = (64.0, 40.0, 1504.0, 850.0)
THREE_CROP = (150.0, 440.0, 470.0, 620.0)       # around the ball in the low camera's picture (its pixels)
THREE_WHOLE = (1528.0, 40.0, 1856.0, 215.0)      # the whole picture, small, with the post
FOUR_FRAME = PUSH


def chip(K: Drawing, c: Canvas, xy, words: str, colour=ACCENT, k: float = 1.0, anchor: str = "lm", face=None):
    if k <= 0.01:
        return None
    return c.plate(xy, words, face or K.f_small, fill=alpha(INK, k), back=alpha(colour, k), pad=(10, 6), anchor=anchor,
                   radius=5)


def note(K: Drawing, c: Canvas, xy, words: str, k: float = 1.0, anchor: str = "lm"):
    """Words on a dark plate, for what is drawn over a picture."""
    if k <= 0.01:
        return None
    return c.plate(xy, words, K.f_small, fill=white(k), back=(7, 11, 17, int(205 * k)), pad=(10, 6), anchor=anchor, radius=5)


# ---- 1: the wide shot, with the fitted lines
def one(K: Drawing, c: Canvas, real: bool, n: int = FURTHEST, lines: float = 1.0, words: float = 1.0, ring: float = 0.0,
        box=FILM_BOX, since: float | None = None):
    real = real and K.footage
    if real:
        K.inset(c, n, box, real=True)
    else:
        K.inset(c, n, box, image=K.traced(n, since=since).image, words=f"OUR DRAWING OF FRAME {n} · NO BROADCAST PICTURE")
    to = K.to_screen(n, box)
    if real and lines > 0.01:
        sx, sy = (box[2] - box[0]) / 1920.0, (box[3] - box[1]) / 1080.0
        for path in K.markings(K.view(n), step=0.5, near=8.0):
            pts = [(box[0] + x * sx, box[1] + y * sy) for x, y in path]
            line_in(c, pts, box, (*ACCENT, int(235 * lines)), width=2.0)
    if words > 0.01:
        what = "OUR LINES, FITTED TO THE PAINTED ONES" if real else "OUR PITCH, DRAWN THROUGH THE FITTED CAMERA"
        chip(K, c, (box[2] - 14, box[1] + 16), what, ACCENT, words * (lines if real else 1.0), anchor="rt")
    if ring > 0.01:
        p = to(K.ball(n))
        c.circle(p, 34 + 18 * (1 - ring), outline=white(ring), width=3.0)
    return to


# ---- 2: the ball at its furthest, enlarged
def two(K: Drawing, c: Canvas, real: bool, box=TWO_BOX, n: int = FURTHEST, edge: float = 1.0, rule: float = 1.0,
        outline: float = 1.0, ray: float = 0.0, words: float = 1.0, grid: float = 0.0, width: float = 72.0,
        rim: float | None = None, at=(0.5, 0.42)):
    """`rim` shows the ball's true size (the camera's prediction) apart from the traced outline; by default with it."""
    rim = outline if rim is None else rim
    crop = ball_crop(K, n, width, (box[2] - box[0]) / (box[3] - box[1]), at=at)
    to = close_view(K, c, n, box, crop, real=real, grid=grid)
    b = K.balls[n]
    scale = (box[2] - box[0]) / (crop[2] - crop[0])
    centre, r, size = np.array(to(b["px"])), b["r_px"] * scale, b["model_r_px"] * scale
    edge_pts, rule_pts = edge_lines(K, n, to)
    inside = (box[0] + 2, box[1] + 2, box[2] - 2, box[3] - 2)
    if edge > 0.01:
        line_in(c, edge_pts, inside, alpha(ACCENT, edge), width=3.4, dashed=True, dash=16, gap=10)
    if rule > 0.01:
        line_in(c, rule_pts, inside, alpha(YELLOW, rule), width=3.4, dashed=True, dash=16, gap=10)
    rays(c, centre, r, b["dropped_deg"], ray)
    if rim > 0.01:
        c.circle(centre, size, outline=white(0.75 * rim), width=2.0)
    if outline > 0.01:
        arc = [(centre[0] + r * np.cos(a), centre[1] + r * np.sin(a)) for a in np.radians(np.arange(150.0, 391.0, 3.0))]
        c.line(arc, fill=alpha(ACCENT, outline), width=4.0, round_caps=False)
        c.circle(centre, 7.0, fill=alpha(INK, outline), outline=white(outline), width=2.0)
    if words > 0.01:
        def exit_point(points):           # where a line leaves the box on the right
            parts = clip(points, inside)
            ends = [p for part in parts for p in (part[0], part[-1])]
            return max(ends, key=lambda p: p[0]) if ends else np.array([box[2], box[3]])
        if edge > 0.01:
            end = exit_point(edge_pts)
            note(K, c, (box[2] - 18, min(box[3] - 60, end[1] + 38)), "THE LINE'S OUTER EDGE, MEASURED", words * edge,
                 anchor="rt")
        if rule > 0.01:
            end = exit_point(rule_pts)
            chip(K, c, (box[2] - 18, max(box[1] + 60, end[1] - 38)), "THE CENTRE HAD TO CROSS THIS LINE", YELLOW,
                 words * rule, anchor="rb")
        if outline > 0.01:
            chip(K, c, (centre[0] - size - 26, centre[1] - size * 0.9), "THE OUTLINE, READ ON ITS UPPER PART", ACCENT,
                 words * outline, anchor="rm")
        if rim > 0.01:
            note(K, c, (centre[0] + size * 0.72 + 14, centre[1] - size * 0.72 - 14), "THE BALL'S TRUE SIZE",
                 words * rim * 0.95, anchor="lb")     # above the paint, clear of the edge's own label
    return to


# ---- 3: the low camera, held, with its two rulers
def three(K: Drawing, c: Canvas, real: bool, box=THREE_BOX, crop=THREE_CROP, n: int = 1700, lines: float = 1.0,
          width_ruler: float = 1.0, ball_ruler: float = 1.0, rule: float = 1.0, whole: float = 1.0, words: float = 1.0,
          post: float = 1.0, ratio_label: bool = True):
    fit = K.low_fit(n)
    to = K.low_shot(c, n, box, crop, real=real)
    (ao, bo), (ai, bi) = fit["outer_edge"][:2], fit["inner_edge"][:2]
    (cx, cy), r = fit["ball"]["centre"], fit["ball"]["radius_px"]
    px, py = fit["point_under"]
    xo, xi = ao + bo * py, ai + bi * py
    wpx = xi - xo
    scale = (box[2] - box[0]) / (crop[2] - crop[0])
    if lines > 0.01:
        ys = np.linspace(crop[1], crop[3], 12)
        c.line([to((ao + bo * y, y)) for y in ys], fill=alpha(ACCENT, lines), width=3.0, round_caps=False)
        c.line([to((ai + bi * y, y)) for y in ys], fill=white(0.7 * lines), width=2.0, round_caps=False)
        c.dashed([to((px - 60, py)), to((xi + 60, py))], fill=white(0.75 * lines), width=2.0, dash=10, gap=7)
        c.circle(to((px, py)), 8.0, fill=alpha(YELLOW, lines), outline=alpha(INK, lines), width=2.0)
        c.circle(to((cx, cy)), r * scale, outline=white(0.6 * lines), width=2.0)
    y_row = to((px, py))[1]
    if width_ruler > 0.01:                      # the line's own width, stepped out from its outer edge to the spot
        k = width_ruler
        dimension(c, to((xo, py)), to((xi, py)), "ONE LINE WIDTH: 12 CM", SOFT, K.f_small, k, side=-1.0, lift=44.0,
                  ticks=18.0)
        steps = [xo - wpx, xo]
        a, b = to((xo - wpx, py)), to((xo, py))
        c.rect((a[0], y_row + 22, b[0], y_row + 40), fill=alpha(ACCENT, 0.85 * k))
        a2 = to((px, py))
        c.rect((a2[0], y_row + 22, a[0] - 3, y_row + 40), fill=alpha(ACCENT, 0.45 * k))
        ratio = (xo - px) / wpx
        if ratio_label:
            chip(K, c, ((a2[0] + b[0]) / 2, y_row + 72), f"{ratio:.2f} LINE WIDTHS = {ratio * 12:.1f} CM", ACCENT, k,
                 anchor="mm", face=K.f_label)
        del steps
    if ball_ruler > 0.01:                       # the ball's own radius, stepped out the same way
        k = ball_ruler
        a, b = to((xo - r, py)), to((xo, py))
        a2 = to((px, py))
        y = y_row + 118
        c.rect((a[0], y, b[0], y + 18), fill=alpha(YELLOW, 0.85 * k))
        c.rect((a2[0], y, a[0] - 3, y + 18), fill=alpha(YELLOW, 0.45 * k))
        ratio = (xo - px) / r
        chip(K, c, ((a2[0] + b[0]) / 2, y + 50), f"{ratio:.2f} BALL RADII: AT MOST {K.low_cap:.1f} CM", YELLOW, k,
             anchor="mm", face=K.f_label)
    if rule > 0.01:
        x11 = xo - THRESHOLD / 12.0 * wpx
        top, bottom = to((x11, py - 70)), to((x11, py + 6))
        c.dashed([top, bottom], fill=alpha(YELLOW, rule), width=3.0, dash=10, gap=6)
        note(K, c, (top[0], top[1] - 8), f"{THRESHOLD:.2f} CM PAST THE EDGE", rule, anchor="mb")
    if words > 0.01:
        note(K, c, (to((xi, py))[0] + 24, to((xi, py - 3.0 * r))[1]), "PITCH", words)
        note(K, c, (box[0] + 24, to((px, py - 3.0 * r))[1]), "OUT", words)
    if whole > 0.01:                            # the whole picture, with the upright post
        wx0, wy0, wx1, wy1 = THREE_WHOLE
        small = K.low_shot(c, n, THREE_WHOLE, (0.0, 0.0, 1188.0, 634.0), real=real, opacity=whole, credit=None)
        a, b = K.low["post"]
        c.line([small((a[0] + 6, a[1] - 14)), small((b[0] + 6, b[1] + 8))], fill=alpha(YELLOW, whole * post), width=2.4,
               round_caps=False)
        c.rect([*small((crop[0], crop[1])), *small((crop[2], crop[3]))], outline=white(0.9 * whole), width=1.6)
        chip(K, c, (wx1, wy1 + 14), "THE POST STANDS UPRIGHT", YELLOW, whole * post, anchor="rt")
    return to


# ---- 4: the push, and the ball's path to the line and back
def four(K: Drawing, c: Canvas, real: bool, n: int = FOUR_FRAME, upto: float = 400.0, path: float = 1.0, tags: float = 1.0,
         box=FILM_BOX, crossing: float = 1.0):
    real = real and K.footage
    if real:
        K.inset(c, n, box, real=True)
    else:
        K.inset(c, n, box, image=K.traced(n, tags=False).image, words=f"OUR DRAWING OF FRAME {n} · NO BROADCAST PICTURE")
    to = K.to_screen(n, box)
    if path > 0.01 and upto > n:
        trail = K.path(n, upto)
        pts = [to((p[0], p[1], 0.0)) for p in trail]
        c.line(pts, fill=(*INK, int(150 * path)), width=7.0)
        c.line(pts, fill=(*YELLOW, int(255 * path)), width=3.6)
        for frame in range(n, int(upto) + 1, 5):
            p = to((*K.ball(frame)[:2], 0.0))
            c.circle(p, 4.0, fill=alpha(YELLOW, path), outline=alpha(INK, path), width=1.2)
    if crossing > 0.01 and upto >= FURTHEST:
        p = to((*K.ball(FURTHEST)[:2], 0.0))
        c.circle(p, 13.0, outline=alpha(YELLOW, crossing), width=3.0)
        chip(K, c, (p[0] + 4, p[1] + 34), "FURTHEST OUT: FRAME 379", YELLOW, crossing, anchor="mt")
    if tags > 0.01:
        eight = to((*K.place("8", n), 2.0))
        chip(K, c, (eight[0] + 6, eight[1] - 16), "LAST TOUCH: LIVERPOOL'S 8", RED[0], tags, anchor="mb", face=K.f_label)
        feet = to((*K.place("27", n), 0.0))
        note(K, c, (feet[0] - 24, feet[1] + 22), "SUNDERLAND'S 27: NO TOUCH", tags * 0.95, anchor="rt")
    return to


def write_all(out: Path, K: Drawing) -> list[Path]:
    """Each still both ways, and a sheet of all eight, in `out`."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [("still1_lines", lambda c, real: one(K, c, real)),
            ("still2_ball", lambda c, real: two(K, c, real, ray=0.0)),
            ("still3_rulers", lambda c, real: three(K, c, real)),
            ("still4_push", lambda c, real: four(K, c, real))]
    paths, small = [], []
    for name, draw in jobs:
        for real, way in ((True, "broadcast"), (False, "traced")):
            c = Canvas(1920, 1080, background=DARK)
            draw(c, real)
            image = Image.fromarray(c.finish())
            path = out / f"{name}_{way}.jpg"
            image.save(path, quality=92)
            paths.append(path)
            small.append(image.resize((480, 270), Image.LANCZOS))
    sheet = Image.new("RGB", (480 * 4, 270 * 2), DARK)
    for index, image in enumerate(small):
        sheet.paste(image, ((index // 2) * 480, (index % 2) * 270))
    sheet.save(out / "compare.jpg", quality=90)
    paths.append(out / "compare.jpg")
    return paths


__all__ = ["one", "two", "three", "four", "write_all", "chip", "note", "BLUE", "SOFT"]
