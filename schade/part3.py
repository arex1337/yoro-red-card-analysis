"""Part 3, who touched it last: Schade's touch on the club's camera, the ball's turn from above, which side of the
ball each boot was on, Yoro's moment and why the low camera cannot settle it, the grass the high camera shows, and
the one restart it cannot be."""
from __future__ import annotations

import math

import numpy as np

from analysis import pitch
from engine import Canvas, arc_points, ramp
from schade import cards
from schade.drawing import ACCENT, BALL, CARD, CLEAR, GRASS, INK, MUTE, OUT, RED, SOFT, TURN, WHITE, YELLOW, on, seconds, tint
from schade.stage import crossing
from schade.stills import DARK_BLUE, ellipse_outline

# The grass between the ball and the nearest boot or leg, frame by frame (`schade/README.md`, "The graze check")
GAPS = ((26188, 7), (26189, 12), (26190, 19), (26191, 28), (26192, 38), (26193, 49))
MOMENT = 748              # club frame: the 15's boot alongside the ball in the picture (747 to 750)
CLOCK = 25441             # main camera frame = club frame + 25441, give or take 2


def goal_line_crossing(stage, first: int, last: int) -> float:
    """Where the drawn ball crosses the goal line (its Y), looked for between two frames."""
    previous = stage.at("ball", seconds(first))
    for n in range(first + 1, last + 1):
        here = stage.at("ball", seconds(n))
        if here[0] <= 0.0 < previous[0]:
            w = previous[0] / (previous[0] - here[0])
            return float(previous[1] + (here[1] - previous[1]) * w)
        previous = here
    raise ValueError("the drawn ball does not cross the goal line")


def beats(cut):
    T, K, S, L = cut.T, cut.K, cut.S, cut.K.look
    cards.shared(cut)
    stage = K.stage
    begin = T.parts[3][0]
    comes, rests, snaps = (T.when("3.1", phrase) for phrase in ("Schade's boot comes down", "then rests against", "In that instant"))
    above, before_at, after_at, turned = (T.at("3.2"), T.when("3.2", "Before it"), T.when("3.2", "After it"),
                                          T.when("3.2", "It turned about"))
    sides, goal_side, other_side = T.at("3.3"), T.when("3.3", "Pushing the ball"), T.when("3.3", "Yoro's was on")
    moment, reach, flattens = T.at("3.4"), T.when("3.4", "his boot seems to reach"), T.when("3.4", "But a low camera")
    settles, touch_rule, grass_at = T.at("3.5"), T.when("3.5", "Two things that touch"), T.when("3.5", "From the frame the ball leaves")
    counted = [T.when("3.5", phrase) for phrase in ("7 centimetres", "then 19", "then half a metre")]
    socks = T.when("3.5", "Yoro's socks")
    last, rolled, no_foul, a_foul, cannot = (T.at("3.6"), T.when("3.6", "and the ball rolled out"), T.when("3.6", "With no foul"),
                                             T.when("3.6", "With a foul"), T.when("3.6", "The one restart"))

    turn = np.asarray(stage.turn_place, dtype=float)
    v_in, v_out = (np.asarray(v, dtype=float) for v in (stage.before_velocity, stage.after_velocity))
    y_in = crossing(turn, v_in)
    y_out = goal_line_crossing(stage, TURN, OUT + 8)
    heading_in, heading_out = math.atan2(v_in[1], v_in[0]), math.atan2(v_out[1], v_out[0])
    turned_by = abs(math.degrees(heading_in - heading_out))
    s_turn = K.state(TURN)

    # ---- 1: the touch, low behind the goal
    def touch_low(t):
        c = Canvas(*K.size, background=cards.DARK)
        S.two(c, cards.FILM_BOX, real=True, before=on(t, comes - 0.2), after=on(t, snaps), boot=on(t, rests))
        return c.finish()

    # ---- 2: the turn, from above: high in front of the goal, the goal line across the top of the picture
    near_half = [(0.0, y, z) for y in (0.0, pitch.GOAL_HALF) for z in (0.0, pitch.GOAL_HEIGHT)]
    plan = cards.framed((20.0, 8.0, 26.0), near_half + [(turn[0], turn[1], 0.0), (-2.8, y_out, 0.0), (-2.8, pitch.GOAL_HALF, 0.0),
                                                       (0.0, y_out + 1.2, 0.0), (*stage.at("ball", seconds(26160))[:2], 0.0)]
                        + K.tall(s_turn.schade) + K.tall(s_turn.yoro), (200.0, 170.0, 1720.0, 900.0))

    def turn_plan(t):
        v = cards.glide(plan)
        k_path, k_in, k_out, k_arc = on(t, above), on(t, before_at), on(t, after_at), on(t, turned)

        def under(c, v):
            jobs = []
            K.path(c, v, stage.trail("ball", seconds(26160), seconds(TURN)), BALL, 4.0, k_path, dash=None)
            if k_in > 0.01:
                K.path(c, v, [turn, (0.0, y_in)], BALL, 3.0, 0.9 * k_in, upto=ramp(t, before_at, before_at + 0.8))
                jobs.append(L.measure(c, v, (-0.9, pitch.GOAL_HALF), (-0.9, y_in), BALL, f"{y_in - pitch.GOAL_HALF:.1f} m",
                                      side=-1.0, opacity=k_in * ramp(t, before_at + 0.6, before_at + 0.9)))
            if k_out > 0.01:
                K.path(c, v, stage.trail("ball", seconds(TURN), seconds(OUT)), ACCENT, 4.0, k_out, dash=None,
                       upto=ramp(t, after_at, after_at + 1.0))
                jobs.append(L.measure(c, v, (-2.4, pitch.GOAL_HALF), (-2.4, y_out), ACCENT, f"{y_out - pitch.GOAL_HALF:.1f} m",
                                      side=-1.0, opacity=k_out * ramp(t, after_at + 0.8, after_at + 1.1)))
            if k_arc > 0.01:
                mid, half = (heading_in + heading_out) / 2.0, abs(heading_in - heading_out) / 2.0
                c.line(v.many(arc_points(turn, 2.6, mid, half * ramp(t, turned, turned + 0.5), 32)),
                       fill=(255, 255, 255, int(255 * k_arc)), width=3.0, round_caps=False)
                at = v.to((turn[0] + 3.6 * math.cos(mid), turn[1] + 3.6 * math.sin(mid), 0.0))
                jobs.append(lambda: K.chip(c, at, f"ABOUT {round(turned_by / 5) * 5:.0f}°", colour=WHITE[0], show=k_arc, anchor="mm"))
            return jobs

        c, _ = K.scene(v, s_turn, under=under, trail=0.0, keep=True, fade=0.6, keeper=0.0)
        K.strap(c, "THE TURN, FROM ABOVE", "THE BALL'S LINE BEFORE SCHADE'S TOUCH AND AFTER IT", on(t, above))
        rect = K.chip(c, (56.0, 950.0), "BEFORE THE TOUCH", colour=BALL, show=k_in, anchor="lb")
        K.chip(c, ((rect[2] + 14.0) if rect else 56.0, 950.0), "AFTER IT", colour=ACCENT, show=k_out, anchor="lb")
        return c.finish()

    # ---- 3: which side of the ball each boot was on: a flat plan round the ball, the goal line at the top as above
    push = v_out - v_in
    push_dir = push / np.linalg.norm(push)
    unit_in, unit_out = v_in / np.linalg.norm(v_in), v_out / np.linalg.norm(v_out)
    toward_goal = -turn / np.linalg.norm(turn)
    middle, scale = np.array((960.0, 560.0)), 380.0        # the ball on the screen, and pixels a metre

    def flat(offset) -> tuple:
        """A place relative to the ball (pitch metres) on the flat plan: towards the goal line is up, +Y right."""
        return (float(middle[0] + offset[1] * scale), float(middle[1] + offset[0] * scale))

    def screen_angle(direction) -> float:
        return math.degrees(math.atan2(direction[0], direction[1]))

    boots = {"schade": (-push_dir * 0.21, K.velocity("schade", seconds(TURN))),
             "yoro": (np.array([0.03, 0.25]), K.velocity("yoro", seconds(TURN)))}
    explain = T.when("3.3", "and that was Schade's")
    field = (200.0, 130.0, 1880.0, 950.0)

    def boot_sides(t):
        c = cut.dark()
        c.rect(field, fill=(*GRASS[0], 255), radius=10)
        band = (field[3] - field[1]) / 7
        for index in range(1, 7, 2):
            c.rect((field[0], field[1] + index * band, field[2], field[1] + (index + 1) * band), fill=(*GRASS[1], 255))
        k_goal, k_side, k_name, k_other = on(t, sides), on(t, goal_side), on(t, explain), on(t, other_side)
        c.line([flat(-unit_in * 1.0), flat((0.0, 0.0))], fill=(*BALL, 255), width=7.0, round_caps=False)
        c.line([flat((0.0, 0.0)), flat(unit_out * 1.0)], fill=(*ACCENT, 255), width=7.0, round_caps=False)
        c.arrow(flat(unit_out * 0.75), flat(unit_out * 1.0), fill=(*ACCENT, 255), width=7.0, head=26)
        K.chip(c, flat(-unit_in * 1.0 + np.array((0.0, 0.06))), "THE BALL COMING IN", colour=BALL, show=1.0, anchor="lm")
        K.chip(c, flat(unit_out * 1.0 + np.array((0.0, 0.06))), "GOING OUT", colour=ACCENT, show=1.0, anchor="lm")
        a, b = flat(toward_goal * 0.55), flat(toward_goal * 1.0)
        c.arrow(a, b, fill=(*SOFT, int(255 * k_goal)), width=4.0, head=18)
        K.chip(c, (b[0] - 10, b[1] - 6), "TO THE GOAL", colour=SOFT, show=k_goal, anchor="rb", solid=False)
        for who, colour, k in (("schade", (238, 240, 242), k_side), ("yoro", (28, 32, 40), k_other)):
            if k <= 0.01:
                continue
            offset, running = boots[who]
            outline = ellipse_outline(flat(offset), 0.16 * scale, 0.06 * scale, screen_angle(running))
            c.polygon(outline, fill=(*colour, int(255 * k)))
            c.line(outline + outline[:1], fill=(*((255, 255, 255) if who == "yoro" else INK), int(230 * k)), width=2.5, round_caps=False)
        r = 0.11 * scale
        c.circle(middle, r + 3, fill=(10, 14, 18))
        c.circle(middle, r, fill=BALL)
        c.circle((middle[0] - r * 0.30, middle[1] - r * 0.32), r * 0.36, fill=(255, 255, 236))
        if k_side > 0.01:
            start = boots["schade"][0] - push_dir * 0.42
            c.arrow(flat(start), flat(boots["schade"][0] - push_dir * 0.12), fill=(*ACCENT, int(255 * k_side)), width=8.0, head=28)
            at = flat(start + np.array((0.06, 0.0)))
            K.chip(c, (at[0], at[1] + 8), "A PUSH AWAY FROM GOAL NEEDS A BOOT HERE", colour=ACCENT, show=k_side, anchor="rt")
            K.chip(c, (at[0], at[1] + 58), "SCHADE'S BOOT", colour=WHITE[0], show=k_name, anchor="rt")
        if k_other > 0.01:
            start = boots["yoro"][0] + np.array((0.0, 0.40))
            c.arrow(flat(start), flat(boots["yoro"][0] + np.array((0.0, 0.17))), fill=(*RED[2], int(255 * k_other)), width=8.0, head=28)
            at = flat(start + np.array((0.0, 0.04)))
            K.chip(c, (at[0], at[1] - 26), "YORO'S BOOT: THE OTHER SIDE", colour=RED[2], show=k_other, anchor="lm")
            K.chip(c, (at[0], at[1] + 24), "IT COULD ONLY PUSH THE BALL TOWARDS GOAL", colour=RED[2], show=k_other, anchor="lm", solid=False)
        K.strap(c, "THE BALL AT SCHADE'S TOUCH, FROM ABOVE", "CLUB CAMERA FRAME 743.5 · THE BOOTS DRAWN ROUGHLY, WHERE THE PICTURES PUT THEM",
                on(t, sides))
        return c.finish()

    # ---- 4: Yoro's moment on the low camera, and why it cannot settle it
    panel = (1100.0, 70.0, 1840.0, 500.0)

    def moment_picture(t):
        c = Canvas(*K.size, background=cards.DARK)
        x0, y0, x1, y1 = cards.FILM_BOX
        if K.footage:
            entry = S.club[MOMENT]
            to = S.show(c, MOMENT, cards.FILM_BOX)
            spot, radius = np.array(to(entry["raw"])), entry["d"] / 2 * (x1 - x0) / 1920.0
            K.credit(c, cards.FILM_BOX, f"PICTURE: BRENTFORD FC, INSIDE BRENTFORD · CLUB CAMERA FRAME {MOMENT}", "bl")
        else:
            n = MOMENT + CLOCK
            v, to = S.traced_low(c, cards.FILM_BOX, n, words=f"OUR DRAWING FROM BEHIND THE GOAL LINE · CLUB FRAME {MOMENT} · NO CLUB PICTURE")
            ball = stage.at("ball", seconds(n))
            spot = np.array(to(v.to((ball[0], ball[1], 0.11))))
            radius = 0.11 * v.metres(1.0, (ball[0], ball[1], 0.11)) * (x1 - x0) / 1920.0
        K.strap(c, "YORO'S MOMENT", f"CLUB CAMERA FRAME {MOMENT} · ABOUT 0.1 s AFTER SCHADE'S TOUCH", on(t, moment))
        k = on(t, reach)
        if k > 0.01:
            c.circle(spot, radius * 1.9, outline=(*YELLOW, int(255 * k)), width=3.5)
            K.chip(c, (spot[0] + radius * 1.9 + 14, spot[1] - radius * 1.2), "IN THIS PICTURE, YORO'S BOOT SEEMS TO REACH THE BALL",
                   colour=YELLOW, show=k, anchor="lb")
        k = on(t, flattens)
        if k > 0.01:
            sheet = K.sheet(c, panel)
            K.card(sheet, panel, "A LOW CAMERA FLATTENS DEPTH")
            px0, py0, px1, py1 = panel
            eye_at = np.array((px0 + 70.0, py0 + 230.0))
            sheet.line([eye_at, (px1 - 40.0, eye_at[1])], fill=tint((255, 255, 255), 0.5), width=2.0, round_caps=False)
            sheet.rect((eye_at[0] - 34, eye_at[1] - 16, eye_at[0] + 4, eye_at[1] + 16), fill=tint((235, 238, 242), 1.0), radius=4)
            sheet.polygon([(eye_at[0] + 4, eye_at[1] - 6), (eye_at[0] + 16, eye_at[1] - 14), (eye_at[0] + 16, eye_at[1] + 14),
                           (eye_at[0] + 4, eye_at[1] + 6)], fill=tint((235, 238, 242), 1.0))
            sheet.text((eye_at[0] - 15, eye_at[1] + 46), "CAMERA", K.f_small, tint(MUTE, 1.0), anchor="ms")
            ball_at, boot_at = np.array((px0 + 330.0, eye_at[1])), np.array((px0 + 560.0, eye_at[1]))
            sheet.ellipse(boot_at, 34.0, 15.0, fill=tint((40, 44, 52), 1.0), outline=tint((255, 255, 255), 0.8), width=2.0)
            sheet.circle(ball_at, 22.0, fill=tint(BALL, 1.0), outline=tint(INK, 1.0), width=2.0)
            sheet.text((px0 + 40, py0 + 132), "IN THE PICTURE: TOUCHING", K.f_mid, tint(YELLOW, 1.0), anchor="ls")
            sheet.line([(ball_at[0], py0 + 300), (boot_at[0], py0 + 300)], fill=tint(ACCENT, 1.0), width=3.0, round_caps=False)
            for x in (ball_at[0], boot_at[0]):
                sheet.line([(x, py0 + 288), (x, py0 + 312)], fill=tint(ACCENT, 1.0), width=3.0, round_caps=False)
            sheet.text(((ball_at[0] + boot_at[0]) / 2, py0 + 346), "ON THE PITCH: UP TO A METRE APART", K.f_label, tint(ACCENT, 1.0),
                       anchor="ms")
            sheet.text((px0 + 40, py1 - 34), "Both on one line of sight from the camera.", K.f_note, tint(SOFT, 1.0), anchor="ls")
            c.stamp(sheet, k)
        return c.finish()

    # ---- 5: the grass on the high camera
    halves = ((40.0, 120.0, 950.0, 632.0), (970.0, 120.0, 1880.0, 632.0))
    lights = [float(np.interp(i, [0, 2, 5], counted)) for i in range(len(GAPS))]

    def grass(t):
        c = Canvas(*K.size, background=cards.DARK)
        c.spaced((44.0, 94.0), "THE HIGH CAMERA · TWO FRAMES, 0.04 s APART", K.f_kicker, (*ACCENT, 255), tracking=3.5)
        S.three(c, halves, real=True, outline=on(t, touch_rule), gaps=on(t, grass_at), socks=on(t, socks), legend=on(t, touch_rule),
                window=0.0)
        K.chip(c, (1880.0, 654.0), "THE 15'S SOCKS: NEVER CLOSER THAN ABOUT 30 cm", colour=DARK_BLUE, show=on(t, socks), anchor="rt")
        k = on(t, grass_at)
        if k > 0.01:
            y0, width = 768.0, 280.0
            c.text((44.0, y0 - 18), "THE GRASS BETWEEN THE BALL AND THE NEAREST BOOT OR LEG, FRAME BY FRAME", K.f_label,
                   (*SOFT, int(255 * k)), anchor="ls")
            for index, (frame, gap) in enumerate(GAPS):
                show = k * on(t, lights[index], fade=0.2)
                if show <= 0.01:
                    continue
                x0 = 44.0 + index * (width + 26.0)
                box = (x0, y0, x0 + width, y0 + 150.0)
                sheet = K.sheet(c, box)
                K.look.panel(sheet, box, cut=14)
                sheet.text((x0 + 22, y0 + 40), f"FRAME {frame}", K.f_small, (*MUTE, 255), anchor="ls")
                sheet.text((x0 + 20, y0 + 118), f"{gap} cm", K.f_big, (*ACCENT, 255), anchor="ls")
                c.stamp(sheet, show)
        return c.finish()

    # ---- 6: out of play, and the restart
    rows = (("NO FOUL", "GOAL KICK", ACCENT, no_foul), ("A FOUL", "PENALTY", ACCENT, a_foul), ("YORO LAST", "CORNER", CARD, cannot))

    def out(t):
        n = float(np.interp(t, [last, rolled + 1.2], [CLEAR, OUT + 4]))
        s = K.state(n)
        v = cards.glide(plan)
        k_line = on(t, rolled + 0.9)

        def under(c, v):
            if k_line <= 0.01:
                return []
            return [L.measure(c, v, (-1.2, pitch.GOAL_HALF), (-1.2, y_out), ACCENT, f"{y_out - pitch.GOAL_HALF:.1f} m OUTSIDE THE POST",
                              side=-1.0, opacity=k_line)]

        c, _ = K.scene(v, s, under=under, trail=1.6, keep=True)
        show = on(t, no_foul - 0.1)
        if show > 0.01:
            box = (56.0, 560.0, 900.0, 960.0)
            sheet = K.sheet(c, box)
            K.card(sheet, box, "SO THE RESTART")
            for index, (who, restart, colour, moment_at) in enumerate(rows):
                k = on(t, moment_at)
                y = box[1] + 140 + index * 92
                sheet.text((box[0] + 40, y), who, K.f_mid, tint((255, 255, 255), k * (0.55 if index == 2 else 1.0)), anchor="ls")
                sheet.text((box[0] + 330, y + 4), restart, K.f_big, tint(colour, k), anchor="ls")
                if index == 2:
                    k_strike = ramp(t, cannot + 0.5, cannot + 0.9)
                    cards.strike(sheet, box[0] + 320, box[0] + 330 + sheet.text_width(restart, K.f_big) + 12, y - 20, k_strike)
                    if k_strike > 0.5:
                        sheet.text((box[2] - 40, y), "NEVER", K.f_mid, tint(CARD, (k_strike - 0.5) * 2), anchor="rs")
            c.stamp(sheet, show)
        return c.finish()

    return [(begin, touch_low, 0.0), (above - 0.3, turn_plan, 0.45), (sides - 0.3, boot_sides, 0.45),
            (moment - 0.3, moment_picture, 0.45), (settles - 0.3, grass, 0.45), (last - 0.3, out, 0.45)]
