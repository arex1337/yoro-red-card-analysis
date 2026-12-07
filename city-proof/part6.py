"""Part 6, what now: the second dial returns. The Appeal Board (three members, a chair who has held judicial office)
is not a second CAS: CAS heard City's appeal afresh, the Board reviews the evidence the Commission heard. What it can
do, and when the league expects its decision; the sanction comes later, before the Commission."""
from __future__ import annotations

from cpf.cards import calendar, card, chip, gauge, note, screen
from cpf.drawing import AMBER, MUTE, SOFT, VIOLET, YELLOW, on

POWERS = (("ALLOW", "can allow"), ("DISMISS", "dismiss it"), ("SEND BACK", "send the case back"),
          ("ANY OTHER ORDER", "or make any other order"))


def beats(cut):
    T, K = cut.T, cut.K
    begin, back = T.parts[6][0], T.at("6.1")
    appealed, chair = T.at("6.2"), T.when("6.2", "Under the league's rules")
    second, afresh = T.when("6.2", "It is not a second CAS"), T.when("6.2", "In 2020, CAS heard")
    review, fresh = T.when("6.2", "This appeal is a review"), T.when("6.2", "New evidence comes in")
    record = T.when("6.2", "Like a VAR")
    can, expects = T.at("6.3"), T.when("6.3", "The league expects")
    later, depends = T.when("6.3", "Any punishment"), T.when("6.3", "Nothing in this film")

    def board(t):
        c = cut.dark()
        k = on(t, back - 0.1)
        gauge(K, c, (960.0, 560.0), 250.0, k, needle=0.25 + 0.6 * on(t, back + 0.3, None, 1.2), colour=YELLOW,
              title="How wrong must it look to overturn?", title_face=K.f_big)
        a = on(t, appealed)
        if a > 0.01:
            c.plate((960.0, 700.0), "CITY'S APPEAL · AN APPEAL BOARD OF THREE", K.f_mid, fill=(16, 20, 26, int(255 * a)),
                    back=(*YELLOW, int(255 * a)), pad=(18, 11), anchor="mm", radius=6)
        b = on(t, chair)
        if b > 0.01:
            c.text((960.0, 800.0), "Its chair has held judicial office", K.f_bold, (255, 255, 255, int(255 * b)),
                   anchor="ms")
            note(K, c, (960.0, 845.0), "Premier League Rule W.77 · the league's statement of 6 December 2026", b,
                 anchor="ms")
        return c.finish()

    def not_cas(t):
        c = cut.dark()
        k = on(t, second - 0.1)
        if k > 0.01:
            c.text((960.0, 150.0), "NOT A SECOND CAS", K.f_head, (255, 255, 255, int(255 * k)), anchor="ms")
        card(K, c, (110.0, 230.0, 930.0, 560.0), "CAS, 2020", "Heard afresh", "City's appeal, on the facts and the law.",
             show=on(t, afresh), accent=VIOLET, source="CAS Code, R57")
        card(K, c, (990.0, 230.0, 1810.0, 560.0), "THE APPEAL BOARD", "A review of the evidence",
             "The evidence the Commission heard.", show=on(t, review), accent=YELLOW,
             source="Premier League Rule W.92")
        # under the Board's card, what it may add; under CAS's, what the Board is like
        f = on(t, fresh)
        if f > 0.01:
            c.text((990.0, 680.0), "NEW EVIDENCE: ONLY WITH PERMISSION", K.f_mid, (255, 255, 255, int(255 * f)), anchor="ls")
            y = K.lines(c, (992.0, 722.0), "and only if it could not have been found before with reasonable effort",
                        K.f_body, (*SOFT, int(255 * f)), 800.0, 38.0)
            note(K, c, (992.0, y + 8), "Premier League Rule W.88", f)
        r = on(t, record)
        if r > 0.01:
            screen(c, (180.0, 720.0), 110.0, YELLOW, r)
            c.text((280.0, 680.0), "LIKE A VAR WITH THE FOOTAGE", K.f_mid, (255, 255, 255, int(255 * r)), anchor="ls")
            K.lines(c, (282.0, 722.0), "It works from the record. It does not replay the match.", K.f_body,
                    (*SOFT, int(255 * r)), 930.0 - 282.0, 38.0)
        return c.finish()

    def next_steps(t):
        c = cut.dark()
        k = on(t, can - 0.1)
        if k > 0.01:
            c.text((110.0, 150.0), "THE APPEAL BOARD CAN", K.f_big, (255, 255, 255, int(255 * k)), anchor="ls")
            note(K, c, (110.0, 190.0), "Premier League Rule W.96 · the league's statement of 2 October 2026", k)
        x = 110.0
        for words, phrase in POWERS:
            box = chip(K, c, (x, 270.0), words, YELLOW, on(t, T.when("6.3", phrase)), anchor="lm", face=K.f_mid)
            x = (box[2] if box else x + 200.0) + 24.0
        e = on(t, expects)
        if e > 0.01:
            calendar(c, (200.0, 500.0), 150.0, YELLOW, e, ring=(0, 0))
            c.text((320.0, 480.0), "THE APPEAL: A DECISION EXPECTED IN THE NEW YEAR", K.f_mid,
                   (255, 255, 255, int(255 * e)), anchor="ls")
            note(K, c, (322.0, 522.0), "The league's statement of 6 December 2026", e)
        s = on(t, later)
        if s > 0.01:
            calendar(c, (200.0, 720.0), 150.0, SOFT, s)
            c.text((320.0, 700.0), "ANY SANCTION: LATER, AT A SEPARATE HEARING", K.f_mid, (255, 255, 255, int(255 * s)),
                   anchor="ls")
            note(K, c, (322.0, 742.0), "Before the Commission · the league's statement of 6 December 2026", s)
        d = on(t, depends)
        if d > 0.01:
            c.text((110.0, 900.0), "NOTHING IN THIS FILM DEPENDS ON HOW EITHER GOES", K.f_big, (255, 255, 255, int(255 * d)),
                   anchor="ls")
        return c.finish()

    return [(begin, board, 0.5), (second - 0.25, not_cas, 0.5), (can - 0.25, next_steps, 0.5)]
