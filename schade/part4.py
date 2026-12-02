"""Part 4, the leg and the fall: Yoro's hand on Schade's arm and Schade's speed through it; the leg coming in and
Schade's foot coming down over the shin, with the frames to the start of his fall (still 4); and why the pictures
cannot prove a touch: a shin is about 7 pixels wide on the high camera."""
from __future__ import annotations

import numpy as np

from engine import Canvas, ramp
from schade import cards
from schade.drawing import ACCENT, HOLD, RED, SOFT, WHITE, YELLOW, on

SHIN_N = 26198                         # the main camera's frame as Schade's right foot comes down (26197 to 26199)
SHIN_CROP = (1370, 435, 1530, 525)     # its pixels round both players' lower legs and the ball
SHIN_PX = 7                            # a shin's width on the main camera here, about 67 px a metre
SHIN_BAR = (1400.0, 517.0)             # where the 7-pixel bar starts, in the frame's pixels: below and left of the feet


def beats(cut):
    T, K, S = cut.T, cut.K, cut.S
    cards.shared(cut)
    begin = T.parts[4][0]
    hand, freed = T.when("4.2", "For about a third"), T.when("4.2", "It does not slow him")
    runs, slower = T.when("4.2", "he runs through it"), T.when("4.2", "no slower than")
    leg_at, leg_in, later = T.at("4.3"), T.when("4.3", "Yoro's right leg comes in"), T.when("4.3", "Less than a third")
    foot_down, falls = T.when("4.3", "comes down over Yoro's shin"), T.when("4.3", "his fall begins")
    so, timing = T.at("4.4"), T.when("4.4", "On the timing")
    asked, cannot, seven = T.at("4.5"), T.when("4.5", "The pictures cannot prove it"), T.when("4.5", "From the high camera")
    likeliest, judged = T.when("4.5", "The likeliest reading"), T.when("4.5", "Whether that was a foul")

    # ---- 1: the hold, on the stage: the camera rides with the pair at one zoom, set by the middle of the hold
    clock_at, clock_frames = [begin + 0.6, hand, freed, slower + 1.2], [26160.0, float(HOLD[0]), float(HOLD[1]), 26190.0]
    middle = K.state(0.5 * (HOLD[0] + HOLD[1]))
    pair = lambda s: (np.asarray(s.schade[:2], dtype=float) + np.asarray(s.yoro[:2], dtype=float)) / 2.0
    hold_target, hold_focal = K.fit(K.tall(middle.schade) + K.tall(middle.yoro), (700.0, 290.0, 1220.0, 650.0))

    def hold(t):
        n = float(np.interp(t, clock_at, clock_frames))
        s = K.state(n)
        v_hold = K.shot((hold_target + np.array([*(pair(s) - pair(middle)), 0.0]), hold_focal))
        k_hand = ramp(n, HOLD[0] - 0.5, HOLD[0] + 0.5) * (1.0 - ramp(n, HOLD[1], HOLD[1] + 2.0))

        def under(c, v):
            if k_hand <= 0.01:
                return []

            def job():
                a, b = v.to((s.yoro[0], s.yoro[1], 1.3)), v.to((s.schade[0], s.schade[1], 1.25))
                c.line([a, b], fill=(*RED[2], int(255 * k_hand)), width=6.0, round_caps=True)
                c.circle(b, 8.0, fill=(*RED[2], int(255 * k_hand)), outline=(255, 255, 255, int(255 * k_hand)), width=2.0)
            return [job]

        c, _ = K.scene(v_hold, s, under=under, trail=0.6, keep=True)
        K.strap(c, f"FRAME {int(round(n))}", f"THE HAND: FRAMES {HOLD[0]} TO {HOLD[1]}", on(t, begin + 0.2))
        k_note = on(t, hand) * (1.0 - on(t, runs))
        if k_note > 0.01:
            # left of the pair at the hand's height, with a thin line to the hand, clear of the names over their heads
            grip = np.array(v_hold.to((s.schade[0], s.schade[1], 1.25)))
            left = min(v_hold.to((s.yoro[0], s.yoro[1], 1.25))[0], grip[0]) - 90.0
            c.line([(left + 8.0, grip[1]), (grip[0] - 10.0, grip[1])], fill=(*RED[2], int(200 * k_note)), width=2.0, round_caps=False)
            K.chip(c, (left, grip[1]), "YORO'S RIGHT HAND ON SCHADE'S LEFT ARM", colour=RED[2], show=k_note, anchor="rm")
        K.lower(c, "THE HOLD", "One hand, a third of a second", "Schade runs through it at about 30 km/h, no slower than at his last touch.",
                on(t, runs))
        return c.finish()

    # ---- 2: the leg, the foot and the fall, on the club's camera (still 4)
    def foot(t):
        c = Canvas(*K.size, background=cards.DARK)
        S.four(c, cards.FILM_BOX, real=True, foot=on(t, foot_down), shin=on(t, leg_in), zoom=on(t, leg_at + 0.2), frames=on(t, later),
               fall=on(t, falls))
        x = cards.FILM_BOX[0] + 30.0
        K.chip(c, (x, 86.0), "HE STARTS TO FALL AFTER HIS FOOT REACHES THE LEG", colour=ACCENT, show=on(t, so), anchor="lt")
        K.chip(c, (x, 140.0), "ON THE TIMING: NOT A DIVE", colour=WHITE[0], show=on(t, timing), anchor="lt")
        return c.finish()

    # ---- 3: a shin on the high camera, its own pixels
    pbox = (240.0, 110.0, 1680.0, 920.0)
    cell = (pbox[2] - pbox[0]) / (SHIN_CROP[2] - SHIN_CROP[0])
    to = lambda p: (pbox[0] + (p[0] - SHIN_CROP[0]) * cell, pbox[1] + (p[1] - SHIN_CROP[1]) * cell)

    def shin(t):
        c = Canvas(*K.size, background=cards.DARK)
        size = (pbox[2] - pbox[0], pbox[3] - pbox[1])
        c.paste(cards.enlarged(K, SHIN_N, SHIN_CROP, size, real=True), (pbox[0], pbox[1]))
        sheet = c.layer(pbox)
        for i in range(SHIN_CROP[2] - SHIN_CROP[0] + 1):
            x = pbox[0] + i * cell
            sheet.line([(x, pbox[1]), (x, pbox[3])], fill=(0, 0, 0, 40), width=1.0, round_caps=False)
        for j in range(SHIN_CROP[3] - SHIN_CROP[1] + 1):
            y = pbox[1] + j * cell
            sheet.line([(pbox[0], y), (pbox[2], y)], fill=(0, 0, 0, 40), width=1.0, round_caps=False)
        c.stamp(sheet)
        c.spaced((pbox[0], 80.0), "DID THEY TOUCH?", K.f_kicker, (*ACCENT, int(255 * on(t, asked))), tracking=3.5)
        K.chip(c, (pbox[0] + 20, pbox[1] + 20), "THE PICTURES CANNOT PROVE IT", colour=WHITE[0], show=on(t, cannot), anchor="lt")
        k = on(t, seven)
        if k > 0.01:
            a = np.array(to(SHIN_BAR))
            b = a + np.array((SHIN_PX * cell, 0.0))
            c.rect((a[0], a[1], b[0], a[1] + cell), fill=(255, 255, 255, int(235 * k)))
            for x in (a[0], b[0]):
                c.line([(x, a[1] - 12), (x, a[1] + cell + 12)], fill=(255, 255, 255, int(255 * k)), width=3.0, round_caps=False)
            K.chip(c, (b[0] + 18, a[1] + cell / 2), "7 PIXELS: A SHIN'S WIDTH ON THE HIGH CAMERA", colour=WHITE[0], show=k, anchor="lm")
        K.chip(c, (pbox[0] + 20, pbox[1] + 74), "THE LIKELIEST READING: HIS FOOT CAUGHT YORO'S SHIN", colour=ACCENT, show=on(t, likeliest),
               anchor="lt")
        K.chip(c, (pbox[0] + 20, pbox[1] + 128), "A FOUL? THE REFEREE'S JUDGEMENT, NOT A MEASUREMENT", colour=YELLOW, show=on(t, judged),
               anchor="lt")
        words = (f"PICTURE: BRENTFORD FC, EXTENDED HIGHLIGHTS · FRAME {SHIN_N}, ITS OWN PIXELS" if K.footage
                 else f"OUR DRAWING OF FRAME {SHIN_N}, AT THE BROADCAST'S PIXEL SIZE · NO BROADCAST PICTURE")
        K.credit(c, pbox, words, "bl")
        c.rect(pbox, outline=(255, 255, 255, 120), width=2.0)
        return c.finish()

    return [(begin, hold, 0.0), (leg_at - 0.3, foot, 0.45), (asked - 0.3, shin, 0.45)]
