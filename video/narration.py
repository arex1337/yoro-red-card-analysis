"""The narration script as data: its parts, paragraphs and sentences, and when each is spoken.

Usage (prints the timing):
    python -I video/narration.py <SCRIPT.md> [--short] [--pace 145] [--recorded spans.json]

The script is a Markdown file. Under the heading "## The long video" each part starts with "### N. Name" and every
line to be spoken starts with ">"; a ">" line with nothing after it ends a paragraph. A paragraph is known by its
part and its place in it ("3.2"), a sentence by the same with its number added ("3.2.1"). A section is found by
the start of its heading, and one without numbered parts (the Short) is read as part 1.

Until the voice is recorded the times come from the word count at --pace words a minute. Afterwards --recorded
gives the real ones, as video/voice.py writes them: {"3.2": [start, end], "3.2.1": [start, end], ..., "gap": 0.6,
"words": {"3.2": [[place in the text, seconds], ...]}} in seconds of the finished sound, for paragraphs, for their
sentences and for every word, with the silence left between two paragraphs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

WORD = re.compile(r"[A-Za-z0-9'.]+")
SENTENCE = re.compile(r'(?<=[.?!"])\s+(?=[A-Z0-9"])')
FIGURE = re.compile(r"\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?")
PART = re.compile(r"### (\d+)\. (.+?)(?: \(.*\))?\s*$")
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen").split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
# Words the voice says otherwise than they are written; the captions and cards keep the written word. "CAS": the
# fourth film's first take spelt it out, "C, A, S", and the owner wants one word that rhymes with "pass" (6 December
# 2026).
SAID = {"CAS": "Cass"}
SAYING = re.compile(r"\b(?:" + "|".join(map(re.escape, SAID)) + r")\b")


@dataclass
class Paragraph:
    key: str
    text: str
    sentences: list[str]
    words: int


def count(text: str) -> int:
    return len(WORD.findall(text))


def number(value: int) -> str:
    """A whole number as it is said."""
    if value < 20:
        return ONES[value]
    if value < 100:
        return TENS[value // 10 - 2] + (" " + ONES[value % 10] if value % 10 else "")
    if value < 1000:
        return ONES[value // 100] + " hundred" + (" and " + number(value % 100) if value % 100 else "")
    if value < 1_000_000:
        return number(value // 1000) + " thousand" + (" " + number(value % 1000) if value % 1000 else "")
    return number(value // 1_000_000) + " million" + (" " + number(value % 1_000_000) if value % 1_000_000 else "")


def year(value: int) -> str:
    """A year as it is said in Britain: "twenty twenty six", "two thousand and nine", "nineteen oh five"."""
    century, rest = divmod(value, 100)
    if 2000 <= value < 2010:
        return "two thousand" + (" and " + ONES[rest] if rest else "")
    if not rest:
        return number(century) + " hundred"
    return number(century) + (" oh " + ONES[rest] if rest < 10 else " " + number(rest))


def spoken(text: str) -> str:
    """The text as it is said: its figures written out ("1.9" is "one point nine") and the words in SAID respelt. The
    scripts write thousands with a comma ("7,000"), so four digits without one, 1100 to 2099, are a year: "2020" is
    "twenty twenty" (the fourth film's years went as "two thousand twenty" before this rule, 6 December 2026)."""
    def figure(match):
        whole, _, part = match.group(0).replace(",", "").partition(".")
        if not part and len(match.group(0)) == 4 and 1100 <= int(whole) < 2100:
            return year(int(whole))
        return number(int(whole)) + (" point " + " ".join(ONES[int(digit)] for digit in part) if part else "")
    return SAYING.sub(lambda match: SAID[match.group(0)], FIGURE.sub(figure, text))


def weight(text: str) -> int:
    """How long a stretch of text takes to say, counted in the letters of its spoken form. It follows a real voice
    more closely than the number of words does: "measurements" takes longer than "a"."""
    return sum(character.isalpha() for character in spoken(text))


def headings(path, section: str = "The long video") -> dict[int, str]:
    """The names of a section's parts, by number."""
    names, inside = {}, False
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = line[3:].strip().startswith(section)
        elif inside and PART.match(line):
            names[int(PART.match(line).group(1))] = PART.match(line).group(2)
    return names


def read_script(path, section: str = "The long video") -> dict[int, list[Paragraph]]:
    parts: dict[int, list[Paragraph]] = {}
    part, block, inside = None, [], False

    def close():
        nonlocal block
        if part is not None and block:
            text = " ".join(block)
            sentences = [piece.strip() for piece in SENTENCE.split(text) if piece.strip()]
            parts[part].append(Paragraph(f"{part}.{len(parts[part]) + 1}", text, sentences, count(text)))
        block = []

    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            close()
            inside, part = line[3:].strip().startswith(section), None
        elif inside:
            heading = re.match(r"### (\d+)\. ", line)
            if heading:
                close()
                part = int(heading.group(1))
                parts[part] = []
            elif line.startswith(">") and line[1:].strip():
                if part is None:
                    part = 1
                    parts[part] = []
                block.append(line[1:].strip())
            else:
                close()
    close()
    return parts


class Timing:
    """When every part, paragraph and sentence starts and ends, in seconds of the film."""

    def __init__(self, parts: dict[int, list[Paragraph]], pace: float = 145.0, gap: float = 0.35, lead: float = 0.5,
                 before: dict | None = None, after: dict | None = None, recorded: dict | None = None):
        before, after, recorded = before or {}, after or {}, recorded or {}
        gap = recorded.get("gap", gap)
        self.start, self.end, self.parts, self.sentences, self.text, self.split = {}, {}, {}, [], {}, {}
        self.words = recorded.get("words", {})           # for a recorded paragraph: [place in its text, seconds] a word
        clock = 0.0
        for number in sorted(parts):
            begin = clock
            clock += lead
            for paragraph in parts[number]:
                self.text[paragraph.key], self.split[paragraph.key] = paragraph.text, paragraph.sentences
                clock += before.get(paragraph.key, 0.0)
                seconds = paragraph.words / pace * 60.0
                if paragraph.key in recorded:
                    clock, seconds = recorded[paragraph.key][0], recorded[paragraph.key][1] - recorded[paragraph.key][0]
                self.start[paragraph.key], self.end[paragraph.key] = clock, clock + seconds
                done = 0
                for index, sentence in enumerate(paragraph.sentences, 1):
                    key = f"{paragraph.key}.{index}"
                    self.start[key] = clock + seconds * done / paragraph.words
                    done += count(sentence)
                    self.end[key] = clock + seconds * done / paragraph.words
                    if key in recorded:
                        self.start[key], self.end[key] = recorded[key]
                    self.sentences.append((self.start[key], self.end[key], sentence))
                clock += seconds + gap + after.get(paragraph.key, 0.0)
            self.parts[number] = (begin, clock)
        self.length = clock

    def at(self, key: str) -> float:
        return self.start[key]

    def span(self, key: str) -> tuple[float, float]:
        return self.start[key], self.end[key]

    def when(self, key: str, phrase: str) -> float:
        """When a phrase inside a paragraph starts being spoken: the time of its first word if the paragraph was
        timed from a recording, and until then its place among the words of its sentence, each taken to last as long
        as the next."""
        text = self.text[key]
        index = text.find(phrase)
        if index < 0:
            raise KeyError(f"{phrase!r} is not in paragraph {key}")
        if key in self.words:
            return max((moment for at, moment in self.words[key] if at <= index), default=self.words[key][0][1])
        at = 0
        for place, sentence in enumerate(self.split[key], 1):
            at = text.index(sentence, at)
            if index < at + len(sentence) or place == len(self.split[key]):
                begin, finish = self.span(f"{key}.{place}")
                return begin + (finish - begin) * count(sentence[:max(0, index - at)]) / max(1, count(sentence))
            at += len(sentence)
        raise KeyError(f"paragraph {key} has no sentences")

    def which(self, t: float) -> int:
        """The part on screen at a moment."""
        for number, (begin, finish) in self.parts.items():
            if t < finish:
                return number
        return max(self.parts)

    def said(self, t: float) -> str | None:
        """The sentence being spoken at a moment, if any (held a quarter of a second past its end)."""
        for begin, finish, sentence in self.sentences:
            if begin <= t < finish + 0.25:
                return sentence
        return None


# Seconds without a voice in the two films: at the start of each part, before a paragraph (the long video's title
# card) and after one (the race that plays unspoken, the end cards).
LONG = {"lead": 0.5, "before": {"1.1": 3.0}, "after": {"0.5": 0.6, "4.6": 6.9, "7.3": 5.0}}
SHORT = {"lead": 0.3, "before": {}, "after": {"1.6": 2.5}}
SECTIONS = {False: "The long video", True: "The Short"}


def timing(script, short: bool = False, pace: float = 145.0, recorded: dict | None = None) -> Timing:
    """The timing of the long video, or of the Short, with that film's own silences."""
    return Timing(read_script(script, SECTIONS[short]), pace=pace, recorded=recorded, **(SHORT if short else LONG))


def stamp(seconds: float) -> str:
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--pace", type=float, default=145.0)
    parser.add_argument("--recorded")
    args = parser.parse_args()
    parts = read_script(args.script, SECTIONS[args.short])
    recorded = json.loads(Path(args.recorded).read_text(encoding="utf-8")) if args.recorded else None
    times = timing(args.script, args.short, args.pace, recorded)
    for number, paragraphs in parts.items():
        begin, finish = times.parts[number]
        print(f"part {number}: {stamp(begin)} to {stamp(finish)}")
        for paragraph in paragraphs:
            a, b = times.span(paragraph.key)
            print(f"  {paragraph.key:5s} {stamp(a)} to {stamp(b)}  {paragraph.words:3d} words, {len(paragraph.sentences)} sentences: {paragraph.text[:60]}")
    print(f"length {stamp(times.length)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
