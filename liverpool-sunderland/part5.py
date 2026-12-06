"""Part 5, how sure: the ball in the main camera's pixels, with the points a fit uses round it and along the line;
the error item by item against the margin; and the grass: how far the ball would have had to sink for either camera's
figure to have it in, and how the two together measure the depth."""
from __future__ import annotations

import numpy as np

from engine import Canvas
from kit import Chart, tint
from lvs import cards, stills
from lvs.cards import Side, dimension, edge_lines, side_view
from lvs.drawing import ACCENT, BLUE, DARK, FURTHEST, INK, MUTE, SOFT, THRESHOLD, YELLOW, on
from lvs.stills import TWO_BOX, chip, note

ERRORS = (("FRAME TO FRAME", 0.5), ("THE OUTLINE'S SIZE", 0.5), ("WHERE AN EDGE IS SET", 0.3), ("THE LINE'S EDGE", 0.3),
          ("THE CAMERA", 0.3))
TOGETHER, MARGIN = 0.9, 4.2
ERROR_BOX = (110.0, 150.0, 1810.0, 860.0)
DEPTH_BOX = (0.0, 0.0, 930.0, 1008.0)
DEPTH_SIDE = Side(edge_x=540.0, ground_y=640.0, scale=12.0)   # the edge clear of the strap, the ball inside the box
DEPTH_CHART = (960.0, 120.0, 1856.0, 880.0)
MAIN_SLOPE, LOW_SLOPE = 2.1, 1.2                  # cm less past the edge for each cm the ball sat lower
AGREE, AGREE_ERROR = -1.0, 1.3                     # cm sunk where the two cameras agree (negative: above the tips)
WIDTH = 56.0                                       # main-camera pixels across the enlarged picture
LOW = BLUE[2]


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin, pixels = T.parts[5][0], T.at("5.2")
    margin_px, dozens = T.when("5.2", "and the margin is about"), T.when("5.2", "A fit can still beat")
    told, margin_at, four = T.when("5.2", "All told"), T.when("5.2", "and the margin, 4.2"), T.when("5.2", "is more than four")
    grass, assume = T.at("5.3"), T.when("5.3", "Both cameras' figures")
    sunk, per_cm = T.when("5.3", "Had it sunk lower"), T.when("5.3", "by 2.1 centimetres")
    stayed, other = T.when("5.3", "To have stayed in"), T.when("5.3", "and more than 4")
    together, same = T.at("5.4"), T.when("5.4", "If both pictures")
    b = K.balls[FURTHEST]
    low_past = K.low_past

    # ---- 1: the ball in pixels
    def grid(t):
        c = Canvas(*K.size, background=DARK)
        to = stills.two(K, c, K.footage, width=WIDTH, grid=on(t, begin + 0.4), edge=1.0, rule=0.0, outline=on(t, dozens),
                        ray=on(t, dozens), rim=0.0, words=0.0, at=(0.5, 0.45))
        px, py = b["px"]
        r = b["model_r_px"]
        k = on(t, pixels)
        if k > 0.01:
            dimension(c, to((px - r, py - r - 1.5)), to((px + r, py - r - 1.5)), f"ABOUT {2 * r:.0f} PX ACROSS", YELLOW,
                      K.f_label, k, side=-1.0, lift=34.0)
            cell = (round(px) + 7, round(py) + 2)
            a, z = to((cell[0] - 0.5, cell[1] - 0.5)), to((cell[0] + 0.5, cell[1] + 0.5))
            c.rect((a[0], a[1], z[0], z[1]), outline=(*YELLOW, int(255 * k)), width=3.0)
            chip(K, c, (z[0] + 18.0, (a[1] + z[1]) / 2), f"1 PX DOWN THE PICTURE = {b['cm_per_px_down']:.1f} CM", YELLOW, k,
                 face=K.f_label)
        k = on(t, margin_px)
        note(K, c, (TWO_BOX[0] + 24.0, TWO_BOX[1] + 24.0), "THE MARGIN: ABOUT 1.5 PX", k, anchor="lt")
        k = on(t, dozens + 0.4)
        if k > 0.01:
            edge_pts, _ = edge_lines(K, FURTHEST, to)
            inside = [p for p in edge_pts if TWO_BOX[0] + 10 < p[0] < TWO_BOX[2] - 10 and TWO_BOX[1] + 10 < p[1] < TWO_BOX[3] - 10]
            if len(inside) > 1:
                ends = np.array([inside[0], inside[-1]])
                for u in np.linspace(0.0, 1.0, 22):
                    p = ends[0] + (ends[1] - ends[0]) * u
                    c.circle(p, 5.0, fill=(*ACCENT, int(255 * k)), outline=(*INK, int(255 * k)), width=1.2)
            chip(K, c, ((TWO_BOX[0] + TWO_BOX[2]) / 2, TWO_BOX[3] - 70.0),
                 "52 POINTS ROUND THE BALL AND 22 ACROSS THE LINE, IN EVERY FRAME", ACCENT, k, anchor="mm", face=K.f_label)
        first, second = "HOW SURE?", "FRAME 379 IN THE MAIN CAMERA'S PIXELS"     # top right: the credit has the corner below
        wide = max(c.text_width(first, K.f_row), c.text_width(second, K.f_small)) + 56.0
        K.strap(c, first, second, on(t, begin + 0.1), xy=(TWO_BOX[2] - 16.0 - wide, TWO_BOX[1] + 16.0))
        return c.finish()

    # ---- 2: the error against the margin
    def errors(t):
        c = cut.dark()
        x0, y0, x1, y1 = ERROR_BOX
        sheet = K.sheet(c, ERROR_BOX)
        K.card(sheet, ERROR_BOX, "THE ERROR, ITEM BY ITEM (ONE STANDARD DEVIATION)")
        mid, unit = x0 + 600.0, 220.0
        for index, (words, value) in enumerate(ERRORS + (("TOGETHER", TOGETHER),)):
            last = index == len(ERRORS)
            k = on(t, told + 0.25 * index + (0.6 if last else 0.0))
            y = y0 + 150.0 + index * 78.0 + (50.0 if last else 0.0)
            colour = YELLOW if last else SOFT
            sheet.text((x0 + 40.0, y), words, K.f_bold if not last else K.f_mid, tint((255, 255, 255), k), anchor="ls")
            sheet.line([(mid - value * unit, y - 10.0), (mid + value * unit, y - 10.0)], fill=tint(colour, k), width=8.0)
            sheet.text((x0 + 960.0, y), f"±{value:.1f} CM", K.f_mid if last else K.f_bold, tint(colour, k), anchor="rs")
            if last:
                sheet.line([(x0 + 40.0, y - 62.0), (x0 + 960.0, y - 62.0)], fill=tint((255, 255, 255), 0.3 * k), width=1.5)
        k = on(t, margin_at)
        if k > 0.01:                       # the margin on a scale with zero (the ball's edge on the line's edge)
            ch = Chart(sheet, (x0 + 1050.0, y0 + 200.0, x1 - 60.0, y0 + 420.0), (-1.0, 6.0), (0.0, 1.0))
            base = ch.y(0.3)
            sheet.line([(ch.x(-1.0), base), (ch.x(6.0), base)], fill=tint((255, 255, 255), 0.6 * k), width=2.0)
            for value in range(0, 7):
                sheet.line([(ch.x(value), base - 6.0), (ch.x(value), base + 6.0)], fill=tint((255, 255, 255), 0.6 * k), width=2.0)
                sheet.text((ch.x(value), base + 32.0), f"{value}", K.f_axis, tint(MUTE, k), anchor="ma")
            sheet.text((ch.x(6.0), base + 66.0), "CM", K.f_axis, tint(MUTE, k), anchor="ra")
            sheet.line([(ch.x(0.0), base - 120.0), (ch.x(0.0), base + 6.0)], fill=tint(SOFT, k), width=2.0)
            sheet.text((ch.x(0.0) + 8.0, base - 104.0), "0: THE BALL'S EDGE", K.f_small, tint(SOFT, k), anchor="ls")
            sheet.text((ch.x(0.0) + 8.0, base - 80.0), "ON THE LINE'S EDGE", K.f_small, tint(SOFT, k), anchor="ls")
            y = base - 34.0
            sheet.line([(ch.x(MARGIN - TOGETHER), y), (ch.x(MARGIN + TOGETHER), y)], fill=tint(YELLOW, k), width=4.0)
            for end in (MARGIN - TOGETHER, MARGIN + TOGETHER):
                sheet.line([(ch.x(end), y - 12.0), (ch.x(end), y + 12.0)], fill=tint(YELLOW, k), width=4.0)
            sheet.circle((ch.x(MARGIN), y), 11.0, fill=tint(YELLOW, k), outline=(*INK, 255), width=2.0)
            sheet.text((ch.x(MARGIN), y - 40.0), f"THE MARGIN: {MARGIN:.1f} ± {TOGETHER:.1f} CM", K.f_label, tint(YELLOW, k),
                       anchor="ms")
        k = on(t, four)
        if k > 0.01:
            sheet.plate((x1 - 60.0, y0 + 600.0), "MORE THAN FOUR TIMES THE ERROR", K.f_label, fill=tint(INK, k),
                        back=tint(YELLOW, k), pad=(14, 9), anchor="rm", radius=6)
        c.stamp(sheet, on(t, told - 0.15))
        return c.finish()

    # ---- 3: the grass
    def sink_at(t: float) -> float:
        times = [sunk - 0.2, sunk + 1.5, stayed, stayed + 1.2, other, other + 1.2, together, together + 1.2]
        return float(np.interp(t, times, [0.0, 1.0, 1.0, 2.0, 2.0, 4.3, 4.3, 0.0]))

    def depth(t):
        c = Canvas(*K.size, background=DARK)
        s = sink_at(t)
        S = DEPTH_SIDE
        side_view(K, c, S, DEPTH_BOX, K.past - MAIN_SLOPE * s, radius=11.0, sink=s, edge=1.0, words=1.0)
        if s > 0.05:
            x = S.to(K.past - MAIN_SLOPE * s - 11.0 - 6.0)[0]
            dimension(c, (x, S.to(0, 0.0)[1]), (x, S.to(0, -s)[1]), f"{s:.1f} CM DOWN", SOFT, K.f_label, 1.0, side=-1.0,
                      lift=-70.0, ticks=10.0)
        K.strap(c, "IF THE BALL HAD SAT LOWER", "THE MAIN CAMERA'S FIGURE, CORRECTED", on(t, sunk - 0.3), xy=(56.0, 150.0))
        note(K, c, (56.0, 270.0), "THE FIGURES ASSUME THE GRASS TIPS, LEVEL WITH THE PAINT", on(t, assume, sunk), anchor="lt")
        chart(c, t, s)
        return c.finish()

    def chart(c: Canvas, t: float, s: float):
        x0, y0, x1, y1 = DEPTH_CHART
        sheet = K.sheet(c, DEPTH_CHART)
        K.card(sheet, DEPTH_CHART, "CM PAST THE OUTER EDGE, IF THE BALL SAT LOWER")
        ch = Chart(sheet, (x0 + 100.0, y0 + 110.0, x1 - 40.0, y1 - 110.0), (-3.0, 5.0), (0.0, 24.0))
        ch.grid(range(-3, 6), (0, 5, 10, 15, 20), lambda v: f"{v}", lambda v: f"{v}", K.f_axis)
        sheet.text((ch.box[2], ch.box[3] + 66.0), "CM BELOW THE GRASS TIPS (LESS THAN 0: ABOVE THEM)", K.f_small, tint(MUTE, 1.0),
                   anchor="rs")
        sheet.line([(ch.x(0.0), ch.box[1]), (ch.x(0.0), ch.box[3])], fill=tint((255, 255, 255), 0.3), width=1.5)
        sheet.dashed([ch.at(-3.0, THRESHOLD), ch.at(5.0, THRESHOLD)], fill=tint(YELLOW, 1.0), width=2.6, dash=12, gap=8)
        sheet.text((ch.box[0] + 8.0, ch.y(THRESHOLD) + 26.0), "11.14: BELOW THIS, IN", K.f_small, tint(YELLOW, 1.0), anchor="ls")
        lines = ((K.past, MAIN_SLOPE, ACCENT, "MAIN CAMERA", 1.96), (low_past, LOW_SLOPE, LOW, "LOW CAMERA", 4.26))
        k_slope = on(t, per_cm)
        for start, slope, colour, name, cross in lines:
            sheet.line([ch.at(-3.0, start + 3.0 * slope), ch.at(5.0, start - 5.0 * slope)], fill=tint(colour, 1.0), width=3.2)
            p = ch.at(min(s, 5.0), start - slope * s)
            sheet.circle(p, 8.0, fill=tint(colour, 1.0), outline=(*INK, 255), width=2.0)
        for row, (start, slope, colour, name, cross) in enumerate(lines):   # the key, where neither line goes
            x, y = ch.x(0.55), ch.y(22.0) + 40.0 * row
            sheet.line([(x, y - 8.0), (x + 30.0, y - 8.0)], fill=tint(colour, 1.0), width=3.2)
            sheet.circle((x + 15.0, y - 8.0), 5.0, fill=tint(colour, 1.0))
            sheet.text((x + 42.0, y), name, K.f_small, tint(SOFT, 1.0), anchor="ls")
            if k_slope > 0.01:
                sheet.text((x + 42.0 + sheet.text_width(name, K.f_small), y), f": {slope:.1f} CM LESS PER CM", K.f_small,
                           tint(SOFT, k_slope), anchor="ls")
        for (start, slope, colour, name, cross), at in zip(lines, (stayed + 0.6, other + 0.6)):
            k = on(t, at)
            if k > 0.01:
                p = ch.at(cross, THRESHOLD)
                sheet.circle(p, 12.0, outline=tint(colour, k), width=3.0)
                sheet.plate((p[0], p[1] + 44.0), f"{cross:.1f} CM DOWN", K.f_small, fill=tint(INK, k), back=tint(colour, k),
                            pad=(10, 6), anchor="mm", radius=5)
        k = on(t, same)
        if k > 0.01:
            a, z = ch.x(AGREE - AGREE_ERROR), ch.x(AGREE + AGREE_ERROR)
            sheet.rect((a, ch.box[3] - 16.0, z, ch.box[3] - 4.0), fill=tint(SOFT, k))
            sheet.plate(((a + z) / 2, ch.y(2.5)), f"THEY AGREE: {-AGREE:.1f} ± {AGREE_ERROR:.1f} CM ABOVE THE TIPS",
                        K.f_small, fill=tint(INK, k), back=tint(SOFT, k), pad=(10, 6), anchor="lm", radius=5)
        c.stamp(sheet, on(t, grass))

    return [(begin, grid, 0.45), (told - 0.3, errors, 0.45), (grass - 0.25, depth, 0.45)]
