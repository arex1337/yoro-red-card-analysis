"""Part 4, the second camera: the check as the upload shows it, with the low camera's replay held in it; that
picture enlarged, with the upright goalpost, the line's own width as a ruler along the ball's row and the ball's size
as a second ruler; then two more pictures from the replay, the ball nearer the line."""
from __future__ import annotations

from engine import Canvas
from lvs import cards, stills
from lvs.drawing import ACCENT, DARK, YELLOW, on
from lvs.stills import THREE_CROP, chip, note

SCREEN_BOX = (264.0, 110.0, 1656.0, 896.0)          # the check's picture, 1188 x 671 of the upload, scaled
STEP_BOXES = ((64.0, 190.0, 944.0, 685.0), (976.0, 190.0, 1856.0, 685.0))


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin, during = T.parts[4][0], T.when("4.1", "During the check")
    low, larger = T.when("4.1", "a low camera"), T.when("4.1", "It sees the ball")
    no_model, post = T.at("4.2"), T.when("4.2", "A goalpost in the picture")
    row, ruler = T.when("4.2", "and along one row"), T.when("4.2", "On that row")
    second = T.when("4.2", "The ball's own size")
    five, nearer = T.at("4.3"), T.when("4.3", "In two more pictures")

    def screen(t):
        c = Canvas(*K.size, background=DARK)
        K.check_screen(c, SCREEN_BOX, real=K.footage, opacity=on(t, begin + 0.1))
        x0, y0, x1, y1 = SCREEN_BOX
        s = (x1 - x0) / 1188.0
        cx, cy = K.low["held"]["ball"]["centre"]
        ball = (x0 + cx * s, y0 + (cy + 37.0) * s)
        r = K.low["held"]["ball"]["radius_px"] * s
        k = on(t, larger)
        if k > 0.01:
            c.circle(ball, r + 10.0, outline=(*YELLOW, int(255 * k)), width=3.0)
            chip(K, c, (ball[0] + r + 24.0, ball[1]), "THE BALL: ABOUT 3 TIMES AS LARGE AS ON THE MAIN CAMERA", YELLOW, k,
                 face=K.f_label)
        K.strap(c, "THE SECOND CAMERA", "LOW, LOOKING ALONG THE TOUCHLINE", on(t, low), xy=(x0, y1 + 24.0))
        note(K, c, (x1, y0 - 14.0), "THE REPLAY THE BROADCAST HELD DURING THE CHECK", on(t, during), anchor="rb")
        return c.finish()

    def rulers(t):
        c = Canvas(*K.size, background=DARK)
        stills.three(K, c, K.footage, lines=on(t, row), width_ruler=on(t, ruler), ball_ruler=on(t, second),
                     rule=on(t, five), whole=on(t, no_model - 0.2), words=on(t, row), post=on(t, post))
        chip(K, c, (784.0, 900.0), "THIS CAMERA: THE WHOLE BALL OUT BY ABOUT 5 CM", YELLOW, on(t, five + 0.4), anchor="mm",
             face=K.f_label)
        return c.finish()

    def steps(t):
        c = Canvas(*K.size, background=DARK)
        for index, (step, box) in enumerate(zip(K.low["steps"], STEP_BOXES)):
            k = on(t, nearer + 0.4 * index)
            if k <= 0.01:
                continue
            stills.three(K, c, K.footage, box=box, crop=THREE_CROP, n=step["shown"], lines=k, width_ruler=k, ball_ruler=0.0,
                         rule=k, whole=0.0, words=0.0, post=0.0, ratio_label=False)
            chip(K, c, ((box[0] + box[2]) / 2, box[3] + 40.0), f"ITS CENTRE {step['median_cm']:.1f} CM PAST THE EDGE",
                 ACCENT, k, anchor="mt", face=K.f_label)
            first, last = step["frames"]
            note(K, c, ((box[0] + box[2]) / 2, box[3] + 92.0), f"UPLOAD FRAMES {first} TO {last}", k, anchor="mt")
        K.strap(c, "TWO MORE PICTURES FROM THE REPLAY", "THE BALL NEARER THE LINE", on(t, nearer - 0.1), xy=(64.0, 40.0))
        return c.finish()

    return [(begin, screen, 0.45), (no_model - 0.3, rulers, 0.45), (nearer - 0.25, steps, 0.45)]
