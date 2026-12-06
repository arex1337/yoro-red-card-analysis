"""Part 0, the cold open: the push and the ball's run to the line and back (drawn), the check, what three people
said, the broadcast's own picture at the ball's furthest, and the answer: the whole ball out by about 4 to 5 cm."""
from __future__ import annotations

import numpy as np

from engine import Canvas
from lvs import cards, stills
from lvs.cards import Top, quote, top_view
from lvs.drawing import ACCENT, BLUE, DARK, FURTHEST, INK, PUSH, RED, YELLOW, on
from lvs.stills import TWO_BOX

LAST = 400                         # the drawn run ends with the ball back in the pitch
QUOTES = (("Régis Le Bris", "Sunderland head coach", "“Watch the angle, out of play”",
           "Sky Sports, 3 December 2026", BLUE[2]),
          ("Florian Wirtz", "Liverpool, the scorer", "From above, “not completely over the line”",
           "Liverpool FC's website", RED[2]),
          ("Keith Hackett", "Former referees' chief", "Backed the VAR: “no conclusive camera angle”",
           "Football Insider, 3 December 2026", ACCENT))
ANSWER_TOP = Top(edge_x=860.0, mid_y=470.0, scale=18.0)


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin = T.parts[0][0]
    chases, back = T.when("0.1", "Dominik Szoboszlai chases"), T.when("0.1", "and brings it back")
    attack = T.when("0.1", "and the attack ends")
    checks, stands, espn = T.at("0.2"), T.when("0.2", "and the goal stands"), T.when("0.2", "ESPN reports")
    coach, wirtz, chief = T.at("0.3"), T.when("0.3", "Wirtz said"), T.when("0.3", "A former referees' chief")
    looks, measured, out = T.at("0.4"), T.when("0.4", "So I measured it"), T.when("0.4", "The whole ball was out")
    how = T.at("0.5")

    def frame_at(t: float) -> float:
        return float(np.interp(t, [chases - 0.3, back, back + 0.6, attack + 0.4], [PUSH, FURTHEST, FURTHEST, LAST]))

    # ---- 1: the run, drawn through the fitted camera
    def run(t):
        n = frame_at(t)
        c = K.live(n, real=False, since=PUSH)
        if n > PUSH + 0.5:                 # the ball's path so far, over the drawing's own faint trail
            to = K.to_screen(n)
            pts = [to((p[0], p[1], 0.0)) for p in K.path(PUSH, n)]
            c.line(pts, fill=(*INK, 150), width=7.0)
            c.line(pts, fill=(*YELLOW, 255), width=3.6)
        K.strap(c, "LIVERPOOL v SUNDERLAND", "2 DECEMBER 2026 · 9TH MINUTE · 0-0", on(t, begin + 0.3, attack), xy=(88.0, 36.0))
        K.lower(c, "THE OPENER", "Wirtz chips it in", "The goal comes from this attack.", on(t, attack), x0=88.0,
                y0=750.0)
        return c.finish()

    # ---- 2: the check
    def check(t):
        c = cut.dark()
        cards.card(K, c, (260.0, 240.0, 1660.0, 470.0), "THE BROADCAST, DURING THE CHECK",
                   "Checking goal: possible ball out of play", source="Liverpool FC's highlights",
                   show=on(t, checks), plate="THE GOAL STANDS", plate_show=on(t, stands))
        cards.card(K, c, (260.0, 510.0, 1660.0, 740.0), "ESPN'S VAR REVIEW", "No angle was conclusive",
                   source="ESPN, 2 December 2026", show=on(t, espn), accent=YELLOW)
        return c.finish()

    # ---- 3: what three people said
    def claims(t):
        c = cut.dark()
        for index, (who, role, said, source, colour) in enumerate(QUOTES):
            x0 = 70.0 + index * 605.0
            quote(K, c, (x0, 270.0, x0 + 570.0, 730.0), who, role, said, source, on(t, (coach, wirtz, chief)[index]),
                  accent=colour)
        return c.finish()

    # ---- 4: the broadcast's own picture at the ball's furthest: it looks on the line
    def picture(t):
        c = Canvas(*K.size, background=DARK)
        stills.two(K, c, K.footage, box=TWO_BOX, edge=0.0, rule=0.0, outline=0.0, words=0.0)
        stills.chip(K, c, ((TWO_BOX[0] + TWO_BOX[2]) / 2, TWO_BOX[1] + 28), "IT LOOKS ON THE LINE", YELLOW,
                    on(t, looks + 0.3), anchor="mt", face=K.f_label)
        return c.finish()

    # ---- 5: the answer, from straight above at true scale
    def answer(t):
        c = Canvas(*K.size, background=DARK)
        top_view(K, c, ANSWER_TOP, (0.0, 0.0, float(K.size[0]), 1008.0), K.past, edge=on(t, measured + 0.4),
                 rule=on(t, measured + 1.0), gap=on(t, out), gap_label="4.2 CM", verdict="OUT", verdict_show=on(t, out))
        K.strap(c, "FRAME 379, FROM STRAIGHT ABOVE", "TO TRUE SCALE · MEASURED FROM TWO CAMERAS", on(t, measured),
                xy=(56.0, 150.0))
        K.lower(c, "THE ANSWER", "Out, by about 4 to 5 cm", "4.2 cm on the main camera, about 5 on the low one.",
                on(t, out + 0.6, how + 1.6))
        return c.finish()

    return [(begin, run, 0.0), (checks - 0.25, check, 0.4), (coach - 0.25, claims, 0.4), (looks - 0.25, picture, 0.4),
            (measured - 0.25, answer, 0.5)]
