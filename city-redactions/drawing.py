"""What's still blacked out? in look A: what this film's pictures share beyond the fourth film's look.

The type, the ground, the captions and the cards are the fourth film's (`city-proof/drawing.py` and `cards.py`, loaded
as `cpf`), and its amber stays the Commission's colour: the decision's own words and dates. The league's words and
dates are plain; the rules have look A's accent. The pages themselves are drawn by sheets.py.
"""
from __future__ import annotations

from cpf.drawing import ACCENT, AMBER, BAHN, DARK, DIM, GREY, INK, MUTE, SOFT, Drawing, on, tint  # noqa: F401

# The working title. The long video's title card shows it, so a change of title is made here and nowhere else. The
# titles tested on YouTube are in thumbnail.py; the Short's last card names none, so it holds whichever wins.
TITLE = ("What's still blacked out?", "The Man City decision: we counted every box")
PLAIN = (226, 231, 237)     # the Premier League's own words and dates
RULES = ACCENT              # the league's rules
DENIAL = "City denies wrongdoing; under appeal"

__all__ = ["ACCENT", "AMBER", "BAHN", "DARK", "DIM", "GREY", "INK", "MUTE", "SOFT", "Drawing", "on", "tint", "TITLE",
           "PLAIN", "RULES", "DENIAL"]
