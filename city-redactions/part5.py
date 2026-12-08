"""Part 5, who decides: the league's rules, W.105.5 (final awards are published on its website) and W.106's two grounds
for redaction as two cards; the rule says nothing of any other ground. The league's line that some redactions are for
medical sensitivities, and a stamp: which ones, not said. No box, appendix or page is shown while the medical reason
is on screen. Then the redaction round as the decision dates it (App 35, p. 914) and as the league dates its own
publications, in order and marked not to scale, with the league's further legal process off the line, undated."""
from __future__ import annotations

from engine import font
from cpf.cards import card, stamp, stamp_title, timeline
from crd.drawing import AMBER, BAHN, MUTE, PLAIN, RULES, SOFT, on

LEAGUE = "‘some … due to medical sensitivities’"
POINTS = ((0.0, "20 July", "Draft decision to the parties"),
          (0.2, "18 August", "Hearing on, among other things, ‘proposed corrections and redactions’"),
          (0.4, "14 September", "The Commission's written ruling"),
          (0.6, "18 September", "Final, unredacted, to the parties"),
          (0.8, "29 September", "The core published, redacted"),
          (1.0, "6 December", "The full decision published"))
DECISION = 4         # the first four dates are the decision's own (App 35, p. 914); the last two the league's


def beats(cut):
    T, K = cut.T, cut.K
    who, rules = T.at("5.1"), T.when("5.1", "The league's rules say")
    may, medical = T.when("5.1", "They let clubs and people"), T.when("5.1", "medically sensitive")
    safeguarding, silent = T.when("5.1", "or confidential in relation"), T.when("5.1", "They do not say whether")
    says, which = T.at("5.2"), T.when("5.2", "It does not say which")
    dates, further = T.at("5.3"), T.when("5.3", "The league also mentions")
    f_quote = font(BAHN, 40, "SemiBold")
    left, right = (120.0, 430.0, 940.0, 640.0), (980.0, 430.0, 1800.0, 640.0)

    def grounds(t):
        c = cut.dark()
        # the title holds until the next sentence, then cross-fades into the rules
        stamp_title(K, c, "Who decides what stays black?", on(t, who - 0.2, rules + 0.4, 0.4), y=520.0)
        k = on(t, rules, None, 0.4)
        if k > 0.01:
            c.spaced((120.0, 112.0), "PREMIER LEAGUE RULES 2026/27 · SECTION W", K.f_kicker, (*RULES, int(255 * k)), tracking=3.0)
        card(K, c, (120.0, 150.0, 1800.0, 300.0), "RULE W.105.5", "Final awards are published on the league's website", show=k,
             accent=RULES, title_face=K.f_mid)
        h = on(t, may, None, 0.4)
        if h > 0.01:
            c.text((120.0, 394.0), "W.106: CLUBS AND PEOPLE BOUND BY THE RULES MAY APPLY TO REDACT INFORMATION THAT IS",
                   K.f_bold, (255, 255, 255, int(255 * h)), anchor="ls")
        card(K, c, left, "(A)", "Medically sensitive", show=on(t, medical - 0.1, None, 0.35), accent=RULES, title_face=K.f_big)
        card(K, c, right, "(B)", "Confidential in relation to safeguarding", show=on(t, safeguarding - 0.1, None, 0.35),
             accent=RULES, title_face=K.f_big)
        n = on(t, silent, says, 0.4)
        if n > 0.01:
            c.text((960.0, 730.0), "Anything else? The rule does not say.", K.f_mid, (255, 255, 255, int(255 * n)), anchor="ms")
        p = on(t, says, None, 0.4)
        if p > 0.01:
            box = (120.0, 690.0, 940.0, 880.0)
            layer = K.sheet(c, box)
            K.card(layer, box, "THE PREMIER LEAGUE · 6 DECEMBER 2026", accent=PLAIN)
            K.lines(layer, (box[0] + 36.0, box[1] + 116.0), LEAGUE, f_quote, (*PLAIN, 255), box[2] - box[0] - 80.0, 50.0)
            c.stamp(layer, p)
        stamp(K, c, ((left[0] + left[2]) / 2 + 40.0, left[3] - 30.0), "WHICH ONES: NOT SAID", SOFT,
              on(t, which, None, 0.3), angle=-5.0, face=K.f_mid)
        return c.finish()

    def round_dated(t):
        c = cut.dark()
        k = on(t, dates - 0.3, None, 0.4)
        c.spaced((120.0, 200.0), "THE REDACTION ROUND, BY ITS DATES", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        # the dates are spaced evenly so that every label has room, and the line under the heading says so (7 December)
        c.text((120.0, 244.0), "Not to scale", K.f_note, (*MUTE, int(255 * k)), anchor="ls")
        x0, x1, y = 230.0, 1690.0, 560.0
        shows = [on(t, dates + 0.2 + 0.35 * index, None, 0.35) for index in range(len(POINTS))]
        decision = [s if index < DECISION else 0.0 for index, s in enumerate(shows)]
        league = [s if index >= DECISION else 0.0 for index, s in enumerate(shows)]
        timeline(K, c, x0, x1, y, POINTS, decision, grow=k, colour=AMBER, width=260.0)
        timeline(K, c, x0, x1, y, POINTS, league, grow=k, colour=PLAIN, width=260.0)
        # who gives each date
        for first, last, words, colour, at in ((0, DECISION - 1, "THE DECISION · APPENDIX 35, P. 914", AMBER, dates + 0.2),
                                                (DECISION, len(POINTS) - 1, "THE LEAGUE", PLAIN, dates + 0.2 + 0.35 * DECISION)):
            s = on(t, at, None, 0.4)
            if s <= 0.01:
                continue
            a, b = x0 + (x1 - x0) * POINTS[first][0] - 40.0, x0 + (x1 - x0) * POINTS[last][0] + 40.0
            c.line([(a, 470.0), (a, 458.0), (b, 458.0), (b, 470.0)], fill=(*colour, int(220 * s)), width=1.6, round_caps=False)
            c.text(((a + b) / 2, 444.0), words, K.f_small, (*colour, int(255 * s)), anchor="ms")
        # the league's further legal process: off the line, with no date
        f = on(t, further, None, 0.4)
        if f > 0.01:
            box = (1180.0, 790.0, 1800.0, 950.0)
            c.dashed([(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3]), (box[0], box[1])],
                     fill=(*PLAIN, int(200 * f)), width=1.6, dash=9.0, gap=7.0)
            K.lines(c, (box[0] + 26.0, box[1] + 48.0), "‘a further legal process regarding redactions’", K.f_bold,
                    (*PLAIN, int(255 * f)), box[2] - box[0] - 50.0, 38.0)
            c.text((box[0] + 26.0, box[3] - 22.0), "The league · no date given", K.f_note, (*MUTE, int(255 * f)), anchor="ls")
        return c.finish()

    return [(who - 0.3, grounds, 0.5), (dates - 0.3, round_dated, 0.5)]
