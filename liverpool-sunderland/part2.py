"""Part 2, why it looks on the line: the two ways a ball at the line fools the eye; the main camera's sight line
through the ball's centre, drawn across the line to true scale, landing 23 cm further in; the picture itself, where
the centre sits on the paint; ESPN's opposite point from straight above; and back to the two ways."""
from __future__ import annotations

from engine import Canvas, ramp
from lvs import cards, stills
from lvs.cards import Side, Top, dimension, side_view, top_view
from lvs.drawing import ACCENT, DARK, FURTHEST, INK, SOFT, THRESHOLD, YELLOW, on
from lvs.stills import TWO_BOX

WAYS = (("FROM HIGH UP", "Out, but looks on the line", YELLOW), ("FROM THE SIDE", "In, but can look out", ACCENT))
WAY_BOXES = ((150.0, 400.0, 930.0, 610.0), (990.0, 400.0, 1770.0, 610.0))
SECTION_BOX = (0.0, 0.0, 1920.0, 1008.0)
SECTION = Side(edge_x=900.0, ground_y=760.0, scale=18.0)
ESPN_TOP = Top(edge_x=860.0, mid_y=470.0, scale=18.0)
ESPN_CENTRE = 5.0                  # cm outside the line's outer edge: where ESPN's ball touches the grass


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    begin, fool = T.parts[2][0], T.when("2.1", "A ball at the line")
    high, up_there = T.at("2.2"), T.when("2.2", "looking down at a slant")
    eleven, further = T.when("2.2", "The ball's centre is 11"), T.when("2.2", "so in the picture")
    furthest, inside = T.at("2.3"), T.when("2.3", "In the picture, it sits 8")
    looks_like = T.when("2.3", "From up there, a ball wholly out")
    espn, touches, curve = T.at("2.4"), T.when("2.4", "From directly above"), T.when("2.4", "because its curve")
    looks_out = T.when("2.4", "That ball looks out")
    here = T.at("2.5")
    slope = 11.0 / K.shift                # the camera's rise over its run across the line, through the ball's centre

    def ways(lit_first: bool):
        def draw(t):
            c = cut.dark()
            c.spaced((960.0, 330.0), "A BALL AT THE LINE CAN FOOL YOU IN TWO WAYS", K.f_kicker, (*SOFT, int(255 * on(t, begin))),
                     tracking=4.0, anchor="m")
            for index, ((kicker, words, colour), box) in enumerate(zip(WAYS, WAY_BOXES)):
                show = on(t, here if lit_first else fool + 0.5 * index)
                if lit_first and index == 1:
                    show *= 0.45
                cards.card(K, c, box, kicker, words, show=show, accent=colour, plate="HERE" if index == 0 else None,
                           plate_colour=YELLOW, plate_show=on(t, here + 0.4) if lit_first else 0.0)
            return c.finish()
        draw.__name__ = "here" if lit_first else "ways"
        return draw

    def section(t):
        c = Canvas(*K.size, background=DARK)
        S = SECTION
        label = "WHERE THE PICTURE PUTS THE CENTRE"
        if t >= inside - 0.2:
            label = f"{-K.seen:.0f} CM INSIDE THE EDGE, ON THE PAINT"
        side_view(K, c, S, SECTION_BOX, K.past, radius=11.0, sight=ramp(t, high + 0.3, up_there + 0.8), slope=slope,
                  camera_label="THE MAIN CAMERA: 15 M UP, 31 M BACK", landing=on(t, further), seen_label=label,
                  measure=on(t, furthest + 0.4), under_label=f"{K.past:.1f} CM OUT", shift=on(t, further + 0.8))
        k = on(t, eleven)
        if k > 0.01:                      # the centre's height above the grass
            x = S.to(K.past + 11.0 + 4.0)[0]
            dimension(c, (x, S.to(0, 0.0)[1]), (x, S.to(0, 11.0)[1]), "11 CM", SOFT, K.f_label, k, side=-1.0, lift=60.0,
                      ticks=12.0)
        K.strap(c, "ACROSS THE LINE, FROM THE SIDE", "THE BALL AT FRAME 379, TO TRUE SCALE", on(t, high - 0.1),
                xy=(56.0, 150.0))
        return c.finish()

    def picture(t):
        c = Canvas(*K.size, background=DARK)
        to = stills.two(K, c, False, box=TWO_BOX, edge=on(t, looks_like - 0.2), rule=0.0, outline=0.0, words=0.0)
        centre = to(K.balls[FURTHEST]["px"])
        k = on(t, looks_like)
        if k > 0.01:
            c.circle(centre, 9.0, fill=(*YELLOW, int(255 * k)), outline=(*INK, int(255 * k)), width=2.0)
            stills.chip(K, c, (centre[0] - 40.0, centre[1] - 150.0), "IN THE PICTURE, THE CENTRE SITS ON THE PAINT",
                        YELLOW, k, anchor="rb", face=K.f_label)
            stills.note(K, c, (TWO_BOX[0] + 24.0, TWO_BOX[1] + 30.0), "WHOLLY OUT, IT LOOKS ON THE LINE", on(t, looks_like + 1.0),
                        anchor="lt")
        return c.finish()

    def overhang(t):
        c = cut.dark()
        top_view(K, c, ESPN_TOP, SECTION_BOX, ESPN_CENTRE, edge=on(t, espn + 0.3), gap=on(t, curve),
                 gap_label="ITS CURVE: 6 CM OVER THE PAINT", verdict="IN", verdict_show=on(t, curve + 0.6))
        k = on(t, touches)
        if k > 0.01:
            centre = ESPN_TOP.to(ESPN_CENTRE)         # beside the ball, level with the cross where it touches
            stills.chip(K, c, (centre[0] + THRESHOLD * ESPN_TOP.scale + 28.0, centre[1]),
                        "TOUCHES THE GRASS 5 CM OUTSIDE THE LINE", YELLOW, k, anchor="lm", face=K.f_label)
        K.strap(c, "ESPN'S POINT, FROM STRAIGHT ABOVE", "TO TRUE SCALE", on(t, espn), xy=(56.0, 150.0))
        K.lower(c, "ESPN'S VAR REVIEW", "Looks out, is in", "Its curve hangs over the paint.", on(t, looks_out), accent=ACCENT)
        return c.finish()

    return [(begin, ways(False), 0.45), (high - 0.25, section, 0.5), (looks_like - 0.25, picture, 0.45),
            (espn - 0.25, overhang, 0.45), (here - 0.25, ways(True), 0.45)]
