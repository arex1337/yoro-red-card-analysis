"""Part 7, check my working: what is public and where, the league's panel, what to look for next time a ball runs
along the line under a high camera, and the question back to the viewer."""
from __future__ import annotations

from engine import Canvas, font
from lvs import cards
from lvs.cards import Side, side_view
from lvs.drawing import ACCENT, BAHN, BALL, DARK, INK, SOFT, YELLOW, on, tint
from lvs.stills import chip

PUBLIC = (("THE CAMERA FITS", "Where the main camera stood and pointed, frame by frame"),
          ("THE BALL", "Its position in every frame"),
          ("BOTH MEASUREMENTS", "With their code, and the method"))
SPOT = Side(edge_x=900.0, ground_y=700.0, scale=16.0)


def beats(cut):
    T, K = cut.T, cut.K
    cards.shared(cut)
    public = T.at("7.1")
    item_at = [T.when("7.1", "the camera fits"), T.when("7.1", "the ball's position"), T.when("7.1", "and both measurements")]
    link, mistake = T.when("7.1", "The link is in the description"), T.when("7.1", "If you find a mistake")
    panel, pinned = T.at("7.2"), T.when("7.2", "I will pin its verdict")
    next_time, beneath = T.at("7.3"), T.when("7.3", "look for the spot beneath it")
    paint, asked = T.when("7.3", "not the paint"), T.when("7.3", "Did you think")
    f_ask = font(BAHN, 120, "Bold Condensed")
    slope = 11.0 / K.shift

    def working(t):
        c = cut.dark()
        box = (180.0, 150.0, 1740.0, 870.0)
        show = on(t, public)
        if show <= 0.01:
            return c.finish()
        x0, y0, x1, y1 = box
        sheet = K.sheet(c, box)
        K.card(sheet, box, "EVERYTHING IS PUBLIC")
        for index, (head, words) in enumerate(PUBLIC):
            k = on(t, item_at[index])
            y = y0 + 160.0 + index * 120.0
            sheet.text((x0 + 40.0, y), head, K.f_big, tint((255, 255, 255), k), anchor="ls")
            sheet.text((x0 + 42.0, y + 44.0), words, K.f_body, tint(SOFT, k), anchor="ls")
        k = on(t, link)
        sheet.text((x0 + 40.0, y1 - 150.0), "THE LINK IS IN THE DESCRIPTION", K.f_mid, tint(ACCENT, k), anchor="ls")
        k = on(t, mistake)
        sheet.text((x0 + 42.0, y1 - 80.0), "Found a mistake? Tell me, and I will fix it.", K.f_bold, tint(SOFT, k), anchor="ls")
        c.stamp(sheet, show)
        return c.finish()

    def kmi(t):
        c = cut.dark()
        box = (240.0, 230.0, 1680.0, 790.0)
        show = on(t, panel)
        if show <= 0.01:
            return c.finish()
        x0, y0, x1, y1 = box
        sheet = K.sheet(c, box)
        K.card(sheet, box, "THE PREMIER LEAGUE'S KEY MATCH INCIDENTS PANEL")
        sheet.text((x0 + 40.0, y0 + 160.0), "IF IT RULES ON THIS GOAL:", K.f_big, tint((255, 255, 255), show), anchor="ls")
        k = on(t, pinned)
        sheet.text((x0 + 40.0, y0 + 250.0), "ITS VERDICT, PINNED UNDER THIS VIDEO", K.f_big, tint(ACCENT, k), anchor="ls")
        sheet.text((x0 + 42.0, y0 + 310.0), "Beside mine.", K.f_body, tint(SOFT, k), anchor="ls")
        c.stamp(sheet, show)
        return c.finish()

    def spot(t):
        c = Canvas(*K.size, background=DARK)
        S = SPOT
        side_view(K, c, S, (0.0, 0.0, float(K.size[0]), 1008.0), K.past, radius=11.0, sight=1.0, slope=slope,
                  landing=on(t, paint), seen_label="THE PAINT IT SEEMS TO SIT ON", words=0.6)
        k = on(t, beneath)
        if k > 0.01:
            under = S.to(K.past, 0.0)
            c.line([S.to(K.past, 11.0), under], fill=(*SOFT, int(200 * k)), width=2.0, round_caps=False)
            c.circle(under, 10.0, fill=(*BALL, int(255 * k)), outline=(*INK, int(255 * k)), width=2.0)
            chip(K, c, (under[0] + 16.0, under[1] + 40.0), "THE SPOT BENEATH IT", ACCENT, k, anchor="lt", face=K.f_label)
        K.strap(c, "NEXT TIME, UNDER A HIGH CAMERA", "LOOK FOR THE SPOT BENEATH THE BALL", on(t, next_time), xy=(56.0, 150.0))
        return c.finish()

    def end(t):
        c = cut.dark()
        q = on(t, asked - 0.2)
        c.text((960.0, 470.0), "DID YOU THINK", f_ask, (255, 255, 255, int(255 * q)), anchor="ms")
        c.text((960.0, 600.0), "THIS ONE WAS OUT?", f_ask, (*YELLOW, int(255 * q)), anchor="ms")
        return c.finish()

    return [(public - 0.3, working, 0.5), (panel - 0.3, kmi, 0.5), (next_time - 0.3, spot, 0.5), (asked - 0.3, end, 0.5)]
