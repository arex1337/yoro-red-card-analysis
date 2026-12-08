"""Part 7, what now: the appeal, the sanction hearing after it, and whether more will be lifted, which nobody has
said; City's denial. Then the whole decision once more, the black in place and the witness appendix as its band,
and the film's last line over it, held to the end."""
from __future__ import annotations

from cpf.cards import calendar, stamp_title
from crd.drawing import ACCENT, DENIAL, MUTE, PLAIN, SOFT, on
from crd.part0 import full_grid

ROWS = (("APPEAL", "A three-member Appeal Board; a decision expected in the new year", PLAIN),
        ("SANCTION", "Later, at a separate hearing before the Commission", PLAIN),
        ("MORE LIFTED?", "Not said, by the league or the Commission", SOFT))


def beats(cut):
    T, K = cut.T, cut.K
    grid = full_grid(cut)
    nxt, denies = T.at("7.1"), T.when("7.1", "City denies wrongdoing")
    sanction, lifted = T.when("7.1", "Any sanction comes later"), T.at("7.2")
    now, end = T.when("7.2", "For now, a black box"), T.length

    def ahead(t):
        c = cut.dark()
        # the question as a title, as parts 3 and 5 open, cross-fading into the rows when the next sentence starts
        stamp_title(K, c, "What happens next?", on(t, nxt - 0.2, denies + 0.4, 0.4), y=520.0)
        k = on(t, denies, None, 0.4)
        c.spaced((160.0, 150.0), "WHAT HAPPENS NEXT", K.f_kicker, (*SOFT, int(255 * k)), tracking=3.0)
        d = on(t, denies, None, 0.4)
        if d > 0.01:
            c.text((1760.0, 154.0), DENIAL, K.f_body, (*SOFT, int(255 * d)), anchor="rs")
        for index, ((label, words, colour), at) in enumerate(zip(ROWS, (denies + 0.6, sanction, lifted))):
            s = on(t, at, None, 0.4)
            if s <= 0.01:
                continue
            y = 300.0 + index * 190.0
            calendar(c, (220.0, y + 10.0), 92.0, PLAIN if index < 2 else MUTE, s)
            c.text((320.0, y), label, K.f_big, (255, 255, 255, int(255 * s)), anchor="ls")
            c.text((322.0, y + 56.0), words, K.f_sub, (*colour, int(255 * s)), anchor="ls")
        return c.finish()

    def last(t):
        c = cut.dark()
        k = on(t, now - 0.3, None, 0.8)
        grid.draw(c, k=0.9 * k)
        a = on(t, now + 0.2, None, 0.5)
        if a > 0.01:
            c.rect((0.0, 390.0, 1920.0, 690.0), fill=(5, 8, 12, int(225 * a)))
            stamp_title(K, c, "A black box tells you where, and how big.", a, y=480.0, face=K.f_title)
            stamp_title(K, c, "Not what, and not who.", on(t, T.when("7.2", "Not what"), None, 0.5), y=600.0, face=K.f_title,
                        colour=ACCENT)
        return c.finish()

    assert end > now
    return [(nxt - 0.3, ahead, 0.5), (now - 0.3, last, 0.8)]
