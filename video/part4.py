"""Part 4, the what-if: the rules of the race Isak never ran, what it would have taken, how far he can reach, and
the race itself at quarter speed."""
from __future__ import annotations

import math

import numpy as np

from engine import View, arc_points, ramp
from kit import on, tint
from look_matchday import BALL, EYE, GOLD, MUTE, RED, WHITE
from story import RACE_RATE, kmh, metres

STAGE = (500.0, 200.0, 1700.0, 650.0)    # the action, clear of the clock above and the tiles below
NEAR = (640.0, 110.0, 1700.0, 720.0)     # the what-if Isak on his own
WIDE_FAN = math.radians(70.0)            # half the opening of the reach fan when it is explained; for show only


def beats(film):
    T, K, L, S, tl = film.T, film.kit, film.look, film.story, film.tl
    race, foul, touch = S.race, S.foul, S.touch
    contact, result = K.state(foul), K.state(touch)
    spot = np.array(race["spot"])
    start, heading, speed0 = np.array(race["isak"]["pos"]), np.array(race["isak"]["heading"]), race["isak"]["speed"]
    running = heading * speed0
    middle = race["fixed"]["middle of the ranges"]
    model = np.array(middle["path"])
    way = np.vstack([model[model[:, 0] <= touch, 1:3], result.ghost[:2]])      # the what-if's run, to the goalkeeper's touch
    low, high = (float(value) * 3.6 for value in race["inputs"]["vmax"].split(","))
    needed, record = race["distance"] / race["seconds"] * 3.6, race["fixed"]["league-record pace at once"]["vmax"] * 3.6
    before = float(tl.at("isak_speed", foul - 0.5)[0]) * 3.6
    turn = tl.at("lammens", 5.9)[:2]
    stage = K.fit(K.tall(contact.keeper) + K.tall(contact.isak) + K.tall(contact.yoro) + [(*spot, 0.0), (*turn, 0.0)], STAGE)

    begin = T.parts[4][0]
    take = T.when("4.1", "Take away the foul")
    r1, r2, r3, half = (T.when("4.2", phrase) for phrase in ("He starts exactly", "He turns onto", "And he speeds up", "Half a second before"))
    same, cover = T.at("4.3"), T.at("4.4")
    body, fastest, starts = (T.when("4.4", phrase) for phrase in ("To have his body", "The fastest speed", "And he starts at 31"))
    foot, leg, sliding = T.at("4.5"), T.when("4.5", "A leg stretched out"), T.when("4.5", "A full-length slide")
    watch, go = T.at("4.6"), T.end["4.6"] + 0.3
    length = (touch - foul) / RACE_RATE
    done = go + length
    beyond = T.when("4.7", "Three quarters")

    # ---- the rules of the what-if, drawn on the grass as each is said
    rules = (("Same start", f"Where he was, at the {kmh(speed0)} km/h he had", r1),
             ("Turns to the ball", "As sharply as a runner can", r2),
             ("Speeds up again", f"Towards a top speed of {low:.0f} to {high:.0f} km/h", r3),
             ("Same goalkeeper", "Exactly what he did on the night", same))

    def whatif(t):
        g = on(t, take, fade=0.5)
        k1, k2, k3, k4 = on(t, r1), on(t, r2), on(t, r3), on(t, same)

        def under(c, v):
            jobs = []
            if k2 > 0.01:
                grow = ramp(t, r2 + 0.2, r2 + 1.8)
                K.path(c, v, tl.trail("ball", foul, touch), BALL, 3.2, 0.9 * k2, dash=3.0, gap=9.0, upto=grow)
                K.path(c, v, way, (255, 255, 255), 4.2, k2, upto=grow)
                K.spot(c, v, spot, (255, 255, 255), 0.5, k2 * ramp(t, r2 + 1.6, r2 + 2.0))
            if k4 > 0.01:
                K.path(c, v, tl.trail("lammens", foul, touch), GOLD[0], 4.5, k4, dash=None, upto=ramp(t, same, same + 1.2))
            if k1 > 0.01:
                jobs.append(L.arrow(c, v, start, running, RED[2], f"{kmh(speed0)} km/h", k1, beside=1.0))
            if k3 > 0.01:
                p = v.to(tuple(way[-1]))
                K.spot(c, v, way[-1], (255, 255, 255), 0.3, k3, width=2.4)
                jobs.append(lambda: K.chip(c, (p[0] + 16, p[1] + 20), f"{kmh(middle['speed_at_touch'])} km/h BY THE END", colour=WHITE[0],
                                           show=k3, anchor="lt"))
            return jobs

        c, tops = K.scene(K.shot(stage), contact, ghost=g, fade=1.0 - 0.55 * g, under=under, keep=True)
        K.readout(c, contact, "PAUSED")
        K.lower(c, "THE WHAT-IF", "What if Isak runs on?", "Take away the foul. Everything else stays as it was.", on(t, begin + 0.4, r1 - 0.1),
                y0=780.0)
        for index, (name, value, moment) in enumerate(rules):
            K.tile(c, K.tile_box(index), str(index + 1), name, show=on(t, moment), value=value, value_show=on(t, moment + 0.35))
        k = on(t, half)
        if k > 0.01:
            box = K.tile_box(2)
            K.chip(c, (box[0], box[1] - 14), f"MEASURED AT {before:.0f} km/h HALF A SECOND BEFORE THE CONTACT", colour=RED[2], show=k,
                   anchor="lb")
        return c.finish()

    # ---- what it would take to have his body at the ball
    bars = ((body, "TO HAVE HIS BODY AT THE BALL, ON AVERAGE", needed, (255, 255, 255), f"{needed:.1f} km/h"),
            (fastest, "FASTEST EVER RECORDED IN THE PREMIER LEAGUE", record, MUTE, f"{record:.1f} km/h"),
            (starts, "HIS SPEED AT THE CONTACT", speed0 * 3.6, RED[2], f"{kmh(speed0)} km/h"))

    def needs(t):
        k, grow = on(t, cover + 0.1), ramp(t, cover + 0.1, cover + 1.1)

        def under(c, v):
            K.spot(c, v, spot, (255, 255, 255), 0.5, 1.0)
            if k <= 0.01:
                return []
            return [L.measure(c, v, start, start + (spot - start) * grow, WHITE[0], f"{race['distance']:.1f} m IN {race['seconds']:.1f} s",
                              opacity=k)]

        c, tops = K.scene(K.shot(stage), contact, ghost=1.0, fade=0.45, under=under, keep=True)
        K.readout(c, contact, "PAUSED")
        box = (56.0, 690.0, 1864.0, 976.0)
        sheet = K.sheet(c, box)
        K.card(sheet, box, "HOW FAST HE WOULD HAVE TO BE")
        x0, x1 = box[0] + 700, box[2] - 190
        scale = (x1 - x0) / 40.0
        for value in (0, 10, 20, 30, 40):
            x = x0 + value * scale
            sheet.line([(x, box[1] + 80), (x, box[3] - 38)], fill=tint((255, 255, 255), 0.5 if value == 0 else 0.13), width=1.4, round_caps=False)
            sheet.text((x, box[3] - 20), f"{value} km/h" if value == 40 else f"{value}", K.f_small, (*MUTE, 255), anchor="mm")
        for row, (moment, words, value, colour, figure) in enumerate(bars):
            show = on(t, moment)
            if show <= 0.01:
                continue
            y = box[1] + 108 + row * 56
            sheet.text((box[0] + 36, y), words, K.f_label, tint((255, 255, 255), show), anchor="lm")
            far = x0 + value * scale * ramp(t, moment, moment + 0.6)
            sheet.rect((x0, y - 17, far, y + 17), fill=tint(colour, show))
            sheet.text((far + 14, y + 1), figure, K.f_num, tint((255, 255, 255), show), anchor="lm")
        c.stamp(sheet, on(t, body - 0.3))
        return c.finish()

    # ---- he needs only a foot there: how far he can reach
    angle = math.atan2(heading[1], heading[0])
    furthest = race["cases"]["slide"]["reach"][1]
    near = K.fit(K.tall(start, 2.2) + [(*p, 0.0) for p in arc_points(start, furthest + 0.2, angle, WIDE_FAN, 13)], NEAR, most=200.0)

    def reach(t):
        def under(c, v):
            return K.reach(c, v, start, angle, on(t, leg), half=WIDE_FAN, slide=on(t, sliding))

        c, tops = K.scene(K.shot(near), contact, ghost=1.0, fade=0.0, keeper=0.0, trail=0.0, bounces=False, ball=False, under=under, keep=True)
        K.lower(c, "HIS REACH", "A foot will do", "Measured from the middle of his body, as his place on the pitch is.", on(t, foot + 0.3))
        return c.finish()

    # ---- the race at quarter speed, and where it ends
    def finish(show: float = 1.0, halo: float = 0.0, view=None, extra=None):
        """The result as the race leaves it: the reach drawn from the what-if Isak, and his distance to the ball.
        `extra(c, v)` draws on the grass first and returns jobs, as K.scene's `under` does."""
        toward = math.atan2(result.ball[1] - result.ghost[1], result.ball[0] - result.ghost[0])

        def under(c, v):
            jobs = list(extra(c, v) or []) if extra else []
            jobs += K.reach(c, v, result.ghost[:2], toward, show) if show > 0.01 else []
            return jobs + [L.measure(c, v, result.ghost, result.ball, WHITE[0], metres(result.gap))]

        return K.scene(view or K.shot(K.close), result, ghost=1.0, fade=0.45, happened=0.8, under=under, halo=halo, keep=True)

    film.result = finish

    def run(t):
        u = min(1.0, max(0.0, (t - go) / length))
        if u >= 1.0:
            c, tops = finish(on(t, done + 0.4), max(0.0, 1.0 - (t - done) / 0.7))
            K.readout(c, result, "PAUSED", who="WHAT-IF ISAK", last=True)
            K.lower(c, "THE RESULT", "Lammens gets there first", f"Isak is still {metres(result.gap)} from the ball.", on(t, done + 0.9))
            K.chip(c, (62.0, 770.0), "ABOUT 0.75 m BEYOND A STRETCHED LEG", colour=WHITE[0], show=on(t, beyond + 0.3), anchor="lb")
            return c.finish()
        s = K.state(foul + (touch - foul) * u)
        x, y, log_focal = (float(value) for value in L.race_path(u))
        v = View.look(EYE, (x, y, 0.0), math.exp(log_focal))

        def under(c, v):
            jobs = []
            near_keeper = ramp(s.keeper_gap, 1.7, 2.6)
            if near_keeper > 0.02:
                jobs.append(L.measure(c, v, s.keeper, s.ball, GOLD[0], metres(s.keeper_gap), side=1.0, opacity=near_keeper))
            jobs.append(L.measure(c, v, s.ghost, s.ball, WHITE[0], metres(s.gap)))
            return jobs

        apart = float(np.hypot(*(s.ghost[:2] - s.isak)))
        c, tops = K.scene(v, s, ghost=1.0, fade=0.45, happened=0.8 * ramp(apart, 1.6, 2.2), under=under, keep=t < go)
        K.readout(c, s, "PAUSED" if t < go else f"{RACE_RATE * 100:.0f}% SPEED", who="WHAT-IF ISAK")
        return c.finish()

    return [(begin, whatif, 0.5), (cover - 0.3, needs, 0.4), (foot - 0.3, reach, 0.5), (watch - 0.3, run, 0.5)]
