"""Part 6, how sure: what was measured and how closely (the two clocks, the ball's curl), what was assumed (the
goalkeeper's reach), and the two things no picture here can settle."""
from __future__ import annotations

from schade import cards
from schade.drawing import ACCENT, INK, MUTE, SOFT, YELLOW, on, tint

ROWS = (("The two clocks", "WITHIN 2 FRAMES", "MEASURED",
         "At one end of that range, Yoro's boot is hidden for a frame or two, and the ball's path does not change there."),
        ("The ball's curl, once it is clear", "4 TO 8°", "MEASURED",
         "On both cameras, with nothing touching it. It fits the spin from Schade's sole."),
        ("The goalkeeper's reach", "1 TO 1.5 m", "ASSUMED",
         "Moved 20 cm either way, the hardest shot in the first 0.7 s still passes within 1.4 m of him."))
UNKNOWN = (("Did Schade's foot touch Yoro's shin?", "THE PICTURES CANNOT PROVE IT"),
           ("Was the hand on his arm a foul?", "THE REFEREE'S JUDGEMENT"))
BOX = (200.0, 96.0, 1720.0, 968.0)


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin = T.parts[6][0]
    starts = [T.at(key) for key in ("6.2", "6.3", "6.4")]
    details = [T.when("6.2", "At one end of that range"), T.when("6.3", "Nothing is touching it"), T.when("6.4", "Move him 20 centimetres")]
    unsettled = T.at("6.5")
    unknown_at = [T.when("6.5", "whether Schade's foot touched"), T.when("6.5", "and whether that hand")]

    def sure(t):
        c = cut.dark()
        show = on(t, begin + 0.2)
        if show <= 0.01:
            return c.finish()
        x0, y0, x1, y1 = BOX
        sheet = K.sheet(c, BOX)
        K.card(sheet, BOX, "HOW SURE IS ALL THIS?")
        for index, (title, figure, kind, detail) in enumerate(ROWS):
            k = on(t, starts[index] + 0.1)
            if k <= 0.01:
                continue
            k *= 1.0 - 0.35 * on(t, (starts + [unsettled])[index + 1])     # the row being read is the brightest
            y = y0 + 150.0 + index * 152.0
            colour = ACCENT if kind == "MEASURED" else YELLOW
            sheet.text((x0 + 40, y), title, K.f_mid, tint((255, 255, 255), k), anchor="ls")
            sheet.text((x1 - 40, y + 6), figure, K.f_big, tint(colour, k), anchor="rs")
            sheet.plate((x1 - 40, y + 30), kind, K.f_small, fill=tint(INK, k), back=tint(colour, k), pad=(10, 6), anchor="rt", radius=5)
            d = on(t, details[index]) * k
            if d > 0.01:
                K.lines(sheet, (x0 + 40, y + 46), detail, K.f_body, tint(SOFT, d), 1040.0, 38.0)
        k = on(t, unsettled)
        if k > 0.01:
            y = y0 + 642.0
            sheet.line([(x0 + 40, y), (x1 - 40, y)], fill=tint(MUTE, 0.6 * k), width=2.0, round_caps=False)
            sheet.spaced((x0 + 40, y + 56), "NOT MEASURABLE", K.f_kicker, tint(YELLOW, k), tracking=3.5)
            for index, (question, answer) in enumerate(UNKNOWN):
                q = on(t, unknown_at[index])
                if q <= 0.01:
                    continue
                row = y + 122.0 + index * 66.0
                sheet.text((x0 + 40, row), question, K.f_mid, tint((255, 255, 255), q), anchor="ls")
                sheet.text((x1 - 40, row), answer, K.f_bold, tint(YELLOW, q), anchor="rs")
        c.stamp(sheet, show)
        return c.finish()

    return [(begin, sure, 0.5)]
