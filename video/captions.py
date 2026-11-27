"""The narration as a subtitle file (.srt) on the film's clock, for the upload.

Usage:
    python -I video/captions.py <SCRIPT.md> <out.srt> [--short] [--recorded spans.json] [--pace 145] [--width 42]

The words are the script's own, with its figures as written ("1.9 metres"), so that names and numbers are right
where a site's automatic captions guess them. With --recorded (what video/voice.py fit or video/speak.py wrote)
every caption starts on the moment its first word is spoken; without it the times are the script's at --pace words
a minute, as for a film that has no voice yet.

A caption is one or two lines of at most --width characters (42 by default, 30 in the Short, whose picture is
narrow). A sentence that fits is one caption. A longer one is cut where it divides most evenly, at a comma, a
colon or a semicolon if one is near; a sentence of a few words joins a neighbour in its paragraph when the two fit
on one line or take a line each. A line does not end between a figure and what it counts, and ends after a word
that leans on the next one ("the", "of", "Isak's") only where nothing else fits.
A caption stays until the next one of its sentence starts, and a quarter of a second past the end of a sentence.
The file is plain SubRip: numbered captions, times as hours:minutes:seconds,milliseconds, no markup, UTF-8.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from narration import SECTIONS, count, read_script, timing  # noqa: E402

SMALL = 24         # a sentence shorter than this joins a neighbour, if the two fit in one caption
HOLD = 0.25        # seconds a caption stays after its sentence has ended
LEAST = 0.9        # a caption is not shown for less than this, where the next one leaves room
APART = 0.02       # seconds between one caption going and the next coming
# Where a caption or a line may end, counted in characters off the even cut: a break is drawn to the end of a
# sentence or a clause and to the front of a linking word, and kept from the back of a word that leans on the next
# one. It never falls between a figure and what the figure counts.
SENTENCE, COLON, CLAUSE, LINK, LEANS, HANGS, FIGURE = 30, 25, 20, 6, 12, 9, 1000
LINKS = set("and but or so with for from to that which where when while before after by because than as at in on into "
            "onto towards against outside beyond between without about".split())
LEANING = set("a an the of to in on at by for from with and or but so his her its their my our your "
              "this that these those than as about one two three four five six seven eight nine ten".split())
HANGING = set("is are was were be".split())             # a break after one of these is poor, but it can be borne
RATES = {"hour", "minute", "second"}                     # "kilometres an hour", "times a second": said in one breath


def bare(word: str) -> str:
    return word.strip("\"'.,;:?!()").lower()


def pull(words: list[str], index: int) -> float:
    """How much a break before words[index] is wanted (less is better), apart from where it falls."""
    last, coming = words[index - 1], words[index]
    if any(character.isdigit() for character in last) and last[-1] not in ".,;:?!":
        return FIGURE
    off = (-SENTENCE if last[-1] in ".?!\"" and last.rstrip("\"")[-1:] in ".?!" else
           -COLON if last[-1] == ":" else -CLAUSE if last[-1] in ",;" else 0)
    if off == 0:
        if bare(last) in LEANING or bare(last).endswith(("'s", "’s")):
            off += LEANS
        elif bare(last) in HANGING:
            off += HANGS
        if bare(coming) in ("a", "an") and index + 1 < len(words) and bare(words[index + 1]) in RATES:
            off += LEANS
    return off - (LINK if bare(coming) in LINKS else 0)


def two(text: str, width: int) -> tuple[str, int, float]:
    """A caption's text on one line if it fits, and otherwise on the two lines that suit it best; the length of its
    longer line; and how little its break is wanted (see `pull`; nothing for a single line). Of two breaks as good
    as each other, the later one."""
    words = text.split()
    if len(text) <= width or len(words) < 2:
        return text, len(text), 0.0

    def longer(index: int) -> int:
        return max(len(" ".join(words[:index])), len(" ".join(words[index:])))

    best = min(range(1, len(words)), key=lambda index: (longer(index) > width, longer(index) + pull(words, index), -index))
    return " ".join(words[:best]) + "\n" + " ".join(words[best:]), longer(best), pull(words, best)


def divide(words: list[tuple[str, float]], width: int) -> list[list[tuple[str, float]]]:
    """A run of words as captions of one or two lines of at most `width` characters: whole if it fits without its
    lines having to part after a word that leans on the next, and otherwise cut in two near its middle, where a
    break suits it best (see `pull`), and each half divided again in the same way."""
    texts = [word for word, _ in words]
    whole = " ".join(texts)
    _, longest, unwanted = two(whole, width)
    if len(words) < 2 or (longest <= width and unwanted < LEANS):
        return [words]
    half = len(whole) / 2.0
    best = min(range(1, len(words)), key=lambda index: (abs(len(" ".join(texts[:index])) - half) + pull(texts, index), -index))
    return divide(words[:best], width) + divide(words[best:], width)


def clock(seconds: float) -> str:
    milliseconds = int(round(max(seconds, 0.0) * 1000.0))
    return f"{milliseconds // 3600000:02d}:{milliseconds // 60000 % 60:02d}:{milliseconds // 1000 % 60:02d},{milliseconds % 1000:03d}"


def captions(script, short: bool = False, pace: float = 145.0, recorded: dict | None = None, width: int | None = None) -> list[tuple[float, float, str]]:
    """Every caption of a film: when it comes, when it goes, and its text."""
    width = width or (30 if short else 42)
    T = timing(script, short, pace, recorded)

    def said(words) -> str:
        return " ".join(word for word, _ in words)
    found: list[list] = []                               # [start, the end of its sentence or None, text]
    for paragraphs in read_script(script, SECTIONS[short]).values():
        for paragraph in paragraphs:
            heard = {int(at): moment for at, moment in T.words.get(paragraph.key, [])}
            groups: list[tuple[list[tuple[str, float]], float]] = []      # a sentence's words with their times, and its end
            at = 0
            for index, sentence in enumerate(paragraph.sentences, 1):
                at = paragraph.text.index(sentence, at)
                begin, finish = T.span(f"{paragraph.key}.{index}")
                words, before = [], 0
                for match in re.finditer(r"\S+", sentence):
                    place = at + match.start()
                    moment = heard.get(place)
                    if moment is None:                   # no recording: each word takes as long as the next
                        moment = begin + (finish - begin) * before / max(1, count(sentence))
                    words.append((match.group(), moment))
                    before += count(match.group())
                at += len(sentence)
                groups.append((words, finish))
            merged: list[tuple[list[tuple[str, float]], float]] = []
            for words, finish in groups:                 # a few words on their own join what stands before them
                before, after = (len(said(merged[-1][0])), len(said(words))) if merged else (0, 0)
                if merged and min(before, after) < SMALL and (before + 1 + after <= width or max(before, after) <= width):
                    merged[-1] = (merged[-1][0] + words, finish)
                else:
                    merged.append((words, finish))
            for words, finish in merged:
                pieces = divide(words, width)
                for order, piece in enumerate(pieces):
                    found.append([piece[0][1], finish if order == len(pieces) - 1 else None, two(said(piece), width)[0]])
    result = []
    for index, (start, finish, text) in enumerate(found):
        later = found[index + 1][0] if index + 1 < len(found) else None
        end = later - APART if finish is None else finish + HOLD
        end = max(end, start + LEAST)
        if later is not None:
            end = min(end, later - APART)
        result.append((start, max(end, start + 0.1), text))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("script")
    parser.add_argument("out")
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--recorded")
    parser.add_argument("--pace", type=float, default=145.0)
    parser.add_argument("--width", type=int, default=None)
    args = parser.parse_args()
    recorded = json.loads(Path(args.recorded).read_text(encoding="utf-8")) if args.recorded else None
    made = captions(args.script, args.short, args.pace, recorded, args.width)
    text = "".join(f"{number}\n{clock(start)} --> {clock(end)}\n{words}\n\n" for number, (start, end, words) in enumerate(made, 1))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    longest = max(len(line) for _, _, words in made for line in words.split("\n"))
    briefest = min(end - start for start, end, _ in made)
    print(f"{args.out}: {len(made)} captions, the longest line {longest} characters, the briefest caption {briefest:.2f} s, "
          f"the last one goes at {clock(made[-1][1])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
