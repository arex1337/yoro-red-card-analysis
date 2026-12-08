"""Part 6, redaction inside the case: not the published decision but the evidence, as the decision tells it. Six cards
in order, each with its page: the 2020 order for complete and unredacted copies; City's privilege claim; the 54
documents the league disputed; the jointly appointed adjudicator; the finding, in amber, that City's position was
justified but for a small number of redactions; and, from the side, City's own challenge to the league's withholding
and redaction of documents."""
from __future__ import annotations

from engine import ease, font
from cpf.cards import clamp
from crd.drawing import AMBER, BAHN, MUTE, SOFT, on

COLUMNS = (60.0, 670.0, 1280.0)
ROWS = (230.0, 560.0)
CARD_W, CARD_H = 580.0, 290.0
CARDS = (
    ("NOVEMBER 2020 · A TRIBUNAL'S ORDER", "City to hand over ‘complete and unredacted copies’ of its disclosable documents",
     "App 33, para 85, p. 871; the order, p. 345", SOFT),
    ("CITY", "‘a significant number’ withheld or redacted: ‘Legal advice privilege applies’", "App 33, para 86, p. 871", SOFT),
    ("THE LEAGUE", "54 documents without ‘sufficient explanation’", "App 33, para 87, p. 872", SOFT),
    ("EARLY 2024", "An ‘independent privilege adjudicator’, jointly appointed", "App 33, para 88, p. 872", SOFT),
    ("THE ADJUDICATOR", "City's position ‘justified’, ‘save for a small number of redactions’", "App 33, para 89, p. 872",
     AMBER),
    ("NOVEMBER 2023 · THE OTHER WAY", "City challenges the league's ‘withholding and redaction of certain documents’",
     "App 35, p. 908", SOFT),
)


def beats(cut):
    T, K = cut.T, cut.K
    kind = T.at("6.1")
    times = (T.when("6.1", "In 2020, a tribunal"), T.when("6.1", "A significant number came back"),
             T.when("6.1", "The league disputed 54"), T.at("6.2"), T.when("6.2", "who found City's position justified"),
             T.when("6.3", "In November 2023, City challenged"))
    both = T.at("6.3")
    f_words = font(BAHN, 36, "SemiBold")

    def one(c, index, k):
        if k <= 0.01:
            return
        kicker, words, source, colour = CARDS[index]
        row, col = divmod(index, 3)
        x0, y0 = COLUMNS[col], ROWS[row]
        if index == len(CARDS) - 1:
            x0 += 240.0 * (1.0 - ease(k))
        box = (x0, y0, x0 + CARD_W, y0 + CARD_H)
        layer = K.sheet(c, box)
        K.card(layer, box, kicker, accent=AMBER if colour == AMBER else SOFT)
        K.lines(layer, (box[0] + 34.0, box[1] + 110.0), words, f_words, (*colour, 255), CARD_W - 70.0, 46.0)
        layer.text((box[0] + 36.0, box[3] - 24.0), source, K.f_note, (*MUTE, 255), anchor="ls")
        c.stamp(layer, clamp(k))

    def evidence(t):
        c = cut.dark()
        k = on(t, kind - 0.3, None, 0.4)
        c.spaced((60.0, 110.0), "REDACTION INSIDE THE CASE", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        c.text((60.0, 180.0), "IN THE EVIDENCE, NOT THE PUBLISHED DECISION", K.f_big, (255, 255, 255, int(255 * k)), anchor="ls")
        for index, at in enumerate(times):
            one(c, index, on(t, at - 0.1, None, 0.4 if index < len(CARDS) - 1 else 0.6))
        w = on(t, both, None, 0.4)
        if w > 0.01:
            c.text((1860.0, 180.0), "AND BOTH WAYS", K.f_mid, (*SOFT, int(255 * w)), anchor="rs")
        return c.finish()

    return [(kind - 0.3, evidence, 0.5)]
