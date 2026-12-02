"""Part 8, check my working: where the working is, the league's panel, and the question back to the viewer. (Its
first paragraph, a correction about the club camera's speed, was cut on 2 December; the others moved up a number.)"""
from __future__ import annotations

from engine import font
from schade import cards
from schade.drawing import ACCENT, BAHN, INK, MUTE, SOFT, YELLOW, on, tint

PUBLIC = (("THE POSITIONS", "The ball and both players, frame by frame"), ("THE CODE", "Everything that measured them"),
          ("THE METHOD", "How each figure was found"))
CHOICES = (("PENALTY", ACCENT), ("SECOND YELLOW", YELLOW), ("GOAL KICK", (255, 255, 255)))


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    public = T.at("8.1")
    item_at = [T.when("8.1", "the positions"), T.when("8.1", "the code"), T.when("8.1", "and the method")]
    link, mistake = T.when("8.1", "The link is in the description"), T.when("8.1", "If you find a mistake")
    panel = T.at("8.2")
    rules, pinned = T.when("8.2", "If it rules on this one"), T.when("8.2", "I will pin its verdict")
    asked, question = T.at("8.3"), T.when("8.3", "penalty, second yellow, or goal kick?")
    f_ask = font(BAHN, 120, "Bold Condensed")
    f_choice = font(BAHN, 64, "Bold Condensed")

    # ---- 1: the working, in public
    def working(t):
        c = cut.dark()
        box = (180.0, 170.0, 1740.0, 850.0)
        show = on(t, public)
        if show <= 0.01:
            return c.finish()
        x0, y0, x1, y1 = box
        sheet = K.sheet(c, box)
        K.card(sheet, box, "CHECK MY WORKING")
        for index, (head, words) in enumerate(PUBLIC):
            k = on(t, item_at[index])
            if k <= 0.01:
                continue
            x = x0 + 40 + index * 500.0
            sheet.text((x, y0 + 190), head, K.f_big, tint(ACCENT, k), anchor="ls")
            K.lines(sheet, (x + 2, y0 + 240), words, K.f_body, tint(SOFT, k), 440.0, 38.0)
        k = on(t, link)
        if k > 0.01:
            sheet.text((x0 + 40, y0 + 430), "The link is in the description.", K.f_mid, tint((255, 255, 255), k), anchor="ls")
        k = on(t, mistake)
        if k > 0.01:
            sheet.plate((x0 + 40, y0 + 500), "FIND A MISTAKE? TELL ME, AND I WILL FIX IT", K.f_label, fill=tint(INK, k), back=tint(ACCENT, k),
                        pad=(14, 9), anchor="lt", radius=6)
        c.stamp(sheet, show)
        return c.finish()

    # ---- 2: the league's panel
    def kmi(t):
        c = cut.dark()
        box = (240.0, 230.0, 1680.0, 790.0)
        show = on(t, panel)
        if show <= 0.01:
            return c.finish()
        x0, y0, x1, y1 = box
        sheet = K.sheet(c, box)
        K.card(sheet, box, "THE PREMIER LEAGUE'S KEY MATCH INCIDENTS PANEL")
        sheet.text((x0 + 40, y0 + 150), "It reviews calls like this one.", K.f_mid, tint((255, 255, 255), show), anchor="ls")
        k = on(t, rules)
        if k > 0.01:
            sheet.text((x0 + 40, y0 + 280), "IF IT RULES ON THIS ONE:", K.f_big, tint((255, 255, 255), k), anchor="ls")
        k = on(t, pinned)
        if k > 0.01:
            sheet.text((x0 + 40, y0 + 350), "ITS VERDICT, PINNED UNDER THIS VIDEO", K.f_big, tint(ACCENT, k), anchor="ls")
            sheet.text((x0 + 42, y0 + 410), "Beside mine.", K.f_body, tint(SOFT, k), anchor="ls")
        c.stamp(sheet, show)
        return c.finish()

    # ---- 3: the question back to the viewer
    def end(t):
        c = cut.dark()
        k = on(t, asked - 0.1)
        c.spaced((960.0, 250.0), "IF YOU REFEREE, OR JUST SHOUT AT REFEREES", K.f_kicker, (*ACCENT, int(255 * k)), tracking=4.0, anchor="m")
        q = on(t, question - 0.2)
        if q > 0.01:
            c.text((960.0, 430.0), "PENALTY, SECOND YELLOW,", f_ask, (255, 255, 255, int(255 * q)), anchor="ms")
            c.text((960.0, 556.0), "OR GOAL KICK?", f_ask, (255, 255, 255, int(255 * q)), anchor="ms")
        icon = 51.0                                   # a card's width and the gap after it, before "SECOND YELLOW"
        widths = [f_choice.getlength(words) / 2 + 84.0 + (icon if words == "SECOND YELLOW" else 0.0) for words, _ in CHOICES]
        x = 960.0 - (sum(widths) + 40.0 * (len(CHOICES) - 1)) / 2
        for index, ((words, colour), width) in enumerate(zip(CHOICES, widths)):
            s = on(t, question + 0.5 + 0.3 * index)
            if s > 0.01:
                box = (x, 660.0, x + width, 770.0)
                sheet = K.sheet(c, box)
                K.card(sheet, box, accent=colour, cut=16.0)
                left = box[0] + 44.0
                if words == "SECOND YELLOW":
                    cards.card_icon(sheet, (left, box[1] + 30), YELLOW, 50.0, 1.0)
                    left += icon
                sheet.text((left, box[1] + 78), words, f_choice, (*colour, 255), anchor="ls")
                c.stamp(sheet, s)
            x += width + 40.0
        return c.finish()

    return [(public - 0.3, working, 0.5), (panel - 0.3, kmi, 0.5), (asked - 0.3, end, 0.5)]
