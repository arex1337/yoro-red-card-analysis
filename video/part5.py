"""Part 5, how sure: what was measured and what was assumed, the race run 200,000 times, the odds in stride and
with a slide, the goalkeeper's margin turned around, and what the pictures cannot say."""
from __future__ import annotations

import math

import numpy as np

from engine import ramp
from kit import YELLOW, Chart, on, tint
from look_matchday import ACCENT, GOLD, INK, MUTE, RED, SOFT

CARD = (150.0, 96.0, 1770.0, 924.0)
COPIES = 44      # how many of the runs are drawn on the grass as faint figures


def beats(film):
    T, K, L, S = film.T, film.kit, film.look, film.story
    race, foul = S.race, S.foul
    result = K.state(S.touch)
    gap, cases, inputs = race["gap"], race["cases"], race["inputs"]
    speed0 = race["isak"]["speed"]
    speed_sd = math.hypot(race["isak"]["speed_error"], inputs["speed_sigma"])      # m/s, as every run draws it
    low, high = (float(value) * 3.6 for value in inputs["vmax"].split(","))
    window = race["touch_window"]
    (s0, s1), (d0, d1) = cases["stride"]["reach"], cases["slide"]["reach"]
    edges, counts = np.array(race["gap_histogram"]["edges"]), np.array(race["gap_histogram"]["counts"], dtype=float)
    delays, in_stride, sliding = (np.array(race["keeper_delay"][key]) for key in ("delay", "stride", "slide"))
    margin = cases["stride"]["margin"]

    # a handful of the runs, drawn where each leaves him: along his line to the ball, at that run's distance from it
    rng = np.random.default_rng(5)
    middles = (edges[:-1] + edges[1:]) / 2
    drawn = rng.choice(middles, size=COPIES, p=counts / counts.sum()) + rng.uniform(-0.025, 0.025, COPIES)
    along = (result.ball[:2] - result.ghost[:2]) / result.gap
    ends = result.ball[:2] - along * drawn[:, None]

    begin = T.parts[5][0]
    every, nobody = T.when("5.1", "Every number here"), T.when("5.1", "and nobody knows")
    once, times, ninety = T.at("5.2"), T.when("5.2", "I ran it 200,000"), T.when("5.2", "In 95 runs")
    stride_at, slide_at, toe = T.at("5.3"), T.when("5.3", "With a full-length slide"), T.when("5.3", "And a toe")
    around, beat, hesitated, fine = (T.at("5.4"), T.when("5.4", "Lammens beat"), T.when("5.4", "Had he hesitated"),
                                     T.when("5.4", "That is how fine"))
    three, rough = T.at("5.5"), T.when("5.5", "So these are")
    unknowns = [T.when("5.5", phrase) for phrase in ("Isak's real reach", "his true top speed", "and whether Lammens")]

    def backdrop():
        return K.backdrop("result", lambda: film.result(1.0)[0])

    def fact(c, index, tag, colour, heading, value, show):
        """One input of the model: whether it was measured or assumed, and how well it is known."""
        if show <= 0.01:
            return
        box = K.tile_box(index)
        x0, y0, x1, y1 = box
        sheet = K.sheet(c, box)
        L.panel(sheet, box, cut=18)
        sheet.rect((x0, y0, x1 - 18, y0 + 5), fill=(*colour, 255))
        sheet.spaced((x0 + 26, y0 + 46), tag, K.f_kicker, (*colour, 255), tracking=3.5)
        y = K.lines(sheet, (x0 + 26, y0 + 104), heading.upper(), K.f_mid, (255, 255, 255, 255), x1 - x0 - 48, 40.0)
        K.lines(sheet, (x0 + 26, y + 10), value, K.f_bold, (*colour, 255), x1 - x0 - 48, 36.0)
        c.stamp(sheet, show)

    # ---- what goes into the race, and the race run again and again
    steady = ((f"{speed0 * 3.6:.1f} km/h, give or take {speed_sd * 3.6:.1f}"),
              (f"To within {inputs['place_sigma'] * 100:.0f} cm and {inputs['ball_sigma'] * 100:.0f} cm"),
              (f"To within {window[1] - window[0]:.2f} s"),
              (f"{low:.0f} to {high:.0f} km/h"))
    facts = (("MEASURED", ACCENT, "His start speed", every), ("MEASURED", ACCENT, "His place, the ball's", every + 0.5),
             ("MEASURED", ACCENT, "The keeper's touch", every + 1.0), ("ASSUMED", YELLOW, "His top speed", nobody))

    def sure(t):
        running = ramp(t, times + 0.2, ninety - 0.6)
        shown = int(round(COPIES * running))
        band = on(t, ninety)

        def extra(c, v):
            for place in ends[:shown]:
                L.piece(c, v, place, RED, opacity=0.13)
            if band <= 0.01:
                return []
            side = np.array([along[1], -along[0]])
            if v.to(tuple(result.ghost[:2] + side))[1] < v.to(tuple(result.ghost[:2]))[1]:
                side = -side        # towards the camera, where the grass is empty
            a, b = (result.ball[:2] - along * gap[key] + side * 1.25 for key in ("high95", "low95"))
            return [L.measure(c, v, a, b, ACCENT, "95 RUNS IN 100", side=1.0, opacity=band, lift=48.0)]

        c, tops = film.result(1.0 - on(t, begin + 0.2, fade=0.6), extra=extra)
        K.readout(c, result, "PAUSED", who="WHAT-IF ISAK", last=True)
        tiles = 1.0 - on(t, ninety - 0.4)
        if 0.0 < running < 1.0:       # while the runs are made, each tile shows the value one run drew
            draw = np.random.default_rng(int(t * 9))
            values = (f"{(speed0 + draw.normal(0, speed_sd)) * 3.6:.1f} km/h",
                      f"{draw.normal(0, inputs['place_sigma']) * 100:+.0f} cm and {draw.normal(0, inputs['ball_sigma']) * 100:+.0f} cm",
                      f"{draw.uniform(*window) - foul:.3f} s after the contact", f"{draw.uniform(low, high):.1f} km/h")
        else:
            values = steady
        for index, (tag, colour, heading, moment) in enumerate(facts):
            fact(c, index, tag, colour, heading, values[index], on(t, moment) * tiles)
        k = on(t, once + 0.2)
        if k > 0.01:
            box = (1480.0, 36.0, 1864.0, 160.0)
            sheet = K.sheet(c, box)
            K.card(sheet, box, "RUNS OF THE RACE", corner="br")
            count = max(1, int(round(race["samples"] * running ** 3)))
            sheet.text((box[2] - 30, box[1] + 106), f"{count:,}", K.f_clock, (255, 255, 255, 255), anchor="rs")
            c.stamp(sheet, k)
        K.lower(c, f"{race['samples']:,} RUNS", f"{gap['low95']:.1f} to {gap['high95']:.1f} metres from the ball",
                "In 95 runs out of 100. Each faint figure is one run.", on(t, ninety + 0.2))
        return c.finish()

    # ---- the runs as a chart: how far from the ball he ends, against how far he can reach
    one_in = round(1.0 / cases["slide"]["isak_first"])
    rarely = int(round(1.0 / cases["stride"]["isak_first"] / 50.0) * 50)

    def spread(t):
        c = backdrop()
        box = CARD
        sheet = K.sheet(c, box)
        K.card(sheet, box, f"{race['samples']:,} RUNS OF THE RACE")
        sheet.text((box[0] + 32, box[1] + 138), "HOW CLOSE DOES HE GET?", K.f_title, (255, 255, 255, 255), anchor="ls")
        chart = Chart(sheet, (box[0] + 70, box[1] + 270, box[0] + 1010, box[3] - 140), (0.7, 3.1), (0.0, counts.max() * 1.1))
        x0, y0, x1, y1 = chart.box
        k1, k2 = on(t, stride_at + 0.2), on(t, slide_at)
        for (a, b), k, strength, name, lift in (((s0, s1), k1, 0.55, "A STRETCHED LEG", 16), ((d0, d1), k2, 0.28, "A FULL SLIDE", 50)):
            if k > 0.01:
                sheet.rect((chart.x(a), y0, chart.x(b), y1), fill=tint(RED[0], strength * k))
                sheet.text(((chart.x(a) + chart.x(b)) / 2, y0 - lift), name, K.f_small, tint(RED[2], k), anchor="ms")
        grow = ramp(t, stride_at - 0.4, stride_at + 0.5)
        for left, right, count in zip(edges[:-1], edges[1:], counts):
            if count <= 0 or left < 0.7 or right > 3.1:
                continue
            inside = gap["low95"] <= (left + right) / 2 <= gap["high95"]
            sheet.rect((chart.x(left) + 1.5, chart.y(count * grow), chart.x(right) - 1.5, y1), fill=tint((255, 255, 255), 0.9 if inside else 0.42))
        chart.grid((1.0, 1.5, 2.0, 2.5, 3.0), (), lambda v: f"{v:g} m", str, K.f_axis)
        x = chart.x(gap["median"])
        sheet.plate((x, y0 - 12), f"MIDDLE: {gap['median']:.1f} m", K.f_small, fill=(*INK, 255), back=(*ACCENT, 255), pad=(10, 6), anchor="mb", radius=5)
        sheet.text(((x0 + x1) / 2, y1 + 62), "ISAK'S DISTANCE FROM THE BALL WHEN THE GLOVES REACH IT", K.f_small, (*MUTE, 255), anchor="ms")
        xa, xb, yb = chart.x(gap["low95"]), chart.x(gap["high95"]), y1 + 92
        sheet.line([(xa, yb), (xb, yb)], fill=(*ACCENT, 255), width=2.4, round_caps=False)
        for x in (xa, xb):
            sheet.line([(x, yb - 9), (x, yb + 9)], fill=(*ACCENT, 255), width=2.4, round_caps=False)
        sheet.text(((xa + xb) / 2, yb + 30), f"95 RUNS IN 100: {gap['low95']:.1f} TO {gap['high95']:.1f} m", K.f_small, (*ACCENT, 255), anchor="ms")
        # the two answers, and what a touch is worth
        xr, y = box[0] + 1080, box[1] + 300
        if k1 > 0.01:
            sheet.spaced((xr, y), "IN STRIDE", K.f_kicker, tint(RED[2], k1), tracking=3.5)
            sheet.text((xr - 2, y + 76), "ALMOST NEVER", K.f_title, tint((255, 255, 255), k1), anchor="ls")
            sheet.text((xr, y + 118), f"A foot to the ball first in about 1 run in {rarely}.", K.f_note, tint(SOFT, k1), anchor="ls")
        y += 196
        if k2 > 0.01:
            sheet.spaced((xr, y), "WITH A FULL SLIDE", K.f_kicker, tint(RED[2], k2), tracking=3.5)
            sheet.text((xr - 2, y + 76), f"ABOUT 1 RUN IN {one_in}", K.f_title, tint((255, 255, 255), k2), anchor="ls")
            for index in range(one_in):
                lit = index == 0
                sheet.circle((xr + 11 + index * 30, y + 112), 10, fill=tint(RED[2] if lit else (255, 255, 255), k2 * (1.0 if lit else 0.24)))
        y += 186
        k3 = on(t, toe)
        if k3 > 0.01:
            sheet.rect((xr, y - 26, xr + 6, y + 44), fill=tint(ACCENT, k3))
            K.lines(sheet, (xr + 26, y), "And a toe on the ball is not control of it.", K.f_bold, tint((255, 255, 255), k3), 440, 40.0)
        c.stamp(sheet, 1.0)
        return c.finish()

    # ---- turned around: how much later would the goalkeeper have had to be?
    later = 0.30
    share = float(np.interp(later, delays, in_stride))

    def delay(t):
        c = backdrop()
        box = CARD
        sheet = K.sheet(c, box)
        K.card(sheet, box, "NOW TURN IT AROUND")
        sheet.text((box[0] + 32, box[1] + 138), "WHAT IF LAMMENS HAD BEEN LATER?", K.f_title, (255, 255, 255, 255), anchor="ls")
        chart = Chart(sheet, (box[0] + 130, box[1] + 290, box[0] + 1000, box[3] - 130), (0.0, 0.4), (0.0, 1.0))
        chart.grid((0.0, 0.1, 0.2, 0.3, 0.4), (0.0, 0.25, 0.5, 0.75, 1.0), lambda v: "AS IT WAS" if v == 0 else f"{v:.1f} s LATER",
                   lambda v: f"{v * 100:.0f}%", K.f_axis)
        x0, y0, x1, y1 = chart.box
        sheet.text((x0 - 74, y0 - 36), "RUNS IN WHICH ISAK GETS A FOOT TO THE BALL FIRST", K.f_small, (*MUTE, 255), anchor="ls")
        sheet.text(((x0 + x1) / 2, y1 + 66), "HOW MUCH LATER THE GOALKEEPER'S GLOVES REACH THE BALL", K.f_small, (*MUTE, 255), anchor="ms")
        keep = delays >= -1e-9
        upto = ramp(t, around + 0.3, around + 1.7)
        for curve, colour, width in ((sliding, tint(RED[2], 0.42), 3.5), (in_stride, (*RED[2], 255), 5.0)):
            points = [chart.at(a, b) for a, b in zip(delays[keep], curve[keep])]
            sheet.line(points[:max(2, int(round(len(points) * upto)))], fill=colour, width=width)
        named = on(t, around + 1.7)
        if named > 0.01:
            a, b = chart.at(0.105, float(np.interp(0.105, delays, sliding)))
            sheet.text((a - 12, b - 8), "WITH A SLIDE", K.f_small, tint(RED[2], 0.6 * named), anchor="rs")
            a, b = chart.at(0.345, float(np.interp(0.345, delays, in_stride)))
            sheet.text((a + 14, b + 16), "IN STRIDE", K.f_small, tint(RED[2], named), anchor="lt")
        k1, k2 = on(t, beat), on(t, hesitated)
        if k1 > 0.01:       # his margin: the delay at which a striding Isak is first in half the runs
            even = margin["median"]
            p = chart.at(even, float(np.interp(even, delays, in_stride)))
            sheet.dashed([(p[0], y1), p], fill=tint(GOLD[0], k1), width=2.0, dash=6, gap=6)
            sheet.circle(p, 9, fill=tint(GOLD[0], k1), outline=(*INK, 255), width=2.0)
            sheet.plate((p[0] + 16, p[1] + 12), f"HIS MARGIN: {even:.2f} s", K.f_label, fill=tint(INK, k1), back=tint(GOLD[0], k1), pad=(12, 7),
                        anchor="lt", radius=6)
        if k2 > 0.01:
            at = margin["median"] + (later - margin["median"]) * ramp(t, hesitated, hesitated + 0.9)
            p = chart.at(at, float(np.interp(at, delays, in_stride)))
            sheet.dashed([(p[0], y1), p], fill=tint((255, 255, 255), k2), width=2.0, dash=6, gap=6)
            sheet.circle(p, 9, fill=tint((255, 255, 255), k2), outline=(*INK, 255), width=2.0)
            k = on(t, hesitated + 0.9)
            if k > 0.01:
                sheet.plate((p[0] - 16, p[1] - 12), f"{later:.2f} s LATER: ISAK FIRST IN {share * 100:.0f}%", K.f_label, fill=tint(INK, k),
                            back=tint((255, 255, 255), k), pad=(12, 7), anchor="rb", radius=6)
        xr, y = box[0] + 1090, box[1] + 310
        if k1 > 0.01:
            sheet.spaced((xr, y), "LAMMENS' MARGIN", K.f_kicker, tint(GOLD[0], k1), tracking=3.5)
            sheet.text((xr - 3, y + 104), f"{margin['median']:.2f} s", K.f_head, tint((255, 255, 255), k1), anchor="ls")
            sheet.text((xr, y + 146), "Over a striding Isak, in the middle run.", K.f_note, tint(SOFT, k1), anchor="ls")
            sheet.text((xr, y + 176), f"95 runs in 100: {margin['low95']:.2f} to {margin['high95']:.2f} s.", K.f_note, tint(SOFT, k1), anchor="ls")
        y += 250
        k = on(t, hesitated + 0.9)
        if k > 0.01:
            sheet.spaced((xr, y), "THREE TENTHS LATER", K.f_kicker, tint(RED[2], k), tracking=3.5)
            sheet.text((xr - 2, y + 76), "ISAK FIRST,", K.f_title, tint((255, 255, 255), k), anchor="ls")
            sheet.text((xr - 2, y + 146), "3 TIMES OUT OF 4", K.f_title, tint((255, 255, 255), k), anchor="ls")
        k = on(t, fine)
        if k > 0.01:
            sheet.rect((xr, y + 178, xr + 6, y + 218), fill=tint(ACCENT, k))
            sheet.text((xr + 26, y + 208), "That is how fine it is.", K.f_bold, tint((255, 255, 255), k), anchor="ls")
        c.stamp(sheet, 1.0)
        return c.finish()

    # ---- what the pictures cannot say
    rows = (("ISAK'S REAL REACH", "No body measurements. The two ranges are assumptions."),
            ("HIS TRUE TOP SPEED", f"No official figure found. The {low:.0f} to {high:.0f} km/h is assumed."),
            ("WHAT LAMMENS WOULD HAVE DONE", "Taken as filmed. With Isak on his feet, he might have acted differently."))

    def unknown(t):
        c = backdrop()
        box = (250.0, 150.0, 1670.0, 880.0)
        sheet = K.sheet(c, box)
        K.card(sheet, box, "NOT MEASURABLE FROM THE PICTURES")
        sheet.text((box[0] + 32, box[1] + 138), "THREE THINGS I CANNOT MEASURE", K.f_title, (255, 255, 255, 255), anchor="ls")
        y = box[1] + 236
        for index, ((name, note), moment) in enumerate(zip(rows, unknowns)):
            k = on(t, moment)
            if k > 0.01:
                sheet.text((box[0] + 40, y + 22), str(index + 1), K.f_big, tint(ACCENT, k), anchor="ls")
                sheet.text((box[0] + 96, y), name, K.f_mid, tint((255, 255, 255), k), anchor="ls")
                sheet.text((box[0] + 96, y + 42), note, K.f_body, tint(SOFT, k), anchor="ls")
            y += 124
        k = on(t, rough)
        if k > 0.01:
            sheet.line([(box[0] + 40, y - 36), (box[2] - 40, y - 36)], fill=tint((255, 255, 255), 0.22 * k), width=1.4, round_caps=False)
            sheet.text((box[0] + 38, y + 50), "ROUGH ODDS, NOT DECIMALS", K.f_title, tint(ACCENT, k), anchor="ls")
        c.stamp(sheet, on(t, three - 0.2))
        return c.finish()

    return [(begin, sure, 0.5), (stride_at - 0.5, spread, 0.5), (around - 0.4, delay, 0.5), (three - 0.4, unknown, 0.5)]
