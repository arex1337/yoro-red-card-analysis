"""Part 3, reading around the boxes. First the Commission's own example: emails in the evidence whose contents were
redacted, and whose subject line still said what they were about (App 15, fn 111, p. 523), beside a drawn email with
its subject in grey bars and its contents black. Then App 21's last pages, pp. 639-645, with their visible headings
set as type in amber and led to where they sit, so that the black falls in the oral evidence and the conclusions
after it are in plain view. Then p. 481: what the Commission expected (para 306), eight black lines, and the start of
what it found (para 307). Last, a made-up line with a box in it: a cursor selects across it and the copy holds
nothing where the box was.

The pages are drawn, never shown, and only the visible words quoted here are set as type: the headings, two short
plain summaries of visible paragraphs, and the quotes. Nothing from under a box: there is nothing there."""
from __future__ import annotations

import random

from engine import ease, font, wrap
from cpf.cards import clamp, stamp_title
from crd.drawing import ACCENT, AMBER, BAHN, DENIAL, INK, MUTE, SOFT, on
from crd.sheets import BLACK, EDGE, GREYLINE, PAPER, sheet

FOOTNOTE = ("‘The contents of those emails were redacted but the subject line confirms that that was what those emails "
            "were about’")
ROW = tuple(range(639, 646))
# Where the visible headings and lines sit on App 21's last pages, in mm from the top: read from the current file's
# text layer on pp. 639 and 642, and by eye, outside the boxes, on pp. 643-644, which are pictures
HEADINGS = ((639, 26.5, "(B) The Open Skies Dispute"),
            (643, 96.0, "ii) Oral evidence relating to the Open Skies Dispute"),
            (644, 194.0, "iii) Conclusions in relation to the Open Skies Dispute"))
NOTES = ((639, 148.1, "US airlines claimed Gulf carriers, Etihad among them, were receiving state subsidies"),
         (642, 106.7, "Etihad rejected the claims"))
# P. 481: the quoted lines of para 306, and the first lines of para 307, in mm from the top (its text layer)
EXPECTED = (41.0, 67.1)
FOUND = (143.2, 153.0)
QUOTE_306 = ("‘we would have expected to see … Extensive contemporaneous negotiations … A documentary trail evidencing "
             "those negotiations’")
QUOTE_307 = "‘what became Etihad 5 was not the result of any such commercial negotiations’"
SELECT = (70, 232, 178)


def words_line(seed: int, x0: float, x1: float) -> list[tuple[float, float]]:
    """A made-up line of words as (start, end) bars: no letters, only their lengths."""
    rng = random.Random(seed)
    out, x = [], x0
    while x < x1:
        w = rng.uniform(26.0, 96.0)
        out.append((x, min(x + w, x1)))
        x += w + 13.0
    return out


def beats(cut):
    T, K, D = cut.T, cut.K, cut.D
    question, one = T.at("3.1"), T.when("3.1", "The Commission shows one way")
    emails, subject = T.when("3.1", "Some emails in the evidence"), T.when("3.1", "It notes that the subject line")
    visible = T.when("3.1", "Read what is visible")
    accounts, section = T.at("3.2"), T.when("3.2", "In a section on a dispute")
    heading, black = T.when("3.2", "a visible heading says"), T.when("3.2", "Most of what follows is black")
    conclusions, going = T.when("3.2", "Then come the Commission's conclusions"), T.when("3.2", "So, going by the headings")
    another, expected = T.at("3.3"), T.when("3.3", "the Commission says it would have expected")
    eight, finding = T.when("3.3", "Then eight black lines"), T.when("3.3", "Then the start of its finding")
    both = T.when("3.3", "What it expected and what it found")
    under, deleted = T.at("3.4"), T.when("3.4", "the words were deleted")
    edge = T.when("3.4", "So we stop at the edge")
    f_quote = font(BAHN, 40, "SemiBold")

    # ---- 3.1: the Commission's own way of reading around a box
    mail = (150.0, 300.0, 690.0, 740.0)
    fields = (("FROM", 0.55), ("TO", 0.42), ("SUBJECT", 0.80))
    note_box = (780.0, 300.0, 1800.0, 650.0)

    def lens(t):
        c = cut.dark()
        # the title holds until the next sentence, then cross-fades into the footnote's card
        stamp_title(K, c, "What can a black box tell you?", on(t, question - 0.2, one + 0.4, 0.4), y=520.0)
        k = on(t, emails - 0.2, None, 0.4)
        if k > 0.01:
            x0, y0, x1, y1 = mail
            c.rect(mail, fill=(*PAPER, int(255 * k)), radius=4)
            for index, (label, length) in enumerate(fields):
                y = y0 + 58.0 + index * 54.0
                c.text((x0 + 30.0, y + 8.0), label, K.f_small, (*INK, int(220 * k)), anchor="ls")
                c.rect((x0 + 150.0, y - 6.0, x0 + 150.0 + (x1 - x0 - 180.0) * length, y + 6.0), fill=(*GREYLINE, int(255 * k)))
            c.line([(x0 + 24.0, y0 + 206.0), (x1 - 24.0, y0 + 206.0)], fill=(*EDGE, int(255 * k)), width=1.5)
            c.rect((x0 + 30.0, y0 + 234.0, x1 - 30.0, y1 - 40.0), fill=(*BLACK, int(255 * k)))
            c.text(((x0 + x1) / 2, y1 + 44.0), "AN EMAIL, DRAWN", K.f_small, (*MUTE, int(255 * k)), anchor="ms")
            s = on(t, subject, None, 0.4) * k
            if s > 0.01:
                y = y0 + 58.0 + 2 * 54.0
                c.rect((x0 + 140.0, y - 17.0, x1 - 18.0, y + 17.0), outline=(*AMBER, int(255 * s)), width=3.0, radius=6)
        n = on(t, one, None, 0.4)
        if n > 0.01:
            layer = K.sheet(c, note_box)
            K.card(layer, note_box, "REDACTED IN THE EVIDENCE", accent=AMBER)
            K.lines(layer, (note_box[0] + 36.0, note_box[1] + 118.0), FOOTNOTE, f_quote, (*AMBER, 255),
                    note_box[2] - note_box[0] - 80.0, 52.0)
            layer.text((note_box[0] + 36.0, note_box[3] - 28.0), "The Commission · Appendix 15, footnote 111, p. 523",
                       K.f_note, (*MUTE, 255), anchor="ls")
            c.stamp(layer, n)
        r = on(t, visible, None, 0.4)
        if r > 0.01:
            c.text((960.0, 900.0), "READ WHAT IS VISIBLE, AND STOP THERE", K.f_mid, (255, 255, 255, int(255 * r)), anchor="ms")
        return c.finish()

    # ---- 3.2: App 21's last pages, by their headings
    w, pitch, top = 230.0, 250.0, 310.0
    rects = {}
    for index, n in enumerate(ROW):
        page = D.page(n)
        x = 95.0 + index * pitch
        rects[n] = (x, top, x + w, top + w * page.height / page.width)
    scale = {n: (rects[n][2] - rects[n][0]) / D.page(n).width for n in ROW}
    assert all(D.page(n).boxes for n in (643, 644)) and not any(D.page(n).boxes for n in ROW if n not in (643, 644))
    times = {639: section, 643: heading, 644: conclusions}
    tiers = {639: 268.0, 643: 222.0, 644: 268.0}
    lefts = {639: 85.0, 643: 1085.0, 644: 1335.0}   # where each heading's leader runs down, in the gap before its page

    def y_at(n: int, mm: float) -> float:
        return rects[n][1] + mm * scale[n]

    def openskies(t):
        c = cut.dark()
        k = on(t, accounts - 0.3, None, 0.4)
        c.spaced((95.0, 112.0), "APPENDIX 21 · ITS LAST PAGES, PP. 639-645", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        c.text((95.0, 172.0), "ETIHAD'S FINANCIAL STATEMENTS AND THE OPEN SKIES DISPUTE", K.f_mid, (*AMBER, int(255 * k)),
               anchor="ls")
        for index, n in enumerate(ROW):
            shown = clamp((t - (accounts - 0.3) - 0.06 * index) / 0.35)
            page = D.page(n)
            sheet(c, rects[n], page, k=shown, boxes=page.boxes)
            c.text(((rects[n][0] + rects[n][2]) / 2, rects[n][3] + 33.0), f"P. {n}", K.f_small, (*MUTE, int(255 * shown)),
                   anchor="ms")
        # the black on pp. 643-644, outlined while the narration says most of what follows is black
        b = on(t, black, conclusions + 0.4, 0.3)
        if b > 0.01:
            for n in (643, 644):
                x0, y0 = rects[n][0], rects[n][1]
                for bx, by, bw, bh in D.page(n).boxes:
                    c.rect((x0 + bx * scale[n] - 3, y0 + by * scale[n] - 3, x0 + (bx + bw) * scale[n] + 3,
                            y0 + (by + bh) * scale[n] + 3), outline=(*ACCENT, int(255 * b)), width=2.5)
        # the headings, set as type and led to where they sit
        for n, mm, words in HEADINGS:
            h = on(t, times[n], None, 0.35)
            if h <= 0.01:
                continue
            x0 = rects[n][0]
            y = y_at(n, mm)
            c.rect((x0 + 35.0 * scale[n], y, x0 + 125.0 * scale[n], y + 3.6 * scale[n]), fill=(*AMBER, int(255 * h)))
            lx = lefts[n]
            plate_w = K.f_label.getlength(words) / 2 + 28.0
            px = min(lx - 12.0, 1860.0 - plate_w)
            c.plate((px, tiers[n]), words, K.f_label, (*AMBER, int(255 * h)), (10, 14, 20, int(235 * h)), pad=(14.0, 8.0),
                    anchor="lb", outline=(*AMBER, int(255 * h)), width=1.5)
            c.line([(lx, tiers[n]), (lx, y + 1.8 * scale[n]), (x0 + 33.0 * scale[n], y + 1.8 * scale[n])],
                   fill=(*AMBER, int(220 * h)), width=1.6, round_caps=False)
        # two visible paragraphs, summed up in plain words
        for index, (n, mm, words) in enumerate(NOTES):
            s = on(t, section + 0.8 + 0.9 * index, None, 0.35)
            if s <= 0.01:
                continue
            x0 = rects[n][0]
            y = y_at(n, mm) + 1.8 * scale[n]
            c.line([(x0 + 14.0, 718.0), (x0 + 14.0, y), (x0 + 32.0 * scale[n], y)], fill=(255, 255, 255, int(200 * s)),
                   width=1.6, round_caps=False)
            K.lines(c, (x0 + 4.0, 752.0), words, K.f_body, (255, 255, 255, int(255 * s)), 560.0, 38.0)
            c.text((x0 + 4.0, 752.0 + 38.0 * len(wrap(words, K.f_body, 560.0)) + 4.0), f"Visible on p. {n}", K.f_note,
                   (*MUTE, int(255 * s)), anchor="ls")
        # going by the headings
        g = on(t, going, None, 0.4)
        if g > 0.01:
            x = rects[644][0]
            c.spaced((x, 742.0), "GOING BY THE HEADINGS", K.f_kicker, (*MUTE, int(255 * g)), tracking=3.0)
            c.rect((x, 770.0, x + 24.0, 796.0), fill=(*PAPER, int(255 * g)))
            c.rect((x + 4.0, 775.0, x + 20.0, 791.0), fill=(*BLACK, int(255 * g)))
            c.text((x + 38.0, 792.0), "THE EVIDENCE: BLACK", K.f_bold, (255, 255, 255, int(255 * g)), anchor="ls")
            c.rect((x, 812.0, x + 24.0, 838.0), fill=(*PAPER, int(255 * g)))
            for yy in (818.0, 824.0, 830.0):
                c.rect((x + 4.0, yy, x + 20.0, yy + 2.0), fill=(*GREYLINE, int(255 * g)))
            c.text((x + 38.0, 834.0), "THE CONCLUSIONS: IN VIEW", K.f_bold, (255, 255, 255, int(255 * g)), anchor="ls")
        return c.finish()

    # ---- 3.3: p. 481, what the Commission expected and what it found
    p481 = D.page(481)
    assert len(p481.boxes) == 8
    page_rect = (100.0, 150.0, 560.0, 150.0 + 460.0 * p481.height / p481.width)
    s481 = 460.0 / p481.width
    black_top = min(by for _, by, _, _ in p481.boxes)
    black_bottom = max(by + bh for _, by, _, bh in p481.boxes)
    card_a = (860.0, 120.0, 1840.0, 390.0)
    card_b = (860.0, 520.0, 1840.0, 770.0)

    def bracket(c, y0_mm, y1_mm, colour, k):
        y0, y1 = page_rect[1] + y0_mm * s481, page_rect[1] + y1_mm * s481
        x = page_rect[2] + 14.0
        c.line([(x - 8.0, y0), (x, y0), (x, y1), (x - 8.0, y1)], fill=(*colour, int(255 * k)), width=2.5, round_caps=False)
        return x, (y0 + y1) / 2

    def quote_card(c, box, kicker, quote, k, extra=None):
        layer = K.sheet(c, box)
        K.card(layer, box, kicker, accent=AMBER)
        y = K.lines(layer, (box[0] + 36.0, box[1] + 112.0), quote, f_quote, (*AMBER, 255), box[2] - box[0] - 80.0, 50.0)
        if extra:
            layer.text((box[0] + 36.0, y + 8.0), extra, K.f_body, (*SOFT, 255), anchor="ls")
        c.stamp(layer, k)

    def expected_found(t):
        c = cut.dark()
        k = on(t, another - 0.3, None, 0.4)
        c.spaced((100.0, 112.0), "APPENDIX 15 · P. 481", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        sheet(c, page_rect, p481, k=k, boxes=p481.boxes, edge=0.6)
        a = on(t, expected, None, 0.35)
        if a > 0.01:
            x, y = bracket(c, EXPECTED[0], EXPECTED[1], AMBER, a)
            c.line([(x, y), (card_a[0] - 10.0, y)], fill=(*AMBER, int(200 * a)), width=1.6)
            quote_card(c, card_a, "PARA 306 · WHAT IT EXPECTED", QUOTE_306, a)
        e = on(t, eight, None, 0.35)
        if e > 0.01:
            x, y = bracket(c, black_top, black_bottom, (255, 255, 255), e)
            c.text((x + 22.0, y + 13.0), f"{len(p481.boxes)} BLACK LINES", K.f_mid, (255, 255, 255, int(255 * e)), anchor="ls")
        f = on(t, finding, None, 0.35)
        if f > 0.01:
            x, y = bracket(c, FOUND[0], FOUND[1], AMBER, f)
            c.line([(x, y), (card_b[0] - 10.0, y)], fill=(*AMBER, int(200 * f)), width=1.6)
            quote_card(c, card_b, "PARA 307 · WHAT IT FOUND", QUOTE_307, f, extra=DENIAL)
        s = on(t, both, None, 0.4)
        if s > 0.01:
            c.text((card_b[0], card_b[3] + 64.0), "The Commission · Appendix 15, paras 306-307, p. 481", K.f_note,
                   (*MUTE, int(255 * s)), anchor="ls")
        return c.finish()

    # ---- 3.4: nothing under the box
    strip = (240.0, 330.0, 1060.0, 640.0)
    line_ys = [384.0 + 50.0 * i for i in range(5)]
    hole = (560.0, 800.0)
    made_up = [words_line(91 + i, strip[0] + 40.0, strip[2] - (40.0 if i < 4 else 300.0)) for i in range(5)]
    selected_line = 2
    sweep0, sweep1 = strip[0] + 30.0, strip[2] - 30.0
    panel = (1160.0, 330.0, 1700.0, 640.0)
    squeeze = (panel[2] - panel[0] - 80.0) / (sweep1 - sweep0)

    def nothing(t):
        c = cut.dark()
        k = on(t, under - 0.3, None, 0.4)
        c.spaced((strip[0], 290.0), "MADE-UP LINES, FOR ILLUSTRATION", K.f_kicker, (*MUTE, int(255 * k)), tracking=3.0)
        c.rect(strip, fill=(*PAPER, int(255 * k)), radius=4)
        y = line_ys[selected_line]
        # the cursor selects across the line: the selection under the words and the box, the cursor over them
        p = ease(clamp((t - (under + 0.2)) / max(0.6, deleted - under + 0.2)))
        x_sel = sweep0 + (sweep1 - sweep0) * p
        if p > 0.0:
            c.rect((sweep0, y - 18.0, x_sel, y + 18.0), fill=(*SELECT, int(80 * k)))
        for index, (yy, bars) in enumerate(zip(line_ys, made_up)):
            for x0, x1 in bars:
                if index == selected_line and x1 > hole[0] and x0 < hole[1]:
                    continue
                c.rect((x0, yy - 7.0, x1, yy + 7.0), fill=(*GREYLINE, int(255 * k)))
        c.rect((hole[0], y - 14.0, hole[1], y + 14.0), fill=(*BLACK, int(255 * k)))
        if p > 0.0:
            if p < 1.0:
                c.line([(x_sel, y - 22.0), (x_sel, y + 22.0)], fill=(255, 255, 255, int(255 * k)), width=2.5)
                c.line([(x_sel - 6.0, y - 22.0), (x_sel + 6.0, y - 22.0)], fill=(255, 255, 255, int(255 * k)), width=2.0)
                c.line([(x_sel - 6.0, y + 22.0), (x_sel + 6.0, y + 22.0)], fill=(255, 255, 255, int(255 * k)), width=2.0)
        # the copy: the words on either side, and nothing for the box
        layer = K.sheet(c, panel)
        K.card(layer, panel, "COPIED", accent=SOFT)
        cy = panel[1] + 150.0
        for x0, x1 in made_up[selected_line]:
            if x1 > hole[0] and x0 < hole[1]:
                continue
            if x0 < x_sel:
                a0 = panel[0] + 40.0 + (x0 - sweep0) * squeeze
                a1 = panel[0] + 40.0 + (min(x1, x_sel) - sweep0) * squeeze
                layer.rect((a0, cy - 6.0, a1, cy + 6.0), fill=(*GREYLINE, 255))
        if x_sel > hole[0]:
            g0 = panel[0] + 40.0 + (hole[0] - sweep0) * squeeze
            g1 = panel[0] + 40.0 + (min(hole[1], x_sel) - sweep0) * squeeze
            layer.dashed([(g0, cy - 14.0), (g1, cy - 14.0), (g1, cy + 14.0), (g0, cy + 14.0), (g0, cy - 14.0)],
                         fill=(*MUTE, 255), width=1.5, dash=6.0, gap=5.0)
        c.stamp(layer, k)
        d = on(t, deleted, None, 0.4)
        if d > 0.01:
            c.text((panel[0], panel[3] + 70.0), "NOTHING UNDER THE BOX", K.f_mid, (255, 255, 255, int(255 * d)), anchor="ls")
            c.text((panel[0], panel[3] + 110.0), "The words were deleted, not covered", K.f_body, (*SOFT, int(255 * d)),
                   anchor="ls")
        e = on(t, edge, None, 0.4)
        if e > 0.01:
            c.rect((hole[0] - 4.0, y - 18.0, hole[1] + 4.0, y + 18.0), outline=(*ACCENT, int(255 * e)), width=3.0)
        return c.finish()

    return [(question - 0.3, lens, 0.5), (accounts - 0.3, openskies, 0.5), (another - 0.3, expected_found, 0.5),
            (under - 0.3, nothing, 0.5)]
