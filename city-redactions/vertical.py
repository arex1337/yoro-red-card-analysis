"""The Short, upright (1080 x 1920): the 958 pages as one grid, the black dropping in at its measured places; the counts
and the 2.4% bar; twenty pages black in a row; the core's 40 pages with September's boxes lifting until only the three
signatures are black; the rule's two grounds, the league's medical reason and the stamp; the pointer to the long
video. The witness appendix is one even band in the grid, as in the long video, and no page is shown while the medical
reason is on screen. The pointer names no title: the long video's title is tested on YouTube, so the card holds
whichever wins. What matters keeps clear of what the Shorts player lays over a video: the top 220 pixels, the bottom
360, and the buttons down the right-hand side of the lower half."""
from __future__ import annotations

from engine import font, wrap
from cpf.cards import card, clamp, stamp
from crd.decision import BAND_SPAN
from crd.drawing import ACCENT, BAHN, PLAIN, RULES, SOFT, on
from crd.part0 import landing
from crd.sheets import BLACK, PAPER, Grid, sheet

LEFT, RIGHT, HEAD = 40.0, 1040.0, 240.0
NARROW = 920.0          # the right edge of anything in the lower half, clear of the player's buttons
GRID = (52.0, 300.0, 1028.0, 1200.0)
COLUMNS = 38
TITLE_AT = 124.0        # a card's first capitals, low enough to clear the Short's larger heading above them
LEAGUE_SMALL = "‘A small number of redactions’"
LEAGUE_MEDICAL = "‘some … due to medical sensitivities’"


def beats(cut):
    T, K, D = cut.T, cut.K, cut.D
    # words at a size a phone shows, as in the earlier Shorts
    K.f_kicker, K.f_label, K.f_small = font(BAHN, 30, "SemiBold"), font(BAHN, 34, "SemiBold"), font(BAHN, 27, "SemiBold")
    K.f_row, K.f_note = font(BAHN, 32, "SemiBold SemiCondensed"), font(BAHN, 27, "Regular")
    K.f_body, K.f_bold = font(BAHN, 38, "Regular"), font(BAHN, 38, "SemiBold")
    K.f_big, K.f_mid = font(BAHN, 76, "Bold Condensed"), font(BAHN, 48, "Bold SemiCondensed")
    f_title = font(BAHN, 120, "Bold Condensed")
    f_quote = font(BAHN, 46, "SemiBold")

    grid = Grid(D.pages, GRID, COLUMNS, boxes=[D.boxes(page.number) for page in D.pages], band=(*BAND_SPAN, D.band_share))
    begin = T.parts[1][0]
    small, counted = T.when("1.1", "a small number"), T.when("1.1", "We counted them")
    tally, area = T.at("1.2"), T.when("1.2", "about 2.4 percent")
    mostly, in_row = T.when("1.2", "But twenty-nine"), T.when("1.2", "twenty of them in a row")
    september, visible = T.at("1.3"), T.when("1.3", "Now all of that")
    apart = T.when("1.3", "apart from the three")
    rules, medical = T.at("1.4"), T.when("1.4", "medically sensitive")
    safeguarding, league = T.when("1.4", "or confidential"), T.when("1.4", "The league says some")
    which = T.when("1.4", "It does not say which")
    denies, channel = T.at("1.5"), T.when("1.5", "The full count")
    drop, band, _ = landing(cut, counted + 0.1, counted + 2.4)
    n = len(D.pages)
    build0, build1 = begin + 0.1, small - 0.3
    run = [number - 1 for number in D.run]

    def shown(t):
        return lambda index: clamp((t - (build0 + (build1 - build0) * index / (n - 1))) / 0.3)

    def pages(t):
        c = cut.dark()
        k = on(t, begin, None, 0.3)
        c.spaced((LEFT + 20.0, 274.0), "THE FULL DECISION · 958 PAGES", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        quiet = 1.0 - 0.4 * on(t, small - 0.1, counted + 0.2, 0.4)
        grid.draw(c, k=quiet, shown=shown(t) if t < build1 + 0.4 else None, boxes=drop(t), band=band(t))
        card(K, c, (LEFT, 1250.0, NARROW, 1530.0), "THE PREMIER LEAGUE · 6 DECEMBER 2026", None, None,
             show=on(t, small, counted + 0.1, 0.35), accent=PLAIN)
        q = on(t, small, counted + 0.1, 0.35)
        if q > 0.01:
            K.lines(c, (LEFT + 36.0, 1250.0 + 140.0), LEAGUE_SMALL, f_quote, (*PLAIN, int(255 * q)), NARROW - LEFT - 80.0, 56.0)
        # No running count of the black's share here, unlike the long video's opening: the next line comes too soon
        # for it to reach 2.4% (with the voice it stopped at 0.7%), so it was dropped (8 December). The 2.4% comes with
        # the bar below.
        # the counts, under the grid
        a = on(t, tally, None, 0.4)
        if a > 0.01:
            c.text((LEFT + 20.0, 1280.0), f"{len(D.redactions)} BLACK BOXES ON {len(D.box_pages)} PAGES", K.f_mid,
                   (255, 255, 255, int(255 * a)), anchor="ls")
            c.text((LEFT + 20.0, 1326.0), f"+ {len(D.signatures)} SIGNATURES", K.f_label, (*SOFT, int(255 * a)), anchor="ls")
        b = on(t, area, None, 0.4)
        if b > 0.01:
            x0, x1, y0, y1 = LEFT + 20.0, NARROW, 1350.0, 1376.0
            c.rect((x0, y0, x1, y1), fill=(*PAPER, int(255 * b)))
            c.rect((x1 - (x1 - x0) * D.share_with_signatures, y0, x1, y1), fill=(*BLACK, int(255 * b)))
            c.rect((x0 - 2.0, y0 - 2.0, x1 + 2.0, y1 + 2.0), outline=(*SOFT, int(255 * b)), width=1.5)
            c.text((LEFT + 20.0, 1418.0), f"ABOUT {D.share_with_signatures * 100:.1f}% OF THE AREA", K.f_label,
                   (*SOFT, int(255 * b)), anchor="ls")
        m = on(t, mostly, None, 0.4)
        if m > 0.01:
            c.text((LEFT + 20.0, 1490.0), f"{D.mostly} PAGES MOSTLY BLACK", K.f_mid, (255, 255, 255, int(255 * m)), anchor="ls")
        r = on(t, in_row, None, 0.4)
        if r > 0.01:
            grid.light(c, run, ACCENT, r, width=2.0, pad=1.0)
            c.text((LEFT + 20.0, 1540.0), f"{len(run)} IN A ROW, IN APPENDIX 37", K.f_label, (*ACCENT, int(255 * r)), anchor="ls")
        return c.finish()

    # the core, as published in September, and its boxes lifting
    core_rects = []
    for index, page in enumerate(D.september):
        row, col = divmod(index, 8)
        x, y = 59.0 + col * 122.0, 320.0 + row * 172.0
        core_rects.append((x, y, x + 108.0, y + 108.0 * page.height / page.width))
    order = [(page.number, box) for page in D.september if page.number != 40 for box in page.boxes]
    order += [(40, box) for box in D.september[39].boxes]
    lifts = {item: visible + 0.1 + (apart - 0.3 - visible) * index / (len(order) - 1) for index, item in enumerate(order)}

    def core(t):
        c = cut.dark()
        k = on(t, september - 0.3, None, 0.4)
        c.spaced((LEFT + 20.0, 274.0), "29 SEPTEMBER · THE CORE DECISION, 40 PAGES", K.f_kicker, (*SOFT, int(255 * k)),
                 tracking=3.0)
        for index, page in enumerate(D.september):
            rect = core_rects[index]
            sheet(c, rect, page, k=k)
            s = (rect[2] - rect[0]) / page.width
            if page.number == 40:
                for bx, by, bw, bh in D.page(40).boxes:
                    c.rect((rect[0] + bx * s, rect[1] + by * s, rect[0] + (bx + bw) * s, rect[1] + (by + bh) * s),
                           fill=(*BLACK, int(255 * k)))
            for box in page.boxes:
                a = k * (1.0 - clamp((t - lifts[(page.number, box)]) / 0.12))
                if a > 0.004:
                    bx, by, bw, bh = box
                    c.rect((rect[0] + bx * s, rect[1] + by * s, rect[0] + (bx + bw) * s + 0.4, rect[1] + (by + bh) * s + 0.4),
                           fill=(*BLACK, int(255 * a)))
        c.text((LEFT + 20.0, 1270.0), f"29 SEPTEMBER: {D.september_boxes} BLACK BOXES", K.f_mid,
               (*tuple(int(v * (1.0 - 0.5 * on(t, apart))) for v in (255, 255, 255)), int(255 * k)), anchor="ls")
        g = on(t, apart, None, 0.4)
        if g > 0.01:
            x0, y0, x1, y1 = core_rects[39]
            c.rect((x0 - 5.0, y0 - 5.0, x1 + 5.0, y1 + 5.0), outline=(*ACCENT, int(255 * g)), width=3.0)
            c.text((LEFT + 20.0, 1330.0), f"NOW: {len(D.signatures)}, THE SIGNATURES ON P. 40", K.f_mid,
                   (255, 255, 255, int(255 * g)), anchor="ls")
        return c.finish()

    left, right = (LEFT, 450.0, RIGHT, 700.0), (LEFT, 730.0, RIGHT, 1000.0)

    def rule(t):
        c = cut.dark()
        k = on(t, rules - 0.3, None, 0.4)
        c.spaced((LEFT + 20.0, 274.0), "PREMIER LEAGUE RULES · W.106", K.f_kicker, (*RULES, int(255 * k)), tracking=3.0)
        K.lines(c, (LEFT + 20.0, 340.0), "THOSE BOUND BY THE RULES MAY ASK TO REDACT INFORMATION THAT IS", K.f_bold,
                (255, 255, 255, int(255 * k)), RIGHT - LEFT - 40.0, 46.0)
        card(K, c, left, "(A)", "Medically sensitive", show=on(t, medical - 0.1, None, 0.35), accent=RULES, title_face=K.f_big,
             title_at=TITLE_AT)
        card(K, c, right, "(B)", "Confidential in relation to safeguarding", show=on(t, safeguarding - 0.1, None, 0.35),
             accent=RULES, title_face=K.f_big, title_at=TITLE_AT)
        p = on(t, league, None, 0.4)
        if p > 0.01:
            box = (LEFT, 1040.0, NARROW, 1260.0)
            layer = K.sheet(c, box)
            K.card(layer, box, "THE PREMIER LEAGUE · 6 DECEMBER", accent=PLAIN)
            K.lines(layer, (box[0] + 36.0, box[1] + 130.0), LEAGUE_MEDICAL, f_quote, (*PLAIN, 255), box[2] - box[0] - 80.0, 56.0)
            c.stamp(layer, p)
        stamp(K, c, (640.0, left[3] - 46.0), "WHICH ONES: NOT SAID", SOFT, on(t, which, None, 0.3), angle=-5.0, face=K.f_mid)
        return c.finish()

    def pointer(t):
        c = cut.dark()
        card(K, c, (LEFT, 300.0, RIGHT, 600.0), "THE CLUB", "City denies wrongdoing, and has appealed", None,
             show=on(t, denies - 0.1), accent=SOFT, title_face=K.f_big, title_at=TITLE_AT,
             source="The league's statement of 6 December 2026")
        k = on(t, channel)
        if k > 0.01:
            # no title named: the long video's title is tested on YouTube, so the card holds whichever title wins
            y = 900.0
            for line in wrap("THE FULL COUNT IS IN THE LONG VIDEO", f_title, NARROW - LEFT - 20.0):
                c.text((LEFT + 16.0, y), line, f_title, (255, 255, 255, int(255 * k)), anchor="ls")
                y += 118.0
            c.text((LEFT + 20.0, y + 10.0), "ON THE CHANNEL", K.f_mid, (*ACCENT, int(255 * k)), anchor="ls")
        return c.finish()

    return [(begin, pages, 0.0), (september - 0.3, core, 0.45), (rules - 0.3, rule, 0.45), (denies - 0.25, pointer, 0.45)]
