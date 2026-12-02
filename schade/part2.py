"""Part 2, two cameras and one clock: where the broadcast camera stands, found from the pitch's lines; how fine its
picture is near the ball; the club's low camera; and the two clocks matched on Schade's steps."""
from __future__ import annotations

import numpy as np

from analysis import pitch
from engine import Canvas, View, ramp
from schade import cards
from schade.drawing import ACCENT, BALL, CONTACT, INK, MUTE, SOFT, TURN, WHITE, YELLOW, on, tint

CAMERA = (51.50, 51.66, 15.15)        # the joint fit, `schade/data/cams/joint_105.json`
# Schade's plants (`schade/README.md`, "Schade's steps" and "The clock between the cameras"): first and last
# frame of each; None is a plant the step finder missed
MAIN_STEPS = ((26052, 26052), (26061, 26061), (26073, 26073), (26083, 26083), (26095, 26097), (26106, 26106), None,
              (26125, 26127), (26137, 26140), (26150, 26152), (26158, 26158), (26171, 26171), (26185, 26185))
MISSED = 26116
CLUB_STEPS = ((608, 608), (618, 618), (623, 623), (633, 633), (639, 644), (649, 650), (656, 656), (670, 670), (674, 674),
              (684, 684), (692, 695), (720, 720))
EVENTS_MAIN = (("PUSH", 26141.5), ("TURN", 26184.5))
EVENTS_CLUB = (("PUSH", 703.5), ("TURN", 743.5))
OFFSET = 25441                        # main = club + 25441, give or take 2
AXIS = (26040.0, 26196.0)
PIXEL_N = 26190
GRID_FRAME = (5.5, pitch.GOAL_HALF + 5.5)      # the goal area's corner, near the ball at the leg contact


def beats(cut):
    T, K, S = cut.T, cut.K, cut.S
    cards.shared(cut)
    begin, lines_at = T.parts[2][0], T.when("2.1", "Its lines have sizes")
    stands, level = T.when("2.1", "where the broadcast camera stands"), T.when("2.1", "15 metres up")
    predicts, fine = T.when("2.1", "The lines it predicts"), T.when("2.1", "a pixel is one and a half")
    hide, added = T.at("2.2"), T.when("2.2", "So I added a second camera")
    clocks, rhythm, agree = T.at("2.3"), T.when("2.3", "one every 11 frames"), T.when("2.3", "They agree")

    def ruler(t):
        c = Canvas(*K.size, background=(5, 8, 12))
        S.one(c, real=True, lines=ramp(t, lines_at, lines_at + 2.2), chip=on(t, lines_at + 1.2))
        return c.finish()

    # ---- where the camera stands, seen from across the pitch
    eye = (52.0, -98.0, 72.0)
    pitch_points = [(0.0, -34.0, 0.0), (0.0, 34.0, 0.0), (105.0, -34.0, 0.0), (105.0, 34.0, 0.0), CAMERA,
                    (CAMERA[0], CAMERA[1], 0.0)]
    overview = cards.framed(eye, pitch_points, (140.0, 150.0, 1780.0, 760.0))
    area = [(0.0, -20.16, 0.0), (16.5, -20.16, 0.0), (16.5, 20.16, 0.0), (0.0, 20.16, 0.0)]
    ball = cut.contact_state.ball

    def camera(t):
        v = cards.glide(overview)
        c = K.ground(v, keep=True, true=True)
        k_sight = on(t, stands + 0.6)
        if k_sight > 0.01:
            corner_pixels = v.many(area)
            c.polygon(corner_pixels, fill=(*ACCENT, int(40 * k_sight)))
            cam_px = v.to(CAMERA)
            for p in corner_pixels:
                c.line([cam_px, p], fill=(*ACCENT, int(150 * k_sight)), width=1.6, round_caps=False)
        foot = v.to((CAMERA[0], CAMERA[1], 0.0))
        top = np.array(v.to(CAMERA))
        fly = ramp(t, stands, stands + 0.8)
        at = np.array((960.0, 540.0)) * (1.0 - fly) + top * fly
        k_dims = on(t, level)
        if k_dims > 0.01:
            c.dashed([foot, top], fill=(255, 255, 255, int(220 * k_dims)), width=2.4, dash=9, gap=6)
            K.dimension(c, foot, top, ACCENT, "15 m", opacity=k_dims, offset=(-58.0, 0.0))
            K.dimension(c, v.to((CAMERA[0], 34.0, 0.0)), foot, WHITE[0], "18 m", opacity=k_dims, offset=(52.0, 18.0))
        c.circle(at, 18.0, fill=(*INK, 230), outline=(*ACCENT, 255), width=3.0)
        c.rect((at[0] - 9, at[1] - 6, at[0] + 5, at[1] + 6), fill=(255, 255, 255, 255), radius=2)
        c.polygon([(at[0] + 5, at[1] - 2), (at[0] + 11, at[1] - 6), (at[0] + 11, at[1] + 6), (at[0] + 5, at[1] + 2)], fill=(255, 255, 255, 255))
        c.circle(v.to((ball[0], ball[1], 0.0)), 6.0, fill=(*BALL, 255), outline=(*INK, 255), width=1.5)
        K.chip(c, (top[0] + 34, top[1] - 34), "THE BROADCAST CAMERA: 15 m UP, LEVEL WITH HALFWAY", colour=ACCENT, show=k_dims,
               anchor="lb")
        K.lower(c, "THE PITCH IS THE RULER", "Found from the lines", "Their sizes are fixed by the Laws; where they land fixes the camera.",
                on(t, stands + 0.3))
        return c.finish()

    # ---- the broadcast's pixels near the ball
    view = View(K.cams[PIXEL_N])
    corner_px = np.array(view.to((*GRID_FRAME, 0.0)))
    ball_px = np.array(view.to((ball[0], ball[1], 0.0)))
    middle = (corner_px + ball_px) / 2.0
    crop = (round(middle[0] - 64), round(middle[1] - 36), round(middle[0] - 64) + 128, round(middle[1] - 36) + 72)
    pbox = (240.0, 120.0, 1680.0, 930.0)
    cell = (pbox[2] - pbox[0]) / 128.0

    def pixels(t):
        c = Canvas(*K.size, background=(5, 8, 12))
        c.paste(cards.enlarged(K, PIXEL_N, crop, (pbox[2] - pbox[0], pbox[3] - pbox[1]), real=True), (pbox[0], pbox[1]))
        sheet = c.layer(pbox)
        for i in range(129):
            x = pbox[0] + i * cell
            sheet.line([(x, pbox[1]), (x, pbox[3])], fill=(0, 0, 0, 46), width=1.0, round_caps=False)
        for j in range(73):
            y = pbox[1] + j * cell
            sheet.line([(pbox[0], y), (pbox[2], y)], fill=(0, 0, 0, 46), width=1.0, round_caps=False)
        c.stamp(sheet)
        to = lambda p: (pbox[0] + (p[0] - crop[0]) * cell, pbox[1] + (p[1] - crop[1]) * cell)
        k = on(t, predicts + 0.2)
        if k > 0.01 and K.footage:
            for path in K.markings(view, step=0.25):
                inside = [to(p) for p in path if crop[0] <= p[0] <= crop[2] and crop[1] <= p[1] <= crop[3]]
                if len(inside) > 1:
                    c.line(inside, fill=(*ACCENT, int(235 * k)), width=2.4, round_caps=False)
            K.chip(c, (pbox[0] + 20, pbox[1] + 20), "OUR LINES, ABOUT A PIXEL FROM THE PAINTED ONES", colour=ACCENT, show=k, anchor="lt")
        k = on(t, fine)
        if k > 0.01:
            p = ball_px + np.array((14.0, -8.0))
            x0, y0 = to((np.floor(p[0]), np.floor(p[1])))
            c.rect((x0, y0, x0 + cell, y0 + cell), outline=(255, 255, 255, int(255 * k)), width=3.0)
            K.chip(c, (x0 + cell + 16, y0 + cell / 2), "1 PIXEL = 1.5 cm ACROSS", colour=WHITE[0], show=k, anchor="lm")
        words = (f"PICTURE: BRENTFORD FC, EXTENDED HIGHLIGHTS · FRAME {PIXEL_N}, ITS OWN PIXELS" if K.footage
                 else f"OUR DRAWING OF FRAME {PIXEL_N}, AT THE BROADCAST'S PIXEL SIZE · NO BROADCAST PICTURE")
        K.credit(c, pbox, words, "bl")
        c.rect(pbox, outline=(255, 255, 255, 120), width=2.0)
        return c.finish()

    # ---- the second camera, and the two clocks
    left, right = (40.0, 150.0, 950.0, 662.0), (970.0, 150.0, 1880.0, 662.0)
    s_turn = K.state(TURN)
    places = [(*s_turn.ball[:2], 0.0), (*s_turn.schade[:2], 0.0), (*s_turn.schade[:2], 1.9), (*s_turn.yoro[:2], 0.0),
              (*s_turn.yoro[:2], 1.9)]
    window = K.window(TURN, places, left, 700.0)
    lane = (260.0, 1840.0)
    X = lambda frame: lane[0] + (frame - AXIS[0]) / (AXIS[1] - AXIS[0]) * (lane[1] - lane[0])

    def row(c, y, label, steps, events, shift, colour, k):
        c.text((60.0, y + 8), label, K.f_label, (*colour, int(255 * k)), anchor="ls")
        c.line([(lane[0], y), (lane[1], y)], fill=(255, 255, 255, int(90 * k)), width=1.4, round_caps=False)
        for step in steps:
            if step is None:
                x = X(MISSED + shift)
                c.circle((x, y), 9.0, outline=(*colour, int(150 * k)), width=2.0)
                continue
            a, b = X(step[0] + shift), X(step[1] + shift)
            if lane[0] <= a <= lane[1]:
                c.rect((a - 7, y - 11, max(b, a) + 7, y + 11), fill=(*colour, int(255 * k)), radius=6)
        for name, frame in events:
            x = X(frame + shift)
            if lane[0] <= x <= lane[1]:
                c.polygon([(x, y - 18), (x - 8, y - 32), (x + 8, y - 32)], fill=(255, 255, 255, int(230 * k)))
                c.text((x, y - 38), name, K.f_small, (255, 255, 255, int(230 * k)), anchor="ms")

    def second(t):
        c = cut.dark()
        k_left = on(t, hide - 0.3)
        to = K.inset(c, TURN, left, window, real=True, credit="bl", opacity=k_left)
        k = on(t, hide + 0.8, added + 0.2)
        if k > 0.01:
            spot = to(View(K.cams[TURN]).to(s_turn.ball))
            c.circle(spot, 34.0, outline=(*YELLOW, int(255 * k)), width=3.0)
            K.chip(c, (spot[0], spot[1] - 46), "THE BALL, HIDDEN BY LEGS", colour=YELLOW, show=k, anchor="mb")
        K.chip(c, (left[0], left[1] - 14), "THE BROADCAST: HIGH, LEVEL WITH HALFWAY", colour=WHITE[0], show=k_left, anchor="lb")
        k_right = on(t, added)
        if k_right > 0.01:
            sheet = c.layer(right)
            S.two(sheet, right, real=True, before=0.0, after=0.0, boot=0.0, credit="bl")
            c.stamp(sheet, k_right)
            K.chip(c, (right[0], right[1] - 14), "THE CLUB'S CAMERA: LOW, BEHIND THE GOAL LINE", colour=ACCENT, show=k_right, anchor="lb")
        k_rows = on(t, clocks)
        if k_rows > 0.01:
            shift_club = OFFSET + 34.0 * (1.0 - ramp(t, clocks + 1.0, agree + 0.2))
            row(c, 772.0, "BROADCAST", MAIN_STEPS, EVENTS_MAIN, 0.0, WHITE[0], k_rows)
            row(c, 892.0, "CLUB CAMERA", CLUB_STEPS, EVENTS_CLUB, shift_club, ACCENT, k_rows)
            k = on(t, rhythm)
            if k > 0.01:
                c.text((lane[0], 728.0), "A STEP EVERY 11 FRAMES, ON BOTH", K.f_small, (*SOFT, int(255 * k)), anchor="ls")
            k = on(t, agree)
            if k > 0.01:
                K.chip(c, (960.0, 832.0), "THE SAME MOMENT TO WITHIN 2 FRAMES: 0.04 s", colour=ACCENT, show=k, anchor="mm")
            c.text((lane[0], 962.0), "SCHADE'S STEPS, ONE MARK FOR EACH FOOT PLANTED", K.f_small, (*MUTE, int(255 * k_rows)), anchor="ls")
        return c.finish()

    return [(begin, ruler, 0.0), (stands - 0.3, camera, 0.45), (predicts - 0.3, pixels, 0.45), (hide - 0.35, second, 0.45)]
