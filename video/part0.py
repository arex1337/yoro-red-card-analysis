"""Part 0, the cold open: what happened, the question, and the answer before the workings."""
from __future__ import annotations

import numpy as np

from analysis import pitch
from engine import ramp
from kit import CARD, on, tint
from look_matchday import ACCENT, BALL, GOLD, MUTE, RED, SAFE, SOFT, WHITE

FIRST = 3.9   # reference seconds where the run in starts


def beats(film):
    T, K, L, S, tl = film.T, film.kit, film.look, film.story, film.tl
    foul, touch = S.foul, S.touch
    goal = [(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
    early, contact, result = K.state(FIRST), K.state(foul), K.state(touch)
    wide = K.fit(goal + K.tall(early.keeper) + K.tall(early.isak) + K.tall(early.yoro) + K.tall(contact.isak) + K.tall(contact.keeper), SAFE)
    film.wide = wide
    # for the question: the three of them and the place where the ball will be met, clear of the words below
    ask_view = K.fit(K.tall(contact.keeper) + K.tall(contact.isak) + K.tall(contact.yoro) + [(*S.race["spot"], 0.0)],
                     (330.0, 230.0, 1680.0, 690.0))
    film.ask_view = ask_view
    # the pitch stepped back, behind every card that has no picture of its own
    film.dark = lambda: K.backdrop("dark", lambda: K.scene(K.shot(ask_view), contact, tags=False)[0], dim=0.30)

    caught = T.when("0.1", "Leny Yoro") + 0.6          # the contact lands as he is named
    sent = T.when("0.1", "Yoro is sent off")
    asked, without = T.at("0.2"), T.when("0.2", "Without the foul")
    said = T.at("0.3")
    close, measured = T.at("0.4"), T.when("0.4", "I measured it")
    gloves, still = T.when("0.4", "When the goalkeeper's"), T.when("0.4", "Isak is still")
    promises = (("How I got that number", T.at("0.5")), ("How wrong it could be", T.when("0.5", "how wrong")),
                ("Why it does not end the argument", T.when("0.5", "and why")))

    def run(t):
        s = K.state(float(np.interp(t, [0.0, caught], [FIRST, foul])))
        push = ramp(t, asked - 0.2, asked + 2.8)
        v = K.shot(wide, ask_view, push)
        ask = on(t, without)

        def under(c, v):
            if ask <= 0.01:
                return []
            K.path(c, v, tl.trail("ball", foul, touch), BALL, 3.2, 0.95 * ask, upto=ramp(t, without, without + 1.4))
            ring = ask * ramp(t, without + 1.2, without + 1.6)
            if ring <= 0.01:
                return []
            K.spot(c, v, S.race["spot"], (255, 255, 255), 0.6, ring)
            at = v.to(S.race["spot"])
            return [lambda: K.chip(c, (at[0], at[1] - 40), "WHO GETS HERE FIRST?", show=ring, anchor="mb")]

        c, tops = K.scene(v, s, under=under, keep=t >= caught and push in (0.0, 1.0))
        k = ramp(t, sent, sent + 0.25)
        if k > 0.01:
            x, y = tops["yoro"][0] + 88, tops["yoro"][1] - 28
            c.rect((x - 15 * k, y - 21 * k, x + 15 * k, y + 21 * k), fill=(*CARD, 255), outline=(255, 255, 255, 255), width=2.0, radius=5)
        K.strap(c, "LIVERPOOL v MANCHESTER UNITED", "ANFIELD · 22 NOVEMBER 2026 · 8TH MINUTE · 0-0", on(t, 0.4, asked + 0.3))
        K.lower(c, "THE QUESTION", "Would Isak have reached the ball?", "Without the foul, and before the goalkeeper.", on(t, asked + 0.3))
        return c.finish()

    def quote(t):
        c = K.backdrop("contact", lambda: K.scene(K.shot(ask_view), contact)[0])
        box = (380.0, 330.0, 1540.0, 690.0)
        sheet = K.sheet(c, box)
        K.card(sheet, box, "LIVERPOOL'S MANAGER, ANDONI IRAOLA")
        sheet.text((box[0] + 30, box[1] + 196), "“WE WILL NEVER KNOW.”", K.f_head, (255, 255, 255, 255), anchor="ls")
        sheet.text((box[0] + 36, box[1] + 258), "On who would have reached the ball first.", K.f_sub, (*SOFT, 255), anchor="ls")
        sheet.text((box[0] + 36, box[3] - 32), "ESPN, 23 November 2026", K.f_note, (*MUTE, 255), anchor="ls")
        c.stamp(sheet, on(t, said - 0.1))
        return c.finish()

    def dots(t):
        ref = float(np.interp(t, [close + 0.2, gloves - 0.5], [FIRST, touch]))
        s = K.state(ref)
        v = K.shot(wide)

        def under(c, v):
            times = tl.t[(tl.t >= FIRST) & (tl.t <= ref + 1e-9)]
            for name, colour in (("lammens", GOLD[0]), ("yoro", WHITE[0]), ("isak", RED[0]), ("ball", BALL)):
                places = [tl.at(name, float(moment)) for moment in times]
                places = [place[:2] for place in places if place is not None]
                if places:
                    for pixel in v.many(places):
                        c.circle(pixel, 2.8, fill=(*colour, 235))
            return []

        c, tops = K.scene(v, s, under=under, trail=0.0, bounces=False, keep=True)
        K.strap(c, f"FRAME {int(round(ref * 50))}", "50 PICTURES A SECOND", 1.0)
        K.lower(c, "THE METHOD", "Measured, frame by frame", "The ball and three players, from the television pictures.", on(t, measured))
        return c.finish()

    def answer(t):
        v = K.shot(K.close)
        draw = ramp(t, still, still + 0.9)

        def under(c, v):
            if draw <= 0.01:
                return []
            end = result.ghost[:2] + (result.ball[:2] - result.ghost[:2]) * draw
            return [L.measure(c, v, result.ghost, end, WHITE[0], f"{result.gap * draw:.1f} m")]

        c, tops = K.scene(v, result, ghost=1.0, fade=0.45, happened=0.8, under=under, keep=True)
        first = promises[0][1]
        K.lower(c, "THE ANSWER", "Isak is still 1.9 metres away", "Not fouled, by the model, when the goalkeeper's gloves reach the ball.",
                on(t, still + 0.6, first))
        show = on(t, first - 0.1)
        if show > 0.01:
            box = (56.0, 716.0, 900.0, 976.0)
            sheet = K.sheet(c, box)
            K.card(sheet, box, "IN THIS VIDEO")
            for index, (words, moment) in enumerate(promises):
                k, y = on(t, moment), box[1] + 114 + index * 56
                sheet.text((box[0] + 36, y), str(index + 1), K.f_mid, tint(ACCENT, k), anchor="ls")
                sheet.text((box[0] + 74, y), words.upper(), K.f_mid, tint((255, 255, 255), k), anchor="ls")
            c.stamp(sheet, show)
        return c.finish()

    return [(T.parts[0][0], run, 0.0), (said - 0.25, quote, 0.4), (close - 0.1, dots, 0.4), (gloves - 0.35, answer, 0.5)]
