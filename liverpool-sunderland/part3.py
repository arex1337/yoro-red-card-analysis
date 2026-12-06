"""Part 3, the main camera: the fitted pitch lines over the painted ones; where the fitted camera stands; the ball's
outline read on its upper part, and the spare ball by the boards that sets its size at 95 per cent; then the ball
followed frame by frame beside the curve of how far its centre was past the line's outer edge, and the separate
measurement landing on it."""
from __future__ import annotations

import json

import numpy as np

from analysis import pitch
from engine import Canvas, View, ramp
from kit import Chart, tint
from lvs import cards, stills
from lvs.cards import OUT_GRASS, alpha, ball_crop, close_view, edge_lines, line_in, white
from lvs.drawing import (ACCENT, BALL, BLUE, CHECK, CHECK_ERROR, DARK, DATA, FURTHEST, INK, MUTE, RED, SOFT, THRESHOLD,
                         YELLOW, on)
from lvs.stills import TWO_BOX, chip, note

SPARE = json.loads((DATA / "spare.json").read_text(encoding="utf-8"))
CHECKED = {int(n): v for n, v in json.loads((DATA / "check.json").read_text(encoding="utf-8"))["frames"].items()}
PLACE_EYE = (14.0, -150.0, 78.0)            # a made-up camera behind and above the main one, to show where it stands
SPARE_BOX = (310.0, 110.0, 1610.0, 841.0)
FOLLOW_BOX = (64.0, 170.0, 904.0, 800.0)
CHART_BOX = (960.0, 170.0, 1856.0, 800.0)
FRAMES = (368, 388)
SHOWN = range(370, 387)                     # from 15 cm short of the edge, out, and back to 15 cm short
OTHER = BLUE[2]                             # the separate measurement's colour


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin, ruler = T.parts[3][0], T.when("3.1", "the pitch is the ruler")
    stands, every = T.when("3.1", "tell me where the camera stands"), T.when("3.1", "frame by frame")
    ball_at, shadow = T.at("3.2"), T.when("3.2", "because its underside")
    inside, spare_at = T.when("3.2", "Even on top"), T.when("3.2", "on a spare ball")
    hold = T.when("3.2", "So I hold")
    follow_at, push = T.at("3.3"), T.when("3.3", "Szoboszlai's push")
    catches, moment = T.when("3.3", "until his boot catches"), T.when("3.3", "At that moment")
    two_frames, minimum = T.at("3.4"), T.when("3.4", "and the Law sets no minimum")
    twentieth = T.when("3.4", "about a twentieth")
    separate = T.when("3.4", "A separate measurement")

    # ---- 1: the pitch is the ruler
    def lines(t):
        c = Canvas(*K.size, background=DARK)
        stills.one(K, c, K.footage, lines=on(t, ruler), words=on(t, ruler + 0.5))
        K.strap(c, "THE MAIN CAMERA", "FRAME 379", on(t, begin + 0.2), xy=(88.0, 860.0))   # clear of the score
        return c.finish()

    # ---- 2: where the camera stands
    cam = K.cams[FURTHEST]
    corners = [(cam[0], cam[1], cam[2]), (cam[0], cam[1], 0.0), (pitch.LENGTH, -34.0, 0.0), (pitch.LENGTH, 34.0, 0.0),
               (pitch.LENGTH / 2, 34.0, 0.0), (pitch.LENGTH / 2, -34.0, 0.0)]
    target, focal = View.fit(PLACE_EYE, corners, (180.0, 150.0, 1740.0, 880.0))
    aerial = View.look(PLACE_EYE, target, focal)

    def place(t):
        v = aerial
        c = K.ground(v, keep=True, true=True)
        ball = K.ball(FURTHEST)
        k = ramp(t, stands - 0.1, stands + 1.4)
        home = np.array(cam[:3])
        start = home + np.array([0.0, -25.0, 30.0])
        where = start + (home - start) * k
        foot = np.array([where[0], where[1], 0.0])
        a = int(255 * on(t, stands - 0.2))
        c.line(v.many([foot, where]), fill=(255, 255, 255, int(0.8 * a)), width=2.5, round_caps=False)
        c.circle(v.to(foot), 6.0, fill=(255, 255, 255, a))
        s = on(t, stands + 1.4)
        if s > 0.01:                        # the chip gives the figures: drawn as lengths, 31 m back foreshortens
            c.dashed(v.many([where, ball]), fill=alpha(YELLOW, s), width=2.6, dash=14, gap=9)
        p = np.array(v.to(where))
        c.rect((p[0] - 18, p[1] - 12, p[0] + 18, p[1] + 12), fill=(*INK, a), outline=(*YELLOW, a), width=2.5, radius=4)
        c.circle(v.to(ball), 7.0, fill=(*BALL, a), outline=(*INK, a), width=2.0)
        chip(K, c, (p[0], p[1] - 34.0), "THE MAIN CAMERA: 15 M UP, 31 M BACK, NEAR HALFWAY", YELLOW, s, anchor="mb",
             face=K.f_label)
        b = np.array(v.to(ball))
        note(K, c, (b[0] + 18.0, b[1] + 16.0), "THE BALL, FRAME 379", s, anchor="lt")
        K.lower(c, "THE CAMERA, FITTED", "On every frame", "From the pitch's markings, to about a pixel.", on(t, every))
        return c.finish()

    # ---- 3: the ball's outline, read on its upper part
    def outline(kind: str):
        def draw(t):
            c = Canvas(*K.size, background=DARK)
            if kind == "rays":
                to = stills.two(K, c, K.footage, edge=0.0, rule=0.0, ray=on(t, ball_at + 0.3), outline=on(t, ball_at + 0.6),
                                rim=on(t, inside), words=1.0)
                b = K.balls[FURTHEST]
                centre = np.array(to(b["px"]))
                scale = (TWO_BOX[2] - TWO_BOX[0]) / 72.0
                note(K, c, (centre[0], centre[1] + b["model_r_px"] * scale * 1.75), "NOT USED: THE UNDERSIDE, IN SHADOW",
                     on(t, shadow), anchor="mt")
            else:
                stills.two(K, c, K.footage, edge=on(t, hold + 0.8), rule=0.0, outline=1.0, rim=1.0, words=1.0)
                chip(K, c, ((TWO_BOX[0] + TWO_BOX[2]) / 2, TWO_BOX[1] + 28.0), "THE OUTLINE HELD AT 95% OF THE TRUE SIZE",
                     ACCENT, on(t, hold), anchor="mt", face=K.f_label)
            return c.finish()
        draw.__name__ = kind
        return draw

    def spare(t):
        c = Canvas(*K.size, background=DARK)
        x0, y0, x1, y1 = SPARE_BOX
        cx, cy = SPARE["centre_px"]
        wide = 64.0
        crop = (cx - wide / 2, cy - wide / 2 * (y1 - y0) / (x1 - x0), cx + wide / 2, cy + wide / 2 * (y1 - y0) / (x1 - x0))
        scale = (x1 - x0) / wide
        to = lambda p: (x0 + (p[0] - crop[0]) * scale, y0 + (p[1] - crop[1]) * scale)  # noqa: E731
        size, traced = SPARE["model_r_px"] * scale, SPARE["model_r_px"] * SPARE["ratio"] * scale
        centre = np.array(to((cx, cy)))
        if K.footage:
            close_view(K, c, SPARE["shown"], SPARE_BOX, crop, real=True)
        else:
            sheet = c.layer(SPARE_BOX)
            sheet.rect((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=(*OUT_GRASS, 255))
            # the red stand the ball sits in, measured on frames 341 to 356 against the ball's own radius
            stand = [(-0.95, 0.80), (-1.06, 1.65), (-1.30, 2.22), (1.30, 2.22), (1.06, 1.65), (0.95, 0.80)]
            sheet.polygon([centre + np.array(p) * size for p in stand], fill=(*RED[0], 255), outline=(*INK, 255), width=2.0)
            sheet.circle(centre, traced + 2.0, fill=(*INK, 255))
            sheet.circle(centre, traced, fill=(*BALL, 255))
            sheet.circle(centre - np.array([0.3, 0.32]) * traced, 0.32 * traced, fill=(255, 255, 236, 255))
            c.stamp(sheet, 1.0)
            c.rect(SPARE_BOX, outline=white(0.47), width=2.0)
            K.credit(c, SPARE_BOX, f"OUR DRAWING OF FRAME {SPARE['shown']}, ENLARGED · NO BROADCAST PICTURE", "bl")
        k = on(t, spare_at + 0.6)
        c.circle(centre, size, outline=white(0.85 * k), width=2.5)
        arc = [(centre[0] + traced * np.cos(a), centre[1] + traced * np.sin(a)) for a in np.radians(np.arange(150.0, 391.0, 3.0))]
        c.line(arc, fill=alpha(ACCENT, k), width=4.5, round_caps=False)
        note(K, c, (centre[0] + size + 30.0, centre[1] - size * 0.5), "THE SIZE THE CAMERA PREDICTS", k)
        chip(K, c, (centre[0] - size - 30.0, centre[1] - size * 0.6), "TRACED: 95% OF IT", ACCENT, k, anchor="rm",
             face=K.f_label)
        K.strap(c, "A SPARE BALL ON ITS STAND, BY THE BOARDS", "THE SAME SHOT, FRAMES 341 TO 356", on(t, spare_at),
                xy=(SPARE_BOX[0], SPARE_BOX[3] + 30.0))
        return c.finish()

    # ---- 4: the ball followed, and its curve
    def frame_at(t: float) -> float:
        return float(np.interp(t, [follow_at + 0.4, push + 0.4, catches, catches + 0.1], [345.0, 356.0, 379.0, 379.0]))

    def follow(t):
        c = Canvas(*K.size, background=DARK)
        n = int(round(frame_at(t)))
        crop = ball_crop(K, n, 140.0, (FOLLOW_BOX[2] - FOLLOW_BOX[0]) / (FOLLOW_BOX[3] - FOLLOW_BOX[1]), at=(0.5, 0.45))
        to = close_view(K, c, n, FOLLOW_BOX, crop, real=K.footage)
        edge_pts, rule_pts = edge_lines(K, n, to)
        inner = (FOLLOW_BOX[0] + 2, FOLLOW_BOX[1] + 2, FOLLOW_BOX[2] - 2, FOLLOW_BOX[3] - 2)
        line_in(c, edge_pts, inner, alpha(ACCENT, 0.95), width=3.0, dashed=True, dash=14, gap=9)
        line_in(c, rule_pts, inner, alpha(YELLOW, 0.95), width=3.0, dashed=True, dash=14, gap=9)
        chip(K, c, (FOLLOW_BOX[0] + 14.0, FOLLOW_BOX[1] + 14.0), f"FRAME {n}", ACCENT, 1.0, anchor="lt", face=K.f_label)
        curve(c, t, n)
        return c.finish()

    def curve(c: Canvas, t: float, n: int):
        x0, y0, x1, y1 = CHART_BOX
        sheet = K.sheet(c, CHART_BOX)
        K.card(sheet, CHART_BOX, "THE BALL'S CENTRE, PAST THE LINE'S OUTER EDGE")
        ch = Chart(sheet, (x0 + 110.0, y0 + 110.0, x1 - 40.0, y1 - 90.0), FRAMES, (-16.0, 20.0))
        ch.grid(range(370, 387, 5), (-10, 0, 10, 20), lambda v: f"{v}", lambda v: "0" if v == 0 else f"{v:+.0f} CM",
                K.f_axis)
        sheet.text((ch.box[2], ch.box[3] + 62.0), "MAIN-CAMERA FRAME, 50 A SECOND", K.f_small, tint(MUTE, 1.0), anchor="rs")
        sheet.text((ch.box[0] + 8.0, ch.y(0.0) - 10.0), "THE OUTER EDGE", K.f_small, tint(SOFT, 1.0), anchor="ls")
        sheet.dashed([ch.at(FRAMES[0], THRESHOLD), ch.at(FRAMES[1], THRESHOLD)], fill=tint(YELLOW, 1.0), width=2.6, dash=12,
                     gap=8)
        sheet.text((ch.box[2] - 4.0, ch.y(THRESHOLD) - 10.0), "11.14: THE WHOLE BALL OUT", K.f_small, tint(YELLOW, 1.0),
                   anchor="rs")

        def key(x: float, colour, words: str, k: float) -> float:
            """One entry of the legend under the heading: the series' mark, then its name in the text colour."""
            y = y0 + 84.0
            sheet.line([(x, y), (x + 30.0, y)], fill=tint(colour, k), width=3.0, round_caps=False)
            sheet.circle((x + 15.0, y), 5.0, fill=tint(colour, k))
            sheet.text((x + 42.0, y + 8.0), words, K.f_small, tint(SOFT, k), anchor="ls")
            return x + 42.0 + sheet.text_width(words, K.f_small) + 40.0

        after = key(x0 + 40.0, ACCENT, "MINE", 1.0)
        key(after, OTHER, f"A SEPARATE MEASUREMENT, ITS OWN CODE: {CHECK:.1f} ± {CHECK_ERROR:.1f} CM",
            on(t, separate + 0.3))
        upto = n if t < two_frames - 0.3 else SHOWN[-1]
        mine = [(f, K.balls[f]["past_cm"]) for f in SHOWN if f <= upto]
        if len(mine) > 1:
            sheet.line([ch.at(f, v) for f, v in mine], fill=tint(ACCENT, 1.0), width=3.2, round_caps=False)
        for f, v in mine:
            sheet.circle(ch.at(f, v), 5.5, fill=tint(ACCENT, 1.0), outline=(*INK, 255), width=1.5)
        if t < two_frames - 0.3 and SHOWN[0] <= n <= SHOWN[-1]:
            x = ch.x(n)
            sheet.line([(x, ch.box[1]), (x, ch.box[3])], fill=tint((255, 255, 255), 0.35), width=1.5, round_caps=False)
        k = on(t, moment) if n >= FURTHEST else 0.0
        if k > 0.01:
            p = ch.at(FURTHEST, K.past)
            sheet.plate((p[0] + 22.0, p[1] - 18.0), f"FRAME 379: {K.past:.1f} CM", K.f_label, fill=tint(INK, k),
                        back=tint(ACCENT, k), pad=(12, 7), anchor="lb", radius=6)
        left = ch.box[0] + 8.0                   # the words stack in the corner the curve never reaches
        k = on(t, two_frames + 0.2)
        if k > 0.01:
            for f in (378, 379, 380):
                sheet.circle(ch.at(f, K.balls[f]["past_cm"]), 11.0, outline=tint(YELLOW, k), width=2.6)
            sheet.plate((left, ch.y(19.0)), "TWO FRAMES OUT, A THIRD LEVEL", K.f_small, fill=tint(INK, k),
                        back=tint(YELLOW, k), pad=(10, 6), anchor="lm", radius=5)
        k = on(t, twentieth)
        if k > 0.01:
            sheet.text((left, ch.y(15.0)), "ABOUT A TWENTIETH OF A SECOND", K.f_small, tint(SOFT, k), anchor="ls")
        k = on(t, minimum)
        if k > 0.01:
            sheet.text((left, ch.y(12.6)), "THE LAW SETS NO MINIMUM", K.f_small, tint(SOFT, k), anchor="ls")
        k = on(t, separate + 0.3)
        if k > 0.01:
            theirs = [(f, CHECKED[f]) for f in SHOWN if f in CHECKED]
            sheet.line([ch.at(f, v) for f, v in theirs], fill=tint(OTHER, k), width=2.4, round_caps=False)
            for f, v in theirs:
                sheet.circle(ch.at(f, v), 4.0, fill=tint(OTHER, k))
            p = ch.at(FURTHEST, CHECK)
            top, bottom = ch.at(FURTHEST, CHECK + CHECK_ERROR), ch.at(FURTHEST, CHECK - CHECK_ERROR)
            sheet.line([(p[0] + 9.0, top[1]), (p[0] + 9.0, bottom[1])], fill=tint(OTHER, k), width=2.4, round_caps=False)
        c.stamp(sheet, on(t, follow_at - 0.1))

    def held(t):
        c = Canvas(*K.size, background=DARK)
        n = FURTHEST
        crop = ball_crop(K, n, 140.0, (FOLLOW_BOX[2] - FOLLOW_BOX[0]) / (FOLLOW_BOX[3] - FOLLOW_BOX[1]), at=(0.5, 0.45))
        to = close_view(K, c, n, FOLLOW_BOX, crop, real=K.footage)
        edge_pts, rule_pts = edge_lines(K, n, to)
        inner = (FOLLOW_BOX[0] + 2, FOLLOW_BOX[1] + 2, FOLLOW_BOX[2] - 2, FOLLOW_BOX[3] - 2)
        line_in(c, edge_pts, inner, alpha(ACCENT, 0.95), width=3.0, dashed=True, dash=14, gap=9)
        line_in(c, rule_pts, inner, alpha(YELLOW, 0.95), width=3.0, dashed=True, dash=14, gap=9)
        chip(K, c, (FOLLOW_BOX[0] + 14.0, FOLLOW_BOX[1] + 14.0), f"FRAME {n}", ACCENT, 1.0, anchor="lt", face=K.f_label)
        curve(c, t, n)
        return c.finish()

    return [(begin, lines, 0.0), (stands - 0.35, place, 0.45), (ball_at - 0.25, outline("rays"), 0.45),
            (spare_at - 0.3, spare, 0.45), (hold - 0.25, outline("sized"), 0.45), (follow_at - 0.25, follow, 0.45),
            (two_frames - 0.3, held, 0.0)]

