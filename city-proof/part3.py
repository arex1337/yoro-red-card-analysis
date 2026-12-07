"""Part 3, 2020: the timeline from Der Spiegel's stories to the CAS award; UEFA's case and CAS's appeal side by side;
the award season by season (out of time, or not proven to CAS's standard); and what was in front of the court."""
from __future__ import annotations

from cpf.cards import card, chip, hatch, note, pages, person, season_table, stamp_title, timeline
from cpf.drawing import ACCENT, AMBER, CAS_NOT, CAS_OUT, CAS_SEASONS, DIM, MUTE, SOFT, VIOLET, on

POINTS = ((0.0, "Late 2018", "Der Spiegel: stories from hacked City documents"),
          (0.25, "7 March 2019", "UEFA opens a formal investigation"),
          (0.5, "14 February 2020", "UEFA: a two-season ban and a €30m fine"),
          (0.75, "Early June 2020", "The hearing at CAS"),
          (1.0, "13 July 2020", "The CAS award, by a majority"))
TABLE = (330.0, 190.0, 1590.0, 470.0)


def beats(cut):
    T, K = cut.T, cut.K
    begin, start = T.parts[3][0], T.at("3.1")
    spiegel, opened = T.when("3.2", "In late 2018"), T.when("3.2", "UEFA opened")
    satisfied, banned = T.when("3.2", "Its adjudicators were"), T.when("3.2", "They banned City")
    appealed, majority = T.at("3.3"), T.when("3.3", "In July 2020")
    old, five = T.at("3.4"), T.when("3.4", "UEFA's own rules")
    etisalat, never = T.when("3.4", "so the Etisalat payments"), T.when("3.4", "The court never decided")
    left, went = T.at("3.5"), T.when("3.5", "The ban went")
    fine = T.when("3.5", "The fine fell")
    front, city = T.at("3.6"), T.when("3.6", "City called five")
    uefa, emails = T.when("3.6", "UEFA called one"), T.when("3.6", "And the evidence that had been")

    def story(t):
        c = cut.dark()
        stamp_title(K, c, "2020", on(t, start - 0.1, spiegel + 0.2), y=420.0, face=K.f_huge, colour=VIOLET)
        shows = (on(t, spiegel), on(t, opened), on(t, banned), on(t, appealed), on(t, majority))
        timeline(K, c, 250.0, 1670.0, 160.0, POINTS, shows, grow=on(t, spiegel - 0.2, None, 1.0), colour=VIOLET,
                 width=290.0)
        box = (110.0, 410.0, 930.0, 840.0)
        y = card(K, c, box, "UEFA'S ADJUDICATORS · COMFORTABLY SATISFIED", "Disguised equity funding",
                 "Payments from City's owning company, dressed up as money from two sponsors, Etihad and Etisalat. "
                 "City's sponsorship overstated by more than £200m.", show=on(t, satisfied), accent=VIOLET,
                 source="The decision, Appendix 12, paras 3-6, pp. 327-328")
        if y is not None:
            k = on(t, banned)
            chip(K, c, (box[0] + 36, box[3] - 84), "TWO-SEASON BAN", VIOLET, k)
            chip(K, c, (box[0] + 280, box[3] - 84), "€30M FINE", VIOLET, on(t, banned + 0.5))
        box = (990.0, 410.0, 1810.0, 840.0)
        y = card(K, c, box, "CITY APPEALS · THE COURT OF ARBITRATION FOR SPORT", "Heard afresh",
                 "An appeal at CAS reviews the facts and the law, and can replace the decision with its own.",
                 show=on(t, appealed), accent=VIOLET, source="CAS Code, R57 · the decision, Appendix 12, para 10, p. 329")
        if y is not None:
            chip(K, c, (box[0] + 36, box[3] - 84), "AWARD, 13 JULY 2020: BY A MAJORITY", VIOLET, on(t, majority))
        return c.finish()

    def award(t):
        def styles(row, col):
            name, marks = ("ETIHAD", "ETISALAT")[row], []
            if (name, col) in CAS_OUT:
                marks.append(("out", on(t, etisalat + 0.2 * CAS_OUT.index((name, col)))))
            if (name, col) in CAS_NOT:
                marks.append(("not", on(t, left + 0.3 + 0.3 * CAS_NOT.index((name, col)))))
            return marks

        c = cut.dark()
        K.strap(c, "WHAT CAS DECIDED, SEASON BY SEASON", "The decision, Appendix 12, para 10(a), pp. 329-330",
                on(t, old - 0.1), xy=(88.0, 40.0), accent=VIOLET)
        season_table(K, c, TABLE, ("ETIHAD", "ETISALAT"), list(CAS_SEASONS), styles, k=on(t, old - 0.1, None, 0.5),
                     label_width=200.0, face=K.f_mid, header_face=K.f_label)
        k = on(t, five)
        if k > 0.01:
            swatch = on(t, etisalat)
            c.rect((330.0, 560.0, 372.0, 602.0), fill=(*DIM, int(230 * swatch)), radius=5)
            hatch(c, (333.0, 563.0, 369.0, 599.0), (150, 158, 168), 0.55 * swatch, step=10.0)
            c.text((396.0, 592.0), "OUT OF TIME", K.f_mid, (255, 255, 255, int(255 * k)), anchor="ls")
            note(K, c, (396.0, 632.0), "UEFA's rules bar a prosecution after five years. Never decided.", k, colour=SOFT,
                 face=K.f_body)
        k = on(t, left + 0.3)
        if k > 0.01:
            c.rect((330.0, 690.0, 372.0, 732.0), fill=(*VIOLET, int(40 * k)), outline=(*VIOLET, int(255 * k)), width=4.0,
                   radius=5)
            c.text((396.0, 722.0), "NOT PROVEN TO CAS'S STANDARD", K.f_mid, (255, 255, 255, int(255 * k)), anchor="ls")
            note(K, c, (396.0, 762.0), "Not comfortably satisfied", k, colour=SOFT, face=K.f_body)
        chip(K, c, (330.0, 870.0), "THE BAN: SET ASIDE", VIOLET, on(t, went))
        chip(K, c, (650.0, 870.0), "THE FINE: €30M CUT TO €10M, FOR NOT CO-OPERATING WITH UEFA", VIOLET, on(t, fine))
        note(K, c, (330.0, 940.0), "The decision, Appendix 12, para 10(b), p. 330", on(t, fine))
        return c.finish()

    def court(t):
        c = cut.dark()
        stamp_title(K, c, "In front of the court", on(t, front), y=150.0, face=K.f_big)
        k = on(t, city)
        if k > 0.01:
            for i in range(5):
                person(c, (230.0 + i * 96.0, 380.0), 110.0, VIOLET, on(t, city + 0.12 * i))
            person(c, (230.0 + 5 * 96.0 + 30.0, 380.0), 110.0, SOFT, on(t, city + 0.8), hollow=True)
            c.text((200.0, 520.0), "CITY: FIVE WITNESSES AND AN EXPERT", K.f_mid, (255, 255, 255, int(255 * k)), anchor="ls")
        k = on(t, uefa)
        if k > 0.01:
            person(c, (1300.0, 380.0), 110.0, SOFT, k, hollow=True)
            c.text((1210.0, 520.0), "UEFA: ONE WITNESS, AN EXPERT", K.f_mid, (255, 255, 255, int(255 * k)), anchor="ls")
        note(K, c, (200.0, 560.0), "The decision, Appendix 12, fn 2, p. 329", on(t, city))
        k = on(t, emails)
        if k > 0.01:
            pages(c, (300.0, 790.0), 150.0, SOFT, k, count=3)
            box = (440.0, 640.0, 1810.0, 960.0)
            card(K, c, box, "BEFORE UEFA'S ADJUDICATORS · IN THE COMMISSION'S WORDS",
                 "“a handful of emails and attachments”",
                 "“a tiny fraction of the documents that were before us”",
                 show=k, accent=AMBER, title_face=K.f_big, body_show=on(t, emails + 1.6),
                 source="The decision, Appendix 12, fn 5, p. 335")
        return c.finish()

    return [(begin, story, 0.5), (old - 0.25, award, 0.5), (front - 0.25, court, 0.5)]
