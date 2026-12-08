"""Part 1, counted: the boxes lift out of the grid and line up as a strip sorted by height (the witness appendix's as one
group, from the middle of its band); the tallies; the black's share of all page area; the smallest box beside a ruler;
the thirty blocks and their share of the black; the twenty-nine mostly black pages as a tally, and App 37's run lit in
the grid. Then three earlier commission decisions beside this one, every page at one scale."""
from __future__ import annotations

from engine import ease, font, lerp
from cpf.cards import chip, clamp, mix
from crd.decision import BAND_SPAN, SIGNATURES
from crd.drawing import ACCENT, BAHN, INK, MUTE, SOFT, on
from crd.sheets import BLACK, GREYLINE, PAPER, Grid, scaled

SMALL = (60.0, 70.0, 940.0, 480.0)      # the grid, small, top left
RIGHT = 1020.0                           # the tallies' left edge
PANEL = (60.0, 545.0, 1360.0, 975.0)     # the strip's paper
BASE = 958.0                             # the strip's baseline
PER_MM = 1.55                            # pixels of a column for each millimetre of a box's height
TALLY = (1406.0, 640.0)                  # the twenty-nine sheets' top left corner
PAGE_W = 18.0                            # the comparison's one page width
GAP = 0.22


def grid_box(x0: float, y0: float, count: int, columns: int, aspect: float) -> tuple:
    """The box a grid of `count` pages in `columns` fills exactly at the comparison's page width."""
    rows = -(-count // columns)
    g = PAGE_W * GAP
    return (x0, y0, x0 + columns * PAGE_W + (columns - 1) * g, y0 + rows * PAGE_W * aspect + (rows - 1) * g)


def comparison_grids(cut):
    """The four decisions at one page scale, kept on the cut: part 2 folds the last one into its column."""
    if not hasattr(cut, "compared"):
        D = cut.D
        everton, forest, leicester = (D.earlier[name] for name in ("everton-2023", "forest-2024", "leicester-2026"))
        cut.compared = {
            "everton": Grid(everton, grid_box(80.0, 112.0, len(everton), 7, 297 / 210), 7),
            "forest": Grid(forest, grid_box(80.0, 362.0, len(forest), 7, 297 / 210), 7),
            "leicester": Grid(leicester, grid_box(80.0, 668.0, len(leicester), 10, 279 / 216), 10),
            "city": Grid(D.pages, grid_box(790.0, 300.0, len(D.pages), 48, 297 / 210), 48,
                         boxes=[D.boxes(page.number) for page in D.pages], band=(*BAND_SPAN, D.band_share)),
        }
    return cut.compared


def beats(cut):
    T, K, D = cut.T, cut.K, cut.D
    small = Grid(D.pages, SMALL, 54, boxes=[D.boxes(page.number) for page in D.pages], band=(*BAND_SPAN, D.band_share))
    cut.small = small
    compared = comparison_grids(cut)

    count, lift = T.at("1.1"), T.when("1.1", "We measured every page")
    boxes116, on52 = T.when("1.1", "116 black boxes"), T.when("1.1", "on 52 of the 958 pages")
    sigs = T.when("1.1", "and three blacked-out signatures")
    area, single = T.when("1.2", "By area"), T.when("1.2", "Most boxes are a single line")
    smallest, another = T.when("1.2", "and the smallest"), T.at("1.3")
    thirty, twentynine = T.when("1.3", "thirty big blocks"), T.when("1.3", "Twenty-nine pages")
    twenty = T.when("1.3", "and twenty of them")
    compare, everton = T.at("1.4"), T.when("1.4", "Everton's")
    forest, letter = T.when("1.4", "Nottingham Forest's"), T.when("1.4", "though both refer")
    leicester = T.when("1.4", "Leicester's")

    items = D.strip()
    n = len(items)
    pitch = (PANEL[2] - PANEL[0] - 40.0) / n
    group = lift + 0.55                      # the band's boxes leave together, from one point
    centre = small.band_centre()
    f_name = font(BAHN, 32, "Bold SemiCondensed")
    run = [number - 1 for number in D.run]
    after = D.after_run.number - 1

    def column(index: int, item) -> tuple:
        x = PANEL[0] + 20.0 + index * pitch
        return (x + pitch * 0.15, BASE - item[1] * PER_MM, x + pitch * 0.85, BASE)

    def start_of(index: int, item) -> float:
        return group if item[2] is None else lift + 1.1 * index / (n - 1)

    def source(item) -> tuple:
        if item[2] is None:
            return (centre[0] - 1.5, centre[1] - 1.5, centre[0] + 1.5, centre[1] + 1.5)
        return scaled(small.rects[item[2] - 1], item[3], D.page(item[2]))

    def strip(c, t):
        k = on(t, count - 0.2, None, 0.4)
        if k <= 0.01:
            return
        c.rect(PANEL, fill=(*PAPER, int(255 * k)), radius=6)
        c.line([(PANEL[0] + 14, BASE + 1.5), (PANEL[2] - 14, BASE + 1.5)], fill=(*GREYLINE, int(255 * k)), width=1.5)
        dim = on(t, thirty, None, 0.5)
        for index, item in enumerate(items):
            p = clamp((t - start_of(index, item)) / 1.0)
            if p <= 0.0:
                continue
            e = ease(p)
            rect = tuple(lerp(source(item), column(index, item), e))
            block = item[1] > 150.0
            colour = mix(BLACK, (170, 176, 184), 0.0 if block else 0.75 * dim)
            c.rect(rect, fill=(*colour, 255))
            if p < 1.0:
                c.rect(rect, outline=(*SOFT, int(200 * (1.0 - e))), width=1.2)
        # what the strip shows, written on its paper
        one = on(t, single, None, 0.4) * (1.0 - 0.6 * dim)
        if one > 0.01:
            x0, x1 = column(0, items[0])[0], column(D.one_line - 1, items[D.one_line - 1])[2]
            y = BASE - 8.0 * PER_MM - 10.0
            c.line([(x0, y), (x1, y)], fill=(*INK, int(255 * one)), width=2.0)
            c.text(((x0 + x1) / 2, y - 10.0), f"{D.one_line} ONE LINE HIGH", K.f_label, (*INK, int(255 * one)), anchor="ms")
        b = on(t, thirty, None, 0.4)
        if b > 0.01:
            first = column(n - D.blocks, items[n - D.blocks])
            c.text((first[0], first[1] - 14.0), f"{D.blocks} BLOCKS", K.f_label, (*INK, int(255 * b)), anchor="ls")

    def tallies(c, t):
        a = on(t, boxes116)
        if a > 0.01:
            c.text((RIGHT, 200.0), str(len(D.redactions)), K.f_huge, (255, 255, 255, int(255 * a)), anchor="ls")
            w = K.f_huge.getlength(str(len(D.redactions))) / 2
            c.text((RIGHT + w + 22.0, 196.0), "BLACK BOXES", K.f_mid, (255, 255, 255, int(255 * a)), anchor="ls")
        a = on(t, on52)
        if a > 0.01:
            c.text((RIGHT, 262.0), f"ON {len(D.box_pages)} OF {len(D.pages)} PAGES", K.f_big, (255, 255, 255, int(255 * a)),
                   anchor="ls")
        a = on(t, sigs)
        if a > 0.01:
            c.text((RIGHT, 314.0), f"+ {len(D.signatures)} SIGNATURES (P. {SIGNATURES})", K.f_mid, (*SOFT, int(255 * a)),
                   anchor="ls")
        a = on(t, area)
        if a > 0.01:
            c.text((RIGHT, 382.0), f"{D.share * 100:.1f}% OF ALL PAGE AREA", K.f_mid, (255, 255, 255, int(255 * a)), anchor="ls")
            bar = (RIGHT, 394.0, 1860.0, 420.0)
            c.rect(bar, fill=(*PAPER, int(255 * a)), radius=3)
            grow = ease(clamp((t - area - 0.2) / 0.6))
            c.rect((bar[2] - (bar[2] - bar[0]) * D.share * grow, bar[1], bar[2], bar[3]), fill=(*BLACK, int(255 * a)))
            c.rect(bar, outline=(*SOFT, int(160 * a)), width=1.2, radius=3)
        a = on(t, thirty)
        if a > 0.01:
            c.text((RIGHT, 470.0), f"{D.blocks} BLOCKS: {D.blocks_share * 100:.0f}% OF THE BLACK", K.f_mid,
                   (255, 255, 255, int(255 * a)), anchor="ls")
            bar = (RIGHT, 482.0, 1860.0, 508.0)
            c.rect(bar, fill=(*mix(BLACK, (170, 176, 184), 0.75), int(255 * a)), radius=3)
            split = bar[0] + (bar[2] - bar[0]) * D.blocks_share * ease(clamp((t - thirty - 0.2) / 0.6))
            c.rect((bar[0], bar[1], split, bar[3]), fill=(*BLACK, int(255 * a)))
            c.rect(bar, outline=(*SOFT, int(160 * a)), width=1.2, radius=3)

    def tally(c, t):
        a = on(t, twentynine - 0.05)
        if a <= 0.01:
            return
        c.text((TALLY[0], TALLY[1] - 22.0), f"{D.mostly} PAGES MOSTLY BLACK", K.f_label, (255, 255, 255, int(255 * a)),
               anchor="ls")
        lit = on(t, twenty)
        for index in range(D.mostly):
            k = clamp((t - twentynine - 0.03 * index) / 0.25)
            if k <= 0.0:
                continue
            row, col = divmod(index, 8)
            x, y = TALLY[0] + col * 57.0, TALLY[1] + row * 74.0
            rect = (x, y, x + 44.0, y + 62.0)
            c.rect(rect, fill=(*PAPER, int(255 * k)))
            c.rect((x + 3.0, y + 4.0, x + 41.0, y + 56.0), fill=(*BLACK, int(255 * k)))
            if index < len(D.run) and lit > 0.01:
                c.rect((x - 3.0, y - 3.0, x + 47.0, y + 65.0), outline=(*ACCENT, int(255 * lit * k)), width=2.5)

    def smallest_box(c, t):
        k = on(t, smallest - 0.1, thirty - 0.1, 0.35)
        if k <= 0.01:
            return
        number, (bx, by, bw, bh) = D.smallest
        box = (SMALL[0], SMALL[1], SMALL[2], SMALL[3])
        sheet = K.sheet(c, box)
        K.card(sheet, box, f"THE SMALLEST BOX · P. {number}", accent=ACCENT)
        scale, left_mm = 10.0, bx - 48.0          # ten pixels a millimetre, the last 48 mm of its line
        x0, y0 = box[0] + 90.0, box[1] + 150.0
        paper = (x0 - 24.0, y0 - 74.0, x0 + (bx + bw + 6.0 - left_mm) * scale, y0 + 118.0)
        sheet.rect(paper, fill=(*PAPER, 255), radius=4)
        for row in range(3):
            y = y0 + (row - 1) * 7.2 * scale + 10.0
            end = (bx - 1.0 - left_mm) if row == 1 else (bx + bw - left_mm)
            sheet.rect((x0, y, x0 + end * scale, y + 2.4 * scale), fill=(*GREYLINE, 255))
        top = y0 + 10.0 + 1.2 * scale - bh * scale / 2
        bxs = x0 + (bx - left_mm) * scale
        sheet.rect((bxs, top, bxs + bw * scale, top + bh * scale), fill=(*BLACK, 255))
        ruler = y0 + 160.0
        sheet.line([(bxs, ruler), (bxs + bw * scale, ruler)], fill=(255, 255, 255, 255), width=2.0)
        for mm in range(int(bw) + 1):
            tick = 14.0 if mm in (0, 7) else 8.0
            sheet.line([(bxs + mm * scale, ruler), (bxs + mm * scale, ruler - tick)], fill=(255, 255, 255, 255), width=1.6)
        sheet.text((bxs + bw * scale / 2, ruler + 40.0), f"{bw:.0f} MM WIDE", K.f_mid, (255, 255, 255, 255), anchor="ms")
        c.stamp(sheet, k)

    def counted(t):
        c = cut.dark()
        small.draw(c, k=on(t, count - 0.3, None, 0.4))
        small.light(c, [SIGNATURES - 1], ACCENT, on(t, sigs, sigs + 3.0, 0.3), width=2.0)
        small.light(c, run, ACCENT, on(t, twenty), width=1.6, pad=1.0)
        small.light(c, [after], ACCENT, 0.5 * on(t, twenty + 0.6), width=1.2, pad=1.0)
        smallest_box(c, t)
        strip(c, t)
        tallies(c, t)
        tally(c, t)
        return c.finish()

    def comparison(t):
        c = cut.dark()
        c.spaced((80.0, 64.0), "THREE EARLIER COMMISSION DECISIONS, AND THIS ONE · EVERY PAGE AT ONE SCALE", K.f_kicker,
                 (*SOFT, int(255 * on(t, compare))), tracking=3.0)
        city = compared["city"]
        city.draw(c, k=on(t, compare - 0.2, None, 0.4))
        a = on(t, compare)
        c.text((790.0, 218.0), "MANCHESTER CITY, 2026", f_name, (255, 255, 255, int(255 * a)), anchor="ls")
        c.text((790.0, 262.0), f"{len(D.pages)} PAGES · {len(D.redactions)} BLACK BOXES ON {len(D.box_pages)} PAGES", K.f_row,
               (*SOFT, int(255 * a)), anchor="ls")
        rows = (("everton", everton, "EVERTON, 2023", "everton-2023", "PLAYER X, PLAYER Y"),
                ("forest", forest, "NOTTINGHAM FOREST, 2024", "forest-2024", "PLAYER A"),
                ("leicester", leicester, "LEICESTER, 2026", "leicester-2026", None))
        for key, at, name, inventory, letters in rows:
            k = on(t, at - 0.15, None, 0.4)
            if k <= 0.01:
                continue
            grid = compared[key]
            grid.draw(c, k=k)
            pages, boxes, with_boxes = D.earlier_counts(inventory)
            x, y = 330.0, grid.bound[1] + 34.0
            c.text((x, y), name, f_name, (255, 255, 255, int(255 * k)), anchor="ls")
            words = (f"{pages} PAGES · NO BLACK BOXES" if boxes == 0 else
                     f"{pages} PAGES · {boxes} SMALL BOXES ON {with_boxes} PAGES")
            c.text((x, y + 40.0), words, K.f_row, (*SOFT, int(255 * k)), anchor="ls")
            if letters:
                chip(K, c, (x, y + 86.0), letters, MUTE, on(t, letter), solid=False)
            if boxes:
                marked = [index for index, page in enumerate(grid.pages) if page.boxes]
                grid.light(c, marked, ACCENT, on(t, at + 0.6), width=1.6, pad=1.2)
        return c.finish()

    return [(count - 0.4, counted, 0.6), (compare - 0.3, comparison, 0.5)]
