"""Three thumbnails for the long Schade video, in look A, each paired with a title for YouTube's test of up to
three: pictures of 1280 x 720, and a sheet that shows each one beside its title at the sizes YouTube shows them.

Usage:
    python -I schade/thumbnail.py <out_folder> [--large]

The first video's thumbnails (`video/thumbnail.py`, whose helpers this imports read-only) set the rules kept here:
every picture is drawn from the measured scene, none holds a broadcast or club picture; the words are few and very
large, because the smallest size YouTube shows is 168 pixels wide; the bottom right-hand corner stays free for the
video's length. Each title adds to the words on its picture instead of repeating them: one of the pair is about
the restart, the other about the card. With --large each picture is also written at the size it is drawn at,
3840 x 2160.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _path in (ROOT, ROOT / "video"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from schade.drawing import BLUE, CARD, CONTACT, OUT, TURN, YELLOW, Drawing  # noqa: E402  (first: it sets up this ground)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from analysis import pitch  # noqa: E402
from engine import FONT_DIR, font  # noqa: E402
from look_matchday import ACCENT, BAHN, BALL, INK, RED  # noqa: E402
from schade import cards  # noqa: E402
from schade.stage import seconds  # noqa: E402
from short import card_picture  # noqa: E402
from thumbnail import DARK, NAME, SIZE, names, shade, towards, words  # noqa: E402

PAIR = (("yoro", "15", "YORO", RED, False, (0, 0)), ("schade", "7", "SCHADE", BLUE, False, (0, 0)))


def flat(place):
    return (float(place[0]), float(place[1]), 0.0)


def edged_line(c, points, colour, width: float, edge: float = 7.0):
    """A line on the grass thick enough for a small picture, with a dark edge so that it holds on the stripes."""
    c.line(points, fill=(*INK, 200), width=width + 2.0 * edge)
    c.line(points, fill=(*colour, 255), width=width)


# ---- the three pictures
def corner(K: Drawing):
    """The finding about the restart: the ball's path after Schade's own touch, wide of the post to the goal line,
    and the restart the referee gave, struck out."""
    stage, s = K.stage, K.state(TURN + 1)
    start, end = stage.at("ball", seconds(TURN + 1))[:2], stage.at("ball", seconds(OUT))[:2]
    goal = [(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
    points = goal + [flat(start), flat(end)] + K.tall(s.schade, 2.3) + K.tall(s.yoro, 2.3)
    # near and to the side, so that the path runs across the picture: Schade's boot on the ball in front, the goal
    # line it went over beyond, and the goal (with the goalkeeper by his post) behind (six views tried, 1 December)
    view = cards.glide(cards.framed((13.0, 24.0, 9.0), points, (1040.0, 150.0, 1790.0, 860.0)))

    def under(c, v):
        towards(c, v, start, end, ACCENT, clear=0.5, stop=0.0)
        return []

    c, tops = K.scene(view, s, under=under, tags=False, trail=0.0, halo=1.0)
    # the two tops are close in this view: the tags are moved apart, the 7's up and the 15's to the left
    names(K.look, c, tops, (("yoro", "15", "YORO", RED, False, (-60, 10)), ("schade", "7", "SCHADE", BLUE, False, (40, -40))))
    shade(c, 720.0, 1000.0, strength=0.97)
    c.rect((0, 0, 14, 1080), fill=(*ACCENT, 255))
    c.spaced((90, 196), "YORO ON SCHADE, MEASURED", font(BAHN, 62, "SemiBold"), (*ACCENT, 255), tracking=5.0)
    face = font(BAHN, 270, "Bold Condensed")
    words(c, (78, 520), "NEVER A", face, (255, 255, 255))
    words(c, (78, 800), "CORNER", face, BALL)
    width = face.getlength("CORNER") / 2
    y = 800 - 100                                   # through the middle of the capitals
    c.line([(60, y + 6), (78 + width + 26, y + 6)], fill=(*DARK, 170), width=40.0, round_caps=False)
    c.line([(60, y), (78 + width + 26, y)], fill=(*CARD, 255), width=30.0, round_caps=False)
    return c


def touched(K: Drawing):
    """The question: Schade's boot on the ball and the 15 beside it, close, as the ball turns."""
    s = K.state(TURN + 2)
    points = K.tall(s.schade, 2.3) + K.tall(s.yoro, 2.3) + [flat(s.ball)]
    view = K.shot(K.fit(points, (430.0, 430.0, 1490.0, 1010.0), most=420.0))
    c, tops = K.scene(view, s, tags=False, trail=0.5, halo=1.0, keeper=0.0)
    names(K.look, c, tops, PAIR)
    shade(c, 270.0, 440.0, down=True, strength=0.95)
    c.rect((0, 0, 14, 1080), fill=(*ACCENT, 255))
    face = font(BAHN, 250, "Bold Condensed")
    words(c, (84, 258), "WHO TOUCHED", face, (255, 255, 255))
    words(c, (84 + face.getlength("WHO TOUCHED ") / 2, 258), "IT?", face, BALL)
    return c


def second(K: Drawing):
    """The argument about the card: the two of them at the leg contact, and the second yellow."""
    s = K.state(CONTACT)
    points = K.tall(s.schade, 2.3) + K.tall(s.yoro, 2.3) + [flat(s.ball)]
    view = K.shot(K.fit(points, (150.0, 400.0, 760.0, 940.0), most=340.0))
    c, tops = K.scene(view, s, tags=False, trail=0.9, keeper=0.0)
    names(K.look, c, tops, (("yoro", "15", "YORO", RED, False, (-50, 0)), ("schade", "7", "SCHADE", BLUE, False, (50, 0))))
    shade(c, 1180.0, 780.0)
    c.rect((0, 0, 14, 1080), fill=(*ACCENT, 255))
    for angle, corner_at in ((8.0, (930.0, 44.0)), (-8.0, (1330.0, 70.0))):
        c.paste(card_picture(YELLOW, 330.0, 470.0, angle), corner_at)
    face = font(BAHN, 236, "Bold Condensed")
    words(c, (900, 800), "SECOND", face, (255, 255, 255))
    words(c, (900, 1010), "YELLOW?", face, BALL)
    return c


# Each picture with its title, the first pair being the one YouTube keeps when a test finds no clear winner. The
# first title is the one drawn in the film (`TITLE` in schade/drawing.py); the other two are the script's 4 and 3
# ("Titles to test" in the narration script, which is not published), reworded to the film's answer.
TESTS = (("A", "corner", corner, "Should Yoro have been sent off again? I measured it", "NEVER A CORNER"),
         ("B", "touched", touched, "Penalty, second yellow or goal kick? Yoro on Schade, measured", "WHO TOUCHED IT?"),
         ("C", "second", second, "Never a corner: Yoro on Schade, measured frame by frame", "SECOND YELLOW?"))
SPARES = ("The corner that could not be right: Yoro on Schade, measured",
          "Man United v Brentford: should Yoro have had a second yellow? I measured it")


def titles() -> str:
    """The titles in the order to enter them, the spares, and the pairs, as the first video's titles.txt set them."""
    lines = ["Titles for the long video's A/B test, in the order to enter them.",
             "The first is the title drawn in both films (the long film's title card, the Short's end card).",
             "YouTube keeps the first one if the test finds no clear winner.", ""]
    lines += [f"{number}. {title}" for number, (_, _, _, title, _) in enumerate(TESTS, 1)]
    lines += ["", "Two more from the script, if you would rather swap one in:", ""]
    lines += [f"- {title}" for title in SPARES]
    lines += ["", "If you test titles and thumbnails together, as pairs:", ""]
    lines += [f"{key}. thumbnail_{key}_{name}.png ({words_on})".ljust(46) + f"with title {number}"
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
    look = kit.look
    look.f_name, look.f_shirt = font(BAHN, NAME, "SemiBold Condensed"), font(BAHN, NAME, "Bold Condensed")
    look.tag_scale = NAME / 22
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
    sheet(pictures, out / "thumbnail_tests.jpg")
    (out / "titles.txt").write_text(titles(), encoding="utf-8")
    print(out / "thumbnail_tests.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
