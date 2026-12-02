"""Part 1, three questions: who touched the ball last, whether the foul denied an obvious goal-scoring
opportunity, and which card; each opens on what the Laws say (the restarts, the four considerations of Law 12, the
cautions with a penalty)."""
from __future__ import annotations

from engine import font, ramp, wrap
from schade import cards
from schade.drawing import ACCENT, BAHN, MUTE, SOFT, TITLE, YELLOW, on, tint

RESTARTS = (("Last touch by an attacker", "GOAL KICK", "LAW 16"),
            ("Last touch by a defender", "CORNER", "LAW 17"),
            ("A foul in the area, ball in play", "PENALTY", "LAW 12"))
CARD_RULES = (("Denying an obvious goal-scoring opportunity, challenging for the ball", "YELLOW", YELLOW),
              ("Stopping a promising attack, challenging for the ball", "NO CARD", ACCENT),
              ("Stopping a promising attack with a hold", "YELLOW", YELLOW),
              ("Reckless", "YELLOW", YELLOW))
DIMMED = 0.35


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin, three = T.parts[1][0], T.at("1.1")
    one, corner_meant, if_schade = T.at("1.2"), T.when("1.2", "A corner means"), T.when("1.2", "If it was Schade")
    two = T.at("1.3")
    named = [T.when("1.3", phrase) for phrase in ("the distance to goal", "the direction of play", "how likely the attacker",
                                                    "and where the defenders")]
    third, booked = T.at("1.4"), T.when("1.4", "Yoro was already")
    answer, judged = T.at("1.5"), T.when("1.5", "The third is partly")
    f_second = font(BAHN, 44, "Bold SemiCondensed")
    asks = wrap(TITLE[0].upper(), K.f_huge, 1500.0)

    def shows(t):
        return [on(t, three + 0.1 + 0.35 * index) for index in range(3)]

    def lit(t):
        values = []
        for a, b in ((one, two), (two, third), (third, answer)):
            inside = ramp(t, a - 0.2, a + 0.2) * (1.0 - ramp(t, b - 0.2, b + 0.2))
            values.append(DIMMED + (1.0 - DIMMED) * max(inside, 1.0 - ramp(t, one - 0.2, one + 0.2), ramp(t, answer - 0.2, answer + 0.2)))
        return values

    def top(c, t):
        cards.header(K, c, shows(t), lit(t), notes=("THE PICTURES CAN ANSWER", "THE PICTURES CAN ANSWER", "PARTLY THE REFEREE'S JUDGEMENT"),
                     note_colours=(ACCENT, ACCENT, YELLOW), note_show=[on(t, answer), on(t, answer + 0.3), on(t, judged)])

    def title(t):
        """The video's title, in the largest letters the film has, and under it how it was answered."""
        c = cut.dark()
        a = int(255 * on(t, begin + 0.15, three - 0.05, 0.35))
        y = 520.0 - 80.0 * (len(asks) - 1)
        for row in asks:
            c.text((960, y), row, K.f_huge, (255, 255, 255, a), anchor="ms")
            y += 160.0
        c.spaced((960, y - 72.0), TITLE[1].upper(), f_second, (*ACCENT, a), tracking=6.0, anchor="m")
        c.text((960, y + 2.0), "Manchester United v Brentford · Old Trafford · 28 November 2026", K.f_sub, (*MUTE, a), anchor="ms")
        return c.finish()

    def restarts(t):
        c = cut.dark()
        top(c, t)
        show = on(t, one + 0.1)
        if show > 0.01:
            box = (260.0, 250.0, 1660.0, 790.0)
            sheet = K.sheet(c, box)
            K.card(sheet, box, "THE RESTART, BY WHO TOUCHED IT LAST")
            for index, (when, restart, law) in enumerate(RESTARTS):
                k = on(t, one + 0.4 + 0.45 * index)
                y = box[1] + 160 + index * 112
                sheet.text((box[0] + 40, y), when, K.f_mid, tint((255, 255, 255), k), anchor="ls")
                sheet.text((box[0] + 760, y + 4), restart, K.f_big, tint(ACCENT, k), anchor="ls")
                sheet.text((box[2] - 40, y), law, K.f_label, tint(MUTE, k), anchor="rs")
            k = on(t, corner_meant)
            if k > 0.01:
                y = box[1] + 160 + 112
                x = box[0] + 760 + sheet.text_width("CORNER", K.f_big) + 22
                sheet.plate((x, y - 16), "THE REFEREE'S CALL", K.f_small, fill=tint((8, 12, 16), k), back=tint(YELLOW, k),
                            pad=(10, 6), anchor="lm", radius=5)
            k = on(t, if_schade)
            sheet.text((box[0] + 40, box[3] - 44), "If Schade touched it last, the corner was wrong, whatever else happened.",
                       K.f_body, tint(SOFT, k), anchor="ls")
            c.stamp(sheet, show)
        return c.finish()

    def considerations(t):
        c, _ = K.scene(K.shot(cut.contact_view), cut.contact_state, keep=True)
        top(c, t)
        for index in range(4):
            cards.tile(K, c, index, show=on(t, named[index]))
        return c.finish()

    def card_rules(t):
        c = cut.dark()
        top(c, t)
        show = on(t, third + 0.1)
        if show > 0.01:
            box = (240.0, 250.0, 1680.0, 790.0)
            sheet = K.sheet(c, box)
            K.card(sheet, box, "INSIDE THE AREA, WITH A PENALTY")
            for index, (offence, card, colour) in enumerate(CARD_RULES):
                k = on(t, third + 0.5 + 0.4 * index)
                y = box[1] + 140 + index * 86
                sheet.text((box[0] + 40, y), offence, K.f_bold, tint((255, 255, 255), k), anchor="ls")
                if card != "NO CARD":
                    cards.card_icon(sheet, (box[2] - 250, y - 38), colour, 44.0, k)
                sheet.text((box[2] - 40, y), card, K.f_mid, tint(colour, k), anchor="rs")
            k = on(t, booked)
            if k > 0.01:
                sheet.plate((box[0] + 36, box[3] - 30), "YORO WAS ALREADY ON A YELLOW: A SECOND ONE SENDS HIM OFF", K.f_label,
                            fill=tint((8, 12, 16), k), back=tint(YELLOW, k), pad=(13, 8), anchor="lb", radius=6)
            c.stamp(sheet, show)
        return c.finish()

    return [(begin, title, 0.5), (three - 0.25, restarts, 0.5), (two - 0.25, considerations, 0.45), (third - 0.25, card_rules, 0.45)]
