"""Pages drawn, never shown: a pale sheet, grey bars for its lines of text, and black boxes where the inventory measured
them. No picture of the document is used, so none of its words reach the screen unless a part sets them as type.

  sheet   one page at any size, upright or on its side, with the boxes it is given;
  cells   where each page of a grid sits, in reading order;
  Grid    every page of a decision at once: the sheets drawn once and kept, the boxes laid over them frame by frame
          so that they can come in page by page, and the witness appendix as one even band.

The lines are made up: paragraphs of three to nine lines, seeded by the page's number, reaching as far down the page
as its text layer's characters would fill. A page that is one picture (no text layer) is drawn full, and so is every
page of the band, whatever its text layer holds.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw

from engine import Canvas
from crd.decision import in_band

PAPER = (216, 221, 228)
EDGE = (150, 158, 168)
GREYLINE = (146, 154, 164)
BLACK = (7, 8, 10)
# Where a page's lines sit, in mm: left and right edges, the first line's top and the last line's lowest top, the
# step from one line to the next and a bar's height. An upright page's body text, and a page on its side.
UPRIGHT = (35.0, 185.0, 24.0, 268.0, 7.2, 2.4)
SIDEWAYS = (20.0, 277.0, 18.0, 190.0, 7.0, 2.4)
FULL = 1900         # characters on a page full of text
SMALLEST = 2.4      # pixels: the closest two lines may be on the screen; a smaller page keeps fewer, thicker ones


def fill_of(page) -> float:
    """How far down the page its text reaches, as a share of the text area."""
    if page.chars == 0 or in_band(page.number):
        return 1.0
    return min(1.0, max(0.08, page.chars / FULL))


@lru_cache(maxsize=8192)
def bars(number: int, landscape: bool, fill: float, every: int) -> tuple:
    """A page's lines as bars (x0, x1, y0, y1) in mm. `every` keeps one line in that many, each thicker by as much,
    for a page drawn too small to show them all."""
    left, right, top, bottom, step, high = SIDEWAYS if landscape else UPRIGHT
    rng = random.Random(number * 7919 + 17)
    lines, y = [], top
    end = top + (bottom - top) * fill
    remaining, first = rng.randint(3, 9), True
    while y <= end:
        remaining -= 1
        last = remaining == 0
        x0 = left + (10.0 if first else 0.0)
        x1 = left + (right - left) * (rng.uniform(0.25, 0.85) if last else rng.uniform(0.965, 1.0))
        lines.append((x0, x1, y, y + high))
        y += step
        first = False
        if last:
            y += step * 0.5
            remaining, first = rng.randint(3, 9), True
    if every > 1:
        thick = min(high * every, step * every * 0.55)
        lines = [(x0, x1, y0, y0 + thick) for x0, x1, y0, _ in lines[::every]]
    return tuple(lines)


def sheet(c: Canvas, rect, page, *, k: float = 1.0, boxes=(), box_k: float = 1.0, lines: bool = True,
          fill: float | None = None, shade: float = 0.0, edge: float = 0.0, paper=PAPER):
    """One page in `rect` (x0, y0, x1, y1 on the screen, the page's own shape). `boxes` are drawn in mm from its top
    left corner, never thinner than a pixel; `shade` darkens the whole page evenly (the band); `edge` draws its
    outline at that strength."""
    a = int(round(255 * max(0.0, min(1.0, k))))
    if a <= 0:
        return
    x0, y0, x1, y1 = rect
    s = (x1 - x0) / page.width
    c.rect(rect, fill=(*paper, a))
    if lines:
        step = (SIDEWAYS if page.landscape else UPRIGHT)[4] * s
        every = max(1, math.ceil(SMALLEST / step))
        # where a box is drawn, the made-up lines stop at its edges rather than peek out round it
        cover = [(bx, bx + bw, by - 0.8, by + bh + 0.8) for bx, by, bw, bh in boxes]
        for bx0, bx1, by0, by1 in bars(page.number, page.landscape, fill_of(page) if fill is None else fill, every):
            pieces = [(bx0, bx1)]
            for cx0, cx1, cy0, cy1 in cover:
                if by1 > cy0 and by0 < cy1:
                    pieces = [(p, q) for p0, p1 in pieces for p, q in ((p0, min(p1, cx0)), (max(p0, cx1), p1)) if q - p > 1.5]
            for p, q in pieces:
                c.rect((x0 + p * s, y0 + by0 * s, x0 + q * s, y0 + max(by1 * s, by0 * s + 0.5)), fill=(*GREYLINE, a))
    b = int(round(255 * max(0.0, min(1.0, k * box_k))))
    if boxes and b > 0:
        for bx, by, bw, bh in boxes:
            c.rect((x0 + bx * s, y0 + by * s, x0 + bx * s + max(bw * s, 0.9), y0 + by * s + max(bh * s, 0.9)),
                   fill=(*BLACK, b))
    if shade > 0.0:
        c.rect(rect, fill=(*BLACK, int(round(255 * k * shade))))
    if edge > 0.0:
        c.rect(rect, outline=(*EDGE, int(round(255 * k * edge))), width=1.0)


def cells(box, count: int, columns: int, aspect: float = 297 / 210, gap: float = 0.22) -> list[tuple]:
    """Where each of `count` pages sits in a grid of `columns`, in reading order: upright rectangles with the given
    height to width, `gap` page widths apart, as large as fits `box` and centred in it."""
    x0, y0, x1, y1 = box
    rows = math.ceil(count / columns)
    w = min((x1 - x0) / (columns + (columns - 1) * gap), (y1 - y0) / (rows * aspect + (rows - 1) * gap))
    g = w * gap
    width, height = columns * w + (columns - 1) * g, rows * w * aspect + (rows - 1) * g
    left, top = x0 + ((x1 - x0) - width) / 2, y0 + ((y1 - y0) - height) / 2
    out = []
    for index in range(count):
        row, column = divmod(index, columns)
        x, y = left + column * (w + g), top + row * (w * aspect + g)
        out.append((x, y, x + w, y + w * aspect))
    return out


def fit(cell, page) -> tuple:
    """A page's own rectangle in its cell: an upright page fills it, a page on its side lies across its middle."""
    x0, y0, x1, y1 = cell
    if not page.landscape:
        return cell
    h = (x1 - x0) * page.height / page.width
    middle = (y0 + y1) / 2
    return (x0, middle - h / 2, x1, middle + h / 2)


def scaled(rect, box, page) -> tuple:
    """A box in mm on a page drawn in `rect`, as a rectangle on the screen."""
    s = (rect[2] - rect[0]) / page.width
    bx, by, bw, bh = box
    return (rect[0] + bx * s, rect[1] + by * s, rect[0] + bx * s + max(bw * s, 0.9), rect[1] + by * s + max(bh * s, 0.9))


class Grid:
    """Every page of a decision at once, in reading order, in `columns` across `box`. `boxes[i]` are the boxes page i
    may show (the band's pages have none); `band` is (first page, last page, share): those pages are shaded evenly by
    that share of black, as one band, and nothing in it is placed on a page of its own."""

    def __init__(self, pages, box, columns: int, boxes=None, band=None):
        self.pages = pages
        first = pages[0]
        aspect = max(first.width, first.height) / min(first.width, first.height)
        self.cells = cells(box, len(pages), columns, aspect)
        self.rects = [fit(cell, page) for cell, page in zip(self.cells, pages)]
        self.band = band
        self.boxes = [() if self.banded(page.number) else (boxes[index] if boxes is not None else page.boxes)
                      for index, page in enumerate(pages)]
        xs = [r[0] for r in self.cells] + [r[2] for r in self.cells]
        ys = [r[1] for r in self.cells] + [r[3] for r in self.cells]
        self.bound = (min(xs), min(ys), max(xs), max(ys))
        self._layer = None

    def banded(self, number: int) -> bool:
        return bool(self.band) and self.band[0] <= number <= self.band[1]

    @property
    def page_width(self) -> float:
        return self.cells[0][2] - self.cells[0][0]

    def band_centre(self) -> tuple[float, float]:
        """The middle of the band's whole extent: one point for all of it, no page's own."""
        rects = [rect for rect, page in zip(self.rects, self.pages) if self.banded(page.number)]
        return ((min(r[0] for r in rects) + max(r[2] for r in rects)) / 2,
                (min(r[1] for r in rects) + max(r[3] for r in rects)) / 2)

    def layer(self, c: Canvas) -> Canvas:
        """The sheets and their lines, drawn once."""
        if self._layer is None:
            layer = c.layer((self.bound[0] - 2, self.bound[1] - 2, self.bound[2] + 2, self.bound[3] + 2))
            for page, rect in zip(self.pages, self.rects):
                sheet(layer, rect, page, fill=1.0 if self.banded(page.number) else None)
            self._layer = layer
        return self._layer

    def draw(self, c: Canvas, k: float = 1.0, shown=None, boxes=None, band: float = 1.0):
        """The grid on the canvas. `shown(i)` says how strongly page i shows (all of them fully if None), `boxes(i)`
        how strongly its boxes do, and `band` how strongly the band's shade does."""
        if k <= 0.004:
            return
        layer = self.layer(c)
        if shown is None:
            c.stamp(layer, k)
        else:
            mask = Image.new("L", layer.image.size, 0)
            pen = ImageDraw.Draw(mask)
            for index, rect in enumerate(self.rects):
                a = shown(index) * k
                if a > 0.004:
                    pen.rectangle([layer._x(rect[0]) - 1, layer._y(rect[1]) - 1, layer._x(rect[2]) + 1, layer._y(rect[3]) + 1],
                                  fill=int(round(255 * min(1.0, a))))
            image = layer.image.copy()
            image.putalpha(ImageChops.multiply(layer.image.getchannel("A"), mask))
            c.paste(image, (layer.ox, layer.oy))
        for index, (page, rect) in enumerate(zip(self.pages, self.rects)):
            if not self.boxes[index]:
                continue
            b = k * (boxes(index) if boxes is not None else 1.0) * (shown(index) if shown is not None else 1.0)
            if b <= 0.004:
                continue
            for box in self.boxes[index]:
                c.rect(scaled(rect, box, page), fill=(*BLACK, int(round(255 * min(1.0, b)))))
        if self.band and band > 0.004:
            share = self.band[2]
            for index, page in enumerate(self.pages):
                if self.banded(page.number):
                    a = share * band * k * (shown(index) if shown is not None else 1.0)
                    if a > 0.002:
                        c.rect(self.rects[index], fill=(*BLACK, int(round(255 * a))))

    def light(self, c: Canvas, indices, colour, k: float, width: float = 2.0, pad: float = 1.5):
        """An outline round some pages (never the band's)."""
        if k <= 0.01:
            return
        for index in indices:
            assert not self.banded(self.pages[index].number)
            x0, y0, x1, y1 = self.rects[index]
            c.rect((x0 - pad, y0 - pad, x1 + pad, y1 + pad), outline=(*colour[:3], int(255 * min(1.0, k))), width=width)
