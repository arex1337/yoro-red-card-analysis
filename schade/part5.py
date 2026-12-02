"""Part 5, was it an obvious goal-scoring opportunity: the leg contact on the broadcast (still 5), then the Law's four
considerations one at a time on the stage (distance, direction, control, defenders), the goalkeeper's hardest test,
and how each consideration reads."""
from __future__ import annotations

import math

import numpy as np

from analysis import pitch
from engine import Canvas, View, arc_points, ramp
from schade import cards
from schade.drawing import ACCENT, BALL, BLUE, GOLD, INK, OTHERS, WHITE, YELLOW, goal_angle, on, rings, seconds

VALUES = (("6.5 m to the goal line", "13.1 m to its centre"),
          ("Ball: 51° off the line to goal", "Schade: 27° off it"),
          ("40 cm from his boot", "Goal angle 17°, 14°, 8°"),
          ("Keeper set on near post", "Next defenders 15 m back"))
MARKS = (("FOR", YELLOW), ("AGAINST", ACCENT), ("A TOUCH, YES; A CLEAR SHOT, NO", ACCENT), ("AGAINST", ACCENT))
SCHADE_AT = 26187                      # Schade's line is read here, before his fall turns him (`schade/README.md`, "Schade's speed")
REACH_FRAMES = tuple(range(26195, 26236, 5))   # each moment Schade might have hit the ball next (`schade/README.md`, "The goalkeeper's reach")
KEEPER_AT = 26205                      # the goalkeeper drawn for the test: the middle of those moments
TARGETS = np.stack([np.zeros(711), np.linspace(-3.55, 3.55, 711)], axis=1)   # ball centres inside the posts on the goal line


def hardest(ball, keeper):
    """Of every ground shot from the ball to the goal, the one passing furthest from the goalkeeper: its target, the
    point of its line nearest him, and that distance (as `schade/reach.py` reads it)."""
    d = TARGETS - ball
    length = np.linalg.norm(d, axis=1)
    u = d / length[:, None]
    along = np.clip(((keeper - ball) * u).sum(axis=1), 0.0, length)
    foot = ball + u * along[:, None]
    dist = np.linalg.norm(foot - keeper, axis=1)
    i = int(np.argmax(dist))
    return TARGETS[i], foot[i], float(dist[i])


def heading_of(vector) -> float:
    return math.atan2(vector[1], vector[0])


def beats(cut):
    T, K, S, L = cut.T, cut.K, cut.S, cut.K.look
    cards.shared(cut)
    stage, s0 = K.stage, cut.contact_state
    b0 = np.asarray(s0.ball[:2], dtype=float)
    begin, four = T.parts[5][0], T.when("5.1", "So, the Law's four things")
    starts = [T.at(key) for key in ("5.2", "5.3", "5.4", "5.5")]
    reach_at, verdict_at = T.at("5.6"), T.at("5.7")
    value_at = ((T.when("5.2", "The ball is 6 and a half"), T.when("5.2", "But it is 13 metres")),
                (T.when("5.3", "the ball is running 51 degrees"), T.when("5.3", "Schade himself")),
                (T.when("5.4", "It was 40 centimetres"), T.when("5.4", "17 degrees of goal")),
                (T.when("5.5", "the goalkeeper is set"), T.when("5.5", "The next defenders")))
    v_contact = K.shot(cut.contact_view)
    roll = np.asarray(stage.after_velocity, dtype=float)
    roll /= np.linalg.norm(roll)
    schade_at = np.asarray(stage.at("schade", seconds(SCHADE_AT))[:2], dtype=float)
    run = np.asarray(stage.velocity("schade", seconds(SCHADE_AT), 0.2), dtype=float)
    run /= np.linalg.norm(run)
    # the first three considerations as a map: nearly straight down over the goal mouth, clear of the tiles, the eye
    # moved across until it looks square at the goal line, so that the line runs level
    on_map = (cards.GOAL + [(5.5, -5.0, 0.0), (0.0, -5.0, 0.0), (*b0, 0.0), (b0[0] + 0.8, b0[1] + 1.2, 0.0), (0.0, b0[1] + 1.2, 0.0)]
              + K.tall(s0.schade) + K.tall(s0.yoro) + K.tall(s0.keeper))
    map_box, eye = (180.0, 160.0, 1740.0, 650.0), np.array((14.0, 4.5, 34.0))
    for _ in range(3):
        eye[1] = View.fit(eye, on_map, map_box)[0][1]
    plan = cards.framed(tuple(eye), on_map, map_box)
    v_plan = cards.glide(plan)

    def tiles(c, t):
        for index in range(4):
            start, end = starts[index], (starts[index + 1] if index < 3 else verdict_at)
            inside = ramp(t, start - 0.2, start + 0.2) * (1.0 - ramp(t, end - 0.2, end + 0.2))
            lit = 0.35 + 0.65 * max(inside, ramp(t, verdict_at - 0.2, verdict_at + 0.2))
            cards.tile(K, c, index, show=on(t, four + 0.25 * index), lit=lit, value=VALUES[index],
                       value_show=[on(t, at) for at in value_at[index]], mark=MARKS[index][0], mark_colour=MARKS[index][1],
                       mark_show=on(t, verdict_at + 0.3 + 0.45 * index))

    # ---- the moment, on the broadcast (still 5)
    def opening(t):
        c = Canvas(*K.size, background=cards.DARK)
        S.five(c, cards.FILM_BOX, real=True, heading=0.0, wedge=0.0, distances=0.0, keeper=0.0)
        K.strap(c, "THE LEG CONTACT, FRAME 26190", "THE MOMENT THE LAW'S FOUR THINGS ARE READ", on(t, begin + 0.4), xy=(96.0, 880.0))
        return c.finish()

    # ---- 1: distance
    six, near_at = T.when("5.2", "one of Sky's pundits"), T.when("5.2", "and 10 from the near post")

    def distance(t):
        def under(c, v):
            jobs = []
            k = on(t, six)
            if k > 0.01:
                c.line(v.many([(5.5, -9.16), (5.5, 9.16)]), fill=(*YELLOW, int(255 * k)), width=4.0, round_caps=False)
                at = v.to((5.5, -2.0, 0.0))
                jobs.append(lambda at=at, k=k: K.chip(c, at, "SIX YARDS: 5.5 m", colour=YELLOW, show=k, anchor="mm"))
            for when, end, label, side in ((value_at[0][0], (0.0, b0[1]), "6.5 m", -1.0), (value_at[0][1], (0.0, 0.0), "13.1 m", 1.0),
                                           (near_at, (0.0, pitch.GOAL_HALF), "10.1 m", -1.0)):
                k = on(t, when)
                if k > 0.01:
                    jobs.append(L.measure(c, v, b0, end, WHITE[0], label, side=side, opacity=k))
            return jobs

        c, _ = K.scene(v_plan, s0, under=under, keep=True)
        K.chip(c, (960.0, 110.0), "A SKY SPORTS PUNDIT, 30 NOVEMBER: “SIX YARDS OUT”", colour=YELLOW, show=on(t, six), anchor="mm",
               solid=False)
        tiles(c, t)
        return c.finish()

    # ---- 2: direction
    def angle_mark(c, v, place, along, colour, k, radius, words, jobs):
        """A line from `place` along `along`, the dashed line from it to the goal's centre, and the angle between."""
        to_goal = -place / np.linalg.norm(place)
        K.path(c, v, [place, (0.0, 0.0)], WHITE[0], 2.4, 0.85 * k, dash=10.0, gap=8.0)
        c.arrow(v.to((*place, 0.0)), v.to((*(place + along * 6.0), 0.0)), fill=(*colour, int(255 * k)), width=5.0, head=20)
        a0, a1 = heading_of(along), heading_of(to_goal)
        mid, half = (a0 + a1) / 2.0, abs(a1 - a0) / 2.0
        c.line(v.many(arc_points(place, radius, mid, half, 24)), fill=(255, 255, 255, int(255 * k)), width=3.0, round_caps=False)
        at = v.to((place[0] + (radius + 1.4) * math.cos(mid), place[1] + (radius + 1.4) * math.sin(mid), 0.0))
        jobs.append(lambda: K.chip(c, at, words, colour=colour, show=k, anchor="mm"))

    def direction(t):
        k_ball, k_run = on(t, value_at[1][0]), on(t, value_at[1][1])

        def under(c, v):
            jobs = []
            if k_ball > 0.01:
                angle_mark(c, v, b0, roll, BALL, k_ball, 2.4, "51°", jobs)
            if k_run > 0.01:
                angle_mark(c, v, schade_at, run, BLUE[2], k_run, 3.4, "27°", jobs)
            return jobs

        c, _ = K.scene(v_plan, s0, under=under, keep=True)
        tiles(c, t)
        return c.finish()

    # ---- 3: control, and the goal closing as the ball runs on
    angle_at = [value_at[2][1], T.when("5.4", "then 14"), T.when("5.4", "then 8")]
    second_at = T.when("5.4", "and a second from the line")

    def control(t):
        n = float(np.interp(t, angle_at, [26190.0, 26205.0, 26225.0]))
        s = K.state(n)
        b = np.asarray(s.ball[:2], dtype=float)
        k_wedge = on(t, angle_at[0])

        def under(c, v):
            if k_wedge <= 0.01:
                return []
            points = [v.to((*b, 0.0)), v.to((0.0, pitch.GOAL_HALF, 0.0)), v.to((0.0, -pitch.GOAL_HALF, 0.0))]
            c.polygon(points, fill=(*ACCENT, int(70 * k_wedge)))
            for p in points[1:]:
                c.line([points[0], p], fill=(*ACCENT, int(230 * k_wedge)), width=2.4, round_caps=False)
            return []

        c, _ = K.scene(v_plan, s, under=under, keep=True, trail=min(1.1, (n - 26190.0) / 50.0))
        early = 1.0 - on(t, angle_at[0] - 0.3)
        # the open grass right of the goal area holds the words, clear of the players' names
        K.chip(c, (1840.0, 200.0), "40 cm FROM HIS BOOT", colour=WHITE[0], show=on(t, value_at[2][0]) * early, anchor="rt")
        K.chip(c, (1840.0, 254.0), "ABOUT A SECOND FROM THE GOAL LINE", colour=WHITE[0], show=on(t, second_at) * early, anchor="rt")
        K.chip(c, (1840.0, 200.0), f"{goal_angle(b):.0f}° OF GOAL TO AIM AT", colour=ACCENT, show=k_wedge, anchor="rt")
        K.strap(c, f"FRAME {int(round(n))}", f"{(n - 26190.0) / 50.0:.2f} s AFTER THE LEG CONTACT", on(t, angle_at[0] - 0.2))
        tiles(c, t)
        return c.finish()

    # ---- 4: defenders and attackers
    others = list(OTHERS.values())
    wide = cards.framed((36.0, 46.0, 38.0), cards.GOAL + K.tall(s0.keeper) + [(x, y, z) for x, y in others for z in (0.0, 1.85)]
                        + [(23.0, -8.0, 0.0), (23.0, 22.0, 0.0), (*b0, 0.0)], (140.0, 160.0, 1780.0, 680.0))
    nobody = T.when("5.5", "and no other Brentford player")

    def defenders(t):
        k_zoom = ramp(t, value_at[3][1] - 0.2, value_at[3][1] + 1.6)
        v = cards.glide(plan, wide, k_zoom)
        k_keeper, k_back, k_band = on(t, value_at[3][0]), on(t, value_at[3][1] + 1.2), on(t, nobody)

        def under(c, v):
            jobs = []
            if k_band > 0.01:
                c.polygon(v.many([(0.0, -34.0), (23.0, -34.0), (23.0, 34.0), (0.0, 34.0)]), fill=(*BLUE[2], int(38 * k_band)))
                c.line(v.many([(23.0, -34.0), (23.0, 34.0)]), fill=(*BLUE[2], int(230 * k_band)), width=3.0, round_caps=False)
            if k_keeper > 0.01:
                rings(c, v, s0.keeper, 1.0, GOLD[0], k_keeper, width=3.0)
            if k_back > 0.01:
                jobs.append(L.measure(c, v, b0, OTHERS["united_5"], WHITE[0], "15 m", side=-1.0, opacity=k_back))
            return jobs

        c, tops = K.scene(v, s0, under=under, others=on(t, value_at[3][1]), keep=False)
        if "keeper" in tops:
            top = tops["keeper"]
            K.chip(c, (top[0], top[1] - 64.0), "SET ON HIS NEAR POST", colour=GOLD[0], show=k_keeper * (1.0 - k_zoom), anchor="mb")
        K.chip(c, (960.0, 110.0), "NO OTHER BRENTFORD PLAYER WITHIN 23 m OF THE GOAL LINE", colour=BLUE[2], show=k_band, anchor="mm")
        tiles(c, t)
        return c.finish()

    # ---- the goalkeeper's hardest test, from above
    places = [np.asarray(stage.at("ball", seconds(n))[:2], dtype=float) for n in REACH_FRAMES]
    keepers = [np.asarray(stage.at("keeper", seconds(n)), dtype=float) for n in REACH_FRAMES]
    tests = [hardest(b, k) for b, k in zip(places, keepers)]
    middle = REACH_FRAMES.index(KEEPER_AT)
    keeper = keepers[middle]
    s_keeper = K.state(KEEPER_AT)
    rim = [(keeper[0] + 1.6 * math.cos(a), keeper[1] + 1.6 * math.sin(a), 0.0) for a in np.linspace(0.0, 2.0 * math.pi, 12)]
    reach_view = cards.framed((15.0, 4.0, 19.0), cards.GOAL + [(*p, 0.0) for p in places] + rim, (200.0, 120.0, 1720.0, 670.0))
    test_at, furthest = T.when("5.6", "Wherever Schade could have hit"), T.when("5.6", "which shot passes furthest")
    about, never = T.when("5.6", "About 1.1 metres"), T.when("5.6", "and never more than 1.4")
    quarter, move, nowhere = (T.when("5.6", "A hard shot reaches him"), T.when("5.6", "so he does not need to move"),
                              T.when("5.6", "No part of the goal"))
    fan = TARGETS[::50]
    worst = max(test[2] for test in tests)

    def reach(t):
        v = cards.glide(reach_view)
        k_places, k_fan, k_hard = on(t, test_at), on(t, test_at + 0.6) * (1.0 - on(t, furthest + 0.8)), on(t, furthest)
        k_about, k_rings = on(t, about), on(t, move)

        def under(c, v):
            jobs = []
            for i, (place, (target, foot, dist)) in enumerate(zip(places, tests)):
                if k_hard > 0.01:
                    strong = i == middle
                    c.line([v.to((*place, 0.0)), v.to((*target, 0.0))], fill=(*ACCENT, int((235 if strong else 120) * k_hard)),
                           width=3.4 if strong else 2.0, round_caps=False)
            if k_fan > 0.01:
                for target in fan:
                    c.line([v.to((*places[middle], 0.0)), v.to((*target, 0.0))], fill=(255, 255, 255, int(110 * k_fan)), width=1.6,
                           round_caps=False)
            if k_rings > 0.01:
                rings(c, v, keeper, 1.0, GOLD[0], k_rings, width=3.0)
                rings(c, v, keeper, 1.5, GOLD[0], 0.8 * k_rings, width=2.4, dash=True)
            if k_about > 0.01:
                target, foot, dist = tests[middle]
                jobs.append(L.measure(c, v, keeper, foot, WHITE[0], f"ABOUT {dist:.1f} m", side=1.0, opacity=k_about))
            for place in places:
                if k_places > 0.01:
                    p = v.to((*place, 0.0))
                    c.circle(p, 7.0, fill=(*BALL, int(255 * k_places)), outline=(*INK, int(255 * k_places)), width=1.6)
            return jobs

        c, tops = K.scene(v, s_keeper, under=under, keep=True, trail=0.0, ball=False, only={"keeper"})
        K.strap(c, "THE GOALKEEPER'S HARDEST TEST", "FROM EACH PLACE SCHADE MIGHT HAVE HIT THE BALL NEXT, 0.1 TO 0.9 s AFTER THE LEG CONTACT",
                on(t, reach_at))
        x, y = 56.0, 690.0 - 54.0 * 4
        for words, colour, when in ((f"NEVER MORE THAN {worst:.1f} m", ACCENT, never),
                                    ("A HARD SHOT REACHES HIM IN ABOUT A QUARTER OF A SECOND", WHITE[0], quarter),
                                    ("1 m: ARMS OUT · 1.5 m: A STEP OR A SHORT DIVE (ASSUMED)", GOLD[0], move),
                                    ("NO PART OF THE GOAL MORE THAN 1.5 m FROM HIM", GOLD[0], nowhere)):
            K.chip(c, (x, y), words, colour=colour, show=on(t, when), anchor="lt")
            y += 54.0
        tiles(c, t)
        return c.finish()

    # ---- how each consideration reads
    obvious, seen = T.when("5.7", "but not an obvious one"), T.when("5.7", "Schade's own touch")

    def verdict(t):
        c, _ = K.scene(v_contact, s0, keep=True, fade=0.8)
        k = on(t, obvious)
        if k > 0.01:
            c.plate((960.0, 104.0), "A GOAL-SCORING OPPORTUNITY. NOT AN OBVIOUS ONE.", K.f_mid, fill=(*INK, int(255 * k)),
                    back=(*ACCENT, int(255 * k)), pad=(22, 12), anchor="mm", radius=8)
        K.chip(c, (960.0, 164.0), "SCHADE'S OWN TOUCH HAD SEEN TO THAT", colour=WHITE[0], show=on(t, seen), anchor="mt", solid=False)
        tiles(c, t)
        return c.finish()

    return [(begin, opening, 0.0), (four - 0.3, distance, 0.5), (starts[1] - 0.3, direction, 0.45), (starts[2] - 0.3, control, 0.45),
            (starts[3] - 0.3, defenders, 0.45), (reach_at - 0.3, reach, 0.5), (verdict_at - 0.3, verdict, 0.5)]
