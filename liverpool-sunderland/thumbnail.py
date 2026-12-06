"""Thumbnails for the Liverpool v Sunderland videos, in look A: three for the long video's A/B test, each paired with
a title, and one upright picture for the Short. A sheet shows each long one beside its title at the sizes YouTube
shows them, and titles.txt lists the titles in the order to enter them.

Usage:
    python -I liverpool-sunderland/thumbnail.py <out_folder> [--large]

The first two videos' thumbnails (video/thumbnail.py, whose helpers this imports read-only, and schade/thumbnail.py)
set the rules kept here: every picture is drawn from the measured scene and none holds a broadcast or club picture;
the words are few and very large, because the smallest size YouTube shows is 168 pixels wide; the bottom right-hand
corner stays free for the video's length. Each title adds to the words on its picture instead of repeating them. The
Short has the draft's first title (TITLE in drawing.py) and the picture "IT WAS OUT", the owner's choice on
3 December, so the long video's three titles are others. With --large each long picture is also written at the size
it is drawn at, 3840 x 2160.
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
if "lvs" not in sys.modules:           # the folder's name holds a hyphen: loaded as the package `lvs`, as cut.py does
    _spec = importlib.util.spec_from_file_location("lvs", HERE / "__init__.py", submodule_search_locations=[str(HERE)])
    sys.modules["lvs"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["lvs"])

from lvs.drawing import ACCENT, BAHN, DARK, FURTHEST, INK, THRESHOLD, TITLE, YELLOW, Drawing  # noqa: E402  (first: it sets up this ground)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from engine import FONT_DIR, Canvas, font  # noqa: E402
from lvs.cards import Side, Top, ball_crop, close_view, side_view, top_view  # noqa: E402
from thumbnail import SIZE, shade, words  # noqa: E402

LONG = (1920, 1080)
UPRIGHT = (1080, 1920)
OVER = 4.0                     # each view is drawn a little past the picture's edges, so that its frame does not show
WHITE = (255, 255, 255)
CAMERA = (176, 186, 198)


def kicker(c: Canvas, string: str, y: float = 196.0, size: float = 62.0):
    c.rect((0, 0, 14, c.h), fill=(*ACCENT, 255))
    c.spaced((90, y), string, font(BAHN, size, "SemiBold"), (*ACCENT, 255), tracking=5.0)


def margin(c: Canvas, T: Top, past: float, y: float, face, label: str = "4 CM", tick: float = 30.0):
    """The whole ball's margin past the line's outer edge, where the ball is widest: a bar with end ticks, thick
    enough for a small picture, and its figure on a dark plate under it."""
    a, b = T.x(0.0), T.x(past - THRESHOLD)
    bars = ([(a, y), (b, y)], [(a, y - tick), (a, y + tick)], [(b, y - tick), (b, y + tick)])
    for points in bars:
        c.line(points, fill=(*INK, 220), width=16.0, round_caps=False)
    for points in bars:
        c.line(points, fill=(*YELLOW, 255), width=8.0, round_caps=False)
    c.plate(((a + b) / 2, y + tick + 22.0), label, face, fill=(*YELLOW, 255), back=(*DARK, 235), pad=(18, 10), anchor="mt",
            radius=10)


def camera(c: Canvas, at, toward, size: float = 1.0):
    """A small camera at `at`, its lens towards `toward`: the end of a sight line too far away to draw to scale."""
    at = np.asarray(at, dtype=float)
    d = np.asarray(toward, dtype=float) - at
    d /= max(float(np.linalg.norm(d)), 1e-6)
    n = np.array([-d[1], d[0]])

    def p(u, v):
        return tuple(at + (d * u + n * v) * size)

    c.polygon([p(-78, -40), p(14, -40), p(14, 40), p(-78, 40)], fill=(*CAMERA, 255), outline=(*INK, 255), width=4.0)
    c.polygon([p(14, -18), p(54, -34), p(54, 34), p(14, 18)], fill=(*CAMERA, 255), outline=(*INK, 255), width=4.0)
    c.polygon([p(-64, 40), p(-40, 40), p(-44, 58), p(-60, 58)], fill=(*CAMERA, 255), outline=(*INK, 255), width=4.0)


# ---- the three pictures for the long video
def answer(K: Drawing) -> Canvas:
    """The finding: frame 379 from straight above, to true scale, the whole ball past the line's outer edge."""
    c = Canvas(*LONG, background=DARK)
    T = Top(edge_x=1250.0, mid_y=540.0, scale=21.0)
    top_view(K, c, T, (-OVER, -OVER, LONG[0] + OVER, LONG[1] + OVER), K.past, words=0.0)
    margin(c, T, K.past, 540.0, font(BAHN, 70, "Bold Condensed"))
    shade(c, 760.0, 1000.0, strength=0.95)
    kicker(c, "LIVERPOOL v SUNDERLAND")
    words(c, (78, 470), "IT WAS", font(BAHN, 230, "Bold Condensed"), WHITE)
    words(c, (70, 860), "OUT", font(BAHN, 420, "Bold Condensed"), YELLOW)
    return c


def question(K: Drawing) -> Canvas:
    """The question: our drawing of frame 379 enlarged, where the ball, wholly out, seems to sit on the paint."""
    c = Canvas(*LONG, background=DARK)
    box = (-OVER, -OVER, LONG[0] + OVER, LONG[1] + OVER)
    crop = ball_crop(K, FURTHEST, 84.0, (box[2] - box[0]) / (box[3] - box[1]), at=(0.67, 0.52))
    close_view(K, c, FURTHEST, box, crop, real=False, credit=False)
    shade(c, 720.0, 980.0, strength=0.93)
    kicker(c, "LIVERPOOL v SUNDERLAND")
    face = font(BAHN, 270, "Bold Condensed")
    words(c, (78, 520), "IN OR", face, WHITE)
    words(c, (78, 800), "OUT?", face, YELLOW)
    return c


def why(K: Drawing) -> Canvas:
    """The explanation: across the line from the side, to true scale, the camera's sight line through the ball's centre
    landing on the paint."""
    c = Canvas(*LONG, background=DARK)
    S = Side(edge_x=1000.0, ground_y=900.0, scale=22.0)
    side_view(K, c, S, (-OVER, -OVER, LONG[0] + OVER, LONG[1] + OVER), K.past, radius=11.0, edge=0.0, words=0.0)
    centre, land = np.array(S.to(K.past, 11.0)), np.array(S.to(K.seen, 0.0))
    way = (centre - land) / np.linalg.norm(centre - land)
    far = land + way * (LONG[0] + 40.0 - land[0]) / way[0]
    eye = land + way * (1790.0 - land[0]) / way[0]
    c.line([land, far], fill=(*INK, 210), width=22.0)
    c.line([land, far], fill=(*YELLOW, 255), width=10.0)
    c.circle(centre, 9.0, fill=(*INK, 255))
    c.circle(land, 22.0, fill=(*YELLOW, 255), outline=(*INK, 255), width=5.0)
    camera(c, eye, land, size=1.1)
    kicker(c, "LIVERPOOL v SUNDERLAND", y=150.0)
    face = font(BAHN, 230, "Bold Condensed")
    words(c, (78, 380), "WHY IT", face, WHITE)
    words(c, (78, 600), "LOOKED IN", face, YELLOW)
    return c


# ---- the Short's picture
def upright(K: Drawing) -> Canvas:
    """The Short's: the finding, as the long video's first picture, upright. The bottom fifth stays free for the title
    the Shorts shelf lays over it."""
    c = Canvas(*UPRIGHT, background=DARK)
    T = Top(edge_x=300.0, mid_y=1230.0, scale=19.0)
    top_view(K, c, T, (-OVER, -OVER, UPRIGHT[0] + OVER, UPRIGHT[1] + OVER), K.past, words=0.0)
    margin(c, T, K.past, 1230.0, font(BAHN, 64, "Bold Condensed"))
    shade(c, 910.0, 1010.0, down=True, strength=0.95)
    kicker(c, "LIVERPOOL v SUNDERLAND", y=330.0, size=50.0)
    words(c, (70, 560), "IT WAS", font(BAHN, 230, "Bold Condensed"), WHITE)
    words(c, (62, 900), "OUT", font(BAHN, 420, "Bold Condensed"), YELLOW)
    return c


# Each picture with its title, the first pair being the one YouTube keeps when a test finds no clear winner. The titles
# are the narration script's candidates 4 and 3 ("Titles to test", which is not published) and the verdict card's own
# words in part 6; its candidates 2 and 5 are the spares. Candidate 1 is the Short's title.
TESTS = (("A", "out", answer, "In or out? Wirtz's goal against Sunderland, measured frame by frame", "IT WAS OUT"),
         ("B", "question", question, "Out by 4 centimetres: why Liverpool's opener looked in", "IN OR OUT?"),
         ("C", "why", why, "The goal that should not have stood: Liverpool v Sunderland, measured", "WHY IT LOOKED IN"))
SPARES = ("It looks on the line. It was out: Liverpool v Sunderland, measured",
          "The ball that looked in: Liverpool v Sunderland, measured")


def titles() -> str:
    """The titles in the order to enter them, the spares, and the pairs, as the first two videos' titles.txt set them."""
    short = f"{TITLE[0]} {TITLE[1]}"
    lines = ["Titles for the long video's A/B test, in the order to enter them.",
             "YouTube keeps the first one if the test finds no clear winner.",
             f'The Short has the title "{short}", so none of these repeats it.',
             "The long film's title card shows the same words as the film's question, which fits whichever title wins.", ""]
    lines += [f"{number}. {title}" for number, (_, _, _, title, _) in enumerate(TESTS, 1)]
    lines += ["", "Two more from the script, if you would rather swap one in:", ""]
    lines += [f"- {title}" for title in SPARES]
    lines += ["", "If you test titles and thumbnails together, as pairs:", ""]
    lines += [f"{key}. thumbnail_{key}_{name}.png ({words_on})".ljust(48) + f"with title {number}"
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
    kit = Drawing(footage=False)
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
    canvas = upright(kit)
    target = out / f"short_thumbnail_{UPRIGHT[0]}x{UPRIGHT[1]}.png"
    Image.fromarray(canvas.finish()).save(target, optimize=True)
    print(target)
    sheet(pictures, out / "thumbnail_tests.jpg")
    (out / "titles.txt").write_text(titles(), encoding="utf-8")
    print(out / "thumbnail_tests.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
