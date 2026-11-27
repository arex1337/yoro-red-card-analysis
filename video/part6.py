"""Part 6, the verdict: three questions that are easily taken for one, what the appeal commission wrote and the
club's own measurement beside ours, a reading of Law 12's four considerations, and the two claims from part 1
against the numbers."""
from __future__ import annotations

import numpy as np

from engine import ramp
from kit import CARD, LAW_TILES, YELLOW, on, tint
from look_matchday import ACCENT, BALL, INK, MUTE, RED, SOFT, WHITE
from story import kmh

QUESTIONS = (("What would have happened?", "That is what I measured."),
             ("What could the referee judge?", "On the night, in real time."),
             ("Was it an obvious error?", "The question on appeal."))
DULL = (70, 78, 88)
# Not ours: how far short of the ball Manchester United's analysis put Isak "at best", in metres, as the commission's
# written reasons were reported on 26 November 2026 (METHOD.md has the reports). How it was measured is not public.
THEIRS = 1.8


def beats(film):
    T, K, L, S, tl = film.T, film.kit, film.look, film.story, film.tl
    race, foul, touch = S.race, S.foul, S.touch
    contact = K.state(foul)
    referee = np.array(S.scene["others_at_foul"]["referee"], dtype=float)
    apart = float(np.hypot(*(referee - contact.isak)))
    margin = race["cases"]["stride"]["margin"]["median"]

    begin = T.parts[6][0]
    careful = T.when("6.1", "Careful")
    one, likely = T.at("6.2"), T.when("6.2", "Most likely")
    two = T.at("6.3")
    look, behind, away, replays, asks = (T.when("6.3", phrase) for phrase in (
        "He had one look", "from 14 metres", "with the ball running", "He did not have", "And the Law asks"))
    three, later, reasons, heavy = (T.at("6.4"), T.when("6.4", "Two days later"), T.when("6.4", "said yes"),
                                    T.when("6.4", "Isak's touch"))
    theirs, untested, ours, opened = (T.at("6.5"), T.when("6.5", "The commission wrote"), T.when("6.5", "I got"),
                                      T.when("6.5", "And mine can"))
    mine = T.at("6.6")
    said = [T.when("6.6", phrase) for phrase in ("distance,", "direction and", "defenders all", "Control of the ball")]
    without = T.when("6.6", "And without control")
    wrong, right = T.at("6.7"), T.when("6.7", "but right about")
    thought, numbers = T.when("6.7", "The video assistant thought"), T.when("6.7", "By these numbers")

    def law_backdrop():
        return K.backdrop("law", lambda: K.scene(K.shot(film.law_view), contact, others=1.0)[0])

    def plate(c, box, words, colour, show):
        """The small verdict in a claim card's corner."""
        if show > 0.01:
            a = int(255 * show)
            c.plate((box[2] - 26, box[3] - 22), words, K.f_label, fill=(*INK, a), back=(*colour, a), pad=(14, 9), anchor="rb", radius=6)

    def tabs(c, current: int, show: float = 1.0):
        """The three questions across the top, the one being answered lit."""
        if show <= 0.01:
            return
        width, gap = 592.0, 16.0
        for index, (words, _) in enumerate(QUESTIONS):
            x0 = 56.0 + index * (width + gap)
            box = (x0, 36.0, x0 + width, 92.0)
            lit = index == current
            edge = ACCENT if lit else DULL
            sheet = K.sheet(c, box)
            L.panel(sheet, box, cut=14, corner="br")
            sheet.rect((x0, box[1], x0 + 6, box[3]), fill=(*edge, 255))
            sheet.text((x0 + 26, box[1] + 39), str(index + 1), K.f_num, (*edge, 255), anchor="ls")
            sheet.text((x0 + 60, box[1] + 38), words.upper(), K.f_row, (255, 255, 255, 255) if lit else (*MUTE, 255), anchor="ls")
            c.stamp(sheet, show)

    # ---- one question becomes three
    def questions(t):
        c = film.dark()
        a = int(255 * on(t, begin + 0.2, fade=0.4))
        c.text((92, 330), "WAS THE RED CARD WRONG?", K.f_head, (255, 255, 255, a), anchor="ls")
        b = int(255 * on(t, careful))
        c.spaced((98, 402), "THREE DIFFERENT QUESTIONS", K.f_label, (*ACCENT, b), tracking=7.0)
        for index, (words, note) in enumerate(QUESTIONS):
            show = on(t, careful + 0.5 + index * 0.45)
            if show <= 0.01:
                continue
            x0 = 96.0 + index * 584.0
            box = (x0, 470.0, x0 + 560.0, 790.0)
            sheet = K.sheet(c, box)
            L.panel(sheet, box, cut=20)
            sheet.rect((x0, box[1], box[2] - 20, box[1] + 5), fill=(*ACCENT, 255))
            sheet.text((x0 + 30, box[1] + 112), str(index + 1), K.f_head, (*ACCENT, 255), anchor="ls")
            y = K.lines(sheet, (x0 + 32, box[1] + 186), words.upper(), K.f_big, (255, 255, 255, 255), 500.0, 60.0)
            sheet.text((x0 + 34, box[3] - 32), note, K.f_note, (*MUTE, 255), anchor="ls")
            c.stamp(sheet, show)
        return c.finish()

    # ---- one: what would have happened
    def first(t):
        c, tops = film.result(1.0)
        tabs(c, 0)
        K.lower(c, "QUESTION 1 · WHAT I MEASURED", "Most likely, Lammens gets the ball", "Isak is close, but not close enough.",
                on(t, likely - 0.2))
        return c.finish()

    # ---- two: what the referee had to go on
    points = (("One look", "At full speed", look), ("From behind the play", f"{apart:.0f} m from the contact", behind),
              ("The ball going away", f"Away from him, at {kmh(contact.ball_speed)} km/h", away),
              ("One decision", f"Not {race['samples']:,} replays", replays))

    def point(c, index, heading, value, show):
        if show <= 0.01:
            return
        box = K.tile_box(index)
        x0, y0, x1, y1 = box
        sheet = K.sheet(c, box)
        L.panel(sheet, box, cut=18)
        sheet.rect((x0, y0, x1 - 18, y0 + 5), fill=(*ACCENT, 255))
        y = K.lines(sheet, (x0 + 26, y0 + 74), heading.upper(), K.f_mid, (255, 255, 255, 255), x1 - x0 - 48, 40.0)
        K.lines(sheet, (x0 + 26, y + 12), value, K.f_bold, (*ACCENT, 255), x1 - x0 - 48, 36.0)
        c.stamp(sheet, show)

    def second(t):
        k_from, k_away, k_law = on(t, behind), on(t, away), on(t, asks)

        def under(c, v):
            jobs = []
            if k_away > 0.01:
                K.path(c, v, tl.trail("ball", foul, touch), BALL, 3.2, 0.95 * k_away, upto=ramp(t, away, away + 1.2))
                jobs.append(L.arrow(c, v, contact.ball, L.ball_velocity(contact), BALL, f"{kmh(contact.ball_speed)} km/h", k_away))
            if k_from > 0.01:
                to = referee + (contact.isak - referee) * ramp(t, behind, behind + 0.7)
                jobs.append(L.measure(c, v, referee, to, WHITE[0], f"{apart:.0f} m", opacity=k_from, side=1.0))
            return jobs

        c, tops = K.scene(K.shot(film.law_view), contact, under=under, others=1.0, keep=True)
        top = tops["referee"]
        c.plate((top[0], top[1] - 12), "REFEREE", L.f_name, fill=(255, 255, 255, 255), back=(9, 13, 19, 215), pad=(11, 6), anchor="mb",
                radius=6)
        tabs(c, 1)
        for index, (heading, value, moment) in enumerate(points):
            point(c, index, heading, value, on(t, moment))
        K.chip(c, (56.0, 700.0), "AND LAW 12 ASKS HIM FOR LIKELIHOOD, NOT CERTAINTY", show=k_law, anchor="lm", face=K.f_mid)
        return c.finish()

    # ---- three: the appeal, and what the commission wrote
    dates = (("22 NOVEMBER", "YORO IS SENT OFF", "8th minute, at 0-0.", three + 0.4),
             ("24 NOVEMBER", "HIS SUSPENSION IS REMOVED", "By a commission, after an appeal.", later),
             ("26 NOVEMBER · THE REASONS", '"OBVIOUS ERROR"', "All three members agreed.", reasons))

    def third(t):
        c = law_backdrop()
        tabs(c, 2)
        box = (190.0, 230.0, 1730.0, 800.0)
        sheet = K.sheet(c, box)
        K.card(sheet, box, "QUESTION 3 · THE TEST ON APPEAL")
        sheet.text((box[0] + 32, box[1] + 138), "WAS IT AN OBVIOUS ERROR?", K.f_title, (255, 255, 255, 255), anchor="ls")
        xs = [box[0] + 110 + index * 500.0 for index in range(3)]
        y = box[1] + 270
        grown = [ramp(t, moment - 0.5, moment) for _, _, _, moment in dates]
        for a, b, k in ((xs[0], xs[1], grown[1]), (xs[1], xs[2], grown[2])):
            if k > 0.0:
                sheet.line([(a, y), (a + (b - a) * k, y)], fill=tint((255, 255, 255), 0.75), width=3.0, round_caps=False)
        for (when, what, note, moment), x in zip(dates, xs):
            k = on(t, moment)
            if k <= 0.01:
                continue
            sheet.circle((x, y), 15, fill=tint(ACCENT, k), outline=(*INK, 255), width=3.0)
            sheet.spaced((x - 14, y + 74), when, K.f_kicker, tint(ACCENT, k), tracking=3.5)
            end_y = K.lines(sheet, (x - 16, y + 138), what, K.f_big, tint((255, 255, 255), k), 440.0, 60.0)
            sheet.text((x - 14, end_y - 8), note, K.f_body, tint(SOFT, k), anchor="ls")
        c.stamp(sheet, on(t, three - 0.2))
        K.chip(c, (190.0, 856.0), "THE COMMISSION: ISAK HAD LOST CONTROL, AND THE GOALKEEPER WOULD HAVE GATHERED THE BALL FIRST",
               show=on(t, heavy), anchor="lm", face=K.f_label)
        return c.finish()

    # ---- two measurements of the same race: the club's, which the commission could not test, and this one
    gap = race["gap"]

    def tested(t):
        c = law_backdrop()
        tabs(c, 2)
        left, right_box = (110.0, 270.0, 930.0, 700.0), (990.0, 270.0, 1810.0, 700.0)
        K.claim(c, left, "MANCHESTER UNITED'S ANALYSIS FOR THE APPEAL", f"Isak, at best, {THEIRS:.1f} metres short of the ball",
                "The written reasons, as reported 26 November 2026", show=on(t, theirs - 0.1), verdict_colour=YELLOW,
                result="The commission: it had no way of testing this analysis, and viewed it with caution.",
                result_show=on(t, untested))
        K.claim(c, right_box, "THIS VIDEO · FROM THE TELEVISION PICTURES", f"Isak, most likely, {gap['median']:.1f} metres from the ball",
                f"95 runs in 100: {gap['low95']:.1f} to {gap['high95']:.1f} m", show=on(t, ours - 0.1),
                result="Public: the positions, the code and the method. Anyone can test it.", result_show=on(t, opened))
        plate(c, left, "NOT TESTED", YELLOW, on(t, untested + 0.9))
        plate(c, right_box, "OPEN TO TESTING", ACCENT, on(t, opened + 0.5))
        a = int(255 * on(t, ours + 0.6))
        c.text((114, 768), "Two measurements, made separately. How United's was made is not public, so they may not measure the same distance.",
               K.f_body, (*SOFT, a), anchor="ls")
        return c.finish()

    # ---- my reading of the four considerations
    def reading(t):
        c = law_backdrop()
        a = int(255 * on(t, mine - 0.1))
        c.spaced((58, 226), "THE FOUR CONSIDERATIONS OF LAW 12", K.f_label, (*ACCENT, a), tracking=5.0)
        c.text((54, 332), "MY READING", K.f_head, (255, 255, 255, a), anchor="ls")
        for index, heading in enumerate(LAW_TILES):
            x0 = K.tile_box(index)[0]
            box = (x0, 390.0, x0 + 434.0, 614.0)
            K.tile(c, box, str(index + 1), heading, show=on(t, mine + 0.2 + index * 0.1))
            k = on(t, said[index])
            if k <= 0.01:
                continue
            alpha = int(255 * k)
            if index < 3:
                c.rect((x0 + 26, box[3] - 66, x0 + 52, box[3] - 28), fill=(*CARD, alpha), outline=(255, 255, 255, alpha), width=1.6, radius=4)
                c.text((x0 + 68, box[3] - 36), "RED CARD", K.f_mid, (255, 255, 255, alpha), anchor="ls")
            else:
                c.plate((x0 + 26, box[3] - 28), "NO", K.f_mid, fill=(*INK, alpha), back=(*YELLOW, alpha), pad=(16, 7), anchor="lb", radius=6)
        k = on(t, without)
        if k > 0.01:
            box = (56.0, 674.0, 1406.0, 886.0)
            sheet = K.sheet(c, box)
            K.card(sheet, box, accent=YELLOW)
            sheet.rect((box[0] + 44, box[1] + 38, box[0] + 142, box[3] - 38), fill=(*YELLOW, 255), outline=(255, 255, 255, 255), width=3.0, radius=10)
            sheet.text((box[0] + 184, box[1] + 114), "WITHOUT CONTROL: A YELLOW CARD", K.f_title, (255, 255, 255, 255), anchor="ls")
            sheet.text((box[0] + 188, box[1] + 164), "For stopping a promising attack.", K.f_sub, (*SOFT, 255), anchor="ls")
            c.stamp(sheet, k)
        return c.finish()

    # ---- the two claims, tested
    def claims(t):
        c = law_backdrop()
        left, right_box = (110.0, 270.0, 930.0, 700.0), (990.0, 270.0, 1810.0, 700.0)
        turn = on(t, thought)
        K.claim(c, left, "CLAIM 1 · THE VIDEO ASSISTANT REFEREE", "Isak would probably get there first", "Reported by Sky Sports, 24 November 2026",
                verdict_colour=RED[2], result=f"By these numbers Lammens is first, by about a quarter of a second ({margin:.2f} s).",
                result_show=on(t, numbers), dim=1.0 - turn)
        K.claim(c, right_box, "CLAIM 2 · MANCHESTER UNITED'S MANAGER", "Isak saw his touch was too long, and stopped running",
                "ESPN, 23 November 2026", verdict_colour=YELLOW,
                result="He slowed from 34 to 31 km/h; he did not stop. But the ball was going to the goalkeeper.",
                result_show=on(t, wrong + 0.6), dim=0.7 * turn)
        plate(c, left, "TO BE TESTED", ACCENT, 1.0 - on(t, numbers - 0.3))
        plate(c, left, "PROBABLY NOT", RED[2], on(t, numbers + 0.9))
        plate(c, right_box, "TO BE TESTED", ACCENT, 1.0 - on(t, wrong + 0.3))
        plate(c, right_box, "HALF RIGHT", YELLOW, on(t, right + 0.4))
        return c.finish()

    return [(begin, questions, 0.5), (one - 0.3, first, 0.5), (two - 0.3, second, 0.5), (three - 0.3, third, 0.5),
            (theirs - 0.3, tested, 0.5), (mine - 0.4, reading, 0.5), (wrong - 0.4, claims, 0.5)]
