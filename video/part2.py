"""Part 2, a pitch is a ruler: the painted lines fix the camera, the camera turns pixels into places, and a second
camera settles how high the ball is."""
from __future__ import annotations

import json
import math

import numpy as np

from analysis import pitch
from engine import Plan, View, ramp
from kit import BIG, CROP, on, tint
from look_matchday import ACCENT, BALL, GRASS, INK, LINE, MUTE, RUNOFF, SOFT, WHITE

LEFT = (56.0, 216.0, 1096.0, 706.0)      # a picture beside a card
RIGHT = (1130.0, 160.0, 1864.0, 920.0)   # the card beside it
HEAD = (56.0, 104.0)                     # the small heading over the two


def beats(film):
    T, K, L, S, tl = film.T, film.kit, film.look, film.story, film.tl
    foul = S.foul
    contact = K.state(foul)
    begin = T.parts[2][0]
    ruler = T.when("2.1", "You need a ruler")
    deep, six, laws = T.at("2.2"), T.when("2.2", "The six-yard box"), T.when("2.2", "The Laws fix")
    find, fits = T.at("2.3"), T.when("2.3", "One answer fits")
    up, back, level = (T.when("2.3", phrase) for phrase in ("a camera 15 metres", "31 metres back", "level with"))
    sweep, swept = T.when("2.3", "The lines it predicts"), T.end["2.3"]
    place, wide_px, deep_px = T.at("2.4"), T.when("2.4", "2 centimetres"), T.when("2.4", "but about 10")
    weak, added, matched, within = (T.at("2.5"), T.when("2.5", "So I added"), T.when("2.5", "matched in time"),
                                    T.when("2.5", "After Isak's touch"))
    base = film.cams[300]
    errors = {int(n): e["rms_px"] for n, e in json.loads((film.data / "cams" / "pass2.json").read_text(encoding="utf-8"))["frames"].items()}
    true_paths = K.markings(View(base), step=1.0)

    # ---- the picture, and our lines drawn over its painted ones
    def picture(t):
        c = film.dark()
        to = K.inset(c, 300, BIG, CROP, opacity=on(t, begin + 0.05, fade=0.5), credit="tl")
        k = ramp(t, ruler, ruler + 1.8)
        if k > 0.0:
            sheet = c.layer(BIG)
            for path in true_paths:
                count = max(2, int(len(path) * k))
                sheet.line([to(p) for p in path[:count]], fill=(*ACCENT, 255), width=3.2, round_caps=False)
            c.stamp(sheet)
            K.chip(c, (BIG[2] - 14, BIG[1] + 14), "OUR LINES, FITTED TO THE PAINTED ONES", show=ramp(t, ruler + 1.4, ruler + 1.8), anchor="rt")
        K.lower(c, "THE METHOD", "A pitch is a ruler", "Its markings are the same size at every ground.", on(t, ruler + 0.4))
        return c.finish()

    # ---- the sizes Law 1 fixes
    eye = (36.0, 0.0, 50.0)                  # high over the pitch's long axis, looking down on the penalty area
    area = [(-1.5, -22.6, 0.0), (17.5, -22.6, 0.0), (17.5, 22.6, 0.0), (-1.5, 22.6, 0.0), (0.0, 0.0, 3.6), (21.0, 0.0, 0.0)]
    sizes_view = View.look(eye, *K.fit(area, (240.0, 196.0, 1680.0, 746.0), eye=eye))
    dimension = K.dimension

    def sizes(t):
        v = sizes_view
        c = K.ground(v, keep=True)
        k = ramp(t, deep, deep + 0.7)
        if k > 0.0:
            dimension(c, v.to((16.5, -21.5)), v.to((16.5 - 16.5 * k, -21.5)), ACCENT, "16.5 m", on(t, deep), offset=(-64.0, 0.0))
        k = ramp(t, six, six + 0.6)
        if k > 0.0:
            dimension(c, v.to((5.5, -10.4)), v.to((5.5 - 5.5 * k, -10.4)), ACCENT, "5.5 m", on(t, six), offset=(-58.0, 0.0))
        more = on(t, laws)
        if more > 0.01:
            dimension(c, v.to((11.0, 1.5)), v.to((0.0, 1.5)), WHITE[0], "11 m", more, offset=(52.0, 0.0))
            dimension(c, v.to((0.0, -pitch.GOAL_HALF, 3.1)), v.to((0.0, pitch.GOAL_HALF, 3.1)), WHITE[0], "7.32 m", more, offset=(0.0, -30.0))
            dimension(c, v.to((17.7, -20.16)), v.to((17.7, 20.16)), WHITE[0], "40.3 m", more, offset=(0.0, 32.0))
        K.lower(c, "LAW 1", "The same at every ground", "Penalty area, six-yard box, penalty mark and goal are fixed sizes.", on(t, laws + 0.2))
        return c.finish()

    # ---- where must the camera be?
    plan = Plan((50.5, -19.0), ((RIGHT[0] + RIGHT[2]) / 2, (RIGHT[1] + RIGHT[3]) / 2 + 26), 5.8)
    segments = list(pitch.segments().values())
    segments += [((101.0 - a[0], a[1]), (101.0 - b[0], b[1])) for a, b in segments]

    def plan_grass(c):
        c.polygon(plan.many([(-5, -39), (106, -39), (106, 39), (-5, 39)]), fill=RUNOFF)
        for band in range(19):
            x0, x1 = band * 5.5, min(101.0, (band + 1) * 5.5)
            c.polygon(plan.many([(x0, -34), (x0, 34), (x1, 34), (x1, -34)]), fill=GRASS[band % 2])

    def plan_lines(c):
        for a, b in segments:
            c.line(plan.many([a, b]), fill=(*LINE, 255), width=1.6, round_caps=False)
        for cx, way in ((11.0, 0.0), (90.0, math.pi)):
            angles = np.linspace(way - 0.921, way + 0.921, 24)
            c.line(plan.many([(cx + 9.09 * math.cos(a), 9.09 * math.sin(a)) for a in angles]), fill=(*LINE, 255), width=1.6, round_caps=False)
        angles = np.linspace(0, 2 * math.pi, 49)
        c.line(plan.many([(50.5 + 9.09 * math.cos(a), 9.09 * math.sin(a)) for a in angles]), fill=(*LINE, 255), width=1.6, round_caps=False)

    def seen(cam):
        """The ground a camera's picture covers, as far as the far touchline."""
        v, eye_ = View(cam), cam[:2]
        border = ([(x, CROP[1]) for x in np.linspace(0, 1920, 9)] + [(1920.0, y) for y in np.linspace(CROP[1], 1080, 5)[1:]]
                  + [(x, 1080.0) for x in np.linspace(1920, 0, 9)[1:]] + [(0.0, y) for y in np.linspace(1080, CROP[1], 5)[1:-1]])
        out = []
        for pixel in border:
            ground = v.ground(pixel)
            if ground[1] < eye_[1]:      # a line of sight above the horizon meets "the ground" behind the camera
                ground = eye_ - (ground - eye_)
            if ground[1] > 34.0:
                ground = eye_ + (ground - eye_) * ((34.0 - eye_[1]) / (ground[1] - eye_[1]))
            out.append(ground)
        return out, out[12], out[20]      # the outline, and the picture's two bottom corners

    aim = np.array([*View(base).ground((960.0, 540.0)), 0.0])     # where the middle of the picture looks
    far_true = float(np.linalg.norm(aim - base[:3]))

    def guess(tau: float, amount: float) -> np.ndarray:
        """A camera somewhere else, turned to look at the same place and zoomed to show it as large."""
        cam = base.copy()
        cam[:3] += amount * np.array([6.0 * math.sin(0.9 * tau), -5.0 + 4.0 * math.cos(0.7 * tau), 3.0 * math.sin(1.1 * tau + 1.0)])
        forward = aim - cam[:3]
        far = float(np.linalg.norm(forward))
        forward /= far
        cam[3] = math.atan2(-forward[0], forward[1]) + amount * 0.004 * math.sin(1.3 * tau)
        cam[4] = math.asin(-forward[2])
        cam[6] = base[6] * far / far_true
        return cam

    def miss(paths) -> float:
        gaps = []
        for mine, true in zip(paths, true_paths):
            inside = (true[:, 0] > 0) & (true[:, 0] < 1920) & (true[:, 1] > CROP[1]) & (true[:, 1] < 1080)
            if inside.any():
                gaps.append(np.hypot(*(mine[inside] - true[inside]).T))
        return float(np.concatenate(gaps).mean())

    def camera_mark(c, cam, colour, show=1.0):
        at = np.array(plan.to(cam[:2]))
        ahead = np.array([-math.sin(cam[3]), -math.cos(cam[3])])   # on the plan the screen's y runs down
        across = np.array([-ahead[1], ahead[0]])
        a = int(255 * show)
        c.polygon([at + ahead * 24 + across * 13, at + ahead * 24 - across * 13, at + ahead * 6], fill=(*colour, a))
        c.rect((at[0] - 13, at[1] - 9, at[0] + 13, at[1] + 9), fill=(*INK, a), outline=(*colour, a), width=2.4, radius=4)

    def find_camera(t):
        c = film.dark()
        amount = 1.0 - ramp(t, fits, fits + 1.6)
        sweeping = t >= sweep
        number = int(round(float(np.interp(t, [sweep + 0.2, swept - 0.3], [0, 474])))) if sweeping else 300
        cam = guess(t - find, amount) if not sweeping else film.cams[number]
        # the picture on the left
        if sweeping:        # our own drawing through each frame's camera, with the pieces where they were measured
            ref = number / 50.0
            if tl.span["isak"][0] <= ref <= S.touch:
                drawn = K.scene(View(cam), K.state(ref), trail=0.0, bounces=False, tags=False, true=True)[0]
            else:
                drawn = K.ground(View(cam), true=True)
            to = K.inset(c, number, LEFT, CROP, credit="bl", image=drawn.image)
        else:
            to = K.inset(c, 300, LEFT, CROP, credit="bl")
            paths = K.markings(View(cam), step=1.0)
            sheet = c.layer(LEFT)
            locked = ramp(t, fits + 1.5, fits + 1.7) * (1.0 - ramp(t, fits + 1.9, fits + 2.5))
            for path in paths:
                sheet.line([to(p) for p in path], fill=(*ACCENT, 255), width=2.6 + 2.4 * locked, round_caps=False)
            c.stamp(sheet)
        K.strap(c, "FITTING THE CAMERA", "WHERE MUST IT BE, AND WHERE MUST IT POINT?", on(t, find), xy=HEAD)
        # how far off this guess is
        x, y = LEFT[0], LEFT[3] + 34
        if sweeping:
            c.spaced((x, y + 22), f"FRAME {number} OF 475", K.f_label, (*MUTE, 255), tracking=2.0)
            c.text((x, y + 92), f"{errors[number]:.1f} px", K.f_big, (*ACCENT, 255), anchor="ls")
            c.text((x + 190, y + 92), "between our lines and the painted ones", K.f_sub, (*SOFT, 255), anchor="ls")
        else:
            off = miss(paths)
            fitted = amount <= 0.001
            c.spaced((x, y + 22), "BEST FIT" if fitted else "THIS GUESS", K.f_label, (*(ACCENT if fitted else MUTE), 255), tracking=2.0)
            words = f"{errors[300]:.1f} px" if fitted else f"{off:.0f} px"
            c.text((x, y + 92), words, K.f_big, (*(ACCENT if fitted else WHITE[0]), 255), anchor="ls")
            c.text((x + 190, y + 92), "between its lines and the painted ones", K.f_sub, (*SOFT, 255), anchor="ls")
        # the plan on the right
        sheet = K.sheet(c, RIGHT)
        K.card(sheet, RIGHT, "FROM ABOVE: WHERE THE CAMERA IS")
        plan_grass(sheet)
        outline, corner_a, corner_b = seen(cam)
        grass = (*plan.to((0.0, 34.0)), *plan.to((101.0, -34.0)))
        cover = sheet.layer(grass)                    # what the picture covers, cut to the pitch
        cover.polygon(plan.many([cam[:2], *outline]), fill=(*ACCENT, 96))
        sheet.stamp(cover)
        plan_lines(sheet)
        for corner in (corner_a, corner_b):
            sheet.line(plan.many([cam[:2], corner]), fill=tint(ACCENT, 0.55), width=1.4, round_caps=False)
        c.stamp(sheet)
        camera_mark(c, cam, ACCENT)
        found = np.array(plan.to(base[:2]))
        k = on(t, up)
        if k > 0.01:
            K.chip(c, (found[0] + 30, found[1] + 4), "15 m UP", show=k, anchor="lm")
        k = on(t, back)
        if k > 0.01:
            a, b = np.array(plan.to((36.0, -33.94))), np.array(plan.to((36.0, base[1])))
            fill = (255, 255, 255, int(255 * k))
            c.line([a, b], fill=fill, width=2.0, round_caps=False)
            for end in (a, b):
                c.line([end - (9, 0), end + (9, 0)], fill=fill, width=2.0, round_caps=False)
            c.dashed([b + (9, 0), found - (16, 0)], fill=(255, 255, 255, int(150 * k)), width=1.4, dash=5, gap=5)
            K.chip(c, ((a[0] + b[0]) / 2 - 12, (a[1] + b[1]) / 2), "31 m BACK", colour=WHITE[0], show=k, anchor="rm")
        k = on(t, level)
        if k > 0.01:
            a, b = plan.to((50.5, -33.94)), plan.to((50.5, base[1] + 3.0))
            c.dashed([a, b], fill=(255, 255, 255, int(230 * k)), width=1.8, dash=7, gap=6)
            K.chip(c, (a[0] + 14, a[1] + 54), "LEVEL WITH HALFWAY", colour=WHITE[0], show=k, anchor="lm")
        return c.finish()

    # ---- one pixel on the grass
    v276 = View(film.cams[276])
    foot = np.array(v276.to((contact.isak[0], contact.isak[1], 0.0)))
    here = v276.ground(foot)
    across, down = v276.ground((foot[0] + 1.0, foot[1])) - here, v276.ground((foot[0], foot[1] + 1.0)) - here
    patch = Plan(here, ((RIGHT[0] + RIGHT[2]) / 2, (RIGHT[1] + RIGHT[3]) / 2 + 26), 1100.0)

    def pixel(t):
        c = film.dark()
        to = K.inset(c, 276, LEFT, CROP, credit="bl")
        mark = np.array(to(foot))
        K.strap(c, "FROM A PIXEL TO A PLACE", "EVERY PIXEL ON THE GRASS IS A SPOT ON THE PITCH", 1.0, xy=HEAD)
        show = on(t, place + 0.2)
        inner = (RIGHT[0] + 34, RIGHT[1] + 84, RIGHT[2] - 34, RIGHT[3] - 34)
        for corner in ((inner[0], inner[1]), (inner[0], inner[3])):
            c.line([mark, corner], fill=(255, 255, 255, int(120 * show)), width=1.4, round_caps=False)
        c.rect((mark[0] - 9, mark[1] - 9, mark[0] + 9, mark[1] + 9), outline=(*ACCENT, 255), width=2.4)
        sheet = K.sheet(c, RIGHT)
        K.card(sheet, RIGHT, "ONE PIXEL OF THE PICTURE, ON THE GRASS")
        sheet.rect(inner, fill=(*GRASS[0], 255), radius=8)
        grid = sheet.layer(inner)
        for i in range(-22, 23):
            for j in range(-4, 5):
                corners = [here + across * (i + a) + down * (j + b) for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
                middle = i == 0 and j == 0
                grid.polygon(patch.many(corners), fill=(*ACCENT, 255) if middle else None, outline=(255, 255, 255, 70), width=1.0)
        ball = here + np.array([-0.17, 0.13])
        grid.circle(patch.to(ball), 0.11 * patch.scale, fill=(*BALL, 235), outline=(*INK, 255), width=2.4)
        sheet.stamp(grid)
        sheet.text(patch.to(ball + np.array([0.0, 0.0])), "THE BALL", K.f_label, (*INK, 255), anchor="mm")
        sheet.text(patch.to(ball + np.array([0.0, -0.035])), "22 cm", K.f_small, (*INK, 255), anchor="mm")
        # the pixel's two sizes
        k = on(t, wide_px)
        if k > 0.01:
            a, b = (np.array(patch.to(here + down * 0.5 + across * s)) + (0, 16) for s in (-0.5, 0.5))
            sheet.line([a, b], fill=tint((255, 255, 255), k, GRASS[0]), width=2.2, round_caps=False)
            sheet.plate(((a[0] + b[0]) / 2, a[1] + 12), f"{np.hypot(*across) * 100:.0f} cm ACROSS", K.f_label, fill=tint(INK, k, GRASS[0]),
                        back=tint(ACCENT, k, GRASS[0]), pad=(13, 8), anchor="mt", radius=6)
        k = on(t, deep_px)
        if k > 0.01:
            a, b = (np.array(patch.to(here + across * 0.5 + down * s)) + (14, 0) for s in (-0.5, 0.5))
            sheet.line([a, b], fill=tint((255, 255, 255), k, GRASS[0]), width=2.2, round_caps=False)
            sheet.plate((max(a[0], b[0]) + 12, (a[1] + b[1]) / 2), f"ABOUT {round(np.hypot(*down) * 100, -1):.0f} cm IN DEPTH", K.f_label,
                        fill=tint(INK, k, GRASS[0]), back=tint(ACCENT, k, GRASS[0]), pad=(13, 8), anchor="lm", radius=6)
        c.stamp(sheet, show)
        return c.finish()

    # ---- higher, or further away? A second camera settles it
    C1, C2 = base[:3], film.second[4959][:3]
    high, low = 4.16, 5.44      # reference seconds: the ball well up in the air, and just after Isak's touch

    def rays(ref):
        s = K.state(ref)
        ball = np.asarray(s.ball, dtype=float)
        out = {"s": s, "ball": ball}
        for name, eye_ in (("main", C1), ("second", C2)):
            ground = eye_ + (ball - eye_) * (eye_[2] / (eye_[2] - ball[2]))
            towards = (eye_ - ball) / np.linalg.norm(eye_ - ball)
            out[name] = (ground, ball + towards * 9.0)
        return out

    def framing(ref):
        r = rays(ref)
        points = [r["ball"], r["main"][0], r["main"][1], r["second"][0], r["second"][1]] + K.tall(r["s"].isak) + K.tall(r["s"].yoro)
        return K.fit([tuple(p) for p in points], (330.0, 190.0, 1640.0, 700.0), most=95.0)

    first_view, last_view = framing(high), framing(low)

    def depth(t):
        move = ramp(t, within - 1.2, within + 1.6)
        ref = high + (low - high) * move
        r = rays(ref)
        s, ball = r["s"], r["ball"]
        v = K.shot(first_view, last_view, move)
        one, two = on(t, weak + 0.6), on(t, added)

        def under(c, v):
            jobs = []
            for name, colour, show in (("main", WHITE[0], one), ("second", ACCENT, two)):
                if show <= 0.01:
                    continue
                ground, behind = r[name]
                a = int(255 * show)
                c.line(v.many([tuple(behind), tuple(ground)]), fill=(*INK, int(120 * show)), width=6.0)
                c.line(v.many([tuple(behind), tuple(ground)]), fill=(*colour, a), width=2.8)
                K.spot(c, v, ground[:2], colour, 0.16, show, width=2.4)
                end = v.to(tuple(behind))
                if name == "main":
                    jobs.append(lambda end=end, show=show: K.chip(c, (end[0] + 16, end[1] + 6), "LINE OF SIGHT, MAIN CAMERA",
                                                                  colour=WHITE[0], show=show, anchor="lt"))
                else:
                    jobs.append(lambda end=end, show=show: K.chip(c, (end[0] - 16, end[1] + 6), "LINE OF SIGHT, SECOND CAMERA",
                                                                  colour=ACCENT, show=show, anchor="rt"))
            return jobs

        c, tops = K.scene(v, s, under=under, trail=0.9, fade=0.8, keeper=0.0, tags=False)
        ground = r["main"][0]
        away = float(np.hypot(*(ground[:2] - ball[:2])))
        only = one * (1.0 - on(t, within - 1.0))
        if only > 0.01:      # what the main camera alone cannot tell apart
            at, spot = v.to(tuple(ball)), v.to(tuple(ground))
            K.chip(c, (at[0] + 26, at[1] - 6), f"{ball[2]:.1f} m UP?", colour=BALL, show=only, anchor="lm")
            c.circle(spot, 13, outline=(*BALL, int(255 * only)), width=2.6)
            K.chip(c, (spot[0], spot[1] - 26), f"OR ON THE GRASS, {away:.0f} m FURTHER AWAY?", colour=BALL, show=only, anchor="mb")
        cross = on(t, within + 1.4)
        if cross > 0.01:
            at = v.to(tuple(ball))
            c.circle(at, 30, outline=(255, 255, 255, int(255 * cross)), width=2.6)
            K.chip(c, (at[0] - 46, at[1] - 4), "THE TWO LINES PASS WITHIN 3 cm", show=cross, anchor="rm")
        k = on(t, matched - 0.2)
        if k > 0.01:      # the two cameras' clocks, set by the two bounces both of them saw
            box = (1290.0, 36.0, 1864.0, 214.0)
            sheet = K.sheet(c, box)
            K.card(sheet, box, "MATCHED IN TIME BY TWO BOUNCES", corner="br")
            x0, x1 = box[0] + 196, box[2] - 34
            slip = 46.0 * (1.0 - ramp(t, matched + 0.3, matched + 1.3))      # the second camera's clock sliding into step
            ticks = [x0 + (x1 - x0) * (bounce - 3.3) / (5.2 - 3.3) for bounce in tl.events["bounces_before"]]
            for row, (name, colour, shift) in enumerate((("MAIN CAMERA", WHITE[0], 0.0), ("SECOND CAMERA", ACCENT, slip))):
                y = box[1] + 98 + row * 54
                sheet.text((box[0] + 34, y), name, K.f_small, (*colour, 255), anchor="lm")
                sheet.line([(x0, y), (x1, y)], fill=tint((255, 255, 255), 0.30), width=1.6, round_caps=False)
                for x in ticks:
                    sheet.circle((x + shift, y), 7.0, fill=(*colour, 255), outline=(*INK, 255), width=1.6)
            if slip < 0.5:
                for x in ticks:
                    sheet.line([(x, box[1] + 108), (x, box[1] + 142)], fill=tint((255, 255, 255), 0.75), width=1.4, round_caps=False)
            c.stamp(sheet, k)
        K.lower(c, "THE WEAK POINT", "Higher, or further away?", "From one camera, a ball in the air could be either.", on(t, weak + 0.3, added - 0.1))
        K.lower(c, "A SECOND CAMERA", "Two lines of sight", "The high replay angle, matched in time by two bounces both cameras saw.",
                on(t, matched - 0.4))
        return c.finish()

    return [(begin, picture, 0.6), (deep - 0.35, sizes, 0.6), (find - 0.35, find_camera, 0.6), (place - 0.3, pixel, 0.5),
            (weak - 0.3, depth, 0.6)]
