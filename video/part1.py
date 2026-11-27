"""Part 1, the question: what Law 12 has the referee weigh, which of it is in dispute, and the two claims."""
from __future__ import annotations

import numpy as np

from analysis import pitch
from engine import font, ramp, wrap
from kit import LAW_TILES, LAW_VALUES, TITLE, on
from look_matchday import ACCENT, BAHN, BALL, INK, MUTE, RED, WHITE


def beats(film):
    T, K, L, S, tl = film.T, film.kit, film.look, film.story, film.tl
    foul, touch = S.foul, S.touch
    contact = K.state(foul)
    goal = [(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
    everyone = goal + K.tall(contact.keeper) + K.tall(contact.isak) + K.tall(contact.yoro)
    for place in S.scene["others_at_foul"].values():
        everyone += K.tall(place)
    law_view = K.fit(everyone, (230.0, 150.0, 1690.0, 640.0))
    film.law_view = law_view

    begin, rule = T.parts[1][0], T.at("1.1")
    four = T.when("1.1", "The referee weighs")
    named = [T.when("1.1", phrase) for phrase in ("the distance to goal", "the direction of play", "where the defenders", "and how likely")]
    filled = [T.when("1.2", phrase) for phrase in ("Isak is 21", "running towards", "with only")]
    fourth, heavy = T.at("1.3"), T.when("1.3", "Isak's last touch")
    judged, opposite = T.at("1.4"), T.when("1.4", "Manchester United's manager")
    test = T.at("1.5")
    heading = np.array(S.race["isak"]["heading"])

    f_second = font(BAHN, 44, "Bold SemiCondensed")
    asks = wrap(TITLE[0].upper(), K.f_huge, 1200.0)

    def title(t):
        """The video's title: its question in the largest letters the film has, and under it how it was answered."""
        c = film.dark()
        a = int(255 * on(t, begin + 0.15, rule - 0.05, 0.35))
        y = 550.0 - 80.0 * (len(asks) - 1)
        for row in asks:
            c.text((960, y), row, K.f_huge, (255, 255, 255, a), anchor="ms")
            y += 160.0
        c.spaced((960, y - 72.0), TITLE[1].upper(), f_second, (*ACCENT, a), tracking=6.0, anchor="m")
        c.text((960, y + 2.0), "Liverpool v Manchester United · Anfield · 22 November 2026", K.f_sub, (*MUTE, a), anchor="ms")
        return c.finish()

    def law(t):
        d1, d2, d3 = (on(t, moment) for moment in filled)
        ask = on(t, heavy)
        isak = contact.isak

        def under(c, v):
            jobs = []
            if d3 > 0.01:   # nobody between him and the goal but the goalkeeper
                c.polygon(v.polygon([isak, (0.0, -pitch.GOAL_HALF), (0.0, pitch.GOAL_HALF)]), fill=(255, 255, 255, int(30 * d3)))
            if d1 > 0.01:
                end = isak + (np.zeros(2) - isak) * ramp(t, filled[0], filled[0] + 0.7)
                jobs.append(L.measure(c, v, isak, end, WHITE[0], "21 m", opacity=d1))
            if d2 > 0.01:
                tip = isak + heading * 6.0 * ramp(t, filled[1], filled[1] + 0.6)
                pa, pb = v.to(isak), v.to(tip)
                c.arrow(pa, pb, fill=(*INK, int(150 * d2)), width=9.0, head=26)
                c.arrow(pa, pb, fill=(*RED[2], int(255 * d2)), width=5.0, head=22)
            if ask > 0.01:
                K.path(c, v, tl.trail("ball", foul, touch), BALL, 3.2, 0.95 * ask, upto=ramp(t, heavy, heavy + 1.2))
                K.spot(c, v, S.race["spot"], (255, 255, 255), 0.6, ask * ramp(t, heavy + 1.0, heavy + 1.4))
            return jobs

        c, tops = K.scene(K.shot(law_view), contact, under=under, others=d3, keep=True)
        K.lower(c, "LAW 12", "Denying an obvious goal-scoring opportunity", "A foul that does that is a red card.",
                on(t, rule, four - 0.05), y0=780.0)
        for index, heading_words in enumerate(LAW_TILES):
            last = index == 3
            lit = 1.0 - 0.7 * on(t, fourth) if not last else 1.0
            K.tile(c, K.tile_box(index), str(index + 1), heading_words, show=on(t, named[index]), lit=lit,
                   value=LAW_VALUES[index], value_show=0.0 if last else on(t, filled[index]), query=on(t, fourth) if last else 0.0)
        return c.finish()

    def claims(t):
        c = K.backdrop("law", lambda: K.scene(K.shot(law_view), contact, others=1.0)[0])
        K.claim(c, (110.0, 270.0, 930.0, 700.0), "CLAIM 1 · THE VIDEO ASSISTANT REFEREE", "Isak would probably get there first",
                "Reported by Sky Sports, 24 November 2026", on(t, judged - 0.1), "TO BE TESTED", ACCENT, on(t, test))
        K.claim(c, (990.0, 270.0, 1810.0, 700.0), "CLAIM 2 · MANCHESTER UNITED'S MANAGER", "Isak saw his touch was too long, and stopped running",
                "ESPN, 23 November 2026", on(t, opposite), "TO BE TESTED", ACCENT, on(t, test + 0.25))
        return c.finish()

    return [(begin, title, 0.5), (rule - 0.25, law, 0.5), (judged - 0.3, claims, 0.45)]
