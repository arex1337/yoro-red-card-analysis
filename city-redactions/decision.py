"""The decision as the film draws it: its pages, where each of its parts starts, and every black box measured on them.

Read from the inventories in work/city-redactions/ (git-ignored, written by the measuring scripts kept there):
  compare/inventory_new.json   the file the league links now: 958 pages, 6,450,579 bytes, uploaded at 19:15 GMT on
                               6 December 2026;
  inventory-september.json     the core decision the league published on 29 September 2026, 40 pages;
  inventory-<case>.json        three earlier commission decisions: Everton (2023), Nottingham Forest (2024) and
                               Leicester (2026).
Each lists every page with its size in millimetres, the characters its text layer holds, the share of it measured
black, and its black boxes as [x, y, width, height] in millimetres from the page's top left corner. Nothing is read
from the first file the league put up on 6 December (`inventory.json`), which it replaced the same evening.

Two things are read from the decision rather than measured, each with how: the first page of each appendix, and which
pages hold passages about Etihad. Everything else the film counts is counted here, and counts.py prints it all.

Appendix 6, on the factual witnesses, is a count and nothing more. Every picture draws its 84 pages as one even band,
shaded by their share of the black, and its boxes move only as one group: `boxes(n)` gives none of them, the strip
gives theirs without a page, and only totals are kept for it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work" / "city-redactions"
EARLIER = ("everton-2023", "forest-2024", "leicester-2026")

# The first page of each appendix, 1 to 37: the page whose visible text carries the heading "APPENDIX N" in capitals,
# found in the current file on 7 December. Appendix 6's own pages were not read: it runs from p. 133, after
# Appendix 5, to p. 216, before Appendix 7.
STARTS = (44, 63, 66, 79, 110, 133, 217, 258, 291, 311, 323, 326, 342, 347, 354, 540, 565, 576, 581, 604, 623, 646, 659,
          666, 688, 731, 749, 780, 797, 807, 813, 836, 847, 882, 906, 915, 937)
LAST = 958
CORE = (1, 40)          # the core decision; its three signatures are on p. 40
INDEX = (41, 43)        # the index, with the list of appendices on pp. 42-43
SIGNATURES = 40
BAND = 6                # the witness appendix: one even band, a count and nothing more
# Pages whose black falls in a passage about Etihad, by the headings and the paragraphs around each box (listed in
# the README): every page with a box in Apps 15 and 21 but pp. 479 and 539, whose passages are about the sponsors more
# widely.
ETIHAD = frozenset({392, 415, 416, 422, 423, 424, 425, 480, 481, 498, 505, 506, 520, 635, 643, 644})
ONE_LINE = 8.0          # mm: a box less tall than this covers one line of text
BLOCK = 150.0           # mm: a box taller than this is a block


@dataclass(frozen=True)
class Page:
    number: int
    width: float        # mm
    height: float       # mm
    chars: int          # characters in the page's text layer (0 on a page that is one picture)
    measured: float     # the share of the page measured black on its picture
    boxes: tuple        # ((x, y, w, h), ...) in mm from the top left corner

    @property
    def landscape(self) -> bool:
        return self.width > self.height

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def black(self) -> float:
        """The page's black in square millimetres, from its boxes."""
        return sum(w * h for _, _, w, h in self.boxes)

    @property
    def share(self) -> float:
        return self.black / self.area


def read(path: Path) -> list[Page]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))["pages"]
    pages = [Page(int(row["page"]), float(row["size_mm"][0]), float(row["size_mm"][1]), int(row["text_chars"]),
                  float(row["black_share"]), tuple(tuple(float(v) for v in box) for box in row["boxes"]))
             for row in rows]
    assert [page.number for page in pages] == list(range(1, len(pages) + 1)), path
    return pages


def span(appendix: int) -> tuple[int, int]:
    """An appendix's first and last pages."""
    first = STARTS[appendix - 1]
    return first, (STARTS[appendix] - 1 if appendix < len(STARTS) else LAST)


BAND_SPAN = span(BAND)


def part(n: int):
    """The part a page belongs to: 0 for the core, "index" for the index, else the appendix's number."""
    if n <= CORE[1]:
        return 0
    if n <= INDEX[1]:
        return "index"
    return max(index for index, start in enumerate(STARTS, 1) if start <= n)


def in_band(n: int) -> bool:
    return BAND_SPAN[0] <= n <= BAND_SPAN[1]


class Decision:
    """The current file's pages and boxes, September's core, the three earlier decisions, and every count."""

    def __init__(self, work=WORK):
        work = Path(work)
        self.pages = read(work / "compare" / "inventory_new.json")
        self.september = read(work / "inventory-september.json")
        self.earlier = {name: read(work / f"inventory-{name}.json") for name in EARLIER}
        assert len(self.pages) == LAST and len(self.september) == CORE[1]

        self.redactions = [(page.number, box) for page in self.pages if page.number != SIGNATURES for box in page.boxes]
        self.signatures = self.page(SIGNATURES).boxes
        self.box_pages = sorted({n for n, _ in self.redactions})
        self.area = sum(page.area for page in self.pages)
        self.black = sum(w * h for _, (_, _, w, h) in self.redactions)
        self.share = self.black / self.area
        self.share_with_signatures = (self.black + sum(w * h for _, _, w, h in self.signatures)) / self.area
        self.one_line = sum(h < ONE_LINE for _, (_, _, _, h) in self.redactions)
        blocks = [(w, h) for _, (_, _, w, h) in self.redactions if h > BLOCK]
        self.blocks = len(blocks)
        self.blocks_share = sum(w * h for w, h in blocks) / self.black
        self.middle = len(self.redactions) - self.one_line - self.blocks

        # Pages mostly black, by their measured pictures; the same pages by their boxes
        mostly = [page.number for page in self.pages if page.measured > 0.5]
        assert mostly == [page.number for page in self.pages if page.share > 0.5]
        self.mostly = len(mostly)
        # The longest run of them in a row, and the page after it
        runs, current = [], []
        for n in mostly:
            current = current + [n] if current and n == current[-1] + 1 else [n]
            runs.append(current)
        self.run = tuple(max(runs, key=len))
        self.after_run = self.page(self.run[-1] + 1)
        assert not any(in_band(n) for n in self.run)

        # The smallest box, by width; it is not in the band, so a picture may draw it on its page
        self.smallest = min(self.redactions, key=lambda item: item[1][2])
        assert not in_band(self.smallest[0])

        # By part: pages with a box, and boxes
        self.by_part = {}
        for n, _ in self.redactions:
            pages, boxes = self.by_part.get(part(n), (set(), 0))
            self.by_part[part(n)] = (pages | {n}, boxes + 1)
        self.by_part = {key: (len(pages), boxes) for key, (pages, boxes) in self.by_part.items()}

        # The band: its span, its totals, and the even shade of its pages
        band = [self.page(n) for n in range(BAND_SPAN[0], BAND_SPAN[1] + 1)]
        self.band_pages = len(band)
        self.band_boxes = sum(len(page.boxes) for page in band)
        self.band_with_boxes = sum(bool(page.boxes) for page in band)
        self.band_share = sum(page.black for page in band) / sum(page.area for page in band)
        self.band_mostly = sum(page.measured > 0.5 for page in band)

        # Apps 15 and 21, and the pages and boxes in passages about Etihad
        sponsors = [n for n in self.box_pages if part(n) in (15, 21)]
        self.sponsor_pages = sponsors
        self.etihad_pages = sum(n in ETIHAD for n in sponsors)
        self.sponsor_boxes = sum(part(n) in (15, 21) for n, _ in self.redactions)
        self.etihad_boxes = sum(n in ETIHAD for n, _ in self.redactions)
        assert ETIHAD <= set(sponsors)

        # September's core against the core now
        self.september_boxes = sum(len(page.boxes) for page in self.september)
        self.september_pages = sum(bool(page.boxes) for page in self.september)
        self.core_now = [(page.number, len(page.boxes)) for page in self.pages[:CORE[1]] if page.boxes]

    def page(self, n: int) -> Page:
        return self.pages[n - 1]

    def boxes(self, n: int) -> tuple:
        """The boxes a picture may draw on a page of the current file: none on the band's pages."""
        return () if in_band(n) else self.page(n).boxes

    def strip(self) -> list[tuple]:
        """The 116 boxes from the lowest to the tallest, as (width, height, page, box); the band's without a page or
        a place on it."""
        return sorted(((w, h, None, None) if in_band(n) else (w, h, n, (x, y, w, h)) for n, (x, y, w, h) in self.redactions),
                      key=lambda item: (item[1], item[0]))

    def earlier_counts(self, name: str) -> tuple[int, int, int]:
        """An earlier decision's pages, boxes, and pages with a box."""
        pages = self.earlier[name]
        return len(pages), sum(len(page.boxes) for page in pages), sum(bool(page.boxes) for page in pages)
