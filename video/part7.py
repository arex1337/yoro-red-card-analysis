"""Part 7, check my working: the fault an independent check found in the first run, what is public, and the
question handed to the viewer."""
from __future__ import annotations

import json

import numpy as np

from engine import mix, ramp
from kit import CARD, YELLOW, Chart, on, tint
from look_matchday import ACCENT, INK, MUTE, RED, SOFT

BOX = (150.0, 96.0, 1770.0, 924.0)
WINDOW = 0.30      # seconds of positions a speed is read from, as scripts/player_speed.py has it


def beats(film):
    T, K, L, S = film.T, film.kit, film.look, film.story
    race, foul = S.race, S.foul
    earlier = json.loads((film.data / "results" / "race_first_run.json").read_text(encoding="utf-8"))
    frames = json.loads((film.data / "tracks" / "isak_two_camera.json").read_text(encoding="utf-8"))["frames"]
    rows = np.array(sorted((float(row["t"]), row["pos"][0], row["pos"][1]) for row in frames.values() if "pos" in row))
    start, heading, speed = np.array(race["isak"]["pos"]), np.array(race["isak"]["heading"]), race["isak"]["speed"]
    since = rows[:, 0] - foul
    ahead = ((rows[:, 1:3] - start) @ heading - since * speed) * 100.0    # cm ahead of a steady run at the corrected speed
    shown = np.flatnonzero((since >= -0.36) & (since <= 0.19))
    jumped = ahead[(since > 1e-9) & (since <= 0.11)]
    cases = race["cases"]

    def read(a: float, b: float):
        """His speed from the positions between a and b seconds from the contact, as scripts/player_speed.py reads it:
        which positions, the speed in m/s, and the straight line through the same positions on the chart."""
        inside = (since >= a - 1e-9) & (since <= b + 1e-9)
        if inside.sum() < 4:
            return inside, None, None
        vx, vy = (np.polyfit(rows[inside, 0], rows[inside, column], 1)[0] for column in (1, 2))
        return inside, float(np.hypot(vx, vy)), np.polyfit(since[inside], ahead[inside], 1)

    assert abs(read(-WINDOW / 2, WINDOW / 2)[1] - earlier["isak"]["speed"]) < 1e-6, "the first run's window is not reproduced"
    assert abs(read(-WINDOW, 0.0)[1] - speed) < 1e-6, "the corrected window is not reproduced"

    begin = T.parts[7][0]
    mine, instead, check, after, fixing, checking = (T.when("7.1", phrase) for phrase in (
        "My first answer", "not 1.9", "An independent check", "from after the contact", "Fixing that", "That is what checking"))
    public = T.at("7.2")
    named = [T.when("7.2", phrase) for phrase in ("the positions", "the code", "and the method")]
    link, mistake = T.when("7.2", "The link is"), T.when("7.2", "If you find")
    last, asked = T.at("7.3"), T.when("7.3", "red or yellow")

    def backdrop():
        return K.backdrop("result", lambda: film.result(1.0)[0])

    # ---- the first answer, and the fault in it
    def correction(t):
        c = backdrop()
        box = BOX
        sheet = K.sheet(c, box)
        K.card(sheet, box, "ONE LAST THING")
        sheet.text((box[0] + 32, box[1] + 138), "WHAT CHECKING CHANGED", K.f_title, (255, 255, 255, 255), anchor="ls")
        white = (255, 255, 255)
        # the two answers
        x, y = box[0] + 40, box[1] + 262
        k1, k2 = on(t, mine), on(t, instead)
        if k1 > 0.01:
            words = f"{earlier['gap']['median']:.1f} m"
            sheet.spaced((x, y), "FIRST ANSWER", K.f_kicker, tint(MUTE, k1), tracking=3.5)
            sheet.text((x - 3, y + 108), words, K.f_head, tint(white, k1 * (1.0 - 0.5 * k2)), anchor="ls")
            if k2 > 0.01:
                far = x + (sheet.text_width(words, K.f_head) + 8) * ramp(t, instead, instead + 0.35)
                sheet.line([(x - 8, y + 72), (far, y + 72)], fill=(*CARD, 255), width=7.0, round_caps=False)
            k = on(t, check + 0.6)
            sheet.text((x, y + 150), f"Start speed {earlier['isak']['speed'] * 3.6:.1f} km/h", K.f_body, tint(SOFT, k * (1.0 - 0.4 * k2)), anchor="ls")
        y += 250
        if k2 > 0.01:
            sheet.spaced((x, y), "AFTER THE CHECK", K.f_kicker, tint(ACCENT, k2), tracking=3.5)
            sheet.text((x - 3, y + 108), f"{race['gap']['median']:.1f} m", K.f_head, tint(white, k2), anchor="ls")
            sheet.text((x, y + 150), f"Start speed {speed * 3.6:.1f} km/h", K.f_body, tint(SOFT, on(t, fixing + 1.0)), anchor="ls")
        # his measured place around the contact, and which of it the speed was read from
        k = on(t, check)
        if k > 0.01:
            chart = Chart(sheet, (box[0] + 660, box[1] + 262, box[2] - 70, box[3] - 196), (-0.36, 0.19), (-7.0, 13.0))
            x0, y0, x1, y1 = chart.box
            sheet.text((x0, y0 - 34), f"ISAK'S MEASURED PLACE, AGAINST A STEADY RUN AT {speed * 3.6:.1f} km/h", K.f_label, tint(SOFT, k), anchor="ls")
            late = on(t, after)
            if late > 0.01:
                sheet.rect((chart.x(0.0), y0, x1, y1), fill=tint(RED[0], 0.34 * late))
                sheet.text(((chart.x(0.0) + x1) / 2, y1 - 20), "THE TWO PLAYERS OVERLAP", K.f_small, tint(RED[2], late), anchor="ms")
            chart.grid((-0.3, -0.2, -0.1, 0.0, 0.1), (-5.0, 0.0, 5.0, 10.0),
                       lambda v: "THE CONTACT" if abs(v) < 1e-9 else (f"{abs(v):.1f} s BEFORE" if v < 0 else f"{v:.1f} s AFTER"),
                       lambda v: "0" if abs(v) < 1e-9 else (f"+{v:g} cm" if v > 0 else f"–{abs(v):g} cm"), K.f_axis, opacity=k)
            sheet.line([(chart.x(0.0), y0), (chart.x(0.0), y1)], fill=tint(white, 0.7 * k), width=2.2, round_caps=False)
            slide = ramp(t, fixing, fixing + 1.0)
            a, b = -WINDOW / 2 - slide * WINDOW / 2, WINDOW / 2 - slide * WINDOW / 2
            inside, read_speed, fit = read(a, b)
            colour = mix(RED[2], ACCENT, slide)
            if fit is not None:
                sheet.line([chart.at(a, float(np.polyval(fit, a))), chart.at(b, float(np.polyval(fit, b)))], fill=tint(colour, k), width=4.0)
            for rank, index in enumerate(shown):
                pop = on(t, check + 0.25 + rank * 0.06, fade=0.2)
                if pop <= 0.01:
                    continue
                strong = 1.0 if inside[index] else 0.32
                dot = mix(white, RED[2], late) if since[index] > 1e-9 else white
                sheet.circle(chart.at(since[index], ahead[index]), 9.0 * pop, fill=tint(dot, strong * k), outline=(*INK, 255), width=2.0)
            if late > 0.01:
                sheet.plate((chart.x(0.0) - 16, chart.y(float(jumped.mean()))), f"A JUMP OF {jumped.min():.0f} TO {jumped.max():.0f} cm", K.f_label,
                            fill=tint(white, late), back=tint(RED[0], late), pad=(13, 8), anchor="rm", radius=6)
            xa, xb, yb = chart.x(a), chart.x(b), y1 + 74
            sheet.line([(xa, yb), (xb, yb)], fill=tint(colour, k), width=2.6, round_caps=False)
            for end_x in (xa, xb):
                sheet.line([(end_x, yb - 10), (end_x, yb + 10)], fill=tint(colour, k), width=2.6, round_caps=False)
            steady = min(1.0, max(0.0, 1.0 - slide * 6.0, (slide - 0.85) / 0.15))     # no figure while the window is on its way
            if read_speed is not None and steady > 0.01:
                sheet.text(((xa + xb) / 2, yb + 38), f"HIS SPEED, READ FROM THESE: {read_speed * 3.6:.1f} km/h", K.f_label,
                           tint(colour, k * steady), anchor="ms")
        k = on(t, checking)
        if k > 0.01:
            sheet.text((box[0] + 40, box[3] - 36), "The check found three smaller faults too. All four are listed with the code.", K.f_note, tint(SOFT, k),
                       anchor="ls")
        c.stamp(sheet, on(t, begin + 0.2))
        return c.finish()

    # ---- what is public
    public_rows = (("THE POSITIONS", "The ball and three players, 50 times a second."),
                   ("THE CODE", "Every step of the measuring, and the race model."),
                   ("THE METHOD", "Each figure, and what was assumed."))

    def workings(t):
        c = backdrop()
        box = (230.0, 170.0, 1690.0, 850.0)
        sheet = K.sheet(c, box)
        K.card(sheet, box, "CHECK MY WORKING")
        sheet.text((box[0] + 32, box[1] + 138), "EVERYTHING IS PUBLIC", K.f_title, (255, 255, 255, 255), anchor="ls")
        for index, ((name, note), moment) in enumerate(zip(public_rows, named)):
            k = on(t, moment)
            if k <= 0.01:
                continue
            x, y = box[0] + 40 + index * 470.0, box[1] + 250
            sheet.rect((x, y - 44, x + 60, y - 39), fill=tint(ACCENT, k))
            sheet.text((x - 2, y + 26), name, K.f_big, tint((255, 255, 255), k), anchor="ls")
            K.lines(sheet, (x, y + 76), note, K.f_body, tint(SOFT, k), 400.0, 40.0)
        y = box[1] + 470
        k = on(t, link)
        if k > 0.01:
            sheet.line([(box[0] + 40, y), (box[2] - 40, y)], fill=tint((255, 255, 255), 0.22 * k), width=1.4, round_caps=False)
            sheet.text((box[0] + 38, y + 92), "THE LINK IS IN THE DESCRIPTION", K.f_title, tint(ACCENT, k), anchor="ls")
        k = on(t, mistake)
        if k > 0.01:
            sheet.text((box[0] + 40, y + 150), "Found a mistake? Tell me, and I will fix it.", K.f_sub, tint((255, 255, 255), k), anchor="ls")
        c.stamp(sheet, on(t, public - 0.2))
        return c.finish()

    # ---- the question, with the numbers beside it
    figures = ((f"{race['gap']['median']:.1f} m", "from the ball when the goalkeeper's gloves reach it"),
               (f"{cases['stride']['margin']['median']:.2f} s", "is Lammens' margin over a striding Isak"),
               (f"1 in {round(1.0 / cases['slide']['isak_first'])}", "runs in which a full slide gets a foot there first"))

    def question(t):
        c = backdrop()
        a = int(255 * on(t, last + 0.2))
        c.spaced((960, 150), "THE NUMBERS", K.f_label, (*ACCENT, a), tracking=7.0, anchor="m")
        for index, (figure, note) in enumerate(figures):
            show = on(t, last + 0.5 + index * 0.9)
            if show <= 0.01:
                continue
            x0 = 96.0 + index * 584.0
            box = (x0, 190.0, x0 + 560.0, 440.0)
            sheet = K.sheet(c, box)
            L.panel(sheet, box, cut=20)
            sheet.rect((x0, box[1], box[2] - 20, box[1] + 5), fill=(*ACCENT, 255))
            sheet.text((x0 + 30, box[1] + 124), figure, K.f_head, (255, 255, 255, 255), anchor="ls")
            K.lines(sheet, (x0 + 34, box[1] + 174), note, K.f_body, (*SOFT, 255), 500.0, 38.0)
            c.stamp(sheet, show)
        k = on(t, asked - 0.1, fade=0.4)
        if k > 0.01:
            alpha = int(255 * k)
            words = "RED OR YELLOW?"
            half = c.text_width(words, K.f_huge) / 2
            c.text((960, 750), words, K.f_huge, (255, 255, 255, alpha), anchor="ms")
            for side, colour in ((-1.0, CARD), (1.0, YELLOW)):
                x = 960 + side * (half + 130)
                c.rect((x - 56, 600, x + 56, 760), fill=(*colour, alpha), outline=(255, 255, 255, alpha), width=3.0, radius=12)
        return c.finish()

    return [(begin, correction, 0.5), (public - 0.3, workings, 0.5), (last - 0.3, question, 0.5)]
