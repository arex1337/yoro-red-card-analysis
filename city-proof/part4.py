"""Part 4, 2026: the hearing's size, like for like with CAS's; then the three other things that changed. The time
limit (six years, five years, neither: no fixed clock), the scope (two sponsors at CAS, five sponsors over nine
seasons here), and City's explanation (never put to CAS, the Commission found). Last the standard, and the sums the
Commission found, season by season."""
from __future__ import annotations

from engine import font
from cpf.cards import card, clock, note, person, rows, season_bars, season_table, stamp, stamp_title, strike
from cpf.drawing import AMBER, BAHN, CAS_SEASONS, FIRST, MUTE, RECORDED, SCHEME, SOFT, SPONSORS, TAGGED, VIOLET, on

TABLE = (150.0, 200.0, 1790.0, 760.0)
LIMITS = (("6 YEARS · ENGLISH LAW?", "City: what it filed before 6 February 2017 was out of time",
           "Appendix 31, paras 2(a)(i), 5, pp. 814-816"),
          ("5 YEARS · UEFA'S RULES?", "City, on the charge about UEFA's rules",
           "Appendix 28, paras 1(a), 2(a), p. 781"))


def beats(cut):
    T, K = cut.T, cut.K
    begin, now = T.parts[4][0], T.at("4.1")
    charged, hearing = T.when("4.1", "The Premier League charged"), T.when("4.1", "The hearing ran")
    twenty, millions = T.when("4.1", "Twenty-seven witnesses"), T.when("4.1", "many millions")
    transcripts, three = T.when("4.1", "and the transcripts"), T.at("4.2")
    limit, english = T.at("4.3"), T.when("4.3", "English law allows")
    uefa, neither = T.when("4.3", "For the charge about UEFA's rules"), T.when("4.3", "The Commission ruled")
    fixed, stale = T.when("4.3", "There is no fixed clock"), T.when("4.3", "Instead, a commission")
    even = T.when("4.3", "And even if a limit")
    scope, two = T.at("4.4"), T.when("4.4", "The case at CAS")
    five, nine = T.when("4.4", "The Commission looked"), T.when("4.4", "over nine")
    why, consistent = T.at("4.5"), T.when("4.5", "City said its case")
    never, weight = T.when("4.5", "The Commission found that"), T.when("4.5", "It called that")
    invented = T.when("4.5", "Taking the evidence")
    standard, proven = T.at("4.6"), T.when("4.6", "On that standard")
    f_tile = font(BAHN, 80, "Bold Condensed")      # the hearing's three figures, each inside its tile

    def hearing_size(t):
        c = cut.dark()
        # "2026", then the charge under it, until the hearing's figures arrive and the charge moves to the corner
        opener = on(t, now - 0.1, hearing - 0.3)
        stamp_title(K, c, "2026", opener, y=470.0, face=K.f_huge, colour=AMBER)
        k = on(t, charged) * opener
        if k > 0.01:
            c.text((960.0, 610.0), "THE PREMIER LEAGUE CHARGES CITY", K.f_big, (255, 255, 255, int(255 * k)), anchor="ms")
            c.text((960.0, 662.0), "6 February 2023", K.f_sub, (*SOFT, int(255 * k)), anchor="ms")
            note(K, c, (960.0, 704.0), "The decision, Glossary, \"Charges\", p. 921", k, anchor="ms")
        K.strap(c, "THE PREMIER LEAGUE'S INDEPENDENT COMMISSION", "Charged: 6 February 2023", on(t, hearing - 0.3),
                xy=(88.0, 40.0), accent=AMBER)
        tiles = (("42 DAYS", "of hearing, late 2024; 34 of them evidence", hearing, "core, para 16, p. 5"),
                 ("MANY MILLIONS", "of documents searched", millions, "core, para 15(a), p. 4"),
                 ("ABOUT 7,000", "pages of transcripts", transcripts, "core, para 18(a), p. 5"))
        for index, (big, small, at, source) in enumerate(tiles):
            box = (110.0 + index * 580.0, 160.0, 650.0 + index * 580.0, 420.0)
            k = on(t, at)
            if k > 0.01:
                sheet = K.sheet(c, box)
                K.card(sheet, box, None, accent=AMBER)
                sheet.text((box[0] + 34, box[1] + 98), big, f_tile, (255, 255, 255, 255), anchor="ls")
                K.lines(sheet, (box[0] + 36, box[1] + 150), small, K.f_body, (*SOFT, 255), box[2] - box[0] - 70, 38.0)
                sheet.text((box[0] + 36, box[3] - 20), source, K.f_note, (*MUTE, 255), anchor="ls")
                c.stamp(sheet, k)
        # like for like: witnesses of fact at each hearing
        k = on(t, twenty)
        if k > 0.01:
            c.text((110.0, 500.0), "WITNESSES OF FACT", K.f_mid, (255, 255, 255, int(255 * k)), anchor="ls")
            c.text((110.0, 610.0), "CAS, 2020", K.f_label, (*VIOLET, int(255 * k)), anchor="ls")
            for i in range(5):
                person(c, (420.0 + i * 52.0, 590.0), 58.0, VIOLET, on(t, twenty + 0.05 * i))
            c.text((700.0, 612.0), "5", K.f_big, (*VIOLET, int(255 * k)), anchor="ls")
            c.text((110.0, 760.0), "COMMISSION, 2026", K.f_label, (*AMBER, int(255 * k)), anchor="ls")
            for i in range(27):
                row, col = divmod(i, 14)
                person(c, (420.0 + col * 52.0, 720.0 + row * 80.0), 58.0, AMBER, on(t, twenty + 0.3 + 0.04 * i))
            c.text((1170.0, 800.0), "27", K.f_big, (*AMBER, int(255 * k)), anchor="ls")
            note(K, c, (110.0, 930.0), "Appendix 12, fn 2, p. 329 · core, para 27, p. 7", k)
        return c.finish()

    def three_things(t):
        c = cut.dark()
        stamp_title(K, c, "Three more things changed", on(t, three - 0.1), y=260.0, face=K.f_head)
        for index, words in enumerate(("THE TIME LIMIT", "THE SCOPE", "THE EXPLANATION")):
            box = (160.0 + index * 547.0, 420.0, 660.0 + index * 547.0, 700.0)
            k = on(t, three + 0.3 + 0.3 * index)
            if k > 0.01:
                sheet = K.sheet(c, box)
                K.card(sheet, box, None, accent=AMBER)
                sheet.text((box[0] + 34, box[1] + 130), str(index + 1), K.f_head, (*AMBER, 255), anchor="ls")
                sheet.text((box[0] + 36, box[1] + 220), words, K.f_big, (255, 255, 255, 255), anchor="ls")
                c.stamp(sheet, k)
        return c.finish()

    def time_limit(t):
        c = cut.dark()
        K.strap(c, "1 · THE TIME LIMIT", None, on(t, limit - 0.1), xy=(88.0, 40.0), accent=AMBER)
        clock(K, c, (360.0, 480.0), 200.0, on(t, limit), strike=on(t, fixed, None, 0.6))
        x, y = 690.0, 230.0
        for index, (words, who, source) in enumerate(LIMITS):
            at = (english, uefa)[index]
            k = on(t, at)
            if k > 0.01:
                c.text((x, y), words, K.f_big, (255, 255, 255, int(255 * k)), anchor="ls")
                note(K, c, (x + 2, y + 42), f"{who} · {source}", k, colour=SOFT, face=K.f_note)
                width = K.f_big.getlength(words) / 2
                strike(c, (x, y - 50, x + width, y - 6), on(t, neither + 0.3 * index, None, 0.5))
            y += 140.0
        k = on(t, fixed)
        if k > 0.01:
            c.text((x, 560.0), "NO FIXED LIMIT", K.f_big, (*AMBER, int(255 * k)), anchor="ls")
            note(K, c, (x + 2, 600.0), "Neither limit applies to a Premier League disciplinary case · Appendix 31, "
                 "paras 6, 16; Appendix 28, paras 7, 13, 16", k, colour=SOFT)
        y = rows(K, c, x + 4, 700.0, (("A case too old to defend fairly can be thrown out", on(t, stale)),
                                      ("If a limit had applied, its clock would have started only when the league found "
                                       "out, or could reasonably have found out, what had been hidden", on(t, even))),
                 1.0, face=K.f_bold, colour=(255, 255, 255), gap=64.0, bullet=AMBER, width=1810.0 - x - 28.0,
                 leading=40.0)
        note(K, c, (x + 4, y - 10), "Appendix 31, para 15(b), p. 822 · Appendix 28, para 20(c), p. 789", on(t, even))
        return c.finish()

    def the_scope(t):
        def styles(row, col):
            name, marks = SPONSORS[row], []
            if name in ("ETIHAD", "ETISALAT") and col in CAS_SEASONS:
                marks.append(("cas", on(t, two + 0.3) * (1.0 - 0.75 * on(t, five + 0.4 * row + 0.6))))
            if col in SCHEME[name]:
                marks.append(("lit", on(t, five + 0.4 * row + 0.2 + 0.05 * col, None, 0.25)))
            if name in FIRST and col in FIRST[name]:
                marks.append(("first", on(t, five + 0.4 * row + 0.2)))
            return marks

        c = cut.dark()
        K.strap(c, "2 · THE SCOPE", "Appendix 4, pp. 82-109 · core, paras 58-61, 71", on(t, scope - 0.1), xy=(88.0, 40.0),
                accent=AMBER)
        rows_shown = lambda i: on(t, scope) if i < 2 else on(t, five + 0.4 * i, None, 0.3)  # noqa: E731
        cell = season_table(K, c, TABLE, SPONSORS, list(range(9)), styles, k=on(t, scope, None, 0.5), short=False,
                            label_width=230.0, face=K.f_mid, header_face=K.f_small, row_show=rows_shown,
                            highlight_cols=lambda j: on(t, nine))
        if cell is not None:
            # the case at CAS stays framed over the larger case; its label moves to the key once the other rows come
            k = on(t, two + 0.3)
            if k > 0.01:
                a, b = cell(0, CAS_SEASONS[0]), cell(1, CAS_SEASONS[-1])
                c.rect((a[0] - 8, a[1] - 8, b[2] + 8, b[3] + 8), outline=(*VIOLET, int(255 * k)), width=3.0, radius=8)
                label = k * (1.0 - on(t, five, None, 0.3))
                if label > 0.01:
                    c.plate((a[0] - 8, b[3] + 22), "AT CAS: TWO SPONSORS", K.f_label, fill=(16, 20, 26, int(255 * label)),
                            back=(*VIOLET, int(255 * label)), pad=(12, 8), anchor="lt", radius=6)
        k = on(t, five + 1.8)
        if k > 0.01:
            key = (((*AMBER, int(235 * k)), None, "Inside the scheme, as the Commission found: every agreement but the "
                    "first two", K.f_bold, (255, 255, 255)),
                   ((255, 255, 255, int(26 * k)), (150, 158, 168, int(200 * k)), "Etisalat's first agreement, accepted "
                    "as fair", K.f_body, SOFT),
                   ((*VIOLET, int(40 * k)), (*VIOLET, int(255 * k)), "The case at CAS: two sponsors, five seasons",
                    K.f_body, SOFT))
            for index, (fill, outline, words, face, ink) in enumerate(key):
                y = 816.0 + index * 50.0
                c.rect((150.0, y, 190.0, y + 32.0), fill=fill, outline=outline, width=2.4, radius=5)
                c.text((210.0, y + 26.0), words, face, (*ink, int(255 * k)), anchor="ls")
        k = on(t, nine)
        if k > 0.01:
            c.plate((1790.0, 82.0), "FIVE SPONSORS · NINE SEASONS", K.f_mid, fill=(16, 20, 26, int(255 * k)),
                    back=(*AMBER, int(255 * k)), pad=(16, 10), anchor="rm", radius=6)
        return c.finish()

    def explanation(t):
        c = cut.dark()
        K.strap(c, "3 · THE EXPLANATION", None, on(t, why - 0.1), xy=(88.0, 40.0), accent=AMBER)
        box = (160.0, 170.0, 1760.0, 470.0)
        card(K, c, box, "CITY'S CASE BEFORE THE COMMISSION", "Abu Dhabi's government, through the Crown Prince Court, "
             "helped the sponsors pay", show=on(t, why), accent=SOFT, title_face=K.f_big,
             source="The decision, core, para 76, p. 21")
        k = on(t, consistent)
        if k > 0.01:
            c.text((200.0, 560.0), "CITY: ITS CASE AT CAS WAS CONSISTENT WITH IT", K.f_mid, (*SOFT, int(255 * k)),
                   anchor="ls")
            note(K, c, (200.0, 598.0), "Appendix 7, para 72(a), p. 241", k)
        stamp(K, c, (560.0, 790.0), "COMMISSION: NOT PUT TO CAS", AMBER, on(t, never, None, 0.5), angle=-4.0,
              face=K.f_big, sub="Appendix 12, para 26, p. 335")
        k = on(t, weight)
        if k > 0.01:
            c.plate((560.0, 935.0), "ONE FACTOR, BUT WITH REAL WEIGHT · APPENDIX 12, PARA 31", K.f_label,
                    fill=(16, 20, 26, int(255 * k)), back=(*SOFT, int(255 * k)), pad=(14, 9), anchor="mm", radius=6)
        stamp(K, c, (1360.0, 800.0), "COMMISSION: INVENTED WELL AFTER THE EVENT", AMBER, on(t, invented + 1.2, None, 0.5),
              angle=3.0, face=K.f_mid, sub="Rejected as untrue · core, para 77, p. 21")
        return c.finish()

    def found(t):
        c = cut.dark()
        # the standard in large type while it is said, then as a label over the bars
        k = on(t, standard) * (1.0 - on(t, proven - 0.4, None, 0.4))
        if k > 0.01:
            c.text((960.0, 470.0), "MORE LIKELY THAN NOT", K.f_head, (*AMBER, int(255 * k)), anchor="ms")
            c.text((960.0, 540.0), "on strong and cogent evidence", K.f_sub, (255, 255, 255, int(255 * k)), anchor="ms")
            note(K, c, (960.0, 590.0), "The standard the Commission applied · Appendix 7, paras 2-5, pp. 219-220", k,
                 anchor="ms")
        k = on(t, proven - 0.4)
        if k > 0.01:
            c.plate((88.0, 82.0), "THE STANDARD: MORE LIKELY THAN NOT, ON STRONG AND COGENT EVIDENCE", K.f_mid,
                    fill=(16, 20, 26, int(255 * k)), back=(*AMBER, int(255 * k)), pad=(18, 11), anchor="lm", radius=6)
        box = (200.0, 220.0, 1120.0, 860.0)
        season_bars(K, c, box, k=on(t, proven - 0.2), grow=min(1.0, max(0.0, (t - proven) / 1.6)), tagged=1.0, short=True,
                    face=K.f_small)
        k = on(t, proven + 1.0)
        if k > 0.01:
            x, width = 1230.0, 580.0
            c.text((x, 330.0), "£830.69M", K.f_head, (*AMBER, int(255 * k)), anchor="ls")
            K.lines(c, (x + 4, 380.0), "found paid by the company that owned City, recorded as sponsorship",
                    K.f_bold, (255, 255, 255, int(255 * k)), width, 40.0)
            c.text((x, 540.0), f"£{sum(RECORDED) - sum(TAGGED):.2f}M", K.f_big, (150, 158, 170, int(255 * k)), anchor="ls")
            K.lines(c, (x + 4, 580.0), "paid by the sponsors themselves", K.f_body, (*SOFT, int(255 * k)), width, 38.0)
            y = K.lines(c, (x + 4, 660.0), "Total recorded: £949.94m, 2009-10 to 2017-18", K.f_body,
                        (*SOFT, int(255 * k)), width, 38.0)
            note(K, c, (x + 4, y + 4), "The decision, core, para 72 and fn 8, pp. 19-20", k)
            c.plate((x, 830.0), "PROVEN, THE COMMISSION FOUND", K.f_label, fill=(16, 20, 26, int(255 * k)),
                    back=(*SOFT, int(255 * k)), pad=(14, 9), anchor="lm", radius=6)
            c.text((x + 2, 900.0), "City denies wrongdoing and has appealed", K.f_body, (*SOFT, int(255 * k)), anchor="ls")
        return c.finish()

    return [(begin, hearing_size, 0.5), (three - 0.25, three_things, 0.5), (limit - 0.25, time_limit, 0.5),
            (scope - 0.25, the_scope, 0.5), (why - 0.25, explanation, 0.5), (standard - 0.25, found, 0.5)]
