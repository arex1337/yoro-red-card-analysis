"""Part 2, the ladder: the first dial's three settings as rungs, from the bottom up. More likely than not (English
civil courts, the league's rules), comfortable satisfaction (UEFA's adjudicators, CAS, the anti-doping code), and
sure (criminal courts), which greys out: nobody used it here."""
from __future__ import annotations

from cpf.cards import card, ladder, rows, stamp
from cpf.drawing import ACCENT, AMBER, GREY, MUTE, SOFT, VIOLET, on

X0, BOTTOM, STEP = 150.0, 830.0, 235.0
PANEL = (1210.0, 150.0, 1830.0, 960.0)


def beats(cut):
    T, K = cut.T, cut.K
    begin, rungs = T.parts[2][0], T.at("2.1")
    low, civil = T.at("2.2"), T.when("2.2", "English civil courts")
    rules, serious = T.when("2.2", "and so do the Premier League's"), T.when("2.2", "A serious allegation")
    every = T.when("2.2", "The Commission says it asked")
    middle, wada = T.at("2.3"), T.when("2.3", "The anti-doping code")
    uefa, cas = T.when("2.3", "UEFA's adjudicators used it"), T.when("2.3", "and so did the Court")
    high, nobody = T.at("2.4"), T.when("2.4", "Nobody used it here")

    def the_ladder(t):
        c = cut.dark()
        shows = tuple(on(t, rungs + 0.4 + 0.45 * i, None, 0.4) for i in range(3))
        lit = (on(t, low), on(t, middle), on(t, high))
        # each rung steps back a little while the next is spoken, and the top one greys out for good
        quiet = (0.35 * on(t, middle), 0.35 * on(t, high), on(t, nobody))
        ladder(K, c, X0, BOTTOM, STEP, shows=shows, lit=lit, grey=quiet, colours=(AMBER, VIOLET, (236, 240, 244)),
               rails=on(t, rungs, None, 0.8), labels=1.0, text_width=700.0,
               tags=("2026", "2020", None), tag_show=(on(t, every), on(t, cas), 0.0))
        # what each rung is, and who uses it, on a panel at the right
        k = on(t, low, middle - 0.1)
        if k > 0.01:
            y = card(K, c, PANEL, "THE BALANCE OF PROBABILITIES", "Used by", show=k, accent=AMBER, title_face=K.f_mid,
                     source="The decision, Appendix 7, paras 2-5, pp. 219-220")
            rows(K, c, PANEL[0] + 40, 330.0, (("English civil courts", on(t, civil)),
                                               ("The Premier League's rules", on(t, rules))), k, bullet=AMBER)
            K.lines(c, (PANEL[0] + 40, 500.0), "One civil standard. A serious allegation needs stronger evidence to "
                    "get over the bar, but the bar does not move.", K.f_body, (*SOFT, int(255 * k * on(t, serious))),
                    PANEL[2] - PANEL[0] - 80, 40.0)
            K.lines(c, (PANEL[0] + 40, 700.0), "The Commission, at every stage: had strong and cogent evidence "
                    "proved it on that standard?", K.f_bold, (*AMBER, int(255 * k * on(t, every))),
                    PANEL[2] - PANEL[0] - 80, 40.0)
        k = on(t, middle, high - 0.1)
        if k > 0.01:
            card(K, c, PANEL, "COMFORTABLE SATISFACTION", "Used by", show=k, accent=VIOLET, title_face=K.f_mid,
                 source="WADA Code 3.1 · App 12 p. 327 · App 28 pp. 791, 794")
            rows(K, c, PANEL[0] + 40, 330.0, (("The anti-doping code", on(t, wada)),
                                               ("UEFA's adjudicators", on(t, uefa)),
                                               ("The Court of Arbitration for Sport", on(t, cas))), k, bullet=VIOLET)
            K.lines(c, (PANEL[0] + 40, 560.0), "More than a balance of probability, but less than proof beyond a "
                    "reasonable doubt.", K.f_body, (*SOFT, int(255 * k * on(t, wada + 0.4))), PANEL[2] - PANEL[0] - 80,
                    40.0)
        k = on(t, high)
        if k > 0.01:
            card(K, c, PANEL, "BEYOND REASONABLE DOUBT", "Used by", show=k, accent=GREY, title_face=K.f_mid,
                 source="CPS, Code for Crown Prosecutors, para 4.7")
            rows(K, c, PANEL[0] + 40, 330.0, (("Criminal courts", 1.0),), k, bullet=GREY)
            K.lines(c, (PANEL[0] + 40, 430.0), "A jury must be sure.", K.f_body, (*SOFT, int(255 * k)),
                    PANEL[2] - PANEL[0] - 80, 40.0)
            stamp(K, c, ((PANEL[0] + PANEL[2]) / 2, 640.0), "NOT USED HERE", (236, 240, 244), on(t, nobody, None, 0.5),
                  sub="This was never a criminal case")
        return c.finish()

    return [(begin, the_ladder, 0.5)]
