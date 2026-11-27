"""Thumbnail tests for the long video, in look A: three pictures of 1280 x 720, and a sheet that shows each one
beside a title at the sizes YouTube shows them.

Usage:
    python -I video/thumbnail.py <data_dir> <out_folder> [--large]

With --large each picture is also written at the size it is drawn at, 3840 x 2160, the largest YouTube asks for.
Every picture is drawn from data/ as the film is; none holds a broadcast picture. The words on a thumbnail are
few and very large because the smallest size it is shown at is 168 pixels wide. The bottom right-hand corner is
left free: YouTube writes the video's length there.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from engine import FONT_DIR, Canvas, font  # noqa: E402
from kit import CARD, YELLOW, Kit  # noqa: E402
from look_matchday import ACCENT, BAHN, BALL, GOLD, INK, RED, WHITE, Matchday  # noqa: E402
from short import card_picture  # noqa: E402
from story import Story  # noqa: E402

SIZE = (1280, 720)
DARK = (5, 11, 12)
NAME = 46.0          # the size of the names on the grass, on the 1920 x 1080 picture the thumbnail is drawn at


def flat(place):
    return (float(place[0]), float(place[1]), 0.0)


def shade(c: Canvas, full: float, none: float, down: bool = False, strength: float = 0.9):
    """Darken the picture for words to stand on: at full strength from the edge to `full` pixels across (or, with
    `down`, down), fading to nothing at `none`. `full` beyond `none` darkens the right-hand side instead."""
    wide, high = c.image.size
    along = np.arange(high if down else wide, dtype=np.float32) / c.s
    k = np.clip((along - full) / (none - full), 0.0, 1.0)
    alpha = (255.0 * strength * (1.0 - k * k * (3.0 - 2.0 * k))).astype(np.uint8)
    layer = np.empty((high, wide, 4), dtype=np.uint8)
    layer[..., 0], layer[..., 1], layer[..., 2] = DARK
    layer[..., 3] = alpha[:, None] if down else alpha[None, :]
    c.paste(Image.fromarray(layer, "RGBA"), (0.0, 0.0))


def words(c: Canvas, xy, string: str, face, fill, anchor: str = "ls"):
    """Large words with a dark edge behind them, so that they hold on any part of the grass."""
    for dx, dy in ((0, 7), (5, 5), (-5, 5)):
        c.text((xy[0] + dx, xy[1] + dy), string, face, (*DARK, 150), anchor=anchor)
    c.text(xy, string, face, (*fill, 255), anchor=anchor)


def measured(c: Canvas, v, a, b):
    """A distance on the grass, drawn thick enough for a small picture."""
    pa, pb = v.to(flat(a)), v.to(flat(b))
    c.line([pa, pb], fill=(*INK, 190), width=20.0)
    c.line([pa, pb], fill=(255, 255, 255, 255), width=10.0)
    for p in (pa, pb):
        c.circle(p, 15.0, fill=(255, 255, 255, 255), outline=(*INK, 255), width=3.0)


def towards(c: Canvas, v, start, end, colour, clear: float = 1.15, stop: float = 0.75):
    """An arrow on the grass from `clear` metres out of `start` to `stop` metres short of `end`."""
    start, end = np.array(start[:2], dtype=float), np.array(end[:2], dtype=float)
    way = end - start
    length = float(np.hypot(*way))
    a, b = start + way / length * clear, end - way / length * stop
    pa, pb = np.array(v.to(flat(a))), np.array(v.to(flat(b)))
    along, edge = (pb - pa) / max(float(np.hypot(*(pb - pa))), 1e-6), 6.0
    # The dark edge is the same arrow grown by `edge` on every side: its head is 0.45 as wide as it is long, so its
    # point moves out by 2.44 edges and its head grows by 3.44.
    c.arrow(pa - along * edge, pb + along * edge * 2.44, fill=(*INK, 200), width=18.0 + 2.0 * edge, head=66.0 + 3.44 * edge)
    c.arrow(pa, pb, fill=(*colour, 255), width=18.0, head=66.0)


def names(L: Matchday, c: Canvas, tops: dict, rows):
    """The names over the pieces: rows of (piece, shirt, name, colours, hollow, how far to shift it)."""
    for who, shirt, name, colours, hollow, shift in rows:
        if who in tops:
            top = tops[who]
            L.tag(c, (top[0] + shift[0], top[1] + shift[1]), shirt, name, colours, hollow=hollow)


# ---- the three tests
def answer(K: Kit, L: Matchday, S: Story) -> Canvas:
    """The finding: the goalkeeper has the ball, and the what-if Isak is 1.9 m from it."""
    result = K.state(S.touch)
    toward = math.atan2(result.ball[1] - result.ghost[1], result.ball[0] - result.ghost[0])
    points = K.tall(result.keeper, 2.3) + K.tall(result.ghost, 2.3) + [flat(result.ball)]
    view = K.shot(K.fit(points, (960.0, 290.0, 1700.0, 850.0), most=340.0))

    def under(c, v):
        K.reach(c, v, result.ghost[:2], toward, 1.0, labels=False, slide=0.0)
        measured(c, v, result.ghost, result.ball)
        return []

    c, tops = K.scene(view, result, ghost=1.0, fade=0.0, under=under, tags=False, trail=0.0, bounces=False)
    names(L, c, tops, (("keeper", "1", "LAMMENS", GOLD, False, (0, 0)), ("ghost", "9", "ISAK", RED, True, (0, 0))))
    shade(c, 780.0, 1080.0, strength=0.97)
    c.rect((0, 0, 14, 1080), fill=(*ACCENT, 255))
    c.spaced((90, 196), "YORO'S RED CARD, MEASURED", font(BAHN, 62, "SemiBold"), (*ACCENT, 255), tracking=5.0)
    f_huge, f_unit, f_big = font(BAHN, 430, "Bold Condensed"), font(BAHN, 230, "Bold Condensed"), font(BAHN, 250, "Bold Condensed")
    value = f"{result.gap:.1f}"
    words(c, (78, 600), value, f_huge, (255, 255, 255))
    words(c, (78 + f_huge.getlength(value) / 2 + 26, 600), "m", f_unit, BALL)
    words(c, (84, 860), "AWAY", f_big, (255, 255, 255))   # the script's word: 1.9 m is from his body to the ball
    return c


def question(K: Kit, L: Matchday, S: Story) -> Canvas:
    """The question: the race 1.2 seconds in, when the goalkeeper and the what-if Isak are about as far from the
    ball as each other, and the ball is running towards the goalkeeper."""
    s = K.state(S.foul + 1.2)
    points = K.tall(s.keeper, 2.3) + K.tall(s.ghost, 2.3) + [flat(s.ball)]
    view = K.shot(K.fit(points, (300.0, 450.0, 1620.0, 950.0), most=340.0))

    def under(c, v):
        towards(c, v, s.keeper, s.ball, GOLD[0], clear=0.95, stop=0.6)
        towards(c, v, s.ghost, s.ball, RED[0], clear=0.95, stop=0.6)
        return []

    c, tops = K.scene(view, s, ghost=1.0, fade=0.0, under=under, tags=False, trail=0.0, bounces=False, halo=1.0)
    names(L, c, tops, (("keeper", "1", "LAMMENS", GOLD, False, (0, 0)), ("ghost", "9", "ISAK", RED, True, (0, 0))))
    shade(c, 270.0, 440.0, down=True, strength=0.95)
    c.rect((0, 0, 14, 1080), fill=(*ACCENT, 255))
    face = font(BAHN, 250, "Bold Condensed")
    words(c, (84, 258), "FIRST TO", face, (255, 255, 255))
    words(c, (84 + face.getlength("FIRST TO ") / 2, 258), "THE BALL?", face, BALL)
    return c


def cards(K: Kit, L: Matchday, S: Story) -> Canvas:
    """The argument: the two of them at the contact, and the two cards."""
    contact = K.state(S.foul)
    points = K.tall(contact.isak, 2.3) + K.tall(contact.yoro, 2.3) + [flat(contact.ball)]
    view = K.shot(K.fit(points, (150.0, 400.0, 760.0, 940.0), most=340.0))
    c, tops = K.scene(view, contact, tags=False, trail=0.9, bounces=False)
    names(L, c, tops, (("yoro", "15", "YORO", WHITE, False, (50, 0)), ("isak", "9", "ISAK", RED, False, (-50, 0))))
    shade(c, 1180.0, 780.0)
    c.rect((0, 0, 14, 1080), fill=(*ACCENT, 255))
    for colour, angle, corner in ((CARD, 8.0, (930.0, 44.0)), (YELLOW, -8.0, (1330.0, 70.0))):
        c.paste(card_picture(colour, 330.0, 470.0, angle), corner)
    face = font(BAHN, 236, "Bold Condensed")
    words(c, (900, 800), "RED OR", face, (255, 255, 255))
    words(c, (900, 1010), "YELLOW?", face, BALL)
    return c


# Each test goes with one of the script's title candidates ("Titles to test"), chosen so that the title adds to the
# words on the picture and does not repeat them.
TESTS = (("A", "answer", answer, "1.9 metres: the measurement behind the Yoro red card"),
         ("B", "question", question, "Would Isak have reached the ball? I measured the Yoro red card"),
         ("C", "cards", cards, "Was it really a goal-scoring chance? The Yoro red card, measured"))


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

    for row, (key, _, _, title), picture in zip(range(len(pictures)), TESTS, pictures):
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
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    story = Story(data / "scene.json", data / "results" / "race.json")
    look = Matchday(story)
    kit = Kit(story, look)
    look.f_name, look.f_shirt = font(BAHN, NAME, "SemiBold Condensed"), font(BAHN, NAME, "Bold Condensed")
    look.tag_scale = NAME / 22
    pictures = []
    for key, name, draw, _ in TESTS:
        canvas = draw(kit, look, story)
        picture = Image.fromarray(canvas.finish()).resize(SIZE, Image.LANCZOS)
        target = out / f"thumbnail_{key}_{name}.png"
        picture.save(target)
        pictures.append(picture)
        print(target)
        if "--large" in sys.argv[3:]:                    # the canvas as it was drawn: 3840 x 2160
            target = out / f"thumbnail_{key}_{name}_{canvas.image.width}x{canvas.image.height}.png"
            canvas.image.convert("RGB").save(target, optimize=True)
            print(target)
    sheet(pictures, out / "thumbnail_tests.jpg")
    print(out / "thumbnail_tests.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
