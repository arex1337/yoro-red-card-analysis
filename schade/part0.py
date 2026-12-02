"""Part 0, the cold open: the run and the fall, the referee's corner, two pundits' verdicts, and the answer to
who touched the ball before the workings."""
from __future__ import annotations

import numpy as np

from engine import Canvas, ramp
from schade import cards
from schade.drawing import ACCENT, BALL, BLUE, CONTACT, FALL, FIRST, OUT, RED, YELLOW, on, seconds

START = 26040        # where the drawn run starts (Schade about 31 m out); his path is drawn back to FIRST


def beats(cut):
    T, K, S = cut.T, cut.K, cut.S
    cards.shared(cut)
    run_path = [K.stage.at("schade", seconds(n)) for n in range(FIRST, CONTACT + 1, 10)]
    # the measured run from near halfway, seen from high on the main camera's side
    wide = cards.framed((27.0, 44.0, 30.0), cards.GOAL + [(p[0], p[1], 0.0) for p in run_path] + K.tall(K.state(CONTACT).keeper),
                        (150.0, 190.0, 1770.0, 730.0))
    cut.wide = wide
    close = cards.contact_shot(cut)
    begin = T.parts[0][0]
    named, booked = T.when("0.1", "Leny Yoro"), T.when("0.1", "already booked")
    down = T.when("0.1", "and Schade goes down") + 0.6
    corner, assistant = T.at("0.2"), T.when("0.2", "The video assistant")
    pundits, chief = T.at("0.3"), T.when("0.3", "A former referees' chief")
    measured, never, did = T.at("0.4"), T.when("0.4", "Yoro never touched"), T.when("0.4", "But Schade did")
    out_at = corner + 1.6

    def frame_at(t: float) -> float:
        return float(np.interp(t, [begin, down, out_at], [START, FALL + 12, OUT + 4]))

    def run(t):
        n = frame_at(t)
        s = K.state(n)
        v = cards.glide(cards.follow(K, min(n, CONTACT)), close, ramp(t, named, down))
        c, tops = K.scene(v, s, runs=1.0 - 0.6 * ramp(t, down, out_at), trail=1.1)
        cards.booked(K, c, tops, on(t, booked))
        K.strap(c, "MANCHESTER UNITED v BRENTFORD", "OLD TRAFFORD · 28 NOVEMBER 2026 · 61ST MINUTE · 0-2", on(t, begin + 0.4, corner))
        K.lower(c, "THE REFEREE'S CALL", "Corner", "The video assistant referee stays out of it.", on(t, corner))
        return c.finish()

    def claims(t):
        c = cut.dark()
        K.claim(c, (110.0, 270.0, 930.0, 700.0), "SKY SPORTS, REF WATCH", "Penalty, and a second yellow for Yoro",
                "Sky Sports, 30 November 2026", on(t, pundits - 0.1))
        K.claim(c, (990.0, 270.0, 1810.0, 700.0), "A FORMER REFEREES' CHIEF", "Penalty, no card",
                "Football Insider, 28 November 2026", on(t, chief))
        return c.finish()

    ball_rows = {int(n): row["ground"] for n, row in S.track.items() if row.get("found") and "ground" in row}

    def dots(t):
        ref = float(np.interp(t, [measured + 0.2, never - 0.5], [START, CONTACT]))
        s = K.state(ref)
        v = cards.glide(wide)

        def under(c, v):
            frames = range(START, int(ref) + 1)
            for name, colour in (("yoro", RED[0]), ("schade", BLUE[0])):
                for pixel in v.many([K.stage.at(name, seconds(n)) for n in frames]):
                    c.circle(pixel, 2.8, fill=(*colour, 235))
            for pixel in v.many([ball_rows[n][:2] for n in frames if n in ball_rows]):
                c.circle(pixel, 2.8, fill=(*BALL, 235))
            return []

        c, tops = K.scene(v, s, under=under, trail=0.0, keep=True)
        K.strap(c, f"FRAME {int(round(ref))}", "50 PICTURES A SECOND", 1.0)
        K.lower(c, "THE METHOD", "Measured, frame by frame", "The ball and both players, from two cameras.", on(t, measured + 0.3))
        return c.finish()

    halves = ((40.0, 180.0, 950.0, 692.0), (970.0, 180.0, 1880.0, 692.0))

    def grass(t):
        c = Canvas(*K.size, background=(5, 8, 12))
        k = ramp(t, never, never + 0.8)
        c.spaced((44.0, 154.0), "THE HIGH CAMERA · TWO FRAMES, 0.04 s APART", K.f_kicker, (*ACCENT, 255), tracking=3.5)
        S.three(c, halves, real=True, outline=k, gaps=ramp(t, never + 0.5, never + 1.2), socks=ramp(t, never + 1.0, never + 1.7),
                legend=k, window=0.0)
        K.lower(c, "WHO TOUCHED IT LAST", "Schade did", "A moment before he fell. Yoro never touched it, as far as two cameras show.",
                on(t, did))
        return c.finish()

    return [(begin, run, 0.0), (pundits - 0.25, claims, 0.4), (measured - 0.1, dots, 0.4), (never - 0.3, grass, 0.4)]
