"""Part 4, September and now: two dated publications, then the core decision's 40 pages as the league published them on
29 September, with their 197 black boxes on 22 pages; the league's line that the majority is now unredacted; then the
boxes lift one by one, as measured in the December file, until only the three signatures on p. 40 are black. Last,
what came back, by kind."""
from __future__ import annotations

from engine import font
from cpf.cards import chip, clamp, pages
from crd.drawing import ACCENT, BAHN, MUTE, PLAIN, SOFT, on
from crd.sheets import sheet

W, PITCH, X0 = 80.0, 88.0, 84.0
ROWS = (240.0, 380.0)
LEAGUE = "‘the majority of redacted material from the previously published Core Decision has now been unredacted’"
KINDS = ("SPONSORS' NAMES", "SEASONS", "FEES", "MOST OF SEVERAL PARAGRAPHS")


def beats(cut):
    T, K, D = cut.T, cut.K, cut.D
    version, september = T.at("4.1"), T.when("4.1", "In September, the league published")
    forty, boxes_at = T.when("4.1", "its first 40 pages"), T.when("4.1", "with 197 black boxes")
    majority = T.when("4.1", "The league says the majority")
    measured, apart = T.at("4.2"), T.when("4.2", "apart from three signatures")
    kinds = (T.when("4.2", "The sponsors"), T.when("4.2", "seasons, fees"), T.when("4.2", "fees, most"),
             T.when("4.2", "most of several paragraphs"))
    plain = T.when("4.2", "all back in plain view")
    f_quote = font(BAHN, 40, "SemiBold")
    f_date = font(BAHN, 44, "Bold SemiCondensed")
    assert D.september_boxes == 197 and D.september_pages == 22 and D.core_now == [(40, 3)]

    rects = []
    for index, page in enumerate(D.september):
        row, col = divmod(index, 20)
        x, y = X0 + col * PITCH, ROWS[row]
        rects.append((x, y, x + W, y + W * page.height / page.width))
    # September's boxes in reading order; p. 40's one block last, over the three signatures that stay black
    order = [(page.number, box) for page in D.september if page.number != 40 for box in page.boxes]
    order += [(40, box) for box in D.september[39].boxes]
    lift_end = apart - 0.2
    lifts = {(n, box): measured + 0.2 + (lift_end - measured - 0.2) * index / (len(order) - 1)
             for index, (n, box) in enumerate(order)}
    signatures = D.page(40).boxes

    def dated(c, x, date, words, count, k, bright):
        if k <= 0.01:
            return
        colour = tuple(int(v * (0.45 + 0.55 * bright)) for v in PLAIN)
        pages(c, (x + 34.0, 128.0), 70.0, colour, k, count=3)
        c.text((x + 92.0, 124.0), date, f_date, (*colour, int(255 * k)), anchor="ls")
        c.text((x + 92.0, 166.0), words, K.f_label, (*tuple(int(v * (0.45 + 0.55 * bright)) for v in SOFT), int(255 * k)),
               anchor="ls")

    def versions(t):
        c = cut.dark()
        k = on(t, version - 0.3, None, 0.4)
        now = on(t, measured, None, 0.5)
        dated(c, 84.0, "29 SEPTEMBER 2026", "THE CORE DECISION · 40 PAGES", 3, k, 1.0 - 0.6 * now)
        dated(c, 980.0, "6 DECEMBER 2026", "THE FULL DECISION · 958 PAGES", 3, k, 0.4 + 0.6 * now)
        drop = [clamp((t - boxes_at - 0.6 * index / 39) / 0.25) for index in range(40)]
        for index, page in enumerate(D.september):
            shown = clamp((t - forty - 0.02 * index) / 0.3)
            if shown <= 0.01:
                continue
            rect = rects[index]
            sheet(c, rect, page, k=shown)
            s = (rect[2] - rect[0]) / page.width
            if page.number == 40:
                for bx, by, bw, bh in signatures:
                    c.rect((rect[0] + bx * s, rect[1] + by * s, rect[0] + (bx + bw) * s, rect[1] + (by + bh) * s),
                           fill=(7, 8, 10, int(255 * shown * drop[index])))
            for box in page.boxes:
                a = drop[index] * (1.0 - clamp((t - lifts[(page.number, box)]) / 0.15)) * shown
                if a > 0.004:
                    bx, by, bw, bh = box
                    c.rect((rect[0] + bx * s, rect[1] + by * s, rect[0] + (bx + bw) * s + 0.4, rect[1] + (by + bh) * s + 0.4),
                           fill=(7, 8, 10, int(255 * a)))
        for index, words, y in ((0, "P. 1", rects[0][1] - 12.0), (39, "P. 40", rects[39][3] + 30.0)):
            c.text(((rects[index][0] + rects[index][2]) / 2, y), words, K.f_small, (*MUTE, int(255 * clamp((t - forty) / 0.4))),
                   anchor="ms")
        # the core's last page, and the signatures that stay black
        g = on(t, apart, None, 0.4)
        if g > 0.01:
            x0, y0, x1, y1 = rects[39]
            c.rect((x0 - 4.0, y0 - 4.0, x1 + 4.0, y1 + 4.0), outline=(*ACCENT, int(255 * g)), width=2.5)
            c.text((x1, y1 + 60.0), "THE SIGNATURES", K.f_label, (*ACCENT, int(255 * g)), anchor="rs")
        # the counts
        a = on(t, boxes_at + 0.4, None, 0.4)
        if a > 0.01:
            c.text((84.0, 600.0), f"29 SEPTEMBER: {D.september_boxes} BLACK BOXES ON {D.september_pages} OF 40 PAGES", K.f_mid,
                   (*tuple(int(v * (1.0 - 0.5 * now)) for v in (255, 255, 255)), int(255 * a)), anchor="ls")
        if g > 0.01:
            c.text((84.0, 648.0), f"6 DECEMBER: {len(signatures)} BLACK BOXES, ALL ON P. 40", K.f_mid, (255, 255, 255, int(255 * g)),
                   anchor="ls")
        # the league's line, plain
        n = on(t, majority, measured + 0.4, 0.4)
        if n > 0.01:
            box = (300.0, 690.0, 1620.0, 890.0)
            layer = K.sheet(c, box)
            K.card(layer, box, "THE PREMIER LEAGUE · 6 DECEMBER 2026", accent=PLAIN)
            K.lines(layer, (box[0] + 36.0, box[1] + 112.0), LEAGUE, f_quote, (*PLAIN, 255), box[2] - box[0] - 80.0, 50.0)
            c.stamp(layer, n)
        # what came back, by kind
        b = on(t, kinds[0] - 0.1, None, 0.4)
        if b > 0.01:
            c.spaced((84.0, 742.0), "BACK IN PLAIN VIEW", K.f_kicker, (*SOFT, int(255 * on(t, plain, None, 0.4))), tracking=3.0)
            x = 84.0
            for words, at in zip(KINDS, kinds):
                shown = on(t, at - 0.05, None, 0.3)
                right = chip(K, c, (x, 800.0), words, SOFT, shown, anchor="lm", face=K.f_bold, solid=False)
                x = (right[2] if right else x + K.f_bold.getlength(words) / 2 + 26.0) + 22.0
        return c.finish()

    return [(version - 0.3, versions, 0.5)]
