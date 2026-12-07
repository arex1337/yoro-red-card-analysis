"""Part 0, the cold open: the 2020 award, then the 2026 decision beside it with the sum the Commission found and
City's denial; then the dial everybody names, and last that dial as one difference among several."""
from __future__ import annotations

from engine import lerp
from cpf.cards import card, chip, clamp, gauge, note, stamp_title
from cpf.drawing import ACCENT, AMBER, GREY, MUTE, SOFT, VIOLET, YELLOW, on

SOLO = (560.0, 190.0, 1360.0, 690.0)
LEFT = (110.0, 190.0, 910.0, 690.0)
RIGHT = (1010.0, 190.0, 1810.0, 690.0)
TILES = ("THE STANDARD OF PROOF", "THE EVIDENCE", "THE TIME LIMIT", "THE SCOPE", "CITY'S EXPLANATION")


def beats(cut):
    T, K = cut.T, cut.K
    begin = T.parts[0][0]
    first, uefa, found = T.at("0.1"), T.when("0.1", "UEFA had decided"), T.when("0.1", "The court found")
    second, runs, million = T.at("0.2"), T.when("0.2", "It runs to 958"), T.when("0.2", "830 million")
    denies = T.when("0.2", "City denies")
    same, quick = T.at("0.3"), T.when("0.3", "The quick explanation")
    several = T.when("0.3", "But read the decision")

    def two_cards(t):
        c = cut.dark()
        slide = on(t, second - 0.3, None, 0.8)
        box = tuple(lerp(SOLO, LEFT, slide))
        y = card(K, c, box, "13 JULY 2020", "Court of Arbitration for Sport", "City's two-season ban from European "
                 "football: set aside.", show=on(t, begin + 0.2, None, 0.5), accent=VIOLET,
                 source="The Commission's decision, Appendix 12, pp. 327-330")
        if y is not None:
            x0, _, x1, y1 = box
            k = on(t, found)
            chip(K, c, (x0 + 36, y1 - 124), "PART OUT OF TIME", GREY, k, anchor="lm")
            chip(K, c, (x0 + 290, y1 - 124), "THE REST NOT PROVEN", VIOLET, on(t, found + 0.6), anchor="lm")
            k = on(t, uefa)
            if k > 0.01:
                K.lines(c, (x0 + 8, y1 + 54), "UEFA's case: money from the company that owned City, passed off as "
                        "sponsorship.", K.f_body, (*SOFT, int(255 * k)), x1 - x0 - 16, 40.0)
        k = on(t, second, None, 0.5)
        y = card(K, c, RIGHT, "6 DECEMBER 2026", "Premier League Independent Commission", "Full decision published: "
                 "958 pages.", show=k, accent=AMBER, body_show=on(t, runs), source="The Commission's decision, core, "
                 "paras 72 and 76, pp. 19-21")
        if y is not None:
            x0, _, x1, y1 = RIGHT
            m = on(t, million)
            if m > 0.01:
                c.text((x0 + 34, y1 - 150), "£830.69M", K.f_big, (*AMBER, int(255 * m * k)), anchor="ls")
                K.lines(c, (x0 + 36, y1 - 110), "over nine seasons, from the company that owned City, recorded as "
                        "sponsorship", K.f_body, (255, 255, 255, int(255 * m * k)), x1 - x0 - 76, 34.0)
            d = on(t, denies)
            if d > 0.01:
                c.plate((x0 + 8, y1 + 50), "CITY DENIES WRONGDOING · UNDER APPEAL", K.f_label,
                        fill=(16, 20, 26, int(255 * d)), back=(*SOFT, int(255 * d)), pad=(14, 9), anchor="lm", radius=6)
        a = on(t, same)
        if a > 0.01:
            c.text((960.0, 905.0), "SAME CLUB · THE SAME KIND OF ALLEGATION · DIFFERENT ANSWERS", K.f_mid,
                   (255, 255, 255, int(255 * a)), anchor="ms")
        return c.finish()

    def dial(t):
        c = cut.dark()
        k = on(t, quick - 0.15, None, 0.4)
        swing = on(t, quick + 0.6, None, 1.4)
        needle = 0.66 + (0.38 - 0.66) * swing
        gauge(K, c, (960.0, 640.0), 260.0, k, needle=needle, colour=ACCENT, title="The standard of proof",
              marks=((0.66, "CAS, 2020", on(t, quick + 0.3), VIOLET), (0.38, "COMMISSION, 2026", on(t, quick + 1.1), AMBER)),
              title_face=K.f_big, mark_face=K.f_label)
        note(K, c, (960.0, 760.0), "How sure a tribunal must be before it finds something proven", on(t, quick + 0.4),
             anchor="ms", colour=SOFT, face=K.f_body)
        return c.finish()

    def tiles(t):
        c = cut.dark()
        stamp_title(K, c, "One difference among several", on(t, several), y=230.0, face=K.f_head)
        width, gap = 330.0, 22.0
        x = (1920.0 - 5 * width - 4 * gap) / 2
        for index, words in enumerate(TILES):
            k = on(t, several + 0.25 + 0.35 * index, None, 0.4) if index else on(t, several - 0.2, None, 0.4)
            box = (x, 420.0, x + width, 800.0)
            if k > 0.01:
                sheet = K.sheet(c, box)
                K.card(sheet, box, None, accent=ACCENT if index == 0 else (90, 98, 110))
                if index:
                    sheet.text(((box[0] + box[2]) / 2, 650.0), "?", K.f_huge, (70, 78, 88, 255), anchor="ms")
                K.lines(sheet, (box[0] + 30, 712.0), words, K.f_mid, (255, 255, 255, 255), width - 60, 42.0)
                c.stamp(sheet, k)
                if index == 0:
                    gauge(K, c, ((box[0] + box[2]) / 2, 630.0), 96.0, k, needle=0.5, colour=ACCENT)
            x += width + gap
        note(K, c, (960.0, 900.0), "Each is in the decision, with its page", on(t, several + 2.0), anchor="ms",
             colour=MUTE, face=K.f_body)
        return c.finish()

    return [(begin, two_cards, 0.0), (quick - 0.25, dial, 0.5), (several - 0.25, tiles, 0.5)]
