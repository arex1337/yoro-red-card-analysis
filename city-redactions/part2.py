"""Part 2, where the black is: the grid folds into a column of the core and the 37 appendices, each as long as its page
count; the five appendices with black light one at a time, each with its title set as type in amber, the decision's
own words from its list of appendices (pp. 42-43). The witness appendix stays one even band, with no page numbers.
Then Apps 15 and 21 open into their eighteen pages with black, a chip by each page whose passage is about Etihad; then
App 37's title page, and its twenty black pages fanning out behind it, and the last, partly black, after them."""
from __future__ import annotations

from engine import ease, font, lerp, wrap
from cpf.cards import chip, clamp, mix
from crd.decision import BAND, BAND_SPAN, CORE, ETIHAD, INDEX, LAST, STARTS, span
from crd.drawing import AMBER, BAHN, INK, MUTE, SOFT, on
from crd.sheets import BLACK, GREYLINE, PAPER, sheet

TOP, PITCH, HIGH = 92.0, 23.0, 17.0      # the column's first row, the step between rows, a row's height
LEFT, SLIVER = 140.0, 5.5                # where the rows start, and the width each page takes in them
CARD_X = 1220.0
TITLES = {   # the list of appendices, pp. 42-43, word for word
    6: "The factual witnesses who gave evidence before the Commission",
    7: "The Commission's approach to the different sources of evidence",
    15: "AD Sponsorship of the Club: the Disguised Funding Scheme and the CPC Explanation",
    21: "Etihad's financial statements and the Open Skies Dispute",
}


def row_of(n: int) -> int:
    """The row a page sits in: 0 for the core and the index, else its appendix."""
    if n <= INDEX[1]:
        return 0
    return max(index for index, start in enumerate(STARTS, 1) if start <= n)


def sliver(n: int) -> tuple:
    """A page's place in the column."""
    row = row_of(n)
    place = n - 1 + (2 if n > CORE[1] else 0) if row == 0 else n - STARTS[row - 1]
    x, y = LEFT + place * SLIVER, TOP + row * PITCH
    return (x, y, x + SLIVER * 0.84, y + HIGH)


def row_end(row: int) -> float:
    last = INDEX[1] if row == 0 else span(row)[1]
    return sliver(last)[2]


def beats(cut):
    T, K, D = cut.T, cut.K, cut.D
    city = cut.compared["city"]
    where, five = T.at("2.1"), T.when("2.1", "all of it is in five")
    core = T.when("2.1", "The core decision's text")
    witnesses, another = T.at("2.2"), T.when("2.2", "and two short boxes")
    fifteen, three = T.when("2.2", "Fifteen pages"), T.when("2.2", "and three on Etihad's accounts")
    most = T.when("2.2", "In those, most of the boxes")
    run, after = T.at("2.3"), T.when("2.3", "After its title page")
    twenty, last = T.when("2.3", "twenty pages almost entirely"), T.when("2.3", "and part of the last")
    f_label = font(BAHN, 20, "SemiBold")
    f_title = font(BAHN, 40, "Bold SemiCondensed")
    lit_rows = (BAND, 7, 15, 21, 37)
    order = ((BAND, witnesses, another, "About a dozen pages"), (7, another, fifteen, "Two short boxes, on p. 251"),
             (15, fifteen, three, f"{D.by_part[15][0]} pages with black"),
             (21, three, most, f"{D.by_part[21][0]} pages with black"))
    fold = where - 0.3

    def shade_of(n: int) -> float:
        return D.band_share if city.banded(n) else D.page(n).share

    def draw_sliver(c, rect, n, k):
        page = D.page(n)
        c.rect(rect, fill=(*mix(PAPER, BLACK, 0.0), int(255 * k)))
        if city.banded(n):
            c.rect(rect, fill=(*BLACK, int(255 * k * D.band_share)))
            return
        sx, sy = (rect[2] - rect[0]) / page.width, (rect[3] - rect[1]) / page.height
        for bx, by, bw, bh in page.boxes:
            c.rect((rect[0] + bx * sx, rect[1] + by * sy, rect[0] + bx * sx + max(bw * sx, 1.0),
                    rect[1] + by * sy + max(bh * sy, 1.0)), fill=(*BLACK, int(255 * k)))

    def title_card(c, row: int, kicker: str, title: str, words: str, k: float):
        if k <= 0.01:
            return
        lines_height = 46.0 * len(wrap(title.upper(), f_title, 560.0))
        extra = "Drawn here as one even shade across the appendix" if row == BAND else None
        high = 120.0 + lines_height + 50.0 + (40.0 if extra else 0.0)
        y_row = TOP + row * PITCH + HIGH / 2
        y0 = min(max(y_row - high / 2, 70.0), 990.0 - high)
        box = (CARD_X, y0, 1860.0, y0 + high)
        layer = K.sheet(c, box)
        K.card(layer, box, kicker, accent=AMBER)
        y = K.lines(layer, (box[0] + 34.0, y0 + 100.0), title.upper(), f_title, (*AMBER, 255), 560.0, 46.0)
        layer.text((box[0] + 36.0, y + 14.0), words, K.f_bold, (255, 255, 255, 255), anchor="ls")
        if extra:
            layer.text((box[0] + 36.0, y + 54.0), extra, K.f_label, (*MUTE, 255), anchor="ls")
        c.stamp(layer, k)
        c.line([(row_end(row) + 12.0, y_row), (CARD_X - 8.0, min(max(y_row, y0 + 30.0), y0 + high - 30.0))],
               fill=(*AMBER, int(200 * k)), width=1.6)

    def column(t):
        c = cut.dark()
        for n in range(1, LAST + 1):
            index = n - 1
            row = row_of(n)
            p = ease(clamp((t - fold - 0.5 * row / 37.0) / 0.9))
            target = sliver(n)
            if p < 1.0:
                rect = tuple(lerp(city.rects[index], target, p))
                c.rect(rect, fill=(*PAPER, 255))
                share = shade_of(n)
                if share > 0.002:
                    c.rect(rect, fill=(*BLACK, int(255 * min(1.0, share))))
            else:
                draw_sliver(c, target, n, 1.0)
        # labels, and the five rows with black
        labels = on(t, fold + 0.9, None, 0.4)
        chosen = on(t, five)
        for row in range(38):
            if labels <= 0.01:
                break
            y = TOP + row * PITCH + HIGH / 2 + 7.0
            bright = 1.0 if row in lit_rows or chosen < 0.01 else 1.0 - 0.6 * chosen
            words = "CORE" if row == 0 else str(row)
            c.text((LEFT - 14.0, y), words, f_label, (*mix(MUTE, (255, 255, 255), 0.6 if row in lit_rows else 0.0),
                                                       int(255 * labels * bright)), anchor="rs")
        for row in lit_rows:
            k = chosen * 0.5
            current = [on(t, at, end, 0.3) for key, at, end, _ in order if key == row]
            k = max(k, current[0] if current else 0.0)
            if k > 0.01:
                y = TOP + row * PITCH
                c.rect((LEFT - 4.0, y - 3.0, row_end(row) + 4.0, y + HIGH + 3.0), outline=(*AMBER, int(255 * k)), width=2.0,
                       radius=3)
        n = on(t, core, witnesses - 0.1, 0.4)
        if n > 0.01:
            c.text((row_end(0) + 16.0, TOP + HIGH / 2 + 7.0), "THE CORE: NO BLACK IN ITS TEXT; THE SIGNATURES ON P. 40",
                   f_label, (*SOFT, int(255 * n)), anchor="ls")
        for row, at, end, words in order:
            kicker = f"APPENDIX {row} · ITS TITLE, P. {42 if row < 21 else 43}"
            title_card(c, row, kicker, TITLES[row], words, on(t, at, end + 0.1, 0.3))
        return c.finish()

    # Apps 15 and 21 opened: the eighteen pages with black
    first_row = [n for n in D.sponsor_pages if row_of(n) == 15][:9]
    second_row = [n for n in D.sponsor_pages if n not in first_row]
    places = []
    for index, n in enumerate(first_row):
        places.append((n, 105.0 + index * 190.0, 236.0))
    x = 95.0
    for n in second_row:
        if row_of(n) == 21 and places[-1][0] < 600:
            x += 60.0
        places.append((n, x, 606.0))
        x += 190.0
    app21_x = min(px for n, px, _ in places if row_of(n) == 21)

    def etihad(t):
        c = cut.dark()
        k = on(t, most - 0.3, None, 0.4)
        c.spaced((105.0, 70.0), "APPENDICES 15 AND 21: THE 18 PAGES WITH BLACK", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        c.text((105.0, 186.0), "APPENDIX 15", K.f_mid, (255, 255, 255, int(255 * k)), anchor="ls")
        c.text((app21_x, 556.0), "APPENDIX 21", K.f_mid, (255, 255, 255, int(255 * k)), anchor="ls")
        for index, (n, x0, y0) in enumerate(places):
            page = D.page(n)
            rect = (x0, y0, x0 + 150.0, y0 + 150.0 * page.height / page.width)
            shown = clamp((t - (most - 0.3) - 0.03 * index) / 0.35)
            sheet(c, rect, page, k=shown, boxes=page.boxes)
            c.text(((rect[0] + rect[2]) / 2, rect[3] + 30.0), f"P. {n}", K.f_small, (*MUTE, int(255 * shown)), anchor="ms")
            if n in ETIHAD:
                chip(K, c, ((rect[0] + rect[2]) / 2, rect[1] - 22.0), "ETIHAD", SOFT,
                     clamp((t - most - 0.4 - 0.08 * index) / 0.3), anchor="mm", face=K.f_small, solid=False)
        return c.finish()

    # App 37: its title page; then the twenty black pages slide out from behind it into rows, and the last after them
    title_page = D.page(span(37)[0])
    behind = [D.page(n) for n in D.run] + [D.after_run]
    w = 620.0
    h = w * title_page.height / title_page.width
    x0, y0 = 100.0, 262.0
    f_page_title = font(BAHN, 38, "Bold Condensed")
    columns, cell_w, gap = 6, 160.0, 18.0
    step = cell_w * 210.0 / 297.0 + gap

    def place(index: int) -> tuple:
        page = behind[index]
        row, col = divmod(index, columns)
        x, y = 800.0 + col * (cell_w + gap), y0 + row * step
        return (x, y, x + cell_w, y + cell_w * page.height / page.width)

    def whoswho(t):
        c = cut.dark()
        k = on(t, run - 0.3, None, 0.4)
        c.spaced((x0, 200.0), f"APPENDIX 37 · ITS TITLE PAGE, P. {title_page.number}", K.f_kicker, (*SOFT, int(255 * k)),
                 tracking=3.0)
        rect = (x0, y0, x0 + w, y0 + h)
        for index in range(len(behind) - 1, -1, -1):
            start = last if index == len(behind) - 1 else after + 0.06 * index
            p = ease(clamp((t - start) / 0.7))
            if p <= 0.0:
                continue
            page = behind[index]
            target = place(index)
            tw = target[2] - target[0]
            hidden = (rect[2] - tw - 20.0, rect[1] + 30.0, rect[2] - 20.0, rect[1] + 30.0 + target[3] - target[1])
            sheet(c, tuple(lerp(hidden, target, p)), page, k=k, boxes=page.boxes, edge=0.6)
        sheet(c, rect, title_page, k=k, lines=False, edge=0.6)
        c.text(((rect[0] + rect[2]) / 2, y0 + 110.0), "APPENDIX 37", K.f_label, (*INK, int(255 * k)), anchor="ms")
        y = y0 + 175.0
        for line in wrap("DRAMATIS PERSONAE OF KEY INDIVIDUALS AND RELEVANT ROLES/FUNCTIONS AT MATERIAL TIMES",
                         f_page_title, w - 140.0):
            c.text(((rect[0] + rect[2]) / 2, y), line, f_page_title, (*INK, int(255 * k)), anchor="ms")
            y += 44.0
        c.rect((x0 + 50.0, y0 + h - 50.0, x0 + 330.0, y0 + h - 44.0), fill=(*GREYLINE, int(255 * k)))
        below = place(len(behind) - 1)[3] + 70.0
        a = on(t, twenty)
        if a > 0.01:
            c.text((800.0, below), f"{len(behind) - 1} PAGES ALMOST ENTIRELY BLACK", K.f_mid, (255, 255, 255, int(255 * a)),
                   anchor="ls")
        b = on(t, last)
        if b > 0.01:
            c.text((800.0, below + 46.0), "AND PART OF THE LAST", K.f_mid, (*SOFT, int(255 * b)), anchor="ls")
        return c.finish()

    return [(fold, column, 0.5), (most - 0.3, etihad, 0.5), (run - 0.3, whoswho, 0.5)]
