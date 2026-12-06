"""Part 6, should the goal have stood: the push, the last touch, and the restart it should have been; out of play is
a fact; the verdict by the Laws beside what the video assistant can do; and the referee's decision is final."""
from __future__ import annotations

import numpy as np

from engine import Canvas
from lvs import cards, stills
from lvs.cards import stamp_title
from lvs.drawing import ACCENT, BLUE, DARK, PUSH, YELLOW, on

LAST = 400
VAR_LINES = (("IFAB · THE VAR PROTOCOL", "Ball out of play before a goal: reviewable", "theifab.com"),
             ("PREMIER LEAGUE · VAR", "A factual decision: no clear-and-obvious test", "premierleague.com"),
             ("ESPN'S VAR REVIEW", "No angle conclusive", "ESPN, 2 December 2026"))
VAR_BOXES = ((1040.0, 150.0, 1856.0, 380.0), (1040.0, 400.0, 1856.0, 630.0), (1040.0, 650.0, 1856.0, 880.0))


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin, push = T.parts[6][0], T.at("6.2")
    nobody, throw = T.when("6.2", "no Sunderland player"), T.when("6.2", "So the restart")
    fact = T.when("6.2", "Out of play is a fact")
    laws, league = T.at("6.3"), T.when("6.3", "In the Premier League")
    espn, measured = T.when("6.3", "ESPN reports"), T.when("6.3", "Measured frame by frame")
    final, answer = T.at("6.4"), T.when("6.4", "But the question has an answer")

    def upto(t: float) -> float:
        return float(np.interp(t, [push, nobody + 0.4], [PUSH + 1.0, LAST]))

    def last_touch(t):
        c = Canvas(*K.size, background=DARK)
        stills.four(K, c, False, upto=upto(t), path=1.0, tags=on(t, push + 0.8), crossing=on(t, nobody))
        K.strap(c, "SHOULD THE GOAL HAVE STOOD?", "FRAME 334: LIVERPOOL'S 8 PUSHES THE BALL ON", on(t, begin + 0.1),
                xy=(88.0, 36.0))
        K.lower(c, "LAW 15 · THE RESTART", "Sunderland throw-in", "From where the ball left the pitch.", on(t, throw, fact),
                accent=BLUE[2], x0=88.0, y0=750.0)
        K.lower(c, "LAWS 8 AND 9", "Out of play is a fact", "Bringing the ball back does not put it back in play.",
                on(t, fact), accent=YELLOW, x0=88.0, y0=750.0)
        return c.finish()

    def verdict(t):
        c = cut.dark()
        cards.card(K, c, (64.0, 150.0, 1000.0, 470.0), "BY THE LAWS", "Out, by about 4 to 5 cm",
                   "The whole ball was over the touchline, so the goal should not have stood.", show=on(t, laws),
                   accent=YELLOW, plate="MEASURED: THE PICTURES SHOW IT", plate_colour=YELLOW, plate_show=on(t, measured))
        for index, ((kicker, words, source), box) in enumerate(zip(VAR_LINES, VAR_BOXES)):
            k = on(t, (league, league + 1.2, espn)[index])
            cards.card(K, c, box, kicker, words, source=source, show=k, title_face=K.f_mid, accent=ACCENT)
        return c.finish()

    def decision(t):
        c = cut.dark()
        cards.card(K, c, (360.0, 170.0, 1560.0, 450.0), "LAW 5 · THE REFEREE", "The referee's decision is final",
                   "The result stands.", show=on(t, final))
        stamp_title(K, c, "The ball went out", on(t, answer + 0.3), y=700.0, colour=YELLOW)
        return c.finish()

    return [(begin, last_touch, 0.0), (laws - 0.25, verdict, 0.45), (final - 0.25, decision, 0.45)]
