"""How sure is proven? in look A: what every picture of the film shares.

  Look     look A (video/look_matchday.py) without a pitch or a story: its panels and its type;
  Drawing  the first film's kit (video/kit.py) for a film of words, dials and tables: every picture is drawn, none
           holds a broadcast or club picture, and a review cut carries the narration as captions.

The figures are the Commission's decision of December 2026, each with its page in the PDF (958 pages; "core" is the
decision before its appendices):
  - each season's recorded sponsorship from the five Abu Dhabi sponsors, and the part the Commission found the
    company that owned the club paid (core, para 72 and fn 8, pp. 19-20);
  - the seasons each sponsor's agreements covered (Appendix 4, pp. 82-109), all of them inside the scheme the
    Commission found except Etihad's and Etisalat's first agreements (core, paras 58, 60 and 71, pp. 15 and 19);
  - what CAS decided in 2020, season by season, as the decision records it (Appendix 12, para 10, pp. 329-330).
The gauges, ladders, tables and cards that draw them are in cards.py; the parts are partN.py, the Short vertical.py.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from engine import H, W, Canvas, font, vignette, wrap
from kit import FLOOR, Kit, on, tint  # noqa: F401
from look_matchday import ACCENT, BAHN, GLASS, INK, MUTE, SOFT, Matchday  # noqa: F401

YELLOW = (255, 212, 58)
DARK = (5, 8, 12)
VIOLET = (178, 156, 255)    # the Court of Arbitration for Sport, 2020 (no club's colour)
AMBER = (255, 178, 32)      # the Premier League's Commission, 2026
GREY = (124, 132, 142)
DIM = (62, 70, 80)
# The working title, the first of the three to test (SCRIPT.md, "Titles to test"): the long video's title card and
# the Short's end card show it, so a change of title is made here and nowhere else.
TITLE = ("How sure is proven?", "Man City's two verdicts, explained")

SEASONS = ("2009-10", "2010-11", "2011-12", "2012-13", "2013-14", "2014-15", "2015-16", "2016-17", "2017-18")
# core, fn 8 (p. 20), in millions of pounds: each season's recorded sponsorship from the five sponsors, and the part
# the Commission found was paid by ADUG, the company that owned the club
RECORDED = (27.0, 41.25, 86.75, 121.75, 127.5, 123.2, 136.17, 140.59, 145.73)
TAGGED = (22.5, 28.5, 70.75, 105.75, 111.5, 107.2, 120.17, 129.59, 134.73)
assert abs(sum(TAGGED) - 830.69) < 0.005 and abs(sum(RECORDED) - 949.94) < 0.005   # core, para 72 (p. 19)

SPONSORS = ("ETIHAD", "ETISALAT", "AABAR", "ADTA", "ARABTEC")
# Appendix 4: the seasons (places in SEASONS) the agreements inside the scheme covered
SCHEME = {
    "ETIHAD": range(0, 9),     # Etihad 2 restated the first agreement from 2009-10 (p. 83); Etihad 3 to 6 run past 2018
    "ETISALAT": range(2, 9),   # Etisalat 2 and 3 from 1 February 2012 (pp. 93-94), Etisalat 4 from June 2016 (p. 95)
    "AABAR": range(0, 9),      # Aabar 1, backdated to 1 December 2009 (p. 97), to Aabar 5 (p. 101)
    "ADTA": range(0, 9),       # ADTA 1, backdated to 1 December 2009 (p. 103), to ADTA 5 (p. 107)
    "ARABTEC": range(5, 8),    # Arabtec 1, 2014-15 to 2016-17 (p. 109)
}
# Appendix 4: seasons under the two first agreements, which the league accepted as fair (pp. 82 and 92)
FIRST = {"ETISALAT": range(0, 2)}
# Appendix 12, para 10(a): what CAS decided. Out of time: Etisalat 2011-12 and 2012-13, Etihad 2012-13. Not proven to
# its standard: Etihad 2013-14 and 2015-16.
CAS_OUT = (("ETISALAT", 2), ("ETISALAT", 3), ("ETIHAD", 3))
CAS_NOT = (("ETIHAD", 4), ("ETIHAD", 6))
CAS_SEASONS = range(2, 7)       # the columns the 2020 table shows: 2011-12 to 2015-16


class Look(Matchday):
    """Look A's panels and type, without a pitch or a story."""

    def __init__(self, size=(W, H)):
        self.shade = vignette(size[0] * 2, size[1] * 2, strength=0.55, inner=0.25)
        self.f_tag = font(BAHN, 19, "SemiBold")
        self.f_name = font(BAHN, 22, "SemiBold Condensed")
        self.f_value = font(BAHN, 30, "Bold SemiCondensed")
        self.f_small = font(BAHN, 17, "SemiBold")
        self.f_kicker = font(BAHN, 22, "SemiBold")
        self.f_title = font(BAHN, 72, "Bold Condensed")
        self.f_sub = font(BAHN, 30, "SemiLight")
        self.tag_scale = 1.0


class Drawing(Kit):
    """The first video's kit for a film drawn from words and figures alone."""

    def __init__(self, size=(W, H)):
        self.look = Look(size)
        self.size = tuple(size)
        self.footage = False
        self._grounds, self._pictures, self._insets, self._backdrops = {}, {}, {}, {}
        self._ground = None
        self.f_kicker = font(BAHN, 22, "SemiBold")
        self.f_title = font(BAHN, 72, "Bold Condensed")
        self.f_sub = font(BAHN, 30, "SemiLight")
        self.f_head = font(BAHN, 104, "Bold Condensed")
        self.f_huge = font(BAHN, 168, "Bold Condensed")
        self.f_big = font(BAHN, 58, "Bold Condensed")
        self.f_mid = font(BAHN, 38, "Bold SemiCondensed")
        self.f_body = font(BAHN, 31, "Regular")
        self.f_bold = font(BAHN, 31, "SemiBold")
        self.f_label = font(BAHN, 24, "SemiBold")
        self.f_note = font(BAHN, 22, "Regular")
        self.f_axis = font(BAHN, 22, "SemiBold SemiCondensed")
        self.f_small = font(BAHN, 20, "SemiBold")
        self.f_row = font(BAHN, 24, "SemiBold SemiCondensed")
        self.f_num = font(BAHN, 31, "Bold SemiCondensed")
        self.f_clock = font(BAHN, 58, "Bold Condensed")
        self.f_caption = font("seguisb.ttf", 27)

    def dark(self) -> Canvas:
        """The film's ground: a deep blue-black, a little lighter high in the middle, with a faint ruled grid."""
        if self._ground is None:
            w, h = self.size[0] * 2, self.size[1] * 2
            y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
            x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
            glow = np.exp(-(((x - 0.5) * w / h) ** 2 + (y - 0.34) ** 2) / 0.22)
            base = np.array(DARK, dtype=np.float32)
            top = np.array((16, 22, 32), dtype=np.float32)
            picture = base + (top - base) * (0.35 * (1.0 - y) + 0.65 * glow)[..., None]
            step = 2 * 64
            ruled = np.zeros((h, w), dtype=bool)
            ruled[::step, :] = True
            ruled[:, ::step] = True
            picture[ruled] += 5.0
            image = Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8), "RGB")
            self._ground = Image.fromarray((np.asarray(image, dtype=np.float32) *
                                            np.asarray(self.look.shade, dtype=np.float32) / 255.0).astype(np.uint8))
        return Canvas(*self.size, image=self._ground.copy())

    # ---- the narration as captions, for a review cut without sound
    def caption(self, frame: np.ndarray, sentence: str | None) -> np.ndarray:
        strip = Canvas(self.size[0], int(self.size[1] - FLOOR * self.size[1] / H), background=DARK)
        if sentence:
            rows = wrap(sentence, self.f_caption, self.size[0] - 160)
            y = strip.h / 2 - (len(rows) - 1) * 17
            for row in rows:
                strip.text((self.size[0] / 2, y), row, self.f_caption, (238, 242, 246), anchor="mm")
                y += 34
        out = frame.copy()
        out[out.shape[0] - strip.h:] = strip.finish()
        return out


def money(value: float) -> str:
    """Millions of pounds as the decision gives them: £830.69m, £27m."""
    return f"£{value:g}m"


def season_short(index: int) -> str:
    """2009-10 as 09-10, for a narrow column."""
    return SEASONS[index][2:]


__all__ = ["ACCENT", "AMBER", "BAHN", "DARK", "DIM", "GLASS", "GREY", "INK", "MUTE", "SOFT", "VIOLET", "YELLOW", "TITLE",
           "SEASONS", "RECORDED", "TAGGED", "SPONSORS", "SCHEME", "FIRST", "CAS_OUT", "CAS_NOT", "CAS_SEASONS", "Drawing",
           "on", "tint", "money", "season_short"]
