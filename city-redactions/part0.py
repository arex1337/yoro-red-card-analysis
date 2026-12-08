"""Part 0, the cold open: the 958 pages appear as a grid in reading order; the league's words, "a small number of
redactions", on a plain card; then the black drops in at its measured places, page by page, while the share of the
page area it covers counts up under the grid. The witness appendix is one even band throughout, shaded as one as the
black reaches it. City's denial, then the title."""
from __future__ import annotations

from engine import font
from cpf.cards import card, clamp
from crd.decision import BAND_SPAN, in_band
from crd.drawing import ACCENT, BAHN, DENIAL, MUTE, PLAIN, SOFT, TITLE, on
from crd.sheets import Grid

GRID = (60.0, 92.0, 1860.0, 900.0)
COLUMNS = 54


def full_grid(cut) -> Grid:
    """The whole decision as one grid across the screen, kept on the cut for the parts that come back to it."""
    if not hasattr(cut, "grid"):
        D = cut.D
        cut.grid = Grid(D.pages, GRID, COLUMNS, boxes=[D.boxes(page.number) for page in D.pages],
                        band=(*BAND_SPAN, D.band_share))
    return cut.grid


def landing(cut, start: float, end: float):
    """When each page's black lands as it drops in, page by page from `start` to `end`: (boxes(t) -> page strength,
    band(t) -> the band's strength, black(t) -> the share of all page area black so far). The band shades as one,
    evenly across the time its pages take, so nothing in it lands on a page of its own."""
    D = cut.D
    n = len(D.pages)
    at = [start + (end - start) * index / (n - 1) for index in range(n)]
    band0, band1 = at[BAND_SPAN[0] - 1], at[BAND_SPAN[1] - 1]
    band_black = sum(D.page(number).black for number in range(BAND_SPAN[0], BAND_SPAN[1] + 1))
    others = [(index, page.black) for index, page in enumerate(D.pages) if page.boxes and not in_band(page.number)]

    def boxes(t):
        return lambda index: clamp((t - at[index]) / 0.2)

    def band(t):
        return clamp((t - band0) / (band1 - band0))

    def black(t):
        return (sum(area * clamp((t - at[index]) / 0.2) for index, area in others) + band_black * band(t)) / D.area

    return boxes, band, black


def beats(cut):
    T, K, D = cut.T, cut.K, cut.D
    grid = full_grid(cut)
    begin = T.parts[0][0]
    pages958, small = T.when("0.1", "958 pages"), T.when("0.1", "a small number")
    every, black = T.at("0.2"), T.when("0.2", "And here is the black")
    denies, learn = T.at("0.3"), T.when("0.3", "what you can and cannot learn")
    n = len(D.pages)
    build0, build1 = begin + 0.2, pages958 - 0.2
    boxes, band, share = landing(cut, black + 0.1, black + 2.7)
    f_second = font(BAHN, 44, "Bold SemiCondensed")

    def shown(t):
        return lambda index: clamp((t - (build0 + (build1 - build0) * index / (n - 1))) / 0.35)

    def head(c, t):
        k = on(t, pages958)
        if k > 0.01:
            c.spaced((60.0, 64.0), "THE FULL DECISION · 958 PAGES", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        d = on(t, denies)
        if d > 0.01:
            c.text((1860.0, 66.0), DENIAL, K.f_body, (*SOFT, int(255 * d)), anchor="rs")
        g = on(t, black)
        if g > 0.01:
            c.text((60.0, 956.0), f"BLACK: {share(t) * 100:.1f}% OF THE PAGE AREA", K.f_mid, (255, 255, 255, int(255 * g)),
                   anchor="ls")

    def pages(t):
        c = cut.dark()
        quiet = 1.0 - 0.45 * on(t, small - 0.1, every + 0.1, 0.4)
        grid.draw(c, k=quiet, shown=shown(t) if t < build1 + 0.4 else None, boxes=boxes(t), band=band(t))
        head(c, t)
        card(K, c, (470.0, 410.0, 1450.0, 580.0), "THE PREMIER LEAGUE · 6 DECEMBER 2026", "‘A small number of redactions’",
             None, show=on(t, small, every + 0.15, 0.35), accent=PLAIN, title_face=K.f_big)
        return c.finish()

    def title(t):
        c = cut.dark()
        grid.draw(c, k=0.12)
        a = int(255 * on(t, learn - 0.05, None, 0.5))
        c.text((960, 520.0), TITLE[0].upper(), K.f_huge, (255, 255, 255, a), anchor="ms")
        c.spaced((960, 610.0), TITLE[1].upper(), f_second, (*ACCENT, a), tracking=6.0, anchor="m")
        c.text((960, 680.0), "The independent Commission's full decision, published by the Premier League on 6 December 2026",
               K.f_sub, (*MUTE, a), anchor="ms")
        return c.finish()

    return [(begin, pages, 0.0), (learn - 0.25, title, 0.6)]
