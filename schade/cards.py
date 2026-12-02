"""What the Schade film's parts share: the shots of the scene and the backdrop behind cards, the three questions
across the top, the four tiles of Law 12, lines struck through, rows of words on a card, and a part of a frame
blown up until its pixels show. The parts are schade/partN.py and the driver schade/cut.py."""
from __future__ import annotations

import numpy as np
from PIL import Image

from analysis import pitch
from engine import H, W, View, ease, lerp, mix, wrap
from schade.drawing import ACCENT, CARD, CONTACT, EYE, INK, LIVE, MUTE, SOFT, YELLOW, on, tint  # noqa: F401

LAW_TILES = ("Distance to goal", "Direction of play", "Likely control of the ball", "Defenders and attackers")
QUESTIONS = ("Who touched it last?", "An obvious goal-scoring opportunity?", "Which card?")
GOAL = [(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
NEAR_POST = np.array((0.0, pitch.GOAL_HALF))
TILE_TOP = 704.0
DIM = (70, 78, 88)        # an edge or a number not yet lit
FILM_BOX = (64.0, 0.0, 1856.0, 1008.0)     # a whole frame in the film: 16:9, clear of the captions' strip
DARK = (5, 8, 12)


def shared(cut):
    """The shots and backdrop more than one part uses, made once and kept on the cut."""
    if getattr(cut, "contact_view", None) is not None:
        return
    K = cut.K
    s = K.state(CONTACT)
    cut.contact_state = s
    cut.contact_view = K.fit(GOAL + K.tall(s.keeper) + K.tall(s.schade) + K.tall(s.yoro) + [(s.ball[0], s.ball[1], 0.0)],
                             (300.0, 190.0, 1620.0, 660.0))
    cut.dark = lambda: K.backdrop("dark", lambda: K.scene(K.shot(cut.contact_view), s, tags=False, trail=0.0)[0], dim=0.30)


def glide(a, b=None, k: float = 0.0) -> View:
    """A camera given as (eye, target, focal), or part of the way from one to another, eased."""
    if b is None or k <= 0.0:
        return View.look(*a)
    k = ease(min(1.0, k))
    return View.look(lerp(np.asarray(a[0], float), np.asarray(b[0], float), k), lerp(a[1], b[1], k), a[2] * (b[2] / a[2]) ** k)


def framed(eye, points, box) -> tuple:
    """The camera at `eye` that holds the points (X, Y, Z) in the box, as (eye, target, focal)."""
    target, focal = View.fit(eye, points, box)
    return (tuple(eye), target, focal)


def follow(K, n: float, focal: float = 1550.0) -> tuple:
    """A camera riding beside the run, high on the main camera's side and a little behind the play, looking
    ahead of it (as (eye, target, focal)). Near the goal it stands about where the made-up camera stands."""
    s = K.state(n)
    p = (np.asarray(s.schade[:2]) + np.asarray(s.ball[:2])) / 2.0
    return ((p[0] + 16.0, p[1] + 20.0, 19.0), np.array([p[0] - 7.0, p[1] - 4.0, 0.0]), focal)


def contact_shot(cut) -> tuple:
    """The shared shot of the leg contact, as (eye, target, focal)."""
    return (tuple(EYE), cut.contact_view[0], cut.contact_view[1])


def tag_tops(K, tops) -> dict:
    """Where Schade's and Yoro's names sit over their pieces, as Drawing.names puts them: the upper of two names
    that would cover each other moves clear."""
    pair = {who: tops[who] for who in ("yoro", "schade") if who in tops}
    if len(pair) == 2:
        upper, other = sorted(pair, key=lambda who: pair[who][1])
        wide = {"yoro": K._tag_width("15", "YORO"), "schade": K._tag_width("7", "SCHADE")}
        high = 38 * K.look.tag_scale
        if abs(pair[upper][0] - pair[other][0]) < (wide[upper] + wide[other]) / 2 + 6 and pair[other][1] - pair[upper][1] < high:
            pair[upper] = (pair[upper][0], pair[other][1] - high)
    return pair


def booked(K, c, tops, k: float):
    """The yellow card Yoro already had, just right of his name."""
    if k <= 0.01 or "yoro" not in tops:
        return
    top = tag_tops(K, tops)["yoro"]
    card_icon(c, (top[0] + K._tag_width("15", "YORO") / 2 + 8, top[1] - 12 - 33), YELLOW, 33.0, k, glass=False)


# ---- words on the glass
def header(K, c, shows, lit, notes=None, note_colours=None, note_show=0.0):
    """The three questions across the top of the picture: each comes in as strongly as `shows` says and is lit as
    `lit` says, with a note under it if asked (`note_show` one strength for all, or one each)."""
    if not isinstance(note_show, (list, tuple)):
        note_show = [note_show] * 3
    for index, (words, show) in enumerate(zip(QUESTIONS, shows)):
        if show <= 0.01:
            continue
        x0 = 56.0 + index * 610.0
        box = (x0, 52.0, x0 + 586.0, 172.0)
        sheet = K.sheet(c, box)
        K.look.panel(sheet, box, cut=16)
        edge = mix(DIM, ACCENT, lit[index])
        grey = int(round(150 + 105 * lit[index]))
        sheet.rect((x0, box[1], x0 + 6, box[3]), fill=(*edge, 255))
        sheet.text((x0 + 30, box[1] + 84), str(index + 1), K.f_big, (*edge, 255), anchor="ls")
        lines = wrap(words.upper(), K.f_mid, 480.0)
        y = box[1] + (74.0 if len(lines) == 1 else 54.0)
        for line in lines:
            sheet.text((x0 + 80, y), line, K.f_mid, (grey, grey, grey, 255), anchor="ls")
            y += 40.0
        c.stamp(sheet, show)
        if notes and notes[index] and note_show[index] > 0.01:
            K.chip(c, (x0, box[3] + 14), notes[index], colour=(note_colours or [ACCENT] * 3)[index],
                   show=note_show[index] * show, anchor="lt")


def tile_box(index: int) -> tuple:
    x0 = 56.0 + index * 458.0
    return x0, TILE_TOP, x0 + 434.0, 976.0


def tile(K, c, index: int, show: float = 1.0, lit: float = 1.0, value=None, value_show: float = 0.0, mark: str | None = None,
         mark_colour=ACCENT, mark_show: float = 0.0, heading: str | None = None):
    """One of the four things Law 12 has the referee weigh: its number and name, up to two lines of what was
    measured (`value_show` one strength for all of them, or one each), and at the bottom how it reads."""
    if show <= 0.01:
        return
    x0, y0, x1, y1 = box = tile_box(index)
    sheet = K.sheet(c, box)
    K.look.panel(sheet, box, cut=18)
    edge = mix(DIM, ACCENT, lit)
    sheet.rect((x0, y0, x1 - 18, y0 + 5), fill=(*edge, 255))
    sheet.text((x0 + 24, y0 + 76), str(index + 1), K.f_big, (*edge, 255), anchor="ls")
    grey = int(round(150 + 105 * lit))
    K.lines(sheet, (x0 + 66, y0 + 54), (heading or LAW_TILES[index]).upper(), K.f_mid, (grey, grey, grey, 255),
            x1 - x0 - 88, 40.0)
    if value:
        rows = [value] if isinstance(value, str) else list(value)
        shows = value_show if isinstance(value_show, (list, tuple)) else [value_show] * len(rows)
        y = y0 + 152.0
        for line, k in zip(rows, shows):
            if k > 0.01:
                sheet.text((x0 + 26, y), line, K.f_bold, tint((255, 255, 255), k), anchor="ls")
            y += 38.0
    if mark and mark_show > 0.01:
        sheet.plate((x0 + 24, y1 - 22), mark, K.f_label, fill=tint(INK, mark_show), back=tint(mark_colour, mark_show),
                    pad=(13, 8), anchor="lb", radius=6)
    c.stamp(sheet, show)


def strike(c, x0: float, x1: float, y: float, k: float, colour=CARD, width: float = 6.0):
    """A line through words, drawn from the left as far as k of its length."""
    if k <= 0.01:
        return
    c.line([(x0, y), (x0 + (x1 - x0) * min(1.0, k), y)], fill=(*colour, 255), width=width, round_caps=False)


def tick(c, xy, size: float, colour, k: float = 1.0):
    if k <= 0.01:
        return
    x, y = xy
    c.line([(x - size * 0.5, y), (x - size * 0.12, y + size * 0.4), (x + size * 0.55, y - size * 0.45)],
           fill=tint(colour, k), width=max(4.0, size * 0.16), round_caps=False)


def cross(c, xy, size: float, colour, k: float = 1.0):
    if k <= 0.01:
        return
    x, y = xy
    h = size * 0.45
    for a, b in (((x - h, y - h), (x + h, y + h)), ((x - h, y + h), (x + h, y - h))):
        c.line([a, b], fill=tint(colour, k), width=max(4.0, size * 0.16), round_caps=False)


def card_icon(c, xy, colour, height: float = 46.0, k: float = 1.0, glass: bool = True):
    """A referee's card, upright, its top-left corner at xy. On a sheet of glass it fades by its colour (see
    tint); straight on the picture, by its alpha."""
    if k <= 0.01:
        return
    w = height * 0.7
    fill, edge = ((tint(colour, k), tint((255, 255, 255), k)) if glass
                  else ((*colour, int(255 * k)), (255, 255, 255, int(255 * k))))
    c.rect((xy[0], xy[1], xy[0] + w, xy[1] + height), fill=fill, outline=edge, width=2.0, radius=4)


# ---- the broadcast's own pixels
def enlarged(K, n: int, crop, size, real: bool) -> Image.Image:
    """The part `crop` of main-camera frame n (whole pixels of the frame) blown up without smoothing to `size` on
    the canvas, so that its pixels show: the broadcast's own, or our drawing of the same moment at the broadcast's
    pixel size."""
    x0, y0, x1, y1 = (int(round(v)) for v in crop)
    if real and K.footage:
        image = Image.open(LIVE / f"f_{n:06d}.png").convert("RGB")
        if image.size != (W, H):
            image = image.resize((W, H), Image.BICUBIC)
    else:
        image = K.picture(n, False).resize((W, H), Image.BOX)
    part = image.crop((x0, y0, x1, y1))
    return part.resize((int(round(size[0] * 2)), int(round(size[1] * 2))), Image.NEAREST).convert("RGBA")
