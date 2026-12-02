"""The Short: who touched the ball last and what follows from it, upright (1080 x 1920), with no broadcast or club
picture in it.

The camera rides behind the play and high above it, looking straight down the pitch, as in the first Short
(`video/short.py`, whose camera, panel places and card pictures this imports read-only): the goal is at the top of
the picture and the goal line stays level. What matters keeps clear of what the Shorts player lays over a video:
the top 220 pixels, the bottom 360, and the buttons down the right-hand side of the lower half."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from analysis import pitch
from engine import Canvas, View, arc_points, font, ramp, wrap
from short import DX, DY, HEAD, LEFT, LOW, RIGHT, SW, Tall, card_picture, fit, move, shot
from schade.drawing import (ACCENT, BAHN, BALL, CARD, CONTACT, FALL, GOLD, INK, OUT, RED, SOFT, TITLE, TURN, WHITE, YELLOW, on,
                            rings, seconds, tint)
from schade.part3 import goal_line_crossing
from schade.stage import crossing
from schade.stills import CLUB_EYE

START = 26040                  # where the run starts, Schade about 31 m out (as in the long video's opening)
GAP_BOXES = ((110.0, 540.0, 970.0, 1024.0), (110.0, 1044.0, 970.0, 1528.0))     # the high camera's two frames, 16:9
VERDICTS = (("THE REFEREE", "CORNER"), ("SKY SPORTS", "PENALTY AND A RED"), ("A FORMER REFEREES' CHIEF", "PENALTY, NO CARD"))


def beats(cut):
    T, K, S = cut.T, cut.K, cut.S
    L, stage = K.look, K.stage
    # names on the grass and words on the glass at a size a phone shows, as in the first Short
    L.f_name, L.f_shirt, L.tag_scale = font(BAHN, 34, "SemiBold Condensed"), font(BAHN, 34, "Bold Condensed"), 34 / 22
    L.f_value = font(BAHN, 44, "Bold SemiCondensed")
    K.f_label, K.f_small = font(BAHN, 34, "SemiBold"), font(BAHN, 27, "SemiBold")
    f_kicker, f_head = font(BAHN, 32, "SemiBold"), font(BAHN, 100, "Bold Condensed")
    f_mid, f_big, f_huge = font(BAHN, 48, "Bold SemiCondensed"), font(BAHN, 84, "Bold Condensed"), font(BAHN, 128, "Bold Condensed")
    f_who = font(BAHN, 34, "SemiBold Condensed")
    f_caption = font("seguisb.ttf", 38, scale=1)

    # ---- when things are said
    begin = T.parts[1][0]
    sky, footage = T.when("1.1", "Sky Sports said"), T.when("1.1", "Here is what the footage says")
    touch_at, turned = T.at("1.2"), T.when("1.2", "and turned it 30 degrees")
    seems, grass_at, shows, every = T.at("1.3"), T.when("1.3", "But from the frame"), T.when("1.3", "the high camera shows"), T.when(
        "1.3", "Two things that touch")
    last, no_foul, a_foul, never = T.at("1.4"), T.when("1.4", "No foul"), T.when("1.4", "A foul: a penalty"), T.when("1.4", "Never a corner")
    same, keeper_set = T.at("1.5"), T.when("1.5", "with the goalkeeper set")
    not_obvious, no_second = T.when("1.5", "Not an obvious"), T.when("1.5", "so no second yellow")
    asked, full = T.at("1.6"), T.when("1.6", "The full working")

    # ---- words on the glass
    def headline(c, *items, show: float = 1.0):
        """The panel at the top: a small heading and one or two lines in capitals. Each item is a heading, its lines
        and how strongly it shows, so that one headline can take over from another on the same panel."""
        items = [item for item in items if item[2] > 0.01]
        if show <= 0.01 or not items:
            return
        total = sum(k for _, _, k in items)
        box = (LEFT, HEAD, RIGHT, HEAD + sum((90.0 + 100.0 * len(rows)) * k for _, rows, k in items) / total)
        sheet = K.sheet(c, box)
        K.card(sheet, box, cut=26.0)
        for kicker, rows, k in items:
            sheet.spaced((box[0] + 36, box[1] + 58), kicker, f_kicker, tint(ACCENT, k), tracking=3.0)
            for index, row in enumerate(rows):
                sheet.text((box[0] + 33, box[1] + 156 + 100 * index), row, f_head, tint((255, 255, 255), k), anchor="ls")
        c.stamp(sheet, show)

    def below(v, place, rows: int = 2) -> float:
        """How strongly a piece stands that the camera may put behind the headline: not at all until its head is out
        below the panel."""
        floor = HEAD + 90.0 + 100.0 * rows
        return ramp(v.to(K.tall(place)[1])[1], floor + 10.0, floor + 70.0)

    def inside(v, place) -> float:
        """How strongly a piece stands near the picture's sides: not at all once its name would be cut off."""
        x = v.to(K.tall(place)[1])[0]
        return ramp(x, 150.0, 230.0) * ramp(SW - x, 150.0, 230.0)

    def angle_mark(c, v, place, along, colour, k: float, radius: float, words: str, length: float = 6.0, gap: float = 2.4):
        """A line from `place` along `along`, the dashed line from it to the goal's centre, and the angle between,
        written `gap` metres beyond its arc. Returns the job that writes the angle."""
        to_goal = -np.asarray(place, dtype=float) / float(np.linalg.norm(place))
        K.path(c, v, [place, (0.0, 0.0)], WHITE[0], 3.0, 0.85 * k, dash=12.0, gap=9.0)
        c.arrow(v.to((*place, 0.0)), v.to((*(place + along * length), 0.0)), fill=(*colour, int(255 * k)), width=7.0, head=26)
        a0, a1 = math.atan2(along[1], along[0]), math.atan2(to_goal[1], to_goal[0])
        mid, half = (a0 + a1) / 2.0, abs(a1 - a0) / 2.0
        c.line(v.many(arc_points(place, radius, mid, half, 24)), fill=(255, 255, 255, int(255 * k)), width=4.0, round_caps=False)
        at = v.to((place[0] + (radius + gap) * math.cos(mid), place[1] + (radius + gap) * math.sin(mid), 0.0))
        return lambda: K.chip(c, at, words, colour=colour, show=k, anchor="mm", face=f_mid)

    # ---- 1: the run and the fall, and what was said of it
    def group(s):
        return K.tall(s.schade) + K.tall(s.yoro) + [(s.ball[0], s.ball[1], 0.0)]

    run_end = FALL + 12
    run_box = (200.0, 700.0, 880.0, 1260.0)
    chase = move([(float(u), fit(group(K.state(START + (run_end - START) * float(u))), run_box, most=95.0))
                  for u in np.linspace(0.0, 1.0, 9)])

    def hook(t):
        n = float(np.interp(t, [begin, footage + 0.6], [START, run_end]))
        s = K.state(n)
        v = shot(chase((n - START) / (run_end - START)))
        c, _ = K.scene(v, s, trail=1.1, keeper=below(v, s.keeper) * inside(v, s.keeper))
        headline(c, ("MANCHESTER UNITED v BRENTFORD · 28 NOVEMBER", ("WHO GOT", "IT RIGHT?"), 1.0))
        shows_at = [begin + 0.2, sky, footage - 0.5]
        if on(t, shows_at[0]) > 0.01:
            sheet = K.sheet(c, LOW)
            K.card(sheet, LOW, cut=24.0)
            for index, (who, said) in enumerate(VERDICTS):
                k = on(t, shows_at[index])
                y = LOW[1] + 72.0 + index * 64.0
                sheet.text((LOW[0] + 36, y), who, f_who, tint(SOFT, k), anchor="ls")
                sheet.text((LOW[2] - 36, y + 4), said, f_mid, tint((255, 255, 255), k), anchor="rs")
            c.stamp(sheet, on(t, shows_at[0]))
        return c.finish()

    # ---- 2: the turn off Schade's boot, from behind
    turn = np.asarray(stage.turn_place, dtype=float)
    v_in, v_out = (np.asarray(value, dtype=float) for value in (stage.before_velocity, stage.after_velocity))
    y_in, y_out = crossing(turn, v_in), goal_line_crossing(stage, TURN, OUT + 8)
    heading_in, heading_out = math.atan2(v_in[1], v_in[0]), math.atan2(v_out[1], v_out[0])
    s_turn = K.state(TURN)
    path_in = [stage.at("ball", seconds(f))[:2] for f in range(26160, TURN + 1)]
    path_out = [stage.at("ball", seconds(f))[:2] for f in range(TURN, OUT + 1)]
    turn_view = fit([(*p, 0.0) for p in path_in + path_out] + [(0.0, y_in, 0.0), (0.0, pitch.GOAL_HALF, 0.0), (0.0, 0.0, 0.0)]
                    + K.tall(s_turn.schade) + K.tall(s_turn.yoro), (150.0, 660.0, 930.0, 1290.0))

    def turn_beat(t):
        v = shot(turn_view)
        k_out, k_arc = on(t, touch_at + 0.8), on(t, turned)

        def under(c, v):
            K.path(c, v, path_in, BALL, 5.0, 0.95, dash=None)
            K.path(c, v, [turn, (0.0, y_in)], BALL, 3.0, 0.8, dash=12.0, gap=9.0)
            jobs = []
            if k_out > 0.01:
                K.path(c, v, path_out, ACCENT, 5.0, k_out, dash=None)
            if k_arc > 0.01:
                mid, half = (heading_in + heading_out) / 2.0, abs(heading_in - heading_out) / 2.0
                c.line(v.many(arc_points(turn, 3.0, mid, half, 24)), fill=(255, 255, 255, int(255 * k_arc)), width=4.0, round_caps=False)
                at = v.to((turn[0] + 6.0 * math.cos(mid), turn[1] + 6.0 * math.sin(mid), 0.0))     # clear of the names
                jobs.append(lambda: K.chip(c, at, "30°", colour=ACCENT, show=k_arc, anchor="mm", face=f_mid))
            return jobs

        c, _ = K.scene(v, s_turn, under=under, trail=0.0, keep=True, keeper=0.0)
        headline(c, ("SCHADE'S OWN TOUCH", ("IT TURNED THE BALL", "AWAY FROM GOAL"), 1.0))
        sheet = K.sheet(c, LOW)
        K.card(sheet, LOW, cut=24.0)
        for index, (words, colour, k) in enumerate((("BEFORE HIS TOUCH", BALL, 1.0), ("AFTER IT", ACCENT, k_out))):
            y = LOW[1] + 84.0 + index * 84.0
            sheet.line([(LOW[0] + 36, y - 14), (LOW[0] + 120, y - 14)], fill=tint(colour, k), width=6.0, round_caps=True)
            sheet.text((LOW[0] + 146, y), words, f_mid, tint((255, 255, 255), k), anchor="ls")
        c.stamp(sheet, on(t, touch_at + 0.2))
        return c.finish()

    # ---- 3: the boot that seems to reach it, from where the club's low camera stood, and the grass the high camera
    # shows. The low view is drawn straight onto the upright picture: its box is moved into the 1920 x 1080 frame a
    # View works in, and the Tall view moves the drawing back.
    moment = K.state(26189)          # club frame 748 on the main camera's clock
    ball_at = (moment.ball[0], moment.ball[1], 0.11)
    low_box = (310.0, 800.0, 770.0, 1180.0)            # with grass round the pair, so the pieces do not fill it
    low_target, low_focal = View.fit(CLUB_EYE, [ball_at, *K.tall(moment.schade), *K.tall(moment.yoro)],
                                     (low_box[0] + DX, low_box[1] + DY, low_box[2] + DX, low_box[3] + DY))
    v_low = Tall(View.look(CLUB_EYE, low_target, low_focal).cam)

    def grass(t):
        later = on(t, grass_at - 0.1)
        if later < 0.99:
            c, _ = K.scene(v_low, moment, trail=0.0, keeper=0.0, ball=False, keep=True,
                           under=lambda cc, vv: [lambda: S.ball(cc, vv, moment.ball)])
            k = on(t, seems + 0.6)
            if k > 0.01:
                centre = v_low.to(ball_at)
                r = max(7.0, 0.11 * v_low.metres(1.0, ball_at) * 1.3) * 1.9
                c.circle(centre, r, outline=(*YELLOW, int(255 * k)), width=4.0)
                K.chip(c, (centre[0], centre[1] + r + 24), "FROM HERE, BALL AND BOOT OVERLAP", colour=YELLOW, show=k, anchor="mt")
            K.credit(c, (LEFT, 0.0, RIGHT, 1540.0), "OUR DRAWING, FROM WHERE THE CLUB'S LOW CAMERA STOOD", "bl")
        else:
            c = Canvas(*K.size, background=(5, 8, 12))
        if later > 0.01:
            sheet = c.layer((0.0, 0.0, float(SW), float(K.size[1])))
            sheet.rect((0.0, 0.0, float(SW), float(K.size[1])), fill=(5, 8, 12, 255))
            S.three(sheet, GAP_BOXES, real=False, outline=1.0, gaps=on(t, shows), socks=0.0, legend=0.0, window=0.0)
            c.stamp(sheet, later)
        headline(c, ("THE LOW CAMERA", ("YORO'S BOOT SEEMS", "TO REACH IT"), 1.0 - later),
                 ("THE HIGH CAMERA, 0.04 s APART", ("GRASS BETWEEN", "THEM"), later * (1.0 - on(t, every))),
                 ("TWO THINGS THAT TOUCH", ("TOUCH IN EVERY", "PICTURE"), on(t, every)))
        return c.finish()

    # ---- 4: so, the restart
    contact = K.state(CONTACT)
    contact_view = fit(K.tall(contact.schade) + K.tall(contact.yoro) + K.tall(contact.keeper)
                       + [(0.0, y, 0.0) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF)], (150.0, 660.0, 930.0, 1290.0))
    backdrop = lambda: K.backdrop("short", lambda: K.scene(shot(contact_view), contact, tags=False, trail=0.0)[0], dim=0.30)
    RESTARTS = (("NO FOUL", "GOAL KICK", ACCENT, no_foul), ("A FOUL", "PENALTY", ACCENT, a_foul), ("THE REFEREE'S CALL", "CORNER", (255, 255, 255), never))

    def restarts(t):
        c = backdrop()
        headline(c, ("WHO TOUCHED IT LAST?", ("SCHADE DID",), 1.0))
        for index, (label, restart, colour, when) in enumerate(RESTARTS):
            k = on(t, when)
            if k <= 0.01:
                continue
            y = 715.0 + index * 250.0                  # the three rows centred between the headline and the captions
            c.spaced((LEFT + 8, y), label, f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
            c.text((LEFT + 4, y + 104), restart, f_huge, (*colour, int(255 * k)), anchor="ls")
            if restart == "CORNER":
                width = c.text_width(restart, f_huge)
                struck = ramp(t, never + 0.2, never + 0.6)
                if struck > 0.01:
                    c.line([(LEFT - 6, y + 62), (LEFT - 6 + (width + 20) * struck, y + 62)], fill=(*CARD, 255), width=12.0, round_caps=False)
                n = on(t, never + 0.5)
                if n > 0.01:
                    c.plate((LEFT + width + 40, y + 60), "NEVER", f_mid, fill=(*INK, int(255 * n)), back=(*RED[2], int(255 * n)), pad=(18, 10),
                            anchor="lm", radius=8)
        return c.finish()

    # ---- 5: the same touch and the goal-scoring opportunity
    b0 = np.asarray(contact.ball[:2], dtype=float)
    roll = v_out / float(np.linalg.norm(v_out))
    chance_view = fit([(0.0, y, z) for y in (-pitch.GOAL_HALF, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
                      + [(*b0, 0.0), (*(b0 + roll * 6.5), 0.0), (b0[0] + 1.0, b0[1] + 1.5, 0.0)]
                      + K.tall(contact.schade) + K.tall(contact.yoro) + K.tall(contact.keeper), (150.0, 640.0, 930.0, 1290.0))

    def chance(t):
        v = shot(chance_view)
        k_line, k_keeper = on(t, same + 0.6), on(t, keeper_set)

        def under(c, v):
            jobs = []
            if k_line > 0.01:
                jobs.append(angle_mark(c, v, b0, roll, BALL, k_line, 2.6, "51°"))
            if k_keeper > 0.01:
                rings(c, v, contact.keeper, 1.0, GOLD[0], k_keeper, width=4.0)
            return jobs

        # the pair's names stay off here, where the angle is written (the earlier beats named them); the keeper's stays
        c, tops = K.scene(v, contact, under=under, trail=0.0, keep=True, tags=False)
        if "keeper" in tops:
            top = tops["keeper"]
            L.tag(c, top, "1", "GOALKEEPER", GOLD)
            if k_keeper > 0.01:
                half = K._tag_width("1", "GOALKEEPER") / 2
                K.chip(c, (top[0] - half - 14, top[1] - 28 * L.tag_scale), "SET", colour=GOLD[0], show=k_keeper, anchor="rm", face=f_mid)
        change = on(t, not_obvious)
        headline(c, ("THAT SAME TOUCH", ("SENT IT TOWARDS", "THE BYLINE"), 1.0 - change),
                 ("AN OBVIOUS GOAL-SCORING OPPORTUNITY?", ("NOT AN", "OBVIOUS ONE"), change))
        k = on(t, same + 0.8) * (1.0 - on(t, no_second - 0.3))
        if k > 0.01:                                   # what the two lines are, until the card replaces it
            sheet = K.sheet(c, LOW)
            K.card(sheet, LOW, cut=24.0)
            for index, (words, colour, dashed) in enumerate((("WHERE HIS TOUCH SENT IT", BALL, False),
                                                             ("THE LINE TO GOAL", (255, 255, 255), True))):
                y = LOW[1] + 84.0 + index * 84.0
                for x0, x1 in ([(36.0, 120.0)] if not dashed else [(36.0, 54.0), (66.0, 84.0), (96.0, 114.0)]):
                    sheet.line([(LOW[0] + x0, y - 14), (LOW[0] + x1, y - 14)], fill=(*colour, 255), width=6.0, round_caps=not dashed)
                sheet.text((LOW[0] + 146, y), words, f_mid, (255, 255, 255, 255), anchor="ls")
            c.stamp(sheet, k)
        k = on(t, no_second)
        if k > 0.01:
            sheet = K.sheet(c, LOW)
            K.card(sheet, LOW, cut=24.0)
            card_x, card_y = LOW[0] + 40, LOW[1] + 52
            sheet.rect((card_x, card_y, card_x + 80, card_y + 114), fill=(*YELLOW, 255), outline=(255, 255, 255, 255), width=2.0, radius=8)
            for a, b in (((card_x - 10, card_y - 6), (card_x + 90, card_y + 120)), ((card_x - 10, card_y + 120), (card_x + 90, card_y - 6))):
                sheet.line([a, b], fill=(*CARD, 255), width=9.0, round_caps=False)
            sheet.text((card_x + 130, LOW[1] + 102), "NO SECOND YELLOW", f_mid, (255, 255, 255, 255), anchor="ls")
            sheet.text((card_x + 130, LOW[1] + 156), "for that", K.f_label, (*SOFT, 255), anchor="ls")
            c.stamp(sheet, k)
        return c.finish()

    # ---- 6: the question back to the viewer, and the long video by its title
    named = [sentence.upper() for sentence in TITLE]
    f_named = font(BAHN, 64, "Bold Condensed")
    widest = max(f_named.getlength(row) / 2 for row in named)
    if widest > 806.0:                                         # a longer title is set smaller, to stay on the card
        f_named = font(BAHN, int(64 * 806.0 / widest), "Bold Condensed")
    yellow = card_picture(YELLOW, 150.0, 214.0, -8.0)

    def end(t):
        c = backdrop()
        k = on(t, asked - 0.1)
        c.paste(yellow, (540.0 - yellow.width / 4, 430.0 + 30.0 * (1.0 - k) - yellow.height / 4), k)
        for index, row in enumerate(("PENALTY,", "SECOND YELLOW,", "OR GOAL KICK?")):
            c.text((540.0, 760.0 + 128.0 * index), row, f_huge, (255, 255, 255, int(255 * on(t, asked + 0.15 * index))), anchor="ms")
        show = on(t, full - 0.1)
        if show > 0.01:
            box = (LEFT, 1130.0, LOW[2], 1276.0 + 70.0 * len(named))
            sheet = K.sheet(c, box)
            K.card(sheet, box, cut=24.0)
            sheet.spaced((box[0] + 36, box[1] + 58), "THE FULL WORKING IS IN THE LONG VIDEO", f_kicker, (*ACCENT, 255), tracking=3.0)
            for index, row in enumerate(named):
                sheet.text((box[0] + 34, box[1] + 138 + 70 * index), row, f_named, (255, 255, 255, 255), anchor="ls")
            sheet.text((box[0] + 36, box[3] - 30), "On this channel.", K.f_label, (*SOFT, 255), anchor="ls")
            c.stamp(sheet, show)
        return c.finish()

    # ---- the narration as captions, for a review cut without sound: where the player's own words will lie
    def caption(frame: np.ndarray, sentence: str | None) -> np.ndarray:
        if not sentence:
            return frame
        top, rows = 1590, wrap(sentence, f_caption, 900.0, scale=1)
        high = 44 * len(rows) + 36
        strip = Canvas(SW, high, scale=1, image=Image.fromarray(frame[top:top + high]))
        strip.rect((40.0, 0.0, SW - 40.0, float(high)), fill=(5, 8, 12, 215), radius=14)
        for index, row in enumerate(rows):
            strip.text((SW / 2, 18 + 22 + 44 * index), row, f_caption, (238, 242, 246), anchor="mm")
        out = frame.copy()
        out[top:top + high] = np.asarray(strip.image)
        return out

    cut.caption = caption
    return [(begin, hook, 0.0), (touch_at - 0.2, turn_beat, 0.45), (seems - 0.2, grass, 0.45), (last - 0.2, restarts, 0.45),
            (same - 0.2, chance, 0.45), (asked - 0.2, end, 0.5)]
