"""Part 5, so was it the standard? The two cases row by row (standard, documents, time limit, scope, City's
explanation); the Commission's own reasons why the 2020 award does not settle this case; the league's reasons it
accepted, the higher standard among them; and both tribunals at their own setting of the dial."""
from __future__ import annotations

from engine import wrap
from cpf.cards import card, gauge, note, stamp_title, tick
from cpf.drawing import ACCENT, AMBER, DIM, MUTE, SOFT, VIOLET, on

ROWS = (("STANDARD", "Comfortable satisfaction", "More likely than not", "It did move"),
        ("DOCUMENTS", "A tiny fraction of the Commission's", "Many millions searched", "UEFA's documents were"),
        ("TIME LIMIT", "Five years", "No fixed limit", "The time limit went"),
        ("SCOPE", "Two sponsors", "Five sponsors, nine seasons", "The case went from two"),
        ("CITY'S EXPLANATION", "Never put to CAS, the Commission found", "Heard, and rejected",
         "And City's main explanation"))
OWN = (("THE LEAGUE WAS NOT A PARTY", "Among them: the league"),
       ("MUCH OF IT NEVER DECIDED: OUT OF TIME", "Much of the old case"),
       ("THE OLD CASE WAS NARROWER", "And the old case was narrower"),
       ("DEFENDED ON A VERY DIFFERENT BASIS", "and City defended it"))
LEAGUE = ("A very different basis", "Much less of the evidence", "A higher standard of proof at CAS",
          "Only Etihad and Etisalat")


def beats(cut):
    T, K = cut.T, cut.K
    begin, question = T.parts[5][0], T.at("5.1")
    moved, rest = T.at("5.2"), T.when("5.2", "But everything else")
    reasons = T.at("5.3")
    league, higher = T.at("5.4"), T.when("5.4", "One of those reasons")
    listed, alone = T.when("5.4", "So the standard is on the list"), T.when("5.4", "It is just not alone")
    last, both = T.at("5.5"), T.when("5.5", "Both tribunals")

    def ask(t):
        c = cut.dark()
        gauge(K, c, (960.0, 470.0), 170.0, on(t, question - 0.1), needle=0.5, colour=ACCENT)
        stamp_title(K, c, "So, was it the standard of proof?", on(t, question), y=700.0, face=K.f_head)
        return c.finish()

    def side_by_side(t):
        c = cut.dark()
        x0, x1, x2, x3 = 110.0, 500.0, 1150.0, 1810.0
        top, step = 230.0, 140.0
        k = on(t, moved - 0.1)
        c.text(((x1 + x2) / 2, 170.0), "CAS, 2020", K.f_big, (*VIOLET, int(255 * k)), anchor="ms")
        c.text(((x2 + x3) / 2, 170.0), "COMMISSION, 2026", K.f_big, (*AMBER, int(255 * k)), anchor="ms")
        for index, (label, before, after, phrase) in enumerate(ROWS):
            y = top + index * step
            shown = on(t, moved - 0.1) if index == 0 else on(t, rest + 0.15 * index)
            if shown <= 0.01:
                continue
            filled = on(t, T.when("5.2", phrase) + 0.2)
            c.rect((x0, y, x3, y + step - 14), fill=(255, 255, 255, int(12 * shown)), radius=8)
            c.text((x0 + 24, y + 76), label, K.f_label, (*MUTE, int(255 * shown)), anchor="ls")
            if filled > 0.01:
                K.lines(c, (x1 + 20, y + 62), before, K.f_bold, (255, 255, 255, int(255 * filled)), x2 - x1 - 50, 38.0)
                K.lines(c, (x2 + 20, y + 62), after, K.f_bold, (255, 255, 255, int(255 * filled)), x3 - x2 - 50, 38.0)
                c.rect((x1, y + 14, x1 + 5, y + step - 28), fill=(*VIOLET, int(255 * filled)))
                c.rect((x2, y + 14, x2 + 5, y + step - 28), fill=(*AMBER, int(255 * filled)))
        note(K, c, (x0, 965.0), "The decision: Appendix 12, fn 5; Appendix 31, para 16; core, paras 59-61, 72; "
             "Appendix 12, para 26", on(t, rest))
        return c.finish()

    def own_reasons(t):
        c = cut.dark()
        k = on(t, reasons - 0.1)
        stamp_title(K, c, "Why the 2020 award does not settle this case", k, y=170.0, face=K.f_big)
        note(K, c, (960.0, 230.0), "THE COMMISSION'S OWN REASONS, AMONG THEM · APPENDIX 31, PARA 34, PP. 830-831", k,
             anchor="ms", colour=AMBER, face=K.f_label)
        for index, (words, phrase) in enumerate(OWN):
            row, col = divmod(index, 2)
            box = (160.0 + col * 820.0, 330.0 + row * 260.0, 940.0 + col * 820.0, 550.0 + row * 260.0)
            shown = on(t, T.when("5.3", phrase))
            if shown > 0.01:
                sheet = K.sheet(c, box)
                K.card(sheet, box, None, accent=AMBER)
                # the words sit in the middle of the card, on one line or two
                lines = wrap(words, K.f_big, box[2] - box[0] - 140)
                cap = K.f_big.size / 2 * 0.7
                y = box[1] + (box[3] - box[1] - cap - (len(lines) - 1) * 62.0) / 2 + cap
                sheet.text((box[0] + 34, y), str(index + 1), K.f_big, (*AMBER, 255), anchor="ls")
                K.lines(sheet, (box[0] + 100, y), words, K.f_big, (255, 255, 255, 255), box[2] - box[0] - 140, 62.0)
                c.stamp(sheet, shown)
        return c.finish()

    def league_reasons(t):
        c = cut.dark()
        box = (260.0, 140.0, 1660.0, 780.0)
        y = card(K, c, box, "AMONG THE LEAGUE'S REASONS, ACCEPTED BY THE COMMISSION",
                 "Why the charge about UEFA's rules was no attack on the 2020 case", show=on(t, league - 0.1),
                 accent=AMBER, title_face=K.f_mid, source="The decision, Appendix 28, paras 24(c) and 34, pp. 791, 794")
        if y is not None:
            for index, words in enumerate(LEAGUE):
                yy = 360.0 + index * 84.0
                standard = index == 2
                lit = on(t, higher) if standard else on(t, alone)
                ink = tuple(int(round(150 + (255 - 150) * lit)) for _ in range(3))
                if standard and lit > 0.01:
                    c.rect((box[0] + 24, yy - 50, box[2] - 24, yy + 22), fill=(*AMBER, int(60 * lit)),
                           outline=(*AMBER, int(255 * lit)), width=2.4, radius=6)
                c.text((box[0] + 110, yy), words.upper(), K.f_mid, (*ink, 255), anchor="ls")
                c.text((box[0] + 50, yy), str(index + 1), K.f_mid, (*(AMBER if lit > 0.5 else MUTE), 255), anchor="ls")
                if standard:
                    tick(c, (box[2] - 80, yy - 14), 56.0, AMBER, on(t, listed))
        k = on(t, alone)
        if k > 0.01:
            c.text((960.0, 900.0), "ON THE LIST. NOT ALONE.", K.f_head, (255, 255, 255, int(255 * k)), anchor="ms")
        return c.finish()

    def own_setting(t):
        c = cut.dark()
        box = (160.0, 110.0, 1760.0, 420.0)
        card(K, c, box, "THE COMMISSION, ON THE CHARGE ABOUT UEFA'S RULES", "No attack on what CAS found",
             "Neither the league's case on that charge nor its own findings “in any way attack or undermine the "
             "findings made by CAS”, it says.", show=on(t, last - 0.1), accent=AMBER, title_face=K.f_big,
             source="The decision, Appendix 28, para 34, p. 794")
        k = on(t, both)
        gauge(K, c, (480.0, 830.0), 190.0, k, needle=0.66, colour=VIOLET, title="CAS, 2020", title_face=K.f_mid,
              marks=((0.66, "COMFORTABLE SATISFACTION", on(t, both + 0.5), VIOLET),), title_gap=70.0)
        gauge(K, c, (1440.0, 830.0), 190.0, on(t, both + 0.4), needle=0.38, colour=AMBER, title="COMMISSION, 2026",
              title_face=K.f_mid, marks=((0.38, "MORE LIKELY THAN NOT", on(t, both + 0.9), AMBER),), title_gap=70.0)
        return c.finish()

    return [(begin, ask, 0.5), (moved - 0.25, side_by_side, 0.5), (reasons - 0.25, own_reasons, 0.5),
            (league - 0.25, league_reasons, 0.5), (last - 0.25, own_setting, 0.5)]
