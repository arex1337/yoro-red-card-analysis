"""Part 7, should he have been sent off again: what each reading of the foul gives, with the two the figures rule
out; the two pundits against the figures; what the video assistant could and could not do; and the answer."""
from __future__ import annotations

from engine import font
from schade import cards
from schade.drawing import ACCENT, BAHN, CARD, INK, MUTE, RED, SOFT, YELLOW, on, tint

READINGS = (("No foul", "GOAL KICK", "NO CARD"),
            ("A careless challenge for the ball, stopping a promising attack", "PENALTY", "NO CARD"),
            ("A reckless challenge", "PENALTY", "SECOND YELLOW"),
            ("Denying an obvious goal-scoring opportunity", "PENALTY", "SECOND YELLOW"),
            ("A hold that stops a promising attack", "PENALTY", "SECOND YELLOW"))
ROW_Y = (270.0, 370.0, 470.0, 570.0, 700.0)    # each reading's line; the last two have notes under them
TABLE = (120.0, 96.0, 1800.0, 968.0)
ASSISTANT = (("Review the penalty", "YES, AND THE CARD WITH IT", True),
             ("Review the corner", "NO", False),
             ("Review a missed second yellow on its own", "NO", False),
             ("Anything, once the corner was taken", "NOTHING", False))
ANSWER = (("PENALTY:", "PROBABLY.", ACCENT), ("SECOND YELLOW:", "PROBABLY NOT.", ACCENT), ("CORNER:", "NEVER.", RED[2]))


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin = T.parts[7][0]
    judged, narrowed = T.when("7.1", "It depends on what the referee judges"), T.when("7.1", "but the figures narrow it down")
    read_at = [T.when("7.2", "No foul"), T.when("7.2", "A careless challenge"), T.when("7.2", "A reckless one"),
               T.when("7.2", "Denying an obvious goal-scoring"), T.at("7.3")]
    none_at = T.when("7.2", "but on these figures there was none")
    one_hand, league, effect = T.when("7.3", "But this was one hand"), T.when("7.3", "This season"), T.when("7.3", "I cannot find the effect")
    pundits = T.at("7.4")
    right_at, yellow_at, by_then = T.when("7.4", "was right that"), T.when("7.4", "His card was a yellow"), T.when("7.4", "But by then")
    hackett, fits = T.when("7.4", "Keith Hackett's reading"), T.when("7.4", "fits the figures")
    assistant = T.at("7.5")
    stepped = T.when("7.5", "Gallagher said it could have stepped in")
    could_at = [T.when("7.5", "For the penalty it could"), T.when("7.5", "It could not review the corner"),
                T.when("7.5", "or a missed second yellow"), T.when("7.5", "And once the corner was taken")]
    with_card = T.when("7.5", "and the card could have come with it")
    reading = T.at("7.6")
    answer_at = [T.when("7.6", "probably a penalty"), T.when("7.6", "probably no second yellow"), T.when("7.6", "and never a corner")]
    f_answer = font(BAHN, 96, "Bold Condensed")

    # ---- 1: the readings
    def readings(t):
        c = cut.dark()
        show = on(t, begin + 0.2)
        if show <= 0.01:
            return c.finish()
        x0, y0, x1, y1 = TABLE
        sheet = K.sheet(c, TABLE)
        K.card(sheet, TABLE, "WHAT EACH READING OF THE FOUL GIVES")
        col_restart, col_card = x0 + 1000.0, x0 + 1270.0
        head = on(t, judged)
        for x, words in ((x0 + 40, "IF THE REFEREE JUDGES IT"), (col_restart, "RESTART"), (col_card, "YORO")):
            sheet.spaced((x, y0 + 112), words, K.f_kicker, tint(MUTE, head), tracking=3.0)
        k = on(t, narrowed)
        if k > 0.01:
            sheet.plate((x1 - 40, y0 + 34), "THE FIGURES NARROW IT DOWN", K.f_label, fill=tint(INK, k), back=tint(ACCENT, k), pad=(13, 8),
                        anchor="rt", radius=6)
        for index, (words, restart, card) in enumerate(READINGS):
            k = on(t, read_at[index])
            if k <= 0.01:
                continue
            y = ROW_Y[index]
            struck = on(t, none_at) if index == 3 else 0.0
            dim = 1.0 - 0.45 * max(struck, on(t, effect) if index == 4 else 0.0)
            ink = tint((255, 255, 255), k * dim)
            bottom = K.lines(sheet, (x0 + 40, y), words, K.f_mid, ink, 930.0, 40.0)
            sheet.text((col_restart, y), restart, K.f_mid, tint(ACCENT if restart == "GOAL KICK" else (255, 255, 255), k * dim), anchor="ls")
            if card == "NO CARD":
                sheet.text((col_card, y), card, K.f_mid, tint(ACCENT, k * dim), anchor="ls")
            else:
                cards.card_icon(sheet, (col_card, y - 36), YELLOW, 40.0, k * dim)
                sheet.text((col_card + 46, y), card, K.f_mid, tint(YELLOW, k * dim), anchor="ls")
            if struck > 0.01:
                width = sheet.text_width(words, K.f_mid)
                cards.strike(sheet, x0 + 34, x0 + 46 + min(width, 930.0), y - 13, struck, colour=CARD)
                cards.strike(sheet, col_restart - 6, x1 - 40, y - 13, ramp_after(struck), colour=CARD)
                n = on(t, none_at + 0.5)
                if n > 0.01:
                    sheet.plate((x0 + 40, bottom - 22), "NO OBVIOUS GOAL-SCORING OPPORTUNITY ON THESE FIGURES", K.f_label, fill=tint(INK, n),
                                back=tint(ACCENT, n), pad=(13, 7), anchor="lt", radius=6)
            if index == 4:
                h = on(t, one_hand)
                if h > 0.01:
                    sheet.text((x0 + 40, y + 46), "One hand, a third of a second, with no sign that it slowed Schade", K.f_body, tint(SOFT, h),
                               anchor="ls")
                p = on(t, league)
                if p > 0.01:
                    sheet.text((x0 + 40, y + 90), "The Premier League this season: clear holding, with a clear effect", K.f_body,
                               tint(SOFT, p), anchor="ls")
                e = on(t, effect)
                if e > 0.01:
                    sheet.plate((col_card, y + 30), "EFFECT NOT FOUND", K.f_label, fill=tint(INK, e), back=tint(ACCENT, e), pad=(13, 8),
                                anchor="lt", radius=6)
        c.stamp(sheet, show)
        return c.finish()

    def ramp_after(k: float) -> float:
        """The second half of a strike, which follows the first along the row."""
        return max(0.0, min(1.0, (k - 0.5) * 2.0))

    # ---- 2: the pundits against the figures
    def mark_row(sheet, x: float, y: float, good: bool, words: str, below: str | None, k: float, k_below: float):
        """A tick or a cross, a line in capitals beside it, and under it a line of how the figures read it."""
        if k <= 0.01:
            return
        colour = ACCENT if good else RED[2]
        (cards.tick if good else cards.cross)(sheet, (x + 18, y - 12), 30.0, colour, k)
        after = K.lines(sheet, (x + 56, y), words, K.f_bold, tint((255, 255, 255), k), 700.0, 36.0)
        if below and k_below > 0.01:
            K.lines(sheet, (x + 56, after + 4), below, K.f_body, tint(SOFT, k_below), 700.0, 36.0)

    def pundit_cards(t):
        c = cut.dark()
        left, right = (110.0, 170.0, 930.0, 860.0), (990.0, 170.0, 1810.0, 860.0)
        K.claim(c, left, "DERMOT GALLAGHER, SKY SPORTS", "Penalty, and a second yellow for Yoro", "Sky Sports, Ref Watch, 30 November 2026",
                on(t, pundits - 0.1))
        K.claim(c, right, "KEITH HACKETT, FORMER REFEREES' CHIEF", "Penalty, no card", "Football Insider, 28 November 2026",
                on(t, pundits + 0.15), verdict="FITS THE FIGURES", verdict_show=on(t, fits))
        sheet = K.sheet(c, left)
        mark_row(sheet, left[0] + 30, left[1] + 310, True, "“He actually plays Schade”", "Yes: Yoro played Schade, not the ball",
                 on(t, right_at), on(t, right_at + 0.6))
        mark_row(sheet, left[0] + 30, left[1] + 420, False, "A yellow: the card for denying an obvious goal-scoring opportunity",
                 "By then, Schade's own touch had turned the ball away from goal", on(t, yellow_at), on(t, by_then))
        c.stamp(sheet, 1.0)
        sheet = K.sheet(c, right)
        mark_row(sheet, right[0] + 30, right[1] + 310, True, "A careless challenge: a penalty, and no card", None, on(t, hackett + 0.4), 0.0)
        c.stamp(sheet, 1.0)
        return c.finish()

    # ---- 3: what the video assistant could do
    def video_assistant(t):
        c = cut.dark()
        box = (260.0, 150.0, 1660.0, 880.0)
        show = on(t, assistant)
        if show <= 0.01:
            return c.finish()
        sheet = K.sheet(c, box)
        K.card(sheet, box, "WHAT THE VIDEO ASSISTANT REFEREE COULD DO")
        k = on(t, stepped)
        if k > 0.01:
            sheet.text((box[0] + 40, box[1] + 120), "Gallagher, on Sky: it could have stepped in", K.f_body, tint(SOFT, k), anchor="ls")
        for index, (words, result, good) in enumerate(ASSISTANT):
            k = on(t, could_at[index])
            if k <= 0.01:
                continue
            y = box[1] + 240.0 + index * 120.0
            colour = ACCENT if good else RED[2]
            (cards.tick if good else cards.cross)(sheet, (box[0] + 58, y - 14), 34.0, colour, k)
            sheet.text((box[0] + 100, y), words, K.f_mid, tint((255, 255, 255), k), anchor="ls")
            r = on(t, with_card) if index == 0 else k
            sheet.text((box[2] - 40, y), result if index else ("YES" if r < 0.5 else result), K.f_mid, tint(colour, k), anchor="rs")
        c.stamp(sheet, show)
        return c.finish()

    # ---- 4: the answer
    def answer(t):
        c = cut.dark()
        box = (380.0, 210.0, 1540.0, 850.0)            # centred on its widest line
        show = on(t, reading)
        if show <= 0.01:
            return c.finish()
        sheet = K.sheet(c, box)
        K.card(sheet, box, "MY READING")
        for index, (label, value, colour) in enumerate(ANSWER):
            k = on(t, answer_at[index])
            if k <= 0.01:
                continue
            y = box[1] + 230.0 + index * 150.0
            sheet.text((box[0] + 50, y), label, f_answer, tint((255, 255, 255), k), anchor="ls")
            sheet.text((box[0] + 78 + sheet.text_width(label, f_answer), y), value, f_answer, tint(colour, k), anchor="ls")
        c.stamp(sheet, show)
        return c.finish()

    return [(begin, readings, 0.5), (pundits - 0.3, pundit_cards, 0.5), (assistant - 0.3, video_assistant, 0.5), (reading - 0.3, answer, 0.5)]
