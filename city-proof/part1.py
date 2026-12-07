"""Part 1, two dials: the title, then football's two dials side by side. How sure you must be to make a call (Law 5:
the referee's opinion, with no percentage), and how wrong a call must look before someone changes it (the VAR's
clear and obvious error; in our first film, the FA commission's obvious error)."""
from __future__ import annotations

import math

from engine import font
from cpf.cards import card, gauge, note, screen, whistle
from cpf.drawing import ACCENT, BAHN, MUTE, SOFT, TITLE, YELLOW, on

LEFT, RIGHT = (550.0, 520.0), (1370.0, 520.0)
R = 220.0
TITLE_WIDTH = 760.0     # each dial's question on one line


def beats(cut):
    T, K = cut.T, cut.K
    begin, dials = T.parts[1][0], T.at("1.1")
    first, laws = T.at("1.2"), T.when("1.2", "The Laws say")
    percentage = T.when("1.2", "There is no percentage")
    second, stands = T.at("1.3"), T.when("1.3", "The referee's decision stands")
    yoro = T.when("1.3", "In Leny Yoro's red card")
    both = T.at("1.4")
    f_second = font(BAHN, 44, "Bold SemiCondensed")

    def title(t):
        """The video's title in the largest letters the film has, and under it what it compares."""
        c = cut.dark()
        a = int(255 * on(t, begin + 0.15, dials - 0.05, 0.35))
        c.text((960, 520.0), TITLE[0].upper(), K.f_huge, (255, 255, 255, a), anchor="ms")
        c.spaced((960, 610.0), TITLE[1].upper(), f_second, (*ACCENT, a), tracking=6.0, anchor="m")
        c.text((960, 680.0), "The Court of Arbitration for Sport, 2020 · The Premier League's Commission, 2026", K.f_sub,
               (*MUTE, a), anchor="ms")
        return c.finish()

    def two_dials(t):
        c = cut.dark()
        k = on(t, dials - 0.1, None, 0.5)
        # both dials, then the first, then the second, then both again
        a, b, d = on(t, first), on(t, second), on(t, both)
        left_lit, right_lit = 1.0 - 0.65 * b * (1.0 - d), 1.0 - 0.65 * a * (1.0 - b)
        # the first dial: no figures on it, and a needle that will not settle
        wobble = 0.5 + 0.09 * math.sin(2.1 * t) + 0.04 * math.sin(5.3 * t)
        gauge(K, c, LEFT, R, k * (0.45 + 0.55 * left_lit), needle=wobble, colour=ACCENT, lit=left_lit,
              title="How sure must you be to decide?", title_face=K.f_mid, title_width=TITLE_WIDTH)
        needle = 0.25 + 0.6 * on(t, stands, None, 1.2)
        gauge(K, c, RIGHT, R, k * (0.45 + 0.55 * right_lit), needle=needle, colour=YELLOW, lit=right_lit,
              title="How wrong must it look to overturn?", title_face=K.f_mid, title_width=TITLE_WIDTH,
              marks=((0.85, "CLEAR AND OBVIOUS", on(t, stands + 0.6), YELLOW),))
        a = on(t, laws) * (0.45 + 0.55 * left_lit)
        if a > 0.01:
            whistle(c, (LEFT[0] - 190.0, 640.0), 60.0, ACCENT, a)
            c.text((LEFT[0] - 140.0, 652.0), "LAW 5 · THE REFEREE'S OPINION", K.f_mid, (255, 255, 255, int(255 * a)),
                   anchor="ls")
            note(K, c, (LEFT[0] - 140.0, 690.0), "theifab.com, Laws of the Game 2026/27", a)
        p = on(t, percentage) * (0.45 + 0.55 * left_lit)
        if p > 0.01:
            c.plate((LEFT[0], 760.0), "NO PERCENTAGE IN THE LAWS", K.f_label, fill=(16, 20, 26, int(255 * p)),
                    back=(*ACCENT, int(255 * p)), pad=(14, 9), anchor="mm", radius=6)
        s = on(t, stands) * (0.45 + 0.55 * right_lit)
        if s > 0.01:
            screen(c, (RIGHT[0] - 200.0, 636.0), 60.0, YELLOW, s)
            c.text((RIGHT[0] - 150.0, 652.0), "VAR · CLEAR AND OBVIOUS ERROR", K.f_mid, (255, 255, 255, int(255 * s)),
                   anchor="ls")
            note(K, c, (RIGHT[0] - 150.0, 690.0), "theifab.com, the VAR protocol", s)
        card(K, c, (RIGHT[0] - 330.0, 740.0, RIGHT[0] + 330.0, 975.0), "OUR FIRST FILM · THE YORO RED CARD",
             "The FA commission's test", "Was the sending-off an obvious error?", show=on(t, yoro, both), accent=YELLOW,
             title_face=K.f_mid)
        b = on(t, both + 0.2)
        if b > 0.01:
            c.text((960.0, 880.0), "TRIBUNALS RUN ON THE SAME TWO DIALS", K.f_big, (255, 255, 255, int(255 * b)),
                   anchor="ms")
            note(K, c, (960.0, 930.0), "How sure to decide. How wrong before overturning.", b, anchor="ms", colour=SOFT,
                 face=K.f_body)
        return c.finish()

    return [(begin, title, 0.0), (dials - 0.25, two_dials, 0.5)]
