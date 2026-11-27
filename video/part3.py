"""Part 3, what the pictures say: the speeds at Isak's touch, the contact, the ball's five bounces and the
goalkeeper's run, with three of the broadcast's frames held still."""
from __future__ import annotations

import json
import math

import numpy as np

from analysis import pitch
from engine import ramp
from kit import BIG, Chart, on, tint
from look_matchday import ACCENT, BALL, GOLD, INK, MUTE, RED, SOFT, WHITE
from story import clock, kmh, metres

HOP = (580.0, 330.0, 1700.0, 720.0)      # where the ball's run is held, clear of the clock in the top left corner
KEEPER = (500.0, 250.0, 1820.0, 720.0)   # and the goalkeeper's, with the goal and the two who went down
BACK = 5.9                               # reference seconds: the goalkeeper stops going back and comes out


def beats(film):
    T, K, L, S, tl = film.T, film.kit, film.look, film.story, film.tl
    foul, touch, his = S.foul, S.touch, S.his_touch
    contact, result = K.state(foul), K.state(touch)
    spot = np.array(S.race["spot"])
    goal = [(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
    events = json.loads((film.data / "tracks" / "ball_final.json").read_text(encoding="utf-8"))["events"]
    struck = next(e for e in events if e["kind"] == "touch")
    bounces = [e for e in events if e["kind"] == "bounce"]
    running = np.array(S.race["isak"]["heading"]) * S.race["isak"]["speed"]

    begin = T.parts[3][0]
    runs_at, drops, heavy, leaves = (T.at("3.2"), T.when("3.2", "The ball is dropping"), T.when("3.2", "His touch is heavy"),
                                     T.when("3.2", "it leaves his foot"))
    doing, behind = T.when("3.2", "He is doing 31"), T.when("3.2", "so the ball is leaving")
    stop, no, lost, holding, again = (T.at("3.3"), T.when("3.3", "No."), T.when("3.3", "He lost 3"), T.when("3.3", "and he was holding"),
                                      T.when("3.3", "But he had not"))
    reaches, outside, ahead = T.at("3.4"), T.when("3.4", "Isak is almost 4"), T.when("3.4", "and the ball is already")
    hops_at = T.at("3.5")
    lammens, tenths, comes, nine = T.at("3.6"), T.when("3.6", "For four tenths"), T.when("3.6", "Then he comes out"), T.when("3.6", "9 metres from")
    gloves, blown, by_then = T.at("3.7"), T.when("3.7", "The whistle comes"), T.when("3.7", "By then")

    # ---- the run in: his speed, and the ball's as it drops in front of him
    def runs(t):
        ref = float(np.interp(t, [begin, runs_at + 1.6, drops + 0.2, heavy + 0.2], [4.30, 4.98, 5.04, his]))
        s = K.state(ref)
        fast, dropping = on(t, runs_at + 1.4, drops + 0.4), on(t, drops + 0.4, heavy + 0.4)

        def under(c, v):
            jobs = []
            if fast > 0.01:
                jobs.append(L.arrow(c, v, s.isak, K.velocity("isak", ref, 0.3), RED[2], "34 km/h", fast, beside=1.0))
            if dropping > 0.01:
                jobs.append(L.arrow(c, v, s.ball, K.velocity("ball", ref), BALL, f"{kmh(math.hypot(*struck['velocity_before'][:2]))} km/h", dropping))
            return jobs

        c, tops = K.scene(K.shot(film.wide, K.medium, ramp(t, runs_at, heavy)), s, under=under, trail=1.4)
        K.readout(c, s, "SLOW MOTION", on(t, begin + 0.3))
        K.lower(c, "THE MEASUREMENTS", "What the pictures say", "Speeds and distances, 50 times a second.", on(t, begin + 0.2, runs_at + 1.2))
        return c.finish()

    # ---- his touch, held still
    at_touch = K.state(his)
    place = np.array(struck["position"])
    v_in, v_out = np.array(struck["velocity_before"]), np.array(struck["velocity_after"])
    crop2 = K.window(266, [tuple(place), *K.tall(at_touch.isak, 1.9), *K.tall(at_touch.yoro, 1.9)], BIG, 1040.0)

    def arrow(c, a, b, colour, show, clear=(0.0, 0.0)):
        """An arrow between two screen points, kept `clear` pixels short of each end."""
        a, b = np.array(a, dtype=float), np.array(b, dtype=float)
        along = (b - a) / max(1e-6, float(np.linalg.norm(b - a)))
        a, b = a + along * clear[0], b - along * clear[1]
        c.arrow(a, b, fill=(*INK, int(150 * show)), width=9.0, head=26)
        c.arrow(a, b, fill=(*colour, int(255 * show)), width=5.0, head=22)

    def still2(t):
        c = film.dark()
        to = K.inset(c, 266, BIG, crop2, credit="tl")
        at = K.through(266, to)
        ball, grass = at(tuple(place)), at((place[0], place[1], 0.0))
        k = on(t, heavy + 0.4)
        if k > 0.01:
            a = int(255 * k)
            c.circle(ball, 25, outline=(*BALL, a), width=3.0)
            c.line([(ball[0], ball[1] + 25), grass], fill=(255, 255, 255, a), width=2.4, round_caps=False)
            c.ellipse(grass, 13, 5, outline=(255, 255, 255, a), width=2.0)
            K.chip(c, (grass[0] + 22, grass[1] + 18), f"{place[2]:.1f} m OFF THE GRASS", colour=WHITE[0], show=k, anchor="rt")
        k_in, k_out = on(t, heavy + 1.0), on(t, leaves + 0.3)
        if k_in > 0.01:
            tail = at(tuple(place - v_in * 0.2))
            arrow(c, tail, ball, BALL, k_in, clear=(0.0, 30.0))
            K.chip(c, (tail[0] + 4, tail[1] - 12), f"IN AT {kmh(math.hypot(*v_in[:2]))} km/h", colour=BALL, show=k_in, anchor="lb")
        if k_out > 0.01:
            tip = at(tuple(place + v_out * 0.2))
            arrow(c, ball, tip, BALL, k_out, clear=(30.0, 0.0))
            K.chip(c, (tip[0] - 16, tip[1]), f"OUT AT {kmh(math.hypot(*v_out[:2]))} km/h", colour=BALL, show=k_out, anchor="rm")
        K.lower(c, "HIS TOUCH", "A heavy touch",
                f"The ball arrives at {kmh(math.hypot(*v_in[:2]))} km/h and leaves his foot at {kmh(math.hypot(*v_out[:2]))}.", on(t, leaves + 0.9))
        return c.finish()

    # ---- at the contact: the ball is getting away from him
    def away(t):
        ref = float(np.interp(t, [doing - 0.3, doing + 1.0], [his, foul]))
        s = K.state(ref)
        show, gain = on(t, doing + 1.0), on(t, behind + 0.6)

        def under(c, v):
            if show <= 0.01:
                return []
            return [L.arrow(c, v, s.ball, L.ball_velocity(s), BALL, f"{kmh(s.ball_speed)} km/h", show),
                    L.arrow(c, v, s.runner, running, RED[2], f"{kmh(S.race['isak']['speed'])} km/h", show, beside=1.0)]

        c, tops = K.scene(K.shot(K.medium), s, under=under, halo=max(0.0, 1.0 - (t - (doing - 0.3)) / 0.6), keep=True)
        K.readout(c, s, "PAUSED" if ref >= foul - 1e-6 else "SLOW MOTION")
        pulling = contact.ball_speed - S.race["isak"]["speed"]
        K.lower(c, "AT THE CONTACT", "The ball is getting away",
                f"{kmh(contact.ball_speed)} km/h against {kmh(S.race['isak']['speed'])}: it gains {pulling:.0f} m on him every second.", gain)
        return c.finish()

    # ---- did he stop running? His measured speed, from zero
    have = ~np.isnan(tl.tracks["isak_speed"][:, 0])
    speed_x, speed_y = tl.t[have] - foul, tl.tracks["isak_speed"][have, 0] * 3.6
    before, at_contact = float(tl.at("isak_speed", 5.0)[0]) * 3.6, S.race["isak"]["speed"] * 3.6
    answers = ((no, f"Never below {speed_y.min():.0f} km/h in this second and a half."),
               (lost, f"He lost {round(before) - round(at_contact)} km/h taking the touch: {before:.0f} down to {at_contact:.0f}."),
               (holding, "He was holding that speed when Yoro arrived."),
               (again, "He had not sped up again."))

    def stopped(t):
        c = K.backdrop("contact3", lambda: K.scene(K.shot(K.medium), contact)[0])
        box = (150.0, 96.0, 1770.0, 924.0)
        sheet = K.sheet(c, box)
        K.card(sheet, box, "ISAK'S SPEED BEFORE THE CONTACT, MEASURED FROM THE PICTURES")
        question = "DID HE STOP RUNNING?"
        sheet.text((box[0] + 32, box[1] + 138), question, K.f_title, (255, 255, 255, 255), anchor="ls")
        sheet.text((box[0] + 32 + K.f_title.getlength(question) / 2 + 26, box[1] + 138), "NO.", K.f_title, tint(ACCENT, on(t, no)), anchor="ls")
        chart = Chart(sheet, (box[0] + 120, box[1] + 240, box[0] + 950, box[3] - 100), (-1.45, 0.06), (0.0, 40.0))
        chart.grid((-1.4, -1.0, -0.5, 0.0), (0, 10, 20, 30, 40), lambda v: "CONTACT" if v == 0 else f"–{abs(v):.1f} s", lambda v: f"{v:.0f}", K.f_axis)
        x0, y0, x1, y1 = chart.box
        sheet.text((x0 - 14, y0 - 30), "km/h", K.f_axis, (*MUTE, 255), anchor="rm")
        sheet.text((x1, y1 - 14), "STANDING STILL", K.f_small, (*MUTE, 255), anchor="rs")
        x = chart.x(his - foul)
        sheet.dashed([(x, y0), (x, y1)], fill=tint((255, 255, 255), 0.5), width=1.6, dash=6, gap=6)
        sheet.text((x - 10, y0 + 6), "HIS TOUCH", K.f_small, (*SOFT, 255), anchor="rt")
        points = [chart.at(a, b) for a, b in zip(speed_x, speed_y)]
        count = max(2, int(round(len(points) * ramp(t, stop + 0.1, stop + 1.5))))
        sheet.line(points[:count], fill=(*RED[2], 255), width=4.5)
        k = on(t, lost)
        if k > 0.01:
            for since, value, anchor, shift in ((-0.5, before, "mb", (0, -16)), (0.0, at_contact, "lb", (2, -16))):
                px = chart.at(since, value)
                sheet.circle(px, 8, fill=tint(RED[2], k), outline=(*INK, 255), width=2.0)
                sheet.plate((px[0] + shift[0], px[1] + shift[1]), f"{value:.0f} km/h", L.f_value, fill=tint(INK, k), back=tint(RED[2], k),
                            pad=(12, 6), anchor=anchor, radius=7)
        y = box[1] + 300
        for moment, words in answers:
            k = on(t, moment)
            if k > 0.01:
                sheet.rect((box[0] + 1090, y - 24, box[0] + 1096, y + 6), fill=tint(ACCENT, k))
                y = K.lines(sheet, (box[0] + 1116, y), words, K.f_body, tint((255, 255, 255), k), box[2] - box[0] - 1116 - 40, 40.0) + 30
        c.stamp(sheet, on(t, stop - 0.3))
        return c.finish()

    # ---- the contact, held still
    crop3 = K.window(276, [*K.tall(contact.isak, 1.9), *K.tall(contact.yoro, 1.9), (contact.ball[0], contact.ball[1], 0.0),
                           (pitch.PEN_DEPTH, contact.isak[1], 0.0)], BIG, 1040.0)

    def still3(t):
        c = film.dark()
        to = K.inset(c, 276, BIG, crop3, credit="tl")
        at = K.through(276, to)
        s = K.state(276 / 50.0)
        k = on(t, reaches + 0.5)
        if k > 0.01:
            a = int(255 * k)
            ball = at(tuple(s.ball))
            c.circle(ball, 25, outline=(*BALL, a), width=3.0)
            K.chip(c, (ball[0] - 36, ball[1] + 4), "THE BALL", colour=BALL, show=k, anchor="rm")
            heads = [at((*s.isak, 2.0)), at((*s.yoro, 2.0))]
            top = min(p[1] for p in heads)
            K.chip(c, ((heads[0][0] + heads[1][0]) / 2, top - 22), "YORO REACHES ISAK", colour=WHITE[0], show=k, anchor="mb")
        K.lower(c, "THE CONTACT", "Two tenths of a second later", f"{foul - his:.2f} s after his touch, by the pictures.", on(t, reaches + 0.9))
        return c.finish()

    # ---- the two distances at the contact
    def apart(t):
        k1, k2 = on(t, outside + 0.4), on(t, ahead + 0.4)
        edge = (pitch.PEN_DEPTH, contact.runner[1])
        to_area = metres(contact.runner[0] - pitch.PEN_DEPTH)

        def under(c, v):
            jobs = []
            if k1 > 0.01:
                jobs.append(L.measure(c, v, contact.runner, edge, ACCENT, to_area, opacity=k1))
            if k2 > 0.01:
                jobs.append(L.measure(c, v, contact.runner, contact.ball, WHITE[0], metres(contact.gap), side=1.0, opacity=k2))
            return jobs

        c, tops = K.scene(K.shot(K.medium), contact, under=under, keep=True)
        K.readout(c, contact, "PAUSED")
        K.lower(c, "THE CONTACT", "Outside the penalty area", f"By {to_area}. The ball is already {metres(contact.gap)} ahead of him.", on(t, ahead + 1.2))
        return c.finish()

    # ---- the ball's five bounces, and the speed it keeps after each
    hop_view = K.fit(K.tall(contact.keeper) + K.tall(result.keeper) + K.tall(contact.isak) + K.tall(contact.yoro) + [(*spot, 0.0)], HOP)
    leaving = [(contact.ball[:2], f"{kmh(contact.ball_speed)} km/h", foul)]
    leaving += [(np.array(e["position"][:2]), kmh(math.hypot(*e["velocity_after"][:2])), e["t"]) for e in bounces if e["velocity_after"]]

    def hops(t):
        ref = float(np.interp(t, [hops_at, lammens - 0.9], [foul, 6.95]))
        s = K.state(ref)

        def under(c, v):
            jobs = []
            for bounce in bounces:
                if ref >= bounce["t"]:
                    K.spot(c, v, bounce["position"][:2], BALL, 0.30, 0.9, width=2.4)
            for where, words, moment in leaving:
                k = ramp(ref, moment, moment + 0.05) if moment > foul else on(t, hops_at + 0.4)
                if k > 0.01:
                    p, a = v.to(tuple(where)), int(255 * k)       # under the path, where no piece's body reaches
                    xy, anchor = ((p[0] + 22, p[1] + 26), "lt") if moment <= foul else ((p[0], p[1] + 26), "mt")
                    jobs.append(lambda xy=xy, anchor=anchor, a=a, words=words: c.plate(xy, words, L.f_value, fill=(*INK, a), back=(*BALL, a),
                                                                                       pad=(11, 5), anchor=anchor, radius=7))
            return jobs

        c, tops = K.scene(K.shot(K.medium, hop_view, ramp(t, hops_at - 0.3, hops_at + 1.4)), s, under=under, since=his, bounces=False)
        K.readout(c, s, "SLOW MOTION", who=None)
        K.lower(c, "THE BALL", "Five bounces", "Each one takes speed out of it. The figures are its speed after each, in km/h.", on(t, hops_at + 1.0))
        return c.finish()

    # ---- the goalkeeper: back and across, then out
    way = tl.trail("lammens", tl.span["lammens"][0], touch)
    keeper_view = K.fit(goal + [(p[0], p[1], 0.0) for p in way[::5]] + K.tall(result.keeper) + K.tall(contact.keeper)
                        + K.tall(contact.isak) + K.tall(contact.yoro) + [(*spot, 0.0)], KEEPER)
    fastest = max(tl.speed("lammens", float(moment), 0.2) for moment in np.arange(BACK, touch, 0.02))
    turn = tl.at("lammens", BACK)[:2]

    def keeper(t):
        ref = float(np.interp(t, [lammens, tenths, comes, nine - 0.5], [foul, foul, BACK, touch]))
        s = K.state(ref)
        last = ref >= touch - 1e-6
        v = K.shot(hop_view, keeper_view, ramp(t, lammens - 0.3, lammens + 1.2))
        k_back, k_out, k_far = on(t, comes - 0.35), on(t, comes + 1.4), on(t, nine)

        def under(c, v):
            jobs = []
            K.path(c, v, tl.trail("lammens", tl.span["lammens"][0], min(ref, BACK)), (196, 204, 214), 4.5, 0.95, dash=None)
            if ref > BACK:
                K.path(c, v, tl.trail("lammens", BACK, ref), GOLD[0], 5.0, 1.0, dash=None)
            if k_back > 0.01:
                p = v.to(tuple(turn))
                jobs.append(lambda p=p: K.chip(c, (p[0] - 44, p[1] - 6), f"STILL GOING BACK AT {clock(BACK - foul, minus='–')}",
                                               colour=(196, 204, 214), show=k_back, anchor="rm"))
            if k_out > 0.01:
                p = v.to(tuple(tl.at("lammens", (BACK + touch) / 2)[:2]))
                jobs.append(lambda p=p: K.chip(c, (p[0] - 100, p[1] + 30), f"THEN OUT, AT UP TO {kmh(fastest)} km/h", colour=GOLD[0],
                                               show=k_out, anchor="rm"))
            if k_far > 0.01:
                jobs.append(L.measure(c, v, (0.0, spot[1]), (spot[0] * ramp(t, nine, nine + 0.7), spot[1]), GOLD[0], f"{spot[0]:.1f} m", side=1.0,
                                      opacity=k_far))
            return jobs

        c, tops = K.scene(v, s, under=under, since=his)
        K.readout(c, s, "PAUSED" if t < tenths or last else "SLOW MOTION", who=None, last=last)
        return c.finish()

    # ---- his gloves on the ball, held still
    at_gloves = K.state(350 / 50.0)
    crop4 = K.window(350, [*K.tall(at_gloves.keeper, 1.9), tuple(at_gloves.ball), (spot[0] + 3.0, spot[1], 0.0), (spot[0] - 3.0, spot[1], 0.0)], BIG, 1040.0)

    def still4(t):
        c = film.dark()
        to = K.inset(c, 350, BIG, crop4, credit="tl")
        at = K.through(350, to)
        k = on(t, gloves + 0.4)
        if k > 0.01:
            ball = at(tuple(at_gloves.ball))
            c.circle(ball, 30, outline=(*GOLD[0], int(255 * k)), width=3.0)
            K.chip(c, (ball[0], ball[1] - 46), "GLOVES ON THE BALL", colour=GOLD[0], show=k, anchor="mb")
        K.lower(c, "THE GOALKEEPER'S TOUCH", f"{S.race['seconds']:.1f} seconds after the contact", f"{spot[0]:.1f} m from his goal line.", on(t, gloves + 0.8))
        return c.finish()

    # ---- the whole incident on one clock, with the whistle
    heard = tl.events["whistle"][0]
    marks = ((his - foul, "HIS TOUCH", RED[2], "rb", None), (0.0, "CONTACT", WHITE[0], "lb", None),
             (touch - foul, "GLOVES ON THE BALL", GOLD[0], "mb", None), (heard - foul, "WHISTLE HEARD", ACCENT, "mb", blown))

    def whistle(t):
        c, tops = K.scene(K.shot(keeper_view), result, since=his, keep=True)
        K.readout(c, result, "PAUSED", who=None, last=True)
        k = on(t, by_then + 0.3)
        if k > 0.01 and "keeper" in tops:
            K.chip(c, (tops["keeper"][0] + 66, tops["keeper"][1] - 58), "THE GOALKEEPER HAS THE BALL", colour=GOLD[0], show=k, anchor="rb")
        box = (56.0, 760.0, 1864.0, 976.0)
        sheet = K.sheet(c, box)
        K.card(sheet, box, "THE INCIDENT ON ONE CLOCK")
        x0, x1, y = box[0] + 150, box[2] - 150, box[1] + 148
        low, high = -0.5, 2.6

        def px(since):
            return x0 + (x1 - x0) * (since - low) / (high - low)

        sheet.line([(x0, y), (x1, y)], fill=tint((255, 255, 255), 0.40), width=2.0, round_caps=False)
        for tick in np.arange(0.0, 2.51, 0.5):
            sheet.line([(px(tick), y), (px(tick), y + 9)], fill=tint((255, 255, 255), 0.40), width=1.6, round_caps=False)
            sheet.text((px(tick), y + 16), f"+{tick:.1f} s" if tick else "0", K.f_small, (*MUTE, 255), anchor="ma")
        for since, name, colour, anchor, moment in marks:
            k = 1.0 if moment is None else on(t, moment)
            if k <= 0.01:
                continue
            x = px(since)
            sheet.line([(x, y - 30), (x, y + 2)], fill=tint(colour, k), width=3.0, round_caps=False)
            sheet.circle((x, y), 7.5, fill=tint(colour, k), outline=(*INK, 255), width=2.0)
            shift = {"l": -4, "m": 0, "r": 4}[anchor[0]]
            sheet.text((x + shift, y - 38), name, K.f_label, tint(colour, k), anchor=anchor[0] + "s")
        k = on(t, blown + 0.7)
        if k > 0.01:        # from the gloves to the whistle
            a, b = px(touch - foul), px(heard - foul)
            sheet.line([(a + 10, y + 52), (b - 10, y + 52)], fill=tint(ACCENT, k), width=2.0, round_caps=False)
            for x in (a + 10, b - 10):
                sheet.line([(x, y + 45), (x, y + 59)], fill=tint(ACCENT, k), width=2.0, round_caps=False)
            sheet.text((b + 8, y + 53), "ABOUT HALF A SECOND", K.f_small, tint(ACCENT, k), anchor="lm")
        c.stamp(sheet, on(t, gloves + 3.0))
        return c.finish()

    held = gloves + 3.4      # how long the last still stays
    return [(begin, runs, 0.6), (heavy - 0.25, still2, 0.4), (doing - 0.3, away, 0.4), (stop - 0.3, stopped, 0.5),
            (reaches - 0.3, still3, 0.4), (outside - 0.35, apart, 0.4), (hops_at - 0.3, hops, 0.5), (lammens - 0.3, keeper, 0.5),
            (gloves - 0.3, still4, 0.4), (held, whistle, 0.4)]
