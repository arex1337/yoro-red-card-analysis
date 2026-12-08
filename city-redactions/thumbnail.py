"""Thumbnails for What's still blacked out?, in look A: three for the long video's A/B test, each paired with one of
the script's three titles, and one upright picture for the Short. A sheet shows each long one beside its title at the
sizes YouTube shows them, and titles.txt lists the titles in the order to enter them.

Usage:
    python -I city-redactions/thumbnail.py <out_folder> [--large] [--work <folder>]

The earlier films' rules hold: every picture is drawn, and none holds a broadcast or club picture, crest or colour;
the words are few and very large, because the smallest size YouTube shows is 168 pixels wide; the bottom right-hand
corner stays free for the video's length; each title adds to the words on its picture instead of repeating them. The
City films add theirs: no individual is named. This film adds its own: the pages are drawn from the inventory, as in
the film, and the witness appendix is one even band wherever the whole decision is drawn.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _path in (ROOT, ROOT / "video"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
for _name, _folder in (("cpf", ROOT / "city-proof"), ("crd", HERE)):
    if _name not in sys.modules:
        _spec = importlib.util.spec_from_file_location(_name, _folder / "__init__.py",
                                                       submodule_search_locations=[str(_folder)])
        sys.modules[_name] = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(sys.modules[_name])

from PIL import Image  # noqa: E402

from engine import Canvas, font  # noqa: E402
from cpf.drawing import YELLOW  # noqa: E402
from cpf.thumbnail import sheet as test_sheet  # noqa: E402
from crd.decision import BAND_SPAN, WORK, Decision  # noqa: E402
from crd.drawing import ACCENT, AMBER, BAHN, TITLE, Drawing  # noqa: E402
from crd.sheets import Grid, sheet  # noqa: E402
from thumbnail import SIZE, words  # noqa: E402

import cpf.thumbnail as cpf_thumbnail  # noqa: E402

LONG = (1920, 1080)
UPRIGHT = (1080, 1920)
WHITE = (255, 255, 255)
KICK = "MAN CITY · THE FULL DECISION"


def kicker(c: Canvas, y: float = 196.0, size: float = 62.0):
    c.rect((0, 0, 14, c.h), fill=(*ACCENT, 255))
    c.spaced((90, y), KICK, font(BAHN, size, "SemiBold"), (*ACCENT, 255), tracking=5.0)


def whole(D: Decision, box, columns: int) -> Grid:
    """The whole decision, the black in place and the witness appendix as its band, as in the film."""
    return Grid(D.pages, box, columns, boxes=[D.boxes(page.number) for page in D.pages], band=(*BAND_SPAN, D.band_share))


# ---- the three pictures for the long video
def edge(K: Drawing, D: Decision) -> Canvas:
    """P. 481 as the film draws it: its eight black lines between what the Commission expected and what it found, the
    two passages marked in amber; and the film's last line, cut to its first half."""
    c = K.dark()
    page = D.page(481)
    w = 560.0
    rect = (1190.0, 140.0, 1190.0 + w, 140.0 + w * page.height / page.width)
    sheet(c, rect, page, boxes=page.boxes, edge=0.8)
    s = w / page.width
    for top, bottom in ((41.0, 67.1), (143.2, 153.0)):
        c.rect((rect[0] - 26.0, rect[1] + top * s, rect[0] - 12.0, rect[1] + bottom * s), fill=(*AMBER, 255))
    kicker(c)
    face = font(BAHN, 196, "Bold Condensed")
    words(c, (78, 470), "WHERE.", face, WHITE)
    words(c, (78, 680), "HOW BIG.", face, WHITE)
    words(c, (78, 890), "NOT WHAT.", face, YELLOW)
    return c


def count(K: Drawing, D: Decision) -> Canvas:
    """The 958 pages at once, the black in place, and the count."""
    c = K.dark()
    whole(D, (1060.0, 250.0, 1860.0, 930.0), 40).draw(c)
    kicker(c)
    words(c, (78, 640), str(len(D.redactions)), font(BAHN, 420, "Bold Condensed"), WHITE)
    words(c, (86, 830), "BLACK BOXES", font(BAHN, 170, "Bold Condensed"), YELLOW)
    return c


def run(K: Drawing, D: Decision) -> Canvas:
    """App 37's twenty pages, almost entirely black, in rows."""
    c = K.dark()
    pages = [D.page(n) for n in D.run]
    cell, gap = 158.0, 16.0
    high = cell * max(page.height / page.width for page in pages)
    # a grey table under the pages, so that their black reads as black and not as the dark around them
    c.rect((976.0, 226.0, 1000.0 + 5 * cell + 4 * gap + 24.0, 250.0 + 4 * high + 3 * gap + 24.0), fill=(92, 100, 112, 255),
           radius=10)
    for index, page in enumerate(pages):
        row, col = divmod(index, 5)
        x, y = 1000.0 + col * (cell + gap), 250.0 + row * (high + gap)
        sheet(c, (x, y, x + cell, y + cell * page.height / page.width), page, boxes=page.boxes)
    kicker(c)
    face = font(BAHN, 210, "Bold Condensed")
    words(c, (78, 520), f"{len(pages)} PAGES", face, WHITE)
    words(c, (78, 750), "BLACKED", face, YELLOW)
    words(c, (78, 960), "OUT", face, YELLOW)
    return c


# ---- the Short's picture
def upright(K: Drawing, D: Decision) -> Canvas:
    """The Short's: the whole decision on top, and its own claim. The bottom fifth stays free for the title the Shorts
    shelf lays over it."""
    c = K.dark()
    kicker(c, y=300.0, size=50.0)
    whole(D, (60.0, 360.0, 1020.0, 1080.0), 30).draw(c)
    face = font(BAHN, 190, "Bold Condensed")
    words(c, (70, 1290), "WE COUNTED", face, WHITE)
    words(c, (70, 1480), "EVERY BOX", face, YELLOW)
    return c


# Each picture with its title, the first pair being the one YouTube keeps when a test finds no clear winner: pair C
# leads (chosen on 7 December), then A and B. The long film's title card names the film by its working title (TITLE in
# drawing.py); the Short's last card names no title, so it holds whichever title wins.
TESTS = (("C", "run", run, "958 pages, 116 black boxes: the Man City redactions, measured", "20 PAGES BLACKED OUT"),
         ("A", "edge", edge, "What's still blacked out in the Man City decision? We counted every box",
          "WHERE. HOW BIG. NOT WHAT."),
         ("B", "count", count, "What a black box can tell you: the Man City decision's redactions", "116 BLACK BOXES"))


def titles() -> str:
    lines = ["Titles for the long video's A/B test, in the order to enter them.",
             "YouTube keeps the first one if the test finds no clear winner.",
             f'The long film\'s title card names the film by its working title, "{TITLE[0]}".',
             "The Short's last card names no title, so it holds whichever title wins.", ""]
    lines += [f"{number}. {title}" for number, (_, _, _, title, _) in enumerate(TESTS, 1)]
    lines += ["", "If you test titles and thumbnails together, as pairs:", ""]
    lines += [f"{key}. thumbnail_{key}_{name}.png ({words_on})".ljust(56) + f"with title {number}"
              for number, (key, name, _, _, words_on) in enumerate(TESTS, 1)]
    lines += ["", "In each pair the picture and the title say different things."]
    return "\n".join(lines) + "\n"


def main() -> int:
    args = sys.argv[1:]
    work = Path(args[args.index("--work") + 1]) if "--work" in args else WORK
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    D = Decision(work)
    kit = Drawing(LONG)
    pictures = []
    for key, name, draw, _, _ in TESTS:
        canvas = draw(kit, D)
        picture = Image.fromarray(canvas.finish()).resize(SIZE, Image.LANCZOS)
        target = out / f"thumbnail_{key}_{name}.png"
        picture.save(target)
        pictures.append(picture)
        print(target)
        if "--large" in args:
            target = out / f"thumbnail_{key}_{name}_{canvas.image.width}x{canvas.image.height}.png"
            canvas.image.convert("RGB").save(target, optimize=True)
            print(target)
    canvas = upright(Drawing(UPRIGHT), D)
    target = out / f"short_thumbnail_{UPRIGHT[0]}x{UPRIGHT[1]}.png"
    Image.fromarray(canvas.finish()).save(target, optimize=True)
    print(target)
    cpf_thumbnail.TESTS = TESTS          # the sheet lays out whatever pairs it is given
    test_sheet(pictures, out / "thumbnail_tests.jpg")
    (out / "titles.txt").write_text(titles(), encoding="utf-8")
    print(out / "thumbnail_tests.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
