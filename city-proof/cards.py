"""What the film's parts share: cards of words, the two dials, the ladder of standards, the tables of seasons, the bars
of the sums the Commission found, a timeline, a clock, a stamp, and a few small pictures (a whistle, a screen, a
person, a stack of pages, a calendar). The parts are partN.py, the Short is vertical.py and the driver is cut.py."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from engine import Canvas, ease, wrap
from kit import Chart, on, tint  # noqa: F401
from cpf.drawing import (ACCENT, AMBER, DIM, GREY, INK, MUTE, RECORDED, SEASONS, SOFT, TAGGED, VIOLET, Drawing,
                         season_short)

FAINT = (255, 255, 255)


def clamp(k: float) -> float:
    return max(0.0, min(1.0, float(k)))


def white(k: float) -> tuple:
    return (255, 255, 255, int(255 * clamp(k)))


def alpha(colour, k: float) -> tuple:
    return (*colour[:3], int(255 * clamp(k)))


def mix(a, b, w: float) -> tuple:
    return tuple(int(round(a[i] + (b[i] - a[i]) * w)) for i in range(3))


# ---- cards of words
def card(K: Drawing, c: Canvas, box, kicker: str | None, title: str | None, body: str | None = None, source: str | None = None,
         show: float = 1.0, accent=ACCENT, title_face=None, body_show: float = 1.0, plate: str | None = None,
         plate_colour=ACCENT, plate_show: float = 0.0, slide: bool = True, body_face=None, leading: float = 40.0,
         title_at: float | None = None):
    """A dark card: a small heading, a line in capitals, a plain sentence or two, and where it comes from. `title_at`
    sets the first capitals' baseline below the card's top, for the Short's larger heading and title."""
    if show <= 0.01:
        return None
    x0, y0, x1, y1 = box
    sheet = K.sheet(c, box)
    K.card(sheet, box, kicker, accent=accent)
    dx = (1.0 - show) * 16 if slide else 0.0
    y = y0 + (title_at if title_at is not None else 104 if kicker else 70)
    if title:
        face = title_face or K.f_big
        y = K.lines(sheet, (x0 + 34 + dx, y), title.upper(), face, (255, 255, 255, 255), x1 - x0 - 76, face.size / 2 * 1.08)
    if body and body_show > 0.01:
        y = K.lines(sheet, (x0 + 36 + dx, y + 10), body, body_face or K.f_body, tint(SOFT, body_show), x1 - x0 - 76, leading)
    if source:
        sheet.text((x0 + 36, y1 - 26), source, K.f_note, (*MUTE, 255), anchor="ls")
    if plate and plate_show > 0.01:
        sheet.plate((x1 - 24, y1 - 22), plate, K.f_label, fill=tint(INK, plate_show), back=tint(plate_colour, plate_show),
                    pad=(14, 9), anchor="rb", radius=6)
    c.stamp(sheet, show)
    return y


def stamp_title(K: Drawing, c: Canvas, words: str, k: float, y: float = 540.0, face=None, colour=(255, 255, 255),
                width: float | None = None):
    """Words in large capitals across the middle of the screen."""
    if k <= 0.01:
        return
    face = face or K.f_head
    lines = wrap(words.upper(), face, width or K.size[0] - 240)
    y -= (len(lines) - 1) * face.size / 4
    for line in lines:
        c.text((K.size[0] / 2, y), line, face, (*colour[:3], int(255 * clamp(k))), anchor="mm")
        y += face.size / 2 * 1.02


def note(K: Drawing, c: Canvas, xy, words: str, k: float = 1.0, anchor: str = "ls", colour=MUTE, face=None):
    """A small line in grey: where a figure comes from."""
    if k > 0.01:
        c.text(xy, words, face or K.f_note, (*colour[:3], int(255 * clamp(k))), anchor=anchor)


def chip(K: Drawing, c: Canvas, xy, words: str, colour=ACCENT, k: float = 1.0, anchor: str = "lm", face=None,
         solid: bool = True):
    return K.chip(c, xy, words, colour, clamp(k), anchor=anchor, face=face, solid=solid)


def rows(K: Drawing, c: Canvas, x: float, y: float, items, k: float = 1.0, face=None, colour=SOFT, gap: float = 44.0,
         bullet=ACCENT, width: float | None = None, leading: float = 40.0):
    """Short lines one under another, each after a small square; with `width`, a long one breaks onto more lines,
    `leading` apart. Each item takes its room whether it is showing yet or not, so nothing moves when it appears."""
    face = face or K.f_bold
    for words, shown in items:
        shown = clamp(shown) * clamp(k)
        lines = wrap(words, face, width) if width else [words]
        if shown > 0.01:
            c.rect((x, y - 15, x + 10, y - 5), fill=(*bullet[:3], int(255 * shown)))
            for index, line in enumerate(lines):
                c.text((x + 24 + (1 - shown) * 12, y + index * leading), line, face, (*colour[:3], int(255 * shown)),
                       anchor="ls")
        y += gap + (len(lines) - 1) * leading
    return y


# ---- the dials
def point(centre, r: float, value: float) -> tuple[float, float]:
    """A place on a dial's half circle: value 0 at the left end, 1 at the right."""
    angle = math.pi * (1.0 - value)
    return centre[0] + r * math.cos(angle), centre[1] - r * math.sin(angle)


def arc(centre, r: float, v0: float, v1: float, count: int = 72) -> list:
    return [point(centre, r, v) for v in np.linspace(v0, v1, max(2, int(count * abs(v1 - v0)) + 2))]


def gauge(K: Drawing, c: Canvas, centre, r: float, k: float = 1.0, needle: float | None = None, colour=ACCENT,
          title: str | None = None, marks=(), lit: float = 1.0, title_face=None, mark_face=None, numbers: bool = False,
          title_gap: float = 46.0, mark_colour=None, title_width: float | None = None):
    """A dial: a half circle with ticks, a coloured arc up to the needle, named marks round the outside, and its
    question above, broken to `title_width` (by default a little wider than the dial). `marks` are (value, words,
    strength) or (value, words, strength, colour). Drawn straight on the picture, never on a sheet: its see-through
    ticks would cut holes in a panel."""
    k = clamp(k)
    if k <= 0.01:
        return
    width = r * 0.12
    c.line(arc(centre, r, 0.0, 1.0), fill=(*DIM, int(255 * k)), width=width, round_caps=True)
    if needle is not None and needle > 0.004:
        c.line(arc(centre, r, 0.0, needle), fill=(*mix(GREY, colour, lit), int(255 * k)), width=width, round_caps=True)
    for i in range(21):
        v = i / 20
        long = i % 5 == 0
        a, b = point(centre, r - width / 2 - 8, v), point(centre, r - width / 2 - (26 if long else 15), v)
        c.line([a, b], fill=(255, 255, 255, int((150 if long else 80) * k)), width=2.4 if long else 1.6, round_caps=False)
    face = mark_face or K.f_label
    for mark in marks:
        value, words, shown = mark[:3]
        tone = mark[3] if len(mark) > 3 else (mark_colour or colour)
        shown = clamp(shown) * k
        if shown <= 0.01:
            continue
        dot = point(centre, r, value)
        c.circle(dot, width * 0.32, fill=(255, 255, 255, int(255 * shown)))
        angle = math.pi * (1.0 - value)
        out = point(centre, r + width / 2 + 16, value)
        anchor = "rm" if math.cos(angle) < -0.35 else ("lm" if math.cos(angle) > 0.35 else "mb")
        if anchor == "mb":
            out = (out[0], out[1] - 4)
        c.plate(out, words, face, fill=(*INK, int(255 * shown)), back=(*tone[:3], int(255 * shown)),
                pad=(11, 7), anchor=anchor, radius=5)
    if needle is not None:
        angle = math.pi * (1.0 - needle)
        tip = (centre[0] + (r - width * 0.2) * math.cos(angle), centre[1] - (r - width * 0.2) * math.sin(angle))
        across = (-math.sin(angle), -math.cos(angle))
        base = r * 0.05
        tail = (centre[0] - r * 0.12 * math.cos(angle), centre[1] + r * 0.12 * math.sin(angle))
        c.polygon([tip, (centre[0] + across[0] * base, centre[1] + across[1] * base), tail,
                   (centre[0] - across[0] * base, centre[1] - across[1] * base)], fill=(255, 255, 255, int(255 * k)))
    c.circle(centre, r * 0.075, fill=(*INK, int(255 * k)), outline=(255, 255, 255, int(255 * k)), width=3.0)
    if numbers:
        for value in (0.0, 0.5, 1.0):
            p = point(centre, r - width / 2 - 46, value)
            c.text(p, f"{value * 100:.0f}%", K.f_small, (*MUTE, int(255 * k)), anchor="mm")
    if title:
        face = title_face or K.f_mid
        lines = wrap(title.upper(), face, title_width or 2 * r + 160)
        y = centre[1] - r - width / 2 - title_gap - (len(lines) - 1) * face.size / 2 * 1.06
        for line in lines:
            c.text((centre[0], y), line, face, (255, 255, 255, int(255 * k)), anchor="ms")
            y += face.size / 2 * 1.06


# ---- the ladder of standards, from the bottom rung up
RUNGS = (("More likely than not", "the balance of probabilities"),
         ("Comfortable satisfaction", "more than a balance of probability, less than beyond reasonable doubt"),
         ("Sure", "beyond reasonable doubt"))


def ladder(K: Drawing, c: Canvas, x0: float, bottom: float, step: float, shows=(1.0, 1.0, 1.0), lit=(0.0, 0.0, 0.0),
           grey=(0.0, 0.0, 0.0), colours=(ACCENT, ACCENT, ACCENT), rails: float = 1.0, width: float = 200.0,
           labels: float = 1.0, words=RUNGS, title_face=None, sub_face=None, text_width: float = 760.0,
           tags=(None, None, None), tag_show=(0.0, 0.0, 0.0)) -> list[float]:
    """Two rails and three rungs; a lit rung takes its colour, a greyed one steps back. Returns each rung's y."""
    top = bottom - 2 * step
    ys = [bottom - i * step for i in range(3)]
    a = clamp(rails)
    if a > 0.01:
        grow = ease(a)
        for x in (x0, x0 + width):
            c.line([(x, bottom + 46), (x, bottom + 46 - (bottom - top + 92) * grow)], fill=(150, 160, 172, int(255 * a)),
                   width=7.0)
    title_face, sub_face = title_face or K.f_big, sub_face or K.f_body
    for i, y in enumerate(ys):
        k = clamp(shows[i])
        if k <= 0.01:
            continue
        g = clamp(grey[i])
        colour = mix(mix((150, 160, 172), colours[i], clamp(lit[i])), DIM, g)
        c.line([(x0 - 6, y), (x0 + width + 6, y)], fill=(*colour, int(255 * k)), width=16.0)
        if clamp(lit[i]) > 0.01 and g < 0.99:
            c.line([(x0 - 6, y), (x0 + width + 6, y)], fill=(255, 255, 255, int(70 * k * clamp(lit[i]) * (1 - g))), width=4.0)
        t = clamp(labels) * k
        if t > 0.01 and words[i]:
            ink = mix((255, 255, 255), (96, 104, 114), g)
            soft = mix(SOFT, (86, 94, 104), g)
            c.text((x0 + width + 44, y + 4), words[i][0].upper(), title_face, (*ink, int(255 * t)), anchor="ls")
            K.lines(c, (x0 + width + 46, y + 44), words[i][1], sub_face, (*soft, int(255 * t)), text_width, 36.0)
        if tags[i] and clamp(tag_show[i]) > 0.01:
            c.plate((x0 - 30, y), tags[i], K.f_label, fill=(*INK, int(255 * clamp(tag_show[i]))),
                    back=(*colours[i][:3], int(255 * clamp(tag_show[i]))), pad=(12, 8), anchor="rm", radius=6)
    return ys


# ---- the tables of seasons
def table_layout(box, n_rows: int, n_cols: int, label_width: float = 190.0, header: float = 58.0, gap: float = 8.0):
    """Where each cell of a table sits: returns a function (row, column) -> box, and the header's centres."""
    x0, y0, x1, y1 = box
    cw = (x1 - x0 - label_width - gap * (n_cols - 1)) / n_cols
    ch = (y1 - y0 - header - gap * (n_rows - 1)) / n_rows

    def cell(row: int, col: int):
        cx0 = x0 + label_width + col * (cw + gap)
        cy0 = y0 + header + row * (ch + gap)
        return cx0, cy0, cx0 + cw, cy0 + ch

    return cell, cw, ch


def hatch(c: Canvas, box, colour, k: float, step: float = 14.0, width: float = 2.0):
    """Diagonal lines across a box."""
    x0, y0, x1, y1 = box
    h = y1 - y0
    x = x0 - h
    while x < x1:
        a = (max(x, x0), y1 - (max(x, x0) - x))
        b = (min(x + h, x1), y1 - (min(x + h, x1) - x))
        if b[0] > a[0]:
            c.line([a, b], fill=(*colour[:3], int(255 * k)), width=width, round_caps=False)
        x += step


def season_table(K: Drawing, c: Canvas, box, sponsors, columns, styles, k: float = 1.0, header: float = 1.0,
                 row_show=None, label_width: float = 190.0, short: bool = False, face=None, header_face=None,
                 highlight_cols=None, col_show=None):
    """A table of sponsors (rows) by seasons (columns). `styles(row, col)` gives the marks of a cell, in drawing order,
    as (style, strength): 'lit' (amber, inside the scheme), 'cas' (violet, the case at CAS), 'out' (out of time),
    'not' (not proven to CAS's standard), 'first' (a first agreement, accepted as fair)."""
    k = clamp(k)
    if k <= 0.01:
        return None
    cell, cw, ch = table_layout(box, len(sponsors), len(columns), label_width)
    face = face or K.f_row
    header_face = header_face or K.f_axis
    for j, col in enumerate(columns):
        shown = k * clamp(header) * (clamp(col_show(j)) if col_show else 1.0)
        if shown <= 0.01:
            continue
        x0, _, x1, _ = cell(0, j)
        words = season_short(col) if short else SEASONS[col]
        lit = clamp(highlight_cols(j)) if highlight_cols else 0.0
        ink = mix(MUTE, (255, 255, 255), lit)
        c.text(((x0 + x1) / 2, box[1] + 36), words, header_face, (*ink, int(255 * shown)), anchor="ms")
    for i, name in enumerate(sponsors):
        shown_row = k * (clamp(row_show(i)) if row_show else 1.0)
        if shown_row <= 0.01:
            continue
        _, y0, _, y1 = cell(i, 0)
        c.text((box[0], (y0 + y1) / 2 + 9), name, face, (255, 255, 255, int(255 * shown_row)), anchor="ls")
        for j, col in enumerate(columns):
            shown = shown_row * (clamp(col_show(j)) if col_show else 1.0)
            if shown <= 0.01:
                continue
            b = cell(i, j)
            c.rect(b, fill=(255, 255, 255, int(14 * shown)), outline=(255, 255, 255, int(40 * shown)), width=1.2, radius=5)
            for style, strength in styles(i, col):
                s = clamp(strength) * shown
                if s <= 0.01:
                    continue
                if style == "lit":
                    c.rect(b, fill=(*AMBER, int(235 * s)), radius=5)
                    c.rect((b[0], b[1], b[2], b[1] + 5), fill=(255, 226, 150, int(200 * s)), radius=3)
                elif style == "cas":
                    c.rect(b, fill=(*VIOLET, int(90 * s)), outline=(*VIOLET, int(255 * s)), width=2.4, radius=5)
                elif style == "out":
                    c.rect(b, fill=(*DIM, int(220 * s)), radius=5)
                    hatch(c, (b[0] + 3, b[1] + 3, b[2] - 3, b[3] - 3), (150, 158, 168), 0.55 * s)
                elif style == "not":
                    c.rect(b, fill=(*VIOLET, int(40 * s)), outline=(*VIOLET, int(255 * s)), width=4.0, radius=5)
                elif style == "first":
                    c.rect(b, fill=(255, 255, 255, int(26 * s)), outline=(150, 158, 168, int(200 * s)), width=2.0, radius=5)
    return cell


# ---- the sums the Commission found, season by season
def season_bars(K: Drawing, c: Canvas, box, k: float = 1.0, grow: float = 1.0, tagged: float = 1.0, top: float = 160.0,
                labels: float = 1.0, short: bool = False, face=None):
    """Each season's recorded sponsorship as a bar: the part the Commission found the company that owned City paid,
    in amber, under the part the sponsors paid themselves, in grey."""
    k = clamp(k)
    if k <= 0.01:
        return None
    chart = Chart(c, box, (-0.6, 8.6), (0.0, top))
    x0, y0, x1, y1 = box
    for value in (50.0, 100.0, 150.0):
        if value > top:
            continue
        y = chart.y(value)
        c.line([(x0, y), (x1, y)], fill=(255, 255, 255, int(30 * k)), width=1.2, round_caps=False)
        c.text((x0 - 12, y), f"£{value:.0f}m", K.f_small, (*MUTE, int(255 * k)), anchor="rm")
    c.line([(x0, y1), (x1, y1)], fill=(255, 255, 255, int(120 * k)), width=1.8, round_caps=False)
    for i in range(len(SEASONS)):
        grown = ease(clamp(grow * 9.0 - i * 0.8)) if grow < 1.0 else 1.0
        if grown <= 0.0:
            continue
        a, b = chart.x(i - 0.34), chart.x(i + 0.34)
        whole, found = RECORDED[i] * grown, TAGGED[i] * grown
        c.rect((a, chart.y(whole), b, y1), fill=(118, 126, 138, int(230 * k)), radius=3)
        part = clamp(tagged)
        if part > 0.01:
            c.rect((a, chart.y(found * ease(part)), b, y1), fill=(*AMBER, int(255 * k)), radius=3)
        if labels > 0.01:
            c.text(((a + b) / 2, y1 + 30), season_short(i) if short else SEASONS[i], face or K.f_small,
                   (*MUTE, int(255 * k * clamp(labels))), anchor="ms")
    return chart


# ---- a timeline across the screen
def timeline(K: Drawing, c: Canvas, x0: float, x1: float, y: float, points, shows, grow: float = 1.0, colour=ACCENT,
             width: float = 300.0, lit=None):
    """A line with dated points; each point's date sits above the line and its words below. `points` are
    (place from 0 to 1, date, words)."""
    g = clamp(grow)
    if g <= 0.01:
        return
    end = x0 + (x1 - x0) * ease(g)
    c.line([(x0, y), (end, y)], fill=(150, 160, 172, int(255 * g)), width=4.0)
    for index, ((place, date, words), shown) in enumerate(zip(points, shows)):
        k = clamp(shown)
        if k <= 0.01:
            continue
        x = x0 + (x1 - x0) * place
        bright = clamp(lit[index]) if lit is not None else 1.0
        dot = mix((150, 160, 172), colour, bright)
        c.circle((x, y), 13.0, fill=(*dot, int(255 * k)), outline=(*INK, int(255 * k)), width=3.0)
        c.text((x, y - 34), date.upper(), K.f_label, (*mix(MUTE, colour, bright), int(255 * k)), anchor="ms")
        K.lines(c, (x - width / 2 + (1 - k) * 0, y + 58), words, K.f_body, (*mix(MUTE, (255, 255, 255), bright), int(255 * k)),
                width, 36.0)


def centred_lines(K: Drawing, c: Canvas, x: float, y: float, words: str, face, fill, width: float, leading: float) -> float:
    for line in wrap(words, face, width):
        c.text((x, y), line, face, fill, anchor="ms")
        y += leading
    return y


# ---- a clock face, struck through
def clock(K: Drawing, c: Canvas, centre, r: float, k: float = 1.0, strike: float = 0.0, colour=(200, 208, 218)):
    k = clamp(k)
    if k <= 0.01:
        return
    c.circle(centre, r, fill=(12, 17, 25, int(235 * k)), outline=(*colour, int(255 * k)), width=5.0)
    for i in range(12):
        angle = math.tau * i / 12
        a = (centre[0] + (r - 12) * math.sin(angle), centre[1] - (r - 12) * math.cos(angle))
        b = (centre[0] + (r - (30 if i % 3 == 0 else 22)) * math.sin(angle),
             centre[1] - (r - (30 if i % 3 == 0 else 22)) * math.cos(angle))
        c.line([a, b], fill=(*colour, int(255 * k)), width=4.0 if i % 3 == 0 else 2.5, round_caps=False)
    for turn, length, width in ((10 / 12, 0.5, 8.0), (2 / 12, 0.72, 5.0)):
        angle = math.tau * turn
        c.line([centre, (centre[0] + r * length * math.sin(angle), centre[1] - r * length * math.cos(angle))],
               fill=(*colour, int(255 * k)), width=width)
    c.circle(centre, 9.0, fill=(*colour, int(255 * k)))
    s = clamp(strike)
    if s > 0.01:
        a = (centre[0] - r * 1.05, centre[1] + r * 1.05)
        b = (a[0] + 2.1 * r * ease(s), a[1] - 2.1 * r * ease(s))
        c.line([a, b], fill=(226, 32, 58, int(255 * k)), width=12.0)


def strike(c: Canvas, box, k: float, colour=(226, 32, 58), width: float = 5.0):
    """A line drawn through words, from left to right."""
    k = clamp(k)
    if k <= 0.01:
        return
    x0, y0, x1, y1 = box
    y = (y0 + y1) / 2
    c.line([(x0 - 8, y), (x0 - 8 + (x1 - x0 + 16) * ease(k), y)], fill=(*colour, 255), width=width)


# ---- a rubber stamp
def stamp(K: Drawing, c: Canvas, centre, words: str, colour, k: float, angle: float = -6.0, face=None, sub: str | None = None,
          sub_face=None):
    """Words in a double-ruled box, set at a slant, landing from a little larger."""
    k = clamp(k)
    if k <= 0.01:
        return
    face = face or K.f_mid
    sub_face = sub_face or K.f_small
    width = max(face.getlength(words) / 2, sub_face.getlength(sub) / 2 if sub else 0.0) + 64
    high = (face.size / 2) * 1.2 + (36 if sub else 0) + 40
    layer = Canvas(int(width) + 8, int(high) + 8, 2, image=Image.new("RGBA", ((int(width) + 8) * 2, (int(high) + 8) * 2),
                                                                     (0, 0, 0, 0)))
    ink = (*colour[:3], 255)
    layer.rect((4, 4, 4 + width, 4 + high), fill=(10, 14, 20, 225), outline=ink, width=4.0, radius=6)
    layer.rect((12, 12, width - 4, high - 4), outline=ink, width=1.6, radius=4)
    layer.text((4 + width / 2, 4 + 20 + (face.size / 2) * 0.86), words, face, ink, anchor="ms")
    if sub:
        layer.text((4 + width / 2, 4 + high - 22), sub, sub_face, (*SOFT, 255), anchor="ms")
    grown = 1.0 + 0.35 * (1.0 - ease(min(1.0, k * 1.4)))
    image = layer.image.rotate(angle, resample=Image.BICUBIC, expand=True)
    if abs(grown - 1.0) > 1e-3:
        image = image.resize((max(1, int(image.width * grown)), max(1, int(image.height * grown))), Image.BICUBIC)
    c.paste(image, (centre[0] - image.width / 4, centre[1] - image.height / 4), min(1.0, k * 1.6))


# ---- small pictures
def whistle(c: Canvas, centre, s: float, colour, k: float = 1.0):
    a = int(255 * clamp(k))
    x, y = centre
    c.circle((x + s * 0.18, y + s * 0.08), s * 0.36, fill=(*colour, a))
    c.rect((x - s * 0.62, y - s * 0.28, x + s * 0.18, y + s * 0.02), fill=(*colour, a), radius=s * 0.06)
    c.circle((x + s * 0.18, y + s * 0.08), s * 0.13, fill=(*INK, a))
    c.circle((x - s * 0.42, y - s * 0.44), s * 0.10, outline=(*colour, a), width=s * 0.05)


def screen(c: Canvas, centre, s: float, colour, k: float = 1.0):
    a = int(255 * clamp(k))
    x, y = centre
    c.rect((x - s * 0.62, y - s * 0.42, x + s * 0.62, y + s * 0.30), outline=(*colour, a), width=s * 0.08, radius=s * 0.06)
    c.polygon([(x - s * 0.16, y + s * 0.18), (x - s * 0.16, y - s * 0.24), (x + s * 0.22, y - s * 0.03)], fill=(*colour, a))
    c.line([(x, y + s * 0.30), (x, y + s * 0.48)], fill=(*colour, a), width=s * 0.08, round_caps=False)
    c.line([(x - s * 0.30, y + s * 0.50), (x + s * 0.30, y + s * 0.50)], fill=(*colour, a), width=s * 0.08)


def person(c: Canvas, centre, s: float, colour, k: float = 1.0, hollow: bool = False):
    a = int(255 * clamp(k))
    x, y = centre
    if hollow:
        c.circle((x, y - s * 0.30), s * 0.20, outline=(*colour, a), width=3.0)
        c.rect((x - s * 0.34, y - s * 0.02, x + s * 0.34, y + s * 0.50), outline=(*colour, a), width=3.0, radius=s * 0.22)
    else:
        c.circle((x, y - s * 0.30), s * 0.20, fill=(*colour, a))
        c.rect((x - s * 0.34, y - s * 0.02, x + s * 0.34, y + s * 0.50), fill=(*colour, a), radius=s * 0.22)


def pages(c: Canvas, centre, s: float, colour, k: float = 1.0, count: int = 3):
    a = int(255 * clamp(k))
    x, y = centre
    for i in range(count):
        dx, dy = (count - 1 - i) * s * 0.10, -(count - 1 - i) * s * 0.10
        box = (x - s * 0.36 + dx, y - s * 0.46 + dy, x + s * 0.36 + dx, y + s * 0.46 + dy)
        c.rect(box, fill=(18, 24, 33, a), outline=(*colour, a), width=2.4, radius=4)
        if i == count - 1:
            for j in range(5):
                yy = box[1] + s * 0.18 + j * s * 0.13
                c.line([(box[0] + s * 0.12, yy), (box[2] - s * (0.12 if j < 4 else 0.30), yy)], fill=(*colour, int(a * 0.7)),
                       width=2.0, round_caps=False)


def calendar(c: Canvas, centre, s: float, colour, k: float = 1.0, ring=None):
    a = int(255 * clamp(k))
    x, y = centre
    box = (x - s * 0.5, y - s * 0.42, x + s * 0.5, y + s * 0.5)
    c.rect(box, fill=(18, 24, 33, a), outline=(*colour, a), width=3.0, radius=6)
    c.rect((box[0], box[1], box[2], box[1] + s * 0.2), fill=(*colour, a), radius=6)
    for i in range(3):
        for j in range(4):
            cx, cy = box[0] + s * (0.16 + j * 0.225), box[1] + s * (0.38 + i * 0.18)
            filled = ring is not None and (i, j) == ring
            c.rect((cx - s * 0.06, cy - s * 0.05, cx + s * 0.06, cy + s * 0.05),
                   fill=(*(colour if filled else (90, 98, 110)), a), radius=2)
    for dx in (-0.25, 0.25):
        c.line([(x + s * dx, box[1] - s * 0.08), (x + s * dx, box[1] + s * 0.08)], fill=(*colour, a), width=s * 0.06)


def tick(c: Canvas, centre, s: float, colour, k: float = 1.0):
    a = int(255 * clamp(k))
    x, y = centre
    c.line([(x - s * 0.4, y), (x - s * 0.1, y + s * 0.3), (x + s * 0.45, y - s * 0.35)], fill=(*colour, a), width=s * 0.16)


__all__ = ["card", "stamp_title", "note", "chip", "rows", "gauge", "point", "ladder", "season_table", "season_bars",
           "timeline", "centred_lines", "clock", "strike", "stamp", "whistle", "screen", "person", "pages", "calendar",
           "tick", "white", "alpha", "mix", "clamp", "on", "tint", "RUNGS"]
