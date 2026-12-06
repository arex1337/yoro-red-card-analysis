"""The Short: why the opener's ball looked on the line and how far out it was, upright (1080 x 1920), with no
broadcast or club picture in it.

Frame 379 is our drawing through the fitted camera, cut to the play around the ball; then the sight line across the
line from the side and the ball from straight above, both to true scale, as in the long video. What matters keeps
clear of what the Shorts player lays over a video: the top 220 pixels, the bottom 360, and the buttons down the
right-hand side of the lower half."""
from __future__ import annotations

from engine import Canvas, font, wrap
from lvs import cards
from lvs.cards import Side, Top, side_view, top_view
from lvs.drawing import ACCENT, BAHN, DARK, FURTHEST, MUTE, SOFT, YELLOW, Drawing, on, tint
from lvs.stills import chip

LEFT, RIGHT, HEAD = 40.0, 1040.0, 240.0
PIC_BOX = (40.0, 700.0, 1040.0, 1500.0)           # frame 379, drawn, cut to the play around the ball
PIC_CROP = (1100.0, 400.0, 1900.0, 1040.0)
VIEW_BOX = (0.0, 640.0, 1080.0, 1520.0)
SIDE = Side(edge_x=380.0, ground_y=1180.0, scale=13.0)          # the 11 cm figure clear of the buttons
TOP = Top(edge_x=330.0, mid_y=1060.0, scale=17.0)


def beats(cut):
    T, K = cut.T, cut.K
    # words at a size a phone shows, as in the first two Shorts
    K.f_kicker, K.f_label, K.f_small = font(BAHN, 30, "SemiBold"), font(BAHN, 34, "SemiBold"), font(BAHN, 27, "SemiBold")
    K.f_row = font(BAHN, 32, "SemiBold SemiCondensed")
    f_kicker, f_head = font(BAHN, 32, "SemiBold"), font(BAHN, 100, "Bold Condensed")
    f_mid, f_title = font(BAHN, 48, "Bold SemiCondensed"), font(BAHN, 112, "Bold Condensed")
    wide = Drawing(footage=False)               # draws the frame at the broadcast's own size, to be cut to fit
    wide.look.f_name, wide.look.f_shirt, wide.look.tag_scale = font(BAHN, 28, "SemiBold Condensed"), font(BAHN, 28, "Bold Condensed"), 28 / 22
    drawn = {}

    begin, was = T.parts[1][0], T.when("1.1", "It was 4 to 5")
    opener, checked = T.at("1.2"), T.when("1.2", "The video assistant referee checked")
    rule, high = T.at("1.3"), T.when("1.3", "But this camera is high")
    eleven, further = T.when("1.3", "The ball's centre is 11"), T.when("1.3", "so in the picture")
    measured, biggest = T.at("1.4"), T.when("1.4", "Even the biggest legal ball")
    out, second = T.when("1.4", "So the whole ball was out"), T.when("1.4", "A second camera says 5")
    full = T.at("1.5")
    slope = 11.0 / K.shift

    def headline(c, *items):
        """The panel at the top: a small heading and one or two lines in capitals. Each item is a heading, its lines
        and how strongly it shows, so that one headline can take over from another on the same panel."""
        items = [item for item in items if item[2] > 0.01]
        if not items:
            return
        total = sum(k for _, _, k in items)
        box = (LEFT, HEAD, RIGHT, HEAD + sum((90.0 + 100.0 * len(rows)) * k for _, rows, k in items) / total)
        sheet = K.sheet(c, box)
        K.card(sheet, box, cut=26.0)
        for kicker, rows, k in items:
            sheet.spaced((box[0] + 36, box[1] + 58), kicker, f_kicker, tint(ACCENT, k), tracking=3.0)
            for index, row in enumerate(rows):
                sheet.text((box[0] + 33, box[1] + 156 + 100 * index), row, f_head, tint((255, 255, 255), k), anchor="ls")
        c.stamp(sheet, max(k for _, _, k in items))

    def swap(t, at: float) -> tuple[float, float]:
        """How strongly the headline before `at` and the one after it show."""
        k = on(t, at - 0.15, None, 0.3)
        return 1.0 - k, k

    # ---- 1: it looks on the line
    def hook(t):
        c = Canvas(*K.size, background=DARK)
        if "image" not in drawn:
            drawn["image"] = wide.traced(FURTHEST).image
        to = K.inset(c, FURTHEST, PIC_BOX, crop=PIC_CROP, image=drawn["image"], words="OUR DRAWING OF FRAME 379")
        ball = to(wide.view(FURTHEST).to(wide.ball(FURTHEST)))
        a, b = swap(t, was)
        headline(c, ("LIVERPOOL v SUNDERLAND", ("IT LOOKS ON", "THE LINE"), a), ("MEASURED FRAME BY FRAME", ("IT WAS OUT", "BY 4 TO 5 CM"), b))
        k = on(t, begin + 0.4, was + 0.2)
        chip(K, c, (ball[0] - 30.0, ball[1] + 60.0), "IN?", YELLOW, k, anchor="rt", face=f_mid)
        chip(K, c, (LEFT + 20.0, PIC_BOX[1] - 36.0), "THE OPENER · 2 DECEMBER 2026", ACCENT, on(t, opener), anchor="lb",
             face=K.f_label)
        chip(K, c, (LEFT + 20.0, PIC_BOX[3] + 36.0), "THE VAR CHECKED: THE GOAL STOOD", YELLOW, on(t, checked), anchor="lt",
             face=K.f_label)
        return c.finish()

    # ---- 2: why: a high camera
    def sight(t):
        c = Canvas(*K.size, background=DARK)
        side_view(K, c, SIDE, VIEW_BOX, K.past, radius=11.0, sight=on(t, high + 0.2, None, 1.6), slope=slope,
                  camera_label="THE CAMERA: 15 M UP", landing=on(t, further), seen_label="WHERE IT LOOKS",
                  shift=on(t, further + 0.6), words=on(t, rule))
        k = on(t, eleven)
        if k > 0.01:
            x = SIDE.to(K.past + 11.0 + 5.0)[0]
            cards.dimension(c, (x, SIDE.to(0, 0.0)[1]), (x, SIDE.to(0, 11.0)[1]), "11 CM", SOFT, K.f_label, k, side=-1.0,
                            lift=58.0, ticks=12.0)
        a, b = swap(t, high)
        headline(c, ("FOR THE BALL TO BE OUT", ("THE WHOLE BALL", "OVER THE LINE"), a), ("WHY IT LOOKS IN", ("A HIGH CAMERA",), b))
        return c.finish()

    # ---- 3: how far out, from straight above
    def above(t):
        c = Canvas(*K.size, background=DARK)
        top_view(K, c, TOP, VIEW_BOX, K.past, edge=on(t, measured), rule=on(t, biggest + 0.4), radius=on(t, biggest),
                 gap=on(t, out), gap_label="4.2 CM", verdict="OUT", verdict_show=on(t, out), rule_left=True)
        a, b = swap(t, out)
        headline(c, ("MEASURED FRAME BY FRAME", (f"{K.past:.1f} CM PAST", "THE LINE"), a), ("THE WHOLE BALL OUT", ("BY ABOUT 4 CM",), b))
        chip(K, c, (LEFT + 20.0, VIEW_BOX[3] - 52.0), "A SECOND CAMERA: ABOUT 5 CM", ACCENT, on(t, second), anchor="lt",
             face=K.f_label)                     # inside the drawing: the bottom 360 pixels belong to the player
        return c.finish()

    # ---- 4: what the long video adds. Not its title: the Short has the draft's first title, and the long video's
    # own comes out of YouTube's test of three (thumbnail.py)
    rows = ("BOTH CAMERAS,", "FRAME BY FRAME")
    lines = wrap("HOW SURE, AND WHAT THE LAW SAYS", f_mid, RIGHT - LEFT - 80)

    def end(t):
        c = cards_dark()
        k = on(t, full - 0.1)
        c.spaced((540.0, 560.0), "THE FULL WORKING, IN THE LONG VIDEO", f_kicker, (*ACCENT, int(255 * k)), tracking=3.0, anchor="m")
        y = 720.0
        for row in rows:
            c.text((540.0, y), row, f_title, (255, 255, 255, int(255 * k)), anchor="ms")
            y += 120.0
        for line in lines:
            c.text((540.0, y + 10.0), line, f_mid, (*YELLOW, int(255 * k)), anchor="ms")
            y += 62.0
        c.text((540.0, y + 60.0), "Liverpool v Sunderland · 2 December 2026", K.f_sub, (*MUTE, int(255 * k)), anchor="ms")
        return c.finish()

    def cards_dark() -> Canvas:
        return Canvas(*K.size, background=DARK)

    return [(begin, hook, 0.0), (rule - 0.25, sight, 0.45), (measured - 0.25, above, 0.45), (full - 0.25, end, 0.45)]
