"""Part 1, the rule: the title, then the line from straight above at true scale with Laws 9, 1 and 2 beside it; a
ball slides out across the line and stays in until its centre is one radius past the outer edge; last, goal-line
technology applies the same test, on the goal line only."""
from __future__ import annotations

import numpy as np

from analysis import pitch
from engine import Canvas, font, wrap
from lvs import cards
from lvs.cards import Top, alpha, line_in, top_view
from lvs.drawing import ACCENT, BAHN, DARK, FILM_BOX, FURTHEST, MUTE, THRESHOLD, TITLE, YELLOW, on
from lvs.stills import chip

LAWS = (("LAW 9 · OUT OF PLAY", "The whole ball over the touchline", "On the ground or in the air."),
        ("LAW 1 · THE LINES", "The line belongs to the pitch", "The lines belong to the areas they bound."),
        ("LAW 2 · THE BALL", "68 to 70 cm round", "A radius of 10.82 to 11.14 cm."))
LAW_BOXES = ((1240.0, 90.0, 1860.0, 350.0), (1240.0, 380.0, 1860.0, 640.0), (1240.0, 670.0, 1860.0, 930.0))
RULE_BOX = (0.0, 0.0, 1210.0, 1008.0)
RULE_TOP = Top(edge_x=700.0, mid_y=520.0, scale=11.0)


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin, whole = T.parts[1][0], T.at("1.1")
    belongs, still_in = T.when("1.1", "and the line belongs"), T.when("1.1", "So while any part")
    down, legal = T.at("1.2"), T.when("1.2", "A legal ball is")
    largest, width = T.when("1.2", "I use the largest"), T.when("1.2", "The line's width plays no part")
    technology = T.at("1.3")
    f_second = font(BAHN, 44, "Bold SemiCondensed")
    asks = wrap(TITLE[0].upper(), K.f_huge, 1500.0)

    def title(t):
        """The video's title in the largest letters the film has, and under it how it was answered."""
        c = cut.dark()
        a = int(255 * on(t, begin + 0.15, whole - 0.05, 0.35))
        y = 520.0 - 80.0 * (len(asks) - 1)
        for row in asks:
            c.text((960, y), row, K.f_huge, (255, 255, 255, a), anchor="ms")
            y += 160.0
        c.spaced((960, y - 72.0), TITLE[1].upper(), f_second, (*ACCENT, a), tracking=6.0, anchor="m")
        c.text((960, y + 2.0), "Liverpool v Sunderland · 2 December 2026", K.f_sub, (*MUTE, a), anchor="ms")
        return c.finish()

    def centre_at(t: float) -> float:
        """The sliding ball's centre, in cm past the line's outer edge."""
        return float(np.interp(t, [still_in, down - 0.3, down + 0.6, legal - 0.6], [-30.0, 4.0, 4.0, 18.0]))

    def rule(t):
        c = cut.dark()
        centre = centre_at(t)
        top_view(K, c, RULE_TOP, RULE_BOX, centre, edge=on(t, down + 0.8), rule=on(t, down + 1.6),
                 radius=on(t, largest), verdict="OUT" if centre >= THRESHOLD else "IN", verdict_show=on(t, still_in),
                 width_label=on(t, width))
        for index, ((kicker, words, body), box) in enumerate(zip(LAWS, LAW_BOXES)):
            cards.card(K, c, box, kicker, words, body, show=on(t, (whole, belongs, legal)[index]), title_face=K.f_mid)
        return c.finish()

    def technology_line(t):
        c = Canvas(*K.size, background=DARK)
        K.inset(c, FURTHEST, FILM_BOX, real=False)
        to = K.to_screen(FURTHEST)
        k = on(t, technology + 0.2)
        goal_line = [to((pitch.LENGTH, y, 0.0)) for y in np.linspace(-34.0, 34.0, 60)]
        line_in(c, goal_line, FILM_BOX, alpha(ACCENT, k), width=7.0)
        post = to((pitch.LENGTH, -pitch.GOAL_HALF, 2.44))
        chip(K, c, (post[0] + 40.0, post[1] - 40.0), "GOAL-LINE TECHNOLOGY: THIS LINE ONLY", ACCENT, k, anchor="lb",
             face=K.f_label)
        K.lower(c, "LAW 1 · GOAL-LINE TECHNOLOGY", "The same test", "On the goal line only.", on(t, technology + 0.4),
                x0=88.0, y0=750.0)
        return c.finish()

    return [(begin, title, 0.5), (whole - 0.25, rule, 0.5), (technology - 0.25, technology_line, 0.45)]
