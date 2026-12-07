"""Thumbnails for How sure is proven?, in look A: three for the long video's A/B test, each paired with one of the
script's three titles, and one upright picture for the Short. A sheet shows each long one beside its title at the
sizes YouTube shows them, and titles.txt lists the titles in the order to enter them.

Usage:
    python -I city-proof/thumbnail.py <out_folder> [--large]

The earlier films' thumbnails set the rules kept here: every picture is drawn, and none holds a broadcast or club
picture, crest or colour; the words are few and very large, because the smallest size YouTube shows is 168 pixels
wide; the bottom right-hand corner stays free for the video's length. Each title adds to the words on its picture
instead of repeating them. The City films add theirs: no individual is named, and a finding is shown as a tribunal's,
on its card. The ladder and the dial are the film's own, at its values (part 5: CAS's needle at 0.66, the
Commission's at 0.38). With --large each long picture is also written at the size it is drawn at, 3840 x 2160.
"""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _path in (ROOT, ROOT / "video"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
if "cpf" not in sys.modules:           # the folder's name holds a hyphen: loaded as the package `cpf`, as cut.py does
    _spec = importlib.util.spec_from_file_location("cpf", HERE / "__init__.py", submodule_search_locations=[str(HERE)])
    sys.modules["cpf"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["cpf"])

from cpf.drawing import ACCENT, AMBER, BAHN, DIM, INK, TITLE, VIOLET, YELLOW, Drawing  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from engine import FONT_DIR, Canvas, font  # noqa: E402
from cpf.cards import arc, point  # noqa: E402
from thumbnail import SIZE, words  # noqa: E402

LONG = (1920, 1080)
UPRIGHT = (1080, 1920)
WHITE = (255, 255, 255)
RAIL = (150, 160, 172)
KICK = "MAN CITY · 2020 AND 2026"


def kicker(c: Canvas, y: float = 196.0, size: float = 62.0):
    c.rect((0, 0, 14, c.h), fill=(*ACCENT, 255))
    c.spaced((90, y), KICK, font(BAHN, size, "SemiBold"), (*ACCENT, 255), tracking=5.0)


def year(c: Canvas, xy, string: str, colour, size: float = 60.0, anchor: str = "lm"):
    c.plate(xy, string, font(BAHN, size, "Bold Condensed"), fill=(*INK, 255), back=(*colour, 255), pad=(18, 10),
            anchor=anchor, radius=8)


def verdict(K: Drawing, c: Canvas, box, label: str, finding: str, colour, big: float, small: float):
    """A tribunal's card: its year and name in its colour, and what it decided in large capitals."""
    K.card(c, box, None, accent=colour)
    c.spaced((box[0] + 40, box[1] + 30 + small), label, font(BAHN, small, "SemiBold"), (*colour, 255), tracking=4.0)
    c.text((box[0] + 36, box[3] - 44), finding, font(BAHN, big, "Bold Condensed"), (*WHITE, 255), anchor="ls")


# ---- the three pictures for the long video
def not_just(K: Drawing) -> Canvas:
    """The film's ladder, thick enough for a small picture: CAS's rung (violet) above the Commission's (amber), and
    the criminal courts' rung at the top, unlit."""
    c = K.dark()
    x0, bottom, step, width = 1310.0, 800.0, 210.0, 330.0
    for x in (x0, x0 + width):
        c.line([(x, bottom + 70), (x, bottom - 2 * step - 70)], fill=(*RAIL, 255), width=18.0)
    for i, colour in enumerate((AMBER, VIOLET, DIM)):
        y = bottom - i * step
        c.line([(x0 - 12, y), (x0 + width + 12, y)], fill=(*colour, 255), width=42.0)
    year(c, (x0 + width + 44, bottom - step), "2020", VIOLET)
    year(c, (x0 + width + 44, bottom), "2026", AMBER)
    kicker(c)
    face = font(BAHN, 210, "Bold Condensed")
    words(c, (78, 470), "NOT JUST", face, WHITE)
    words(c, (78, 700), "THE STANDARD", face, YELLOW)
    return c


def dial(K: Drawing) -> Canvas:
    """The film's dial with both needles: the Commission's (amber) lower than CAS's (violet)."""
    c = K.dark()
    centre, r, width = (1460.0, 800.0), 320.0, 54.0
    c.line(arc(centre, r, 0.0, 1.0), fill=(*DIM, 255), width=width, round_caps=True)
    c.line(arc(centre, r, 0.0, 0.66), fill=(*VIOLET, 255), width=width, round_caps=True)
    c.line(arc(centre, r, 0.0, 0.38), fill=(*AMBER, 255), width=width, round_caps=True)
    for value, colour in ((0.66, VIOLET), (0.38, AMBER)):
        angle = math.pi * (1.0 - value)
        tip = (centre[0] + r * 0.84 * math.cos(angle), centre[1] - r * 0.84 * math.sin(angle))
        tail = (centre[0] - r * 0.14 * math.cos(angle), centre[1] + r * 0.14 * math.sin(angle))
        across, base = (-math.sin(angle), -math.cos(angle)), r * 0.065
        c.polygon([tip, (centre[0] + across[0] * base, centre[1] + across[1] * base), tail,
                   (centre[0] - across[0] * base, centre[1] - across[1] * base)], fill=(*colour, 255),
                  outline=(*INK, 255), width=4.0)
    c.circle(centre, r * 0.09, fill=(*INK, 255), outline=(*WHITE, 255), width=5.0)
    year(c, point(centre, r + width / 2 + 22, 0.66), "2020", VIOLET, anchor="lm")
    year(c, point(centre, r + width / 2 + 22, 0.38), "2026", AMBER, anchor="rm")
    kicker(c)
    face = font(BAHN, 230, "Bold Condensed")
    words(c, (78, 470), "HOW SURE", face, WHITE)
    words(c, (78, 700), "IS PROVEN?", face, YELLOW)
    return c


def both(K: Drawing) -> Canvas:
    """The two verdicts as the film opens on them, each on its tribunal's card, and the film's question."""
    c = K.dark()
    verdict(K, c, (1180.0, 230.0, 1800.0, 480.0), "2020 · CAS", "BAN LIFTED", VIOLET, 130.0, 40.0)
    verdict(K, c, (1180.0, 540.0, 1800.0, 790.0), "2026 · COMMISSION", "PROVEN", AMBER, 130.0, 40.0)
    kicker(c)
    face = font(BAHN, 200, "Bold Condensed")
    words(c, (78, 470), "HOW CAN", face, WHITE)
    words(c, (78, 700), "BOTH BE TRUE?", face, YELLOW)
    return c


# ---- the Short's picture
def upright(K: Drawing) -> Canvas:
    """The Short's: its own opening question over the two verdicts. The bottom fifth stays free for the title the
    Shorts shelf lays over it."""
    c = K.dark()
    kicker(c, y=330.0, size=50.0)
    face = font(BAHN, 190, "Bold Condensed")
    words(c, (70, 560), "HOW CAN", face, WHITE)
    words(c, (70, 750), "BOTH BE", face, WHITE)
    words(c, (70, 940), "TRUE?", face, YELLOW)
    verdict(K, c, (60.0, 1040.0, 520.0, 1300.0), "2020 · CAS", "BAN LIFTED", VIOLET, 96.0, 32.0)
    verdict(K, c, (560.0, 1040.0, 1020.0, 1300.0), "2026 · COMMISSION", "PROVEN", AMBER, 96.0, 32.0)
    return c


# Each picture with its title, the first pair being the one YouTube keeps when a test finds no clear winner. The
# titles are the script's three ("Titles to test"); the first is the working title, which the long film's title card
# and the Short's last card show (TITLE in drawing.py).
TESTS = (("A", "not_just", not_just, "How sure is proven? Man City's two verdicts, explained", "NOT JUST THE STANDARD"),
         ("B", "dial", dial, "Same club, different verdicts: what changed between 2020 and 2026", "HOW SURE IS PROVEN?"),
         ("C", "both", both, "It wasn't just the standard of proof: Man City, CAS and the 958-page decision",
          "HOW CAN BOTH BE TRUE?"))


def titles() -> str:
    """The titles in the order to enter them, and the pairs, as the earlier films' titles.txt set them."""
    working = f"{TITLE[0]} {TITLE[1]}"
    lines = ["Titles for the long video's A/B test, in the order to enter them.",
             "YouTube keeps the first one if the test finds no clear winner.",
             f'The first is the working title, "{working}".',
             "The long film's title card and the Short's last card name the film by its first half.",
             "If another title wins, the Short's last card can say only that the full working is in the long video.", ""]
    lines += [f"{number}. {title}" for number, (_, _, _, title, _) in enumerate(TESTS, 1)]
    lines += ["", "If you test titles and thumbnails together, as pairs:", ""]
    lines += [f"{key}. thumbnail_{key}_{name}.png ({words_on})".ljust(52) + f"with title {number}"
              for number, (key, name, _, _, words_on) in enumerate(TESTS, 1)]
    lines += ["", "In each pair the picture and the title say different things."]
    return "\n".join(lines) + "\n"


def sheet(pictures, out: Path):
    """Each thumbnail at three of the sizes YouTube uses, with its title beside it as YouTube sets it."""
    bold, plain = (ImageFont.truetype(str(FONT_DIR / name), size) for name, size in (("seguisb.ttf", 30), ("segoeui.ttf", 22)))
    small, tiny = ImageFont.truetype(str(FONT_DIR / "seguisb.ttf"), 20), ImageFont.truetype(str(FONT_DIR / "seguisb.ttf"), 15)
    page = Image.new("RGB", (1640, 40 + 510 * len(pictures)), (15, 15, 15))
    draw = ImageDraw.Draw(page)

    def wrapped(xy, string, face, width, leading, fill=(241, 241, 241)):
        line, y = "", xy[1]
        for word in string.split():
            if line and draw.textlength(f"{line} {word}", font=face) > width:
                draw.text((xy[0], y), line, font=face, fill=fill)
                line, y = word, y + leading
            else:
                line = f"{line} {word}".strip()
        draw.text((xy[0], y), line, font=face, fill=fill)

    for row, (key, _, _, title, _), picture in zip(range(len(pictures)), TESTS, pictures):
        y = 40 + 510 * row
        draw.text((40, y - 6), f"TEST {key}", font=small, fill=(120, 230, 190))
        page.paste(picture.resize((640, 360), Image.LANCZOS), (40, y + 26))
        wrapped((40, y + 396), title, bold, 640, 38)
        page.paste(picture.resize((360, 202), Image.LANCZOS), (730, y + 26))
        wrapped((1104, y + 30), title, small, 480, 27)
        draw.text((1104, y + 92), "the size in a phone's feed", font=plain, fill=(150, 150, 150))
        page.paste(picture.resize((168, 94), Image.LANCZOS), (730, y + 262))
        wrapped((912, y + 262), title, tiny, 300, 20)
        draw.text((912, y + 310), "the size beside another video", font=plain, fill=(150, 150, 150))
    page.save(out, quality=92)


def main() -> int:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    kit = Drawing(LONG)
    pictures = []
    for key, name, draw, _, _ in TESTS:
        canvas = draw(kit)
        picture = Image.fromarray(canvas.finish()).resize(SIZE, Image.LANCZOS)
        target = out / f"thumbnail_{key}_{name}.png"
        picture.save(target)
        pictures.append(picture)
        print(target)
        if "--large" in sys.argv[2:]:
            target = out / f"thumbnail_{key}_{name}_{canvas.image.width}x{canvas.image.height}.png"
            canvas.image.convert("RGB").save(target, optimize=True)
            print(target)
    canvas = upright(Drawing(UPRIGHT))
    target = out / f"short_thumbnail_{UPRIGHT[0]}x{UPRIGHT[1]}.png"
    Image.fromarray(canvas.finish()).save(target, optimize=True)
    print(target)
    sheet(pictures, out / "thumbnail_tests.jpg")
    (out / "titles.txt").write_text(titles(), encoding="utf-8")
    print(out / "thumbnail_tests.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
