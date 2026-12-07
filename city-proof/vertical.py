"""The Short, upright (1080 x 1920): the two answers stacked, the ladder with its two rungs lit, three other
differences in turn, and the pointer to the long video. What matters keeps clear of what the Shorts player lays over a
video: the top 220 pixels, the bottom 360, and the buttons down the right-hand side of the lower half."""
from __future__ import annotations

from engine import font, wrap
from cpf.cards import card, chip, clamp, ladder
from cpf.drawing import ACCENT, AMBER, BAHN, DARK, MUTE, SOFT, TITLE, VIOLET, on

LEFT, RIGHT, HEAD = 40.0, 1040.0, 240.0
NARROW = 920.0          # the right edge of anything in the lower half, clear of the player's buttons
TITLE_AT = 124.0        # a card's first capitals, low enough to clear the Short's larger heading above them


def beats(cut):
    T, K = cut.T, cut.K
    # words at a size a phone shows, as in the earlier Shorts
    K.f_kicker, K.f_label, K.f_small = font(BAHN, 30, "SemiBold"), font(BAHN, 34, "SemiBold"), font(BAHN, 27, "SemiBold")
    K.f_row, K.f_note = font(BAHN, 32, "SemiBold SemiCondensed"), font(BAHN, 27, "Regular")
    K.f_body, K.f_bold = font(BAHN, 38, "Regular"), font(BAHN, 38, "SemiBold")
    K.f_big, K.f_mid = font(BAHN, 76, "Bold Condensed"), font(BAHN, 48, "Bold SemiCondensed")
    f_head, f_title = font(BAHN, 100, "Bold Condensed"), font(BAHN, 120, "Bold Condensed")

    begin, later = T.parts[1][0], T.when("1.1", "Six years later")
    both = T.when("1.1", "How can both")
    quick, cas = T.at("1.2"), T.when("1.2", "CAS had to be")
    needed, several = T.when("1.2", "The Commission needed"), T.when("1.2", "That is real")
    documents, limit = T.at("1.3"), T.when("1.3", "Part of the 2020 case")
    explanation = T.when("1.3", "And the Commission found")
    denies, channel = T.at("1.4"), T.when("1.4", "The full working")

    def headline(c, kicker, lines, k, colour=ACCENT):
        if k <= 0.01:
            return
        c.spaced((LEFT + 20, HEAD + 40), kicker, K.f_kicker, (*colour, int(255 * k)), tracking=3.0)
        y = HEAD + 140
        for line in lines:
            c.text((LEFT + 16, y), line, f_head, (255, 255, 255, int(255 * k)), anchor="ls")
            y += 100

    def answers(t):
        c = cut.dark()
        card(K, c, (LEFT, 260.0, RIGHT, 470.0), "2020 · COURT OF ARBITRATION FOR SPORT", "City's European ban lifted",
             None, show=on(t, begin + 0.1), accent=VIOLET, title_face=K.f_big, title_at=TITLE_AT,
             source="Appendix 12, para 10, p. 329")
        card(K, c, (LEFT, 510.0, RIGHT, 850.0), "2026 · PREMIER LEAGUE COMMISSION", "£830M recorded as sponsorship",
             "From the company that owned City, the Commission found.", show=on(t, later), accent=AMBER,
             title_face=K.f_big, title_at=TITLE_AT, source="Core, para 72 and fn 8, pp. 19-20")
        k = on(t, both)
        if k > 0.01:
            y = 1120.0
            for line in ("HOW CAN BOTH", "BE TRUE?"):
                c.text((LEFT + 16, y), line, f_title, (255, 255, 255, int(255 * k)), anchor="ls")
                y += 118.0
        return c.finish()

    def rungs(t):
        c = cut.dark()
        headline(c, "THE QUICK ANSWER", ("THE STANDARD", "OF PROOF"), on(t, quick - 0.1))
        ladder(K, c, 130.0, 1320.0, 250.0, shows=(on(t, quick), on(t, quick + 0.2), on(t, quick + 0.4)),
               lit=(on(t, needed), on(t, cas), 0.0), grey=(0.0, 0.0, on(t, quick + 0.6)), colours=(AMBER, VIOLET, SOFT),
               rails=on(t, quick - 0.1, None, 0.8), width=150.0, title_face=font(BAHN, 56, "Bold Condensed"),
               sub_face=font(BAHN, 32, "Regular"), text_width=560.0,
               words=(("More likely than not", "the Commission, 2026"), ("Comfortably satisfied", "CAS, 2020"),
                      ("Sure", "criminal courts")))
        k = on(t, several)
        if k > 0.01:
            c.plate((LEFT + 20, 1480.0), "ONE DIFFERENCE OF SEVERAL", K.f_mid, fill=(16, 20, 26, int(255 * k)),
                    back=(*ACCENT, int(255 * k)), pad=(18, 12), anchor="lm", radius=8)
        return c.finish()

    def others(t):
        c = cut.dark()
        items = (("THE DOCUMENTS", "A handful of emails and attachments", "A tiny fraction of the Commission's, in its words",
                  documents, (LEFT, 260.0, RIGHT, 610.0)),
                 ("THE TIME LIMIT", "2020: part out of time", "2026: no fixed limit", limit, (LEFT, 650.0, RIGHT, 920.0)),
                 ("CITY'S EXPLANATION", "The Commission found: never put to CAS",
                  "City said its case at CAS was consistent with it.", explanation, (LEFT, 960.0, NARROW, 1310.0)))
        for index, (kicker, title, body, at, box) in enumerate(items):
            k = on(t, at)
            if k <= 0.01:
                continue
            nxt = items[index + 1][3] if index + 1 < len(items) else None
            dim = 0.45 * on(t, nxt) if nxt is not None else 0.0
            card(K, c, box, kicker, title, body, show=k * (1.0 - dim), accent=AMBER, title_face=K.f_big, title_at=TITLE_AT)
        return c.finish()

    def pointer(t):
        c = cut.dark()
        card(K, c, (LEFT, 300.0, RIGHT, 600.0), "THE CLUB", "City denies wrongdoing, and has appealed", None,
             show=on(t, denies), accent=SOFT, title_face=K.f_big, title_at=TITLE_AT,
             source="The league's statement of 6 December 2026")
        k = on(t, channel)
        if k > 0.01:
            c.spaced((LEFT + 20, 820.0), "THE FULL WORKING IS IN THE LONG VIDEO", K.f_kicker,
                     (*ACCENT, int(255 * k)), tracking=3.0)
            y = 950.0
            for line in wrap(TITLE[0].upper(), f_title, NARROW - LEFT - 20):
                c.text((LEFT + 16, y), line, f_title, (255, 255, 255, int(255 * k)), anchor="ls")
                y += 118.0
            c.text((LEFT + 20, y + 10), "ON THE CHANNEL", K.f_mid, (*AMBER, int(255 * k)), anchor="ls")
        return c.finish()

    return [(begin, answers, 0.0), (quick - 0.25, rungs, 0.45), (documents - 0.25, others, 0.45),
            (denies - 0.25, pointer, 0.45)]
