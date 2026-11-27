"""The narration as sound: the sheet to read from, the recordings fitted to the script, and the voice under the film.

Usage:
    python -I video/voice.py sheet <SCRIPT.md> <READING.md> [--new 6.4,6.5]
    python -I video/voice.py fit <SCRIPT.md> <recordings> <out_dir> [--short] [--gap S] [--pace 145] [--level -14]
                                 [--plain] [--deaf]
    python -I video/voice.py join <film.mp4> <narration.wav> <out.mp4>

sheet writes the lines to speak and nothing else, part by part, each part under the name of its sound file.

fit reads one recording for each part from the folder <recordings>: part0, part1 and so on for the long video,
short for the Short (--short), in any format ffmpeg reads. It finds the paragraphs by the silences between them,
and it needs two habits in the reading for that: a silence of about three seconds between paragraphs, and after a
slip the whole paragraph read again. A paragraph read twice is taken from its last reading. It writes into
<out_dir>:
    spans.json          when each paragraph, sentence and word is spoken, on the film's clock (for film.py --recorded)
    narration.wav       the voice laid out on that clock, at an even level, with the room's own quiet between
                        (two channels, the same voice in both)
    narration_raw.wav   the same before the level was evened (one channel)
    sources.json        where in the recordings each paragraph was taken from
    report.txt          what was found, what was left out, and what to listen to
    words/              what the speech recogniser was given and what it heard (see below)
A part that has no recording yet keeps the time its words take at --pace, so a film can be cut before all parts
exist. --gap is the silence between two paragraphs (0.6 s; 0.35 s in the Short). --level is the loudness of the
finished voice in LUFS, measured on the two channels the film carries; -14 is the level YouTube plays at.
--plain leaves out the compression. --deaf leaves out the speech recogniser.

join puts the voice under a film that film.py drew with the same spans.json.

How a paragraph is found. Every 10 ms of a recording has a level. Speech is what rises well above the room; a
silence of 1.5 s ends a take. The takes are then matched to the part's paragraphs in order, by three kinds of
evidence. One is length: how much speech each paragraph should hold at the reader's own pace (its letters, with the
figures spelled out, against the speech alone: the pauses are left out, because a reader's pauses vary far more than
the pace of the words). One is shape: a paragraph's full stops and commas should fall on pauses, with as much speech
between two of them as the letters between them ask. One is sound: a take whose first words are heard again at the
start of the next take was read again, so it is a false start or an earlier reading. A take may be left out, a
paragraph may run over a long silence (a long breath) and a paragraph may end at a shorter pause inside a take (no
count to three before the next one); each of those costs something, and the cheapest reading of the whole part
wins. Inside a paragraph every word is then placed between the pauses its commas and full stops took, by its
letters. None of that hears a word.

A second pair of ears, where there is one. On Windows, fit then asks the speech recogniser the system carries
(System.Speech, through voice_words.ps1; it runs on this computer and sends nothing anywhere) which run of
consecutive words of the part's script each take holds, and when each of those words begins. That does two things.
It checks the matching: the report says where the recogniser heard other words than the paragraph the silences put
there, and what it heard in every take that was left out. And where it heard a paragraph's own words in the
paragraph's own stretch, each word takes the moment it was heard at, not the one its letters give it: a reader
draws out the last word before a pause and hurries others, and on a real voice the letters were within 0.2 s for
half the words and 0.4 s for nine in ten, and put one sentence break of six at the wrong pause, 1.5 s early. That
is not close enough for a picture tied to a word. Only the first
word after a pause keeps the moment the level rises, because there the recogniser is the less exact of the two.
What it heard is kept in words/, so that a second fit of the same recording gives the same times. On another
system, or with --deaf, the fit works by the silences and the letters alone.

A recogniser can mishear, and it is asked only about the script's own words: a word read wrongly is not found by
it. So the report has to be read and the result listened to. The matching was tested on a computer voice with
slips put in; the whole has run on one real recording so far.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from scipy import fft, signal  # noqa: E402

from narration import LONG, SECTIONS, SHORT, headings, read_script, spoken, stamp, timing, weight  # noqa: E402

RATE = 48000
HOP = 480                     # samples in 10 ms, the step of every level
STEP = HOP / RATE
SOUNDS = (".wav", ".m4a", ".mp3", ".flac", ".aac", ".ogg", ".opus", ".wma", ".aif", ".aiff", ".mp4", ".mov", ".mkv", ".webm")
BLOCK_GAP = 1.5               # a silence this long ends a take
JOIN_GAP = 0.12               # a shorter silence is inside a word, or between two words
NOISE = 0.30                  # a take shorter than this is a noise, never a paragraph
LEAST = 0.30                  # the least speech, in seconds, that two takes' starts can be compared by
SOFT = 3.0                    # a sound this many decibels over the room still belongs to the speech it touches,
DEEP = 6.0                    # if it is no further than this under the level that counts as speech
SKIP, MERGE, SPLIT = 2.0, 6.0, 5.0
SHAPE = 0.5                   # the weight of how a paragraph's sentences sit on the pauses, against its length
FAR = 16.0                    # a stretch this far from a paragraph's length (four spreads) is not looked at closer
HOLD = 1.2                    # what a silence of BLOCK_GAP or more inside a paragraph counts as, among its pauses
AGAIN = 6.0                   # using a take although its first words are heard again right after it
ALIKE = (0.60, 0.75)          # two starts sound alike below the first number, unlike above the second (see `again`)
PAUSE = 0.6                   # the usual pause between two sentences, where two paragraphs share a take
INNER = (0.25, 0.45)          # what is kept of a silence of BLOCK_GAP or more inside a paragraph: after, and before
CROSS = 0.06                  # the dissolve where such a silence was cut
PRE, POST = 0.15, 0.25        # the room kept before a paragraph's first sound and after its last
HELD = 4.0                    # the most, in decibels, that the loudest peaks may be held back
# The compression before that, tried in this order until the peaks need holding back by no more than HELD: a light
# one, and a firmer and faster one for a voice whose peaks stand high over its loudness (a close microphone).
SQUEEZE = (("light", "acompressor=threshold=-18dB:ratio=2:attack=10:release=150:knee=4"),
           ("firmer", "acompressor=threshold=-20dB:ratio=3:attack=2:release=120:knee=6"))
# How a mark in the text is matched to a pause: the reward for each second of pause, the longest pause that counts,
# and the cost of finding no pause for it.
MARKS = {"sentence": (3.0, 1.2, 5.0), "clause": (3.0, 0.6, 0.6)}
CLAUSE = re.compile(r"[,;:][\"')\]]*$")
LEAD = 0.3                    # of the recording given to the speech recogniser on either side of a take
REAL = 0.25                   # a pause this long is a pause; a shorter gap may be the closed lips inside a word
UNSURE = 0.2                  # a word the recogniser is less sure of than this (0 to 1) is named in the report

HOW_TO = """## How to record

- One sound file for each part, saved in the folder `voice/` under the name on the part's heading (`part0`,
  `part1`, ..., `short`). WAV, M4A, MP3 and FLAC all work.
- Before the first paragraph, between two paragraphs and after the last one: stay silent and count to three.
  Inside a paragraph read on naturally, and stop for no longer than a breath.
- After a slip: stop, count to three, and read that whole paragraph again from its first word. The last full
  reading of a paragraph is the one that is used, so never start again from the middle.
- The numbers in bold are for finding your place. Do not read them out.
- Keep the same room and the same distance to the microphone for every part. A part can be recorded again on its
  own later: replace its file.
- Leave the files as they come out of the recorder: no noise removal, no levelling, no trimming. The silences
  are how the paragraphs are found, and the room's own quiet is used between them. Only make sure the loudest
  words stay clear of the top of the meter.
- Do not chase a pace. The film is timed to the voice, not the voice to the film. The Short is the exception:
  read it briskly, because it has to end inside a minute.
- Figures are said as they are written: "1.9" is "one point nine", "36.7" is "thirty-six point seven",
  "200,000" is "two hundred thousand".
- If a paragraph's wording changes as it is read, change the script to match before the recordings are fitted.
"""


# ---------------------------------------------------------------------------------------------------- the sheet
def sheet(args) -> int:
    new = {key.strip() for key in (args.new or "").split(",") if key.strip()}
    lines = ["# Reading sheet", "",
             f"Made from `{Path(args.script).as_posix()}` by `video/voice.py sheet`. Change the script, not this file.", "",
             HOW_TO]
    for short in (False, True):
        parts, names = read_script(args.script, SECTIONS[short]), headings(args.script, SECTIONS[short])
        for number, paragraphs in parts.items():
            words = sum(paragraph.words for paragraph in paragraphs)
            file = "short" if short else f"part{number}"
            lines += ["## The Short" if short else f"## Part {number}. {names.get(number, '')}".rstrip(". "), "",
                      f"Record as `voice/{file}`. {len(paragraphs)} paragraphs, {words} words, about "
                      f"{round(words / 145.0 * 60.0 / 5.0) * 5} seconds of speech at 145 words a minute.", ""]
            for paragraph in paragraphs:
                lines += [f"**{paragraph.key}**" + ("  (new)" if paragraph.key in new and not short else ""), "", paragraph.text, ""]
    Path(args.out).write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(args.out)
    return 0


# ---------------------------------------------------------------------------------------- listening to a recording
def decode(path: Path) -> np.ndarray:
    """A recording as one channel at 48,000 samples a second."""
    result = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                            capture_output=True)
    if result.returncode or not result.stdout:
        raise SystemExit(f"{path}: ffmpeg could not read it. {result.stderr.decode(errors='replace').strip()[:300]}")
    return np.frombuffer(result.stdout, dtype="<f4").copy()


def levels(samples: np.ndarray) -> np.ndarray:
    """How loud each 10 ms is, in decibels, with the rumble below a voice left out."""
    clean = signal.sosfilt(signal.butter(2, 90.0, "highpass", fs=RATE, output="sos"), samples.astype(np.float64))
    count = len(clean) // HOP
    power = (clean[:count * HOP] ** 2).reshape(count, HOP).mean(axis=1)
    power = np.convolve(power, np.ones(3) / 3.0, mode="same")
    return 10.0 * np.log10(power + 1e-12)


def colours(samples: np.ndarray) -> np.ndarray:
    """What each 10 ms sounds like with its loudness and its pitch left out: twelve numbers for the shape of the
    spectrum (mel cepstra), which is what tells one spoken sound from another."""
    x = signal.resample_poly(samples.astype(np.float64), 1, 3)           # 16,000 samples a second
    x = np.append(x[:1], x[1:] - 0.97 * x[:-1]).astype(np.float32)
    size, hop, bins, bands = 400, 160, 512, 26
    if len(x) < size:
        return np.zeros((0, 12), dtype=np.float32)
    edges = 700.0 * (10.0 ** (np.linspace(2595.0 * np.log10(1 + 100.0 / 700.0), 2595.0 * np.log10(1 + 6800.0 / 700.0), bands + 2) / 2595.0) - 1.0)
    at = np.floor((bins + 1) * edges / 16000.0).astype(int)
    bank = np.zeros((bands, bins // 2 + 1), dtype=np.float32)
    for band in range(bands):
        a, b, c = at[band], at[band + 1], at[band + 2]
        bank[band, a:b] = (np.arange(a, b) - a) / max(b - a, 1)
        bank[band, b:c] = (c - np.arange(b, c)) / max(c - b, 1)
    window = np.hamming(size).astype(np.float32)
    out = []
    frames = np.lib.stride_tricks.sliding_window_view(x, size)[::hop]
    for start in range(0, len(frames), 4000):                            # in stretches, to stay small in memory
        power = np.abs(np.fft.rfft(frames[start:start + 4000] * window, bins)) ** 2
        out.append(fft.dct(np.log(power @ bank.T + 1e-10), type=2, norm="ortho", axis=1)[:, 1:13])
    return np.concatenate(out).astype(np.float32)


def stretches(mask: np.ndarray) -> list[tuple[int, int]]:
    """The runs of True in a mask, as (first, one past the last)."""
    edges = np.flatnonzero(np.diff(np.concatenate(([0], mask.astype(np.int8), [0]))))
    return list(zip(edges[::2].tolist(), edges[1::2].tolist()))


@dataclass
class Heard:
    """What one recording holds: where the speech runs, how loud it is, and where the room is quiet."""
    samples: np.ndarray
    runs: list[tuple[float, float]]       # speech with no silence over JOIN_GAP inside it, in seconds
    takes: list[list[int]]                # runs with no silence of BLOCK_GAP between them
    noises: list[tuple[float, float]]     # what was too short to be a take
    again: list[float]                    # for each take: how surely its first words are heard again right after it
    unlike: list[float | None]            # the measure behind it (see `again`)
    level: float                          # the speech, in decibels
    floor: float                          # the room
    quiet: list[tuple[float, float]]      # silences long and clean enough to stand in for the room

    def span(self, take: int) -> tuple[float, float]:
        return self.runs[self.takes[take][0]][0], self.runs[self.takes[take][-1]][1]


def apart(first: np.ndarray, second: np.ndarray) -> float:
    """How unlike two stretches of speech are: the mean distance between their sounds along the best path that walks
    both from their first moment, the first one to its end, each free to run up to twice as fast as the other.
    The first may stop a little short (a false start breaks off inside a word)."""
    n, m = len(first), len(second)
    d = np.sqrt(((first[:, None, :] - second[None, :, :]) ** 2).mean(axis=2))
    total = np.full((n, m), np.inf)
    total[0, :8] = d[0, :8]                                               # the two onsets need not be found alike
    for i in range(1, n):
        row = np.full(m, np.inf)
        row[1:] = total[i - 1, :-1] + d[i, 1:]
        row[2:] = np.minimum(row[2:], total[i - 1, :-2] + d[i, 2:])
        if i >= 2:
            row[1:] = np.minimum(row[1:], total[i - 2, :-1] + d[i - 1, 1:] + d[i, 1:])
        total[i] = row
    return float(min(total[i].min() / (i + 1) for i in range(int(0.85 * n), n)))


def again(runs: list[tuple[float, float]], takes: list[list[int]], sound: np.ndarray):
    """For each take, whether its first words are heard again at the start of the next take: 1 for surely, 0 for
    surely not. The measure is how unlike the two starts are (`apart`), against how unlike this take's start is to
    the other places in the recording where speech sets in. Two readings of the same words by the same voice come
    out far below 1; different words come out near 1. Where the next take is too short to carry the comparison (a
    cough, or a false start broken off at once), the take after that is asked too, and the lower measure counts."""
    surely, measure = [0.0] * len(takes), [None] * len(takes)
    spans = [(runs[take[0]][0], runs[take[-1]][1]) for take in takes]
    onsets = [a for a, b in runs if b - a >= 0.3]

    def other(start: float, limit: float, frames: int) -> np.ndarray:
        return sound[int(start / STEP):int(start / STEP) + min(int(1.6 * frames) + 20, int(limit / STEP))]

    for index in range(len(takes) - 1):
        a, b = spans[index]
        for ahead in (1, 2):
            if index + ahead >= len(takes):
                break
            c, d = spans[index + ahead]
            frames = int(min(b - a, 0.8 * (d - c), 3.0) / STEP)
            if frames >= int(LEAST / STEP):
                mine = sound[int(a / STEP):int(a / STEP) + frames]
                others = [onset for onset in onsets if min(abs(onset - a), abs(onset - c)) > 0.5]
                others = others[::max(1, len(others) // 16)]
                usual = [apart(mine, other(onset, 1e9, frames)) for onset in others if len(other(onset, 1e9, frames)) >= frames]
                if len(mine) >= frames and len(usual) >= 4:
                    found = apart(mine, other(c, d - c + 0.2, frames)) / float(np.median(usual))
                    measure[index] = found if measure[index] is None else min(measure[index], found)
            if 0.8 * (d - c) >= min(b - a, 3.0):         # the next take was long enough to tell
                break
        if measure[index] is not None:
            surely[index] = float(np.clip((ALIKE[1] - measure[index]) / (ALIKE[1] - ALIKE[0]), 0.0, 1.0))
    return surely, measure


def listen(samples: np.ndarray) -> Heard:
    db = levels(samples)
    if not len(db):
        raise SystemExit("an empty recording")
    floor, top = float(np.percentile(db, 10)), float(np.percentile(db, 95))
    high, low = max(floor + 12.0, top - 30.0), max(floor + 6.0, top - 42.0)
    loud = [[a, b] for a, b in stretches(db > low) if b - a >= 6 and db[a:b].max() > high]
    # a weak first or last sound belongs to the speech it touches. In a loud room that is a sound just over the
    # room; in a very quiet one the room lies far below every spoken sound, and what is found down there is the
    # room's own echo and the reader's breath, so the search stops DEEP under the level that counts as speech
    soft = max(floor + SOFT, low - DEEP)
    for index, run in enumerate(loud):
        first = loud[index - 1][1] if index else 0
        last = loud[index + 1][0] if index + 1 < len(loud) else len(db)
        start, end = run
        while run[0] > first and start - run[0] < 20 and db[run[0] - 1] > soft:
            run[0] -= 1
        while run[1] < last and run[1] - end < 35 and db[run[1]] > soft:
            run[1] += 1
    found: list[tuple[int, int]] = []
    for a, b in loud:                                    # what only a breath's length apart is one run
        if found and (a - found[-1][1]) * STEP < JOIN_GAP:
            found[-1] = (found[-1][0], b)
        else:
            found.append((a, b))
    blocks: list[list[int]] = []
    for index, (a, b) in enumerate(found):
        if blocks and (a - found[blocks[-1][-1]][1]) * STEP < BLOCK_GAP:
            blocks[-1].append(index)
        else:
            blocks.append([index])
    runs = [(a * STEP, b * STEP) for a, b in found]
    takes = [block for block in blocks if runs[block[-1]][1] - runs[block[0]][0] >= NOISE]
    noises = [(runs[block[0]][0], runs[block[-1]][1]) for block in blocks if runs[block[-1]][1] - runs[block[0]][0] < NOISE]
    speech = np.zeros(len(db), dtype=bool)
    for a, b in found:
        speech[a:b] = True
    strong = speech & (db > high)
    level = float(10.0 * np.log10(np.mean(10.0 ** (db[strong] / 10.0)))) if strong.any() else top
    quiet = []
    for a, b in stretches(~speech):                      # the room: silence with nothing in it, away from the speech
        inner = [(c, d) for c, d in stretches(db[a:b] <= low) if (d - c) * STEP >= 1.0]
        for c, d in inner:
            quiet.append(((a + c) * STEP + 0.25, (a + d) * STEP - 0.25))
    sound = colours(samples)
    if strong.any() and len(sound):
        said = sound[np.flatnonzero(strong[:len(sound)])]
        sound = (sound - said.mean(axis=0)) / (said.std(axis=0) + 1e-6)
    surely, measure = again(runs, takes, sound)
    return Heard(samples, runs, takes, noises, surely, measure, level, floor, quiet)


# ------------------------------------------------------------------------------------- matching takes to paragraphs
def spread(seconds: float) -> float:
    """How far a stretch of speech strays from the length its letters give it, as a ratio: a tenth for a long one,
    more for a short one."""
    return math.hypot(0.10, 0.25 / math.sqrt(max(seconds, 0.5)))


class Shapes:
    """How well a paragraph's sentences and clauses sit on the pauses of a stretch of speech: `place`'s own cost,
    weighted by SHAPE, and kept so that no stretch is weighed twice. A paragraph's length says little when it is
    read faster or slower than its letters ask; where its full stops fall among the pauses says much more."""

    def __init__(self, paragraphs, runs: list[tuple[float, float]]):
        self.rows = [tokens(paragraph) for paragraph in paragraphs]
        self.runs, self.seen = runs, {}

    def __call__(self, paragraph: int, index: list[int]) -> float:
        key = (paragraph, index[0], index[-1])
        if key not in self.seen:
            runs, shift, last = [], 0.0, None
            for run in index:                            # a silence of BLOCK_GAP or more counts as a pause of HOLD
                a, b = self.runs[run]
                if last is not None and a - last >= BLOCK_GAP:
                    shift += a - last - HOLD
                runs.append((a - shift, b - shift))
                last = b
            rows = self.rows[paragraph]
            self.seen[key] = SHAPE * place([row[1] for row in rows], [row[2] for row in rows], runs)[2]
        return self.seen[key]


def chunk(runs: list[tuple[float, float]], needs: list[float], rate: float, shape=None):
    """The cheapest way for a stretch of speech to hold one, two or three paragraphs one after another. A paragraph
    should hold the speech its letters ask at the reader's pace (the speech alone: the pauses between its runs are
    left out, because a reader's pauses vary far more than the pace of the words), and its sentences should sit on
    the pauses (`shape`, which is given the paragraph's place among `needs` and its runs as first and one past the
    last); it ends at a pause, at no cost if the pause is a take's end and at a cost that falls with the pause's
    length if it is shorter; and a silence of BLOCK_GAP or more inside a paragraph costs MERGE. Returns the cost and
    each paragraph's runs as (first, one past the last). Without `shape` this is the rough form: the whole stretch
    against all the letters, and no borders."""
    count = len(runs)
    pauses = [runs[k + 1][0] - runs[k][1] for k in range(count - 1)]
    long, voiced = [0], [0.0]                             # the long pauses so far, and the speech before each run
    for pause in pauses:
        long.append(long[-1] + (pause >= BLOCK_GAP))
    for a, b in runs:
        voiced.append(voiced[-1] + b - a)

    def length(a: int, b: int, need: float) -> float:
        said, want = voiced[b] - voiced[a], need / rate
        return (math.log(max(said, 1e-3) / want) / spread(want)) ** 2

    def one(order: int, a: int, b: int) -> float:
        cost = length(a, b, needs[order])
        if shape and cost < FAR:
            cost += shape(order, a, b)
        return cost + MERGE * (long[b - 1] - long[a])

    def cut(k: int) -> float:
        return 0.0 if pauses[k] >= BLOCK_GAP else SPLIT - 2.0 * pauses[k]

    if len(needs) == 1:
        return one(0, 0, count), [(0, count)]
    if not shape:
        return length(0, count, sum(needs)) + MERGE * long[-1] + (SPLIT - 2.0 * PAUSE) * (len(needs) - 1), None
    ends = sorted(sorted(range(count - 1), key=lambda k: -pauses[k])[:10])       # a border is one of the ten longest pauses
    best, inside = math.inf, None
    for x, k in enumerate(ends):
        head = one(0, 0, k + 1) + cut(k)
        if len(needs) == 2:
            cost = head + one(1, k + 1, count)
            if cost < best:
                best, inside = cost, [(0, k + 1), (k + 1, count)]
            continue
        for l in ends[x + 1:]:
            cost = head + one(1, k + 1, l + 1) + cut(l) + one(2, l + 1, count)
            if cost < best:
                best, inside = cost, [(0, k + 1), (k + 1, l + 1), (l + 1, count)]
    return best, inside


def match(needs: list[float], heard: Heard, rate: float, shapes: Shapes | None = None):
    """The cheapest reading of a part: which takes hold which paragraphs, in order. `needs` are the paragraphs'
    letters and `rate` the reader's letters for a second of speech. A take is left out, nearly for nothing if its
    first words are heard again right after it; or one to three takes hold one to three paragraphs (`chunk`), at a
    cost if any of them is read again right after it. Without `shapes` it is the rough form, by lengths alone.
    Returns the steps, each (paragraphs, takes, each paragraph's runs as indices into heard.runs), the takes left
    out, and the cost."""
    takes, surely = heard.takes, heard.again
    n, m = len(needs), len(takes)
    best = [[math.inf] * (m + 1) for _ in range(n + 1)]
    back: list[list] = [[None] * (m + 1) for _ in range(n + 1)]
    best[0][0] = 0.0
    for i in range(n + 1):
        for j in range(m + 1):
            here = best[i][j]
            if here == math.inf:
                continue
            if j < m:
                cost = here + SKIP * (1.0 - 0.9 * surely[j]) + 1e-3 * j
                if cost < best[i][j + 1]:
                    best[i][j + 1], back[i][j + 1] = cost, (i, j, None)
            for s in (1, 2, 3):
                if j + s > m:
                    continue
                index = [run for take in takes[j:j + s] for run in take]
                runs, penalty = [heard.runs[run] for run in index], AGAIN * sum(surely[j:j + s])
                for r in (1, 2, 3):
                    if i + r > n or (shapes is None and r > 1 and s > 1) or len(runs) < r:
                        continue
                    shape = shapes and (lambda order, a, b: shapes(i + order, index[a:b]))
                    cost, inside = chunk(runs, needs[i:i + r], rate, shape)
                    cost += here + penalty
                    if cost < best[i + r][j + s]:
                        best[i + r][j + s] = cost
                        back[i + r][j + s] = (i, j, [index[a:b] for a, b in inside] if inside else [])
    if best[n][m] == math.inf:
        return None, None, math.inf
    steps, unused, i, j = [], [], n, m
    while (i, j) != (0, 0):
        pi, pj, inside = back[i][j]
        if inside is None:
            unused.append(pj)
        else:
            steps.append((list(range(pi, i)), list(range(pj, j)), inside))
        i, j = pi, pj
    return steps[::-1], unused[::-1], best[n][m]


def choose(paragraphs, heard: Heard, usual: float | None = None):
    """The matching of a part at the pace that makes it cheapest. The pace is searched, not taken from the
    recording's length: false starts and second readings would slow it. `usual` is the pace of the other parts,
    which this one should not stray far from. Returns the steps, the takes left out, the reader's letters for a
    second of speech (pauses left out), and the cost."""
    needs = [float(weight(paragraph.text)) for paragraph in paragraphs]
    if not heard.takes:
        raise SystemExit("no speech found in the recording")

    shapes = Shapes(paragraphs, heard.runs)

    def at(rate: float, closely: bool = True):
        steps, unused, cost = match(needs, heard, rate, shapes if closely else None)
        return cost + ((math.log(rate / usual) / 0.15) ** 2 if usual else 0.0), rate, steps, unused

    # by lengths alone from 6 to 32 letters a second; then closely, a fifth to either side of the best of those
    near = min((at(6.0 * 1.025 ** step, False) for step in range(68)), key=lambda found: found[0])
    best = min((at(near[1] * 1.03 ** step) for step in range(-6, 7)), key=lambda found: found[0])
    if best[2] is None:
        raise SystemExit(f"{len(paragraphs)} paragraphs do not fit the {len(heard.takes)} takes in the recording")
    for _ in range(3):                                   # then the pace of the paragraphs found whole, and once more
        whole = [(p[0], inside[0]) for p, t, inside in best[2] if len(p) == 1 and len(t) == 1]
        if not whole:
            break
        said = sum(heard.runs[run][1] - heard.runs[run][0] for _, runs in whole for run in runs)
        finer = at(sum(needs[p] for p, _ in whole) / said)
        if finer[0] >= best[0] - 1e-9:
            break
        best = finer
    return best[2], best[3], best[1], best[0]


# ------------------------------------------------------------------------------------- the words inside a paragraph
def tokens(paragraph) -> list[tuple[int, float, str | None]]:
    """A paragraph's words: where each starts in the text, its letters as spoken, and the mark that follows it (a
    comma or the like: "clause"; the end of its sentence: "sentence")."""
    ends, at = [], 0
    for sentence in paragraph.sentences:
        at = paragraph.text.index(sentence, at) + len(sentence)
        ends.append(at)
    found = [(match.start(), match.group()) for match in re.finditer(r"\S+", paragraph.text)]
    rows, sentence = [], 0
    for index, (place, word) in enumerate(found):
        while place >= ends[sentence]:
            sentence += 1
        last = index + 1 == len(found) or found[index + 1][0] >= ends[sentence]
        rows.append((place, float(weight(word)), "sentence" if last else ("clause" if CLAUSE.search(word) else None)))
    return rows


def place(letters: list[float], marks: list[str | None], runs: list[tuple[float, float]]):
    """When each word of a paragraph starts, among the runs of speech that hold it. The marks of the text are
    matched to the pauses between the runs: between two matched marks the speech should last as long as its letters
    ask at the paragraph's own pace, a long pause is taken by a mark sooner than a short one, and a mark may go
    without a pause. Between matched marks the words are placed by their letters, over the speech alone. Returns
    the words' times and, for each mark, the index of the pause it took or None."""
    voiced, text = [0.0], [0.0]                                                   # speech before each run, letters before each word
    for a, b in runs:
        voiced.append(voiced[-1] + b - a)
    for value in letters:
        text.append(text[-1] + value)
    rate = max(text[-1], 1.0) / max(voiced[-1], 1e-6)
    pauses = [runs[index + 1][0] - runs[index][1] for index in range(len(runs) - 1)]
    wanted = [index for index, mark in enumerate(marks[:-1]) if mark]             # the last word ends the speech itself
    free = [0.0]                                                                  # the cost of the marks so far going without
    for index in wanted:
        free.append(free[-1] + MARKS[marks[index]][2])

    def stretch(word_a: int, run_a: int, word_b: int, run_b: int) -> float:
        """The cost of words a to b - 1 being what runs a to b - 1 say."""
        want, said = (text[word_b] - text[word_a]) / rate, voiced[run_b] - voiced[run_a]
        if want <= 0.0 or said <= 0.0:
            return math.inf
        return (math.log(said / want) / spread(want)) ** 2

    # best[k][q]: the k-th wanted mark sits in pause q, and everything before it is settled
    best = [[math.inf] * len(pauses) for _ in wanted]
    back: list[list] = [[None] * len(pauses) for _ in wanted]
    for k, word in enumerate(wanted):
        reward, most, _ = MARKS[marks[word]]
        for q, pause in enumerate(pauses):
            cost, came = free[k] + stretch(0, 0, word + 1, q + 1), None           # no mark before it took a pause
            for j in range(k - 1, -1, -1):
                between = free[k] - free[j + 1]
                if between > 12.0:                                                # too many marks without a pause
                    break
                want = (text[word + 1] - text[wanted[j] + 1]) / rate
                if want <= 0.0:
                    continue
                wide = spread(want)
                for p in range(q - 1, -1, -1):
                    said = voiced[q + 1] - voiced[p + 1]
                    if said > 3.0 * want:
                        break
                    if best[j][p] < math.inf:
                        other = best[j][p] + between + (math.log(said / want) / wide) ** 2
                        if other < cost:
                            cost, came = other, (j, p)
            best[k][q], back[k][q] = cost - reward * min(pause, most), came
    taken: dict[int, int] = {}
    end, last = free[-1] + stretch(0, 0, len(letters), len(runs)), None           # no mark took a pause at all
    for k in range(len(wanted)):
        for q in range(len(pauses)):
            if best[k][q] < math.inf:
                cost = best[k][q] + free[-1] - free[k + 1] + stretch(wanted[k] + 1, q + 1, len(letters), len(runs))
                if cost < end:
                    end, last = cost, (k, q)
    while last is not None:
        k, q = last
        taken[wanted[k]] = q
        last = back[k][q]

    def moment(run_a: int, run_b: int, share: float) -> float:
        """The time by which that share of the speech in runs a to b - 1 has been said."""
        left = share * (voiced[run_b] - voiced[run_a])
        for a, b in runs[run_a:run_b]:
            if left <= b - a + 1e-9:
                return a + left
            left -= b - a
        return runs[run_b - 1][1]

    times, word_a, run_a = [], 0, 0
    for word_b, run_b in sorted((word + 1, pause + 1) for word, pause in taken.items()) + [(len(letters), len(runs))]:
        for word in range(word_a, word_b):
            times.append(moment(run_a, run_b, (text[word] - text[word_a]) / max(text[word_b] - text[word_a], 1.0)))
        word_a, run_a = word_b, run_b
    return times, [taken.get(index) for index in range(len(marks))], end


# ------------------------------------------------------------------------------- the words, by a speech recogniser
def spoken_words(paragraphs) -> tuple[list[str], list[tuple[int, int]]]:
    """A part's words as they are said, in order, and for each one the paragraph it is in and where its written
    word starts in that paragraph's text: "52" is two spoken words at one place."""
    words, home = [], []
    for order, paragraph in enumerate(paragraphs):
        for match in re.finditer(r"\S+", paragraph.text):
            for word in re.findall(r"[a-z]+(?:'[a-z]+)*", spoken(match.group()).lower().replace("’", "'")):
                words.append(word)
                home.append((order, match.start()))
    return words, home


def grammar(words: list[str]) -> str:
    """A grammar (SRGS) that allows any run of consecutive words of a script, and tells where the run starts."""
    rows = ['<?xml version="1.0" encoding="utf-8"?>',
            '<grammar version="1.0" xml:lang="en-US" root="top" tag-format="semantics/1.0" '
            'xmlns="http://www.w3.org/2001/06/grammar">', '<rule id="top" scope="public"><one-of>']
    rows += [f'<item><ruleref uri="#w{index}"/><tag>out={index};</tag></item>' for index in range(len(words))]
    rows.append("</one-of></rule>")
    for index, word in enumerate(words):
        more = f'<item repeat="0-1"><ruleref uri="#w{index + 1}"/></item>' if index + 1 < len(words) else ""
        rows.append(f'<rule id="w{index}"><item>{word}</item>{more}</rule>')
    rows.append("</grammar>")
    return "\n".join(rows)


def recognise(heard: Heard, words: list[str], folder: Path, name: str):
    """What the speech recogniser that Windows carries (System.Speech: it runs on this computer) hears in each take
    of a recording, when asked which run of consecutive words of the part's script it is. Returns, for each take,
    the phrases heard in it, each as the place of its first word among `words` and, for every word, when it begins
    in the recording and how sure the recogniser is of it (0 to 1); and a note. A take is given whole. Where the
    recogniser ends its phrase before the take's speech does, or hears nothing it can place, what follows is given
    again on its own. Where there is no such recogniser the first is None and the note says why."""
    if sys.platform != "win32":
        return None, "this is not Windows"
    folder.mkdir(parents=True, exist_ok=True)
    # what it heard is kept beside the fit: the same recording and script are not asked about twice, so that a film
    # drawn after one fit and a voice laid out by the next have the same word times
    kept = folder / f"{name}.heard.json"
    key = hashlib.sha1(heard.samples.tobytes() + json.dumps([words, heard.runs, heard.takes]).encode()).hexdigest()
    if kept.exists():
        saved = json.loads(kept.read_text(encoding="utf-8"))
        if saved.get("key") == key:
            return [[(first, [tuple(row) for row in rows]) for first, rows in take] for take in saved["told"]], ""
    (folder / f"{name}.grxml").write_text(grammar(words), encoding="utf-8")
    told: list[list] = [[] for _ in heard.takes]
    waiting = [(take, runs[0]) for take, runs in enumerate(heard.takes)]          # a take, and the run to listen from
    for attempt in range(8):
        if not waiting:
            break
        cuts = []
        for number, (take, run) in enumerate(waiting):
            start, wav = max(heard.runs[run][0] - LEAD, 0.0), folder / f"{name}_{attempt}_{number}.wav"
            clip = heard.samples[int(start * RATE):int((heard.span(take)[1] + LEAD) * RATE)]
            clip = np.concatenate([clip, np.zeros(int(0.6 * RATE), dtype=np.float32)])
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-ar", "16000",
                            "-c:a", "pcm_s16le", str(wav)], input=clip.astype("<f4").tobytes(), check=True)
            cuts.append((take, run, start, wav))
        files, answer = folder / f"{name}_{attempt}.txt", folder / f"{name}_{attempt}.json"
        files.write_text("".join(f"{wav.resolve()}\n" for *_, wav in cuts), encoding="utf-8")
        answer.unlink(missing_ok=True)
        try:
            result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-File", str(HERE / "voice_words.ps1"),
                                     "-Grammar", str((folder / f"{name}.grxml").resolve()), "-List", str(files.resolve()),
                                     "-Out", str(answer.resolve())], capture_output=True, text=True)
        except OSError as error:
            return None, f"PowerShell could not be started ({error})"
        if result.returncode or not answer.exists():
            return None, " ".join((result.stderr or result.stdout).split())[:200] or "it gave no answer"
        waiting = []
        for (take, run, start, _), found in zip(cuts, json.loads(answer.read_text(encoding="utf-8-sig"))):
            first, rows = found["first"], found["words"]
            last = run                                   # the run of speech its last word starts in
            if first >= 0 and rows and [row[0].lower() for row in rows] == words[first:first + len(rows)]:
                told[take].append((first, [(start + row[2], float(row[1])) for row in rows]))
                last = max([other for other in heard.takes[take] if heard.runs[other][0] <= start + rows[-1][2] + 0.1] or [run])
            if last < heard.takes[take][-1]:
                waiting.append((take, last + 1))
    kept.write_text(json.dumps({"key": key, "told": told}), encoding="utf-8")
    return told, ""


def named(paragraphs, home: list[tuple[int, int]], first: int, last: int) -> str:
    """A run of a part's spoken words, from the first to the last, in words for the report."""
    a, b = home[first][0], home[last][0]
    before = sum(1 for index in range(first) if home[index][0] == a)
    after = sum(1 for index in range(last + 1, len(home)) if home[index][0] == b)
    start = f"{paragraphs[a].key} from its " + (f"word {before + 1}" if before else "first word")
    whose = "its" if a == b else f"{paragraphs[b].key}'s"
    return f"{start} up to {after} words before {whose} end" if after else f"{start} to {whose} last word"


def settle(starts: list[float | None], letters: list[float], runs: list[tuple[float, float]]):
    """A paragraph's word times as a recogniser gave them, set among the runs of speech that hold the paragraph.
    A word belongs to the run it starts in, or to the nearer of the two runs around the pause it starts in. The
    first word after a real pause starts where its run does: there the recogniser gives a word a little of the
    silence before it, or loses its first sound, and the level does neither. Returns the words' times and, for
    each word, the pause between it and the next word (its index among the pauses) or None."""
    known = list(starts)
    for index in range(len(known) - 1, -1, -1):          # a written word that is not spoken takes the next one's time
        if known[index] is None and index + 1 < len(known):
            known[index] = known[index + 1]
    for index in range(len(known)):
        if known[index] is None:
            known[index] = known[index - 1] if index else runs[0][0]
    home, run = [], 0
    for moment in known:
        while run + 1 < len(runs) and moment >= runs[run + 1][0]:
            run += 1
        if run + 1 < len(runs) and moment > runs[run][1] and runs[run + 1][0] - moment <= moment - runs[run][1]:
            run += 1                                     # in the pause after that run, and nearer to the next one
        home.append(run)
    times = []
    for index, (moment, run) in enumerate(zip(known, home)):
        a, b = runs[run]
        if (index == 0 or home[index - 1] < run) and (run == 0 or a - runs[run - 1][1] >= REAL):
            moment = a
        times.append(min(max(moment, a), b))
    index = 0
    while index < len(times):                            # words the recogniser put before their run's first sound
        a, b = runs[home[index]]
        last = index
        while last + 1 < len(times) and home[last + 1] == home[index] and times[last + 1] <= a + 1e-6:
            last += 1
        if last > index and times[index] <= a + 1e-6:
            until = times[last + 1] if last + 1 < len(times) and home[last + 1] == home[index] else b
            total, done = sum(letters[index:last + 1]) or 1.0, 0.0
            for word in range(index, last + 1):
                times[word] = a + (until - a) * done / total
                done += letters[word]
        index = last + 1
    for index in range(1, len(times)):
        times[index] = max(times[index], times[index - 1])
    return times, [home[index] if index + 1 < len(home) and home[index + 1] > home[index] else None for index in range(len(home))]


@dataclass
class Cut:
    """One paragraph as found in its part's recording (times in seconds of that recording)."""
    key: str
    pieces: list[tuple[float, float]]               # the stretches of the recording it is made of, in order
    sentences: list[tuple[float, float, bool]]      # start, end, and whether the end was heard as a pause
    words: list[tuple[int, float]]                  # where each word starts in the text, and when it is said
    pre: float
    post: float
    ratio: float                                    # its speech against what its letters ask for at the part's pace
    off: float                                      # the same, counted in spreads (see `spread`)
    note: str
    heard: bool = False                             # its words were timed by the speech recogniser, not by their letters
    unsure: tuple = ()                              # the words the recogniser was least sure of

    @property
    def start(self) -> float:
        return self.pieces[0][0]

    @property
    def end(self) -> float:
        return self.pieces[-1][1]

    @property
    def seconds(self) -> float:
        return sum(b - a for a, b in self.pieces)

    def clock(self, moment: float) -> float:
        """A moment of the recording in seconds from the paragraph's first sound, with what was cut out left out."""
        done = 0.0
        for a, b in self.pieces:
            if moment <= b:
                return done + min(max(moment - a, 0.0), b - a)
            done += b - a
        return done


def fit_part(paragraphs, heard: Heard, steps, rate: float, told=None) -> list[Cut]:
    """Every paragraph of a part, cut out of its recording as the matching says. `told` is what a speech recogniser
    heard in each take (see `recognise`): where it heard a paragraph's own words in the paragraph's own stretch,
    the words take its times; where it did not, they are placed by their letters and the paragraph's note says
    what was heard there instead."""
    found = []
    words, home = spoken_words(paragraphs)
    for chosen, takes, inside in steps:
        for order, p in enumerate(chosen):
            index = inside[order]
            runs, rows = [heard.runs[run] for run in index], tokens(paragraphs[p])
            marks = [row[2] for row in rows]
            times, taken, _ = place([row[1] for row in rows], marks, runs)
            by_ear, unsure, other = False, (), ""
            if told is not None:
                mine = [i for i, (o, _) in enumerate(home) if o == p]
                # what was heard in this paragraph's stretch: from halfway through the pause before it to halfway
                # through the pause after it
                low = runs[0][0] - min(0.5, (runs[0][0] - heard.runs[index[0] - 1][1]) / 2.0 if index[0] else 0.5)
                high = runs[-1][1] + min(0.3, (heard.runs[index[-1] + 1][0] - runs[-1][1]) / 2.0 if index[-1] + 1 < len(heard.runs) else 0.3)
                seen, there = {}, []
                for take in takes:
                    for first, phrase in told[take]:
                        for k, (moment, sure) in enumerate(phrase):
                            if low <= moment <= high:
                                there.append(first + k)
                                seen[first + k] = (moment, sure)
                if mine and all(i in seen for i in mine) and min(there) >= mine[0] and max(there) <= mine[-1]:
                    lead = {}                            # the first spoken word of each written one
                    for i in mine:
                        lead.setdefault(home[i][1], i)
                    times, taken = settle([seen[lead[row[0]]][0] if row[0] in lead else None for row in rows], [row[1] for row in rows], runs)
                    weak = sorted((seen[i][1], words[i]) for i in mine if seen[i][1] < UNSURE)
                    by_ear, unsure = True, tuple(word for _, word in weak[:4])
                elif there:
                    other = f"THE RECOGNISER HEARD OTHER WORDS HERE: {named(paragraphs, home, min(there), max(there))}"
                else:
                    other = "the recogniser could place no words here"
            start, end = runs[0][0], runs[-1][1]
            # the nearest sound on either side
            earlier = max((d for _, d in heard.runs if d <= start + 1e-6), default=0.0)
            later = min((c for c, _ in heard.runs if c >= end - 1e-6), default=len(heard.samples) / RATE)
            notes = []
            if order and runs[0][0] - heard.runs[index[0] - 1][1] < BLOCK_GAP:
                notes.append(f"only {runs[0][0] - heard.runs[index[0] - 1][1]:.1f} s of silence before it")
            if order + 1 < len(chosen) and heard.runs[index[-1] + 1][0] - runs[-1][1] < BLOCK_GAP:
                notes.append(f"only {heard.runs[index[-1] + 1][0] - runs[-1][1]:.1f} s of silence after it")
            if any(heard.again[take] > 0.5 for take in takes):
                notes.append("its first words are heard again right after it, but only this one has the length")
            if other:
                notes.append(other)
            found.append(cut(paragraphs[p], rows, runs, times, taken, (earlier, later), rate, notes, by_ear, unsure))
    return found


def cut(paragraph, rows, runs: list[tuple[float, float]], times: list[float], taken: list, around: tuple[float, float],
        rate: float, notes: list[str], heard: bool = False, unsure: tuple = ()) -> Cut:
    """One paragraph as it lies in a sound. `runs` are the runs of speech that hold it, `rows` its words (see
    `tokens`), `times` when each of them is said, `taken` the pause each word's mark took (see `place`), `around`
    the end of the last sound before it and the start of the first one after it, and `rate` the letters a second
    its voice speaks at."""
    marks = [row[2] for row in rows]
    start, end = runs[0][0], runs[-1][1]
    sentences, begin = [], start
    for word, mark in enumerate(marks):
        if mark == "sentence":
            last = word == len(rows) - 1
            finish = end if last else (runs[taken[word]][1] if taken[word] is not None else times[word + 1])
            sentences.append((begin, finish, last or taken[word] is not None))
            begin = finish if last else times[word + 1]
    pieces, begin, longest = [], start, 0.0             # a silence of BLOCK_GAP or more inside it is cut down
    for (_, d), (c, _) in zip(runs, runs[1:]):
        if c - d >= BLOCK_GAP:
            pieces.append((begin, d + INNER[0]))
            begin, longest = c - INNER[1], max(longest, c - d)
    pieces.append((begin, end))
    if len(pieces) > 1:
        notes = [f"a silence of {longest:.1f} s inside it was cut to {sum(INNER):.1f} s", *notes]
    # the room kept around it: half the silence to the nearest sound on either side
    item = Cut(paragraph.key, pieces, sentences, [(row[0], time) for row, time in zip(rows, times)],
               min(PRE, (start - around[0]) / 2.0), min(POST, (around[1] - end) / 2.0), 1.0, 0.0, "; ".join(notes), heard, unsure)
    want = float(weight(paragraph.text)) / rate
    item.ratio = sum(b - a for a, b in runs) / want
    item.off = math.log(item.ratio) / spread(want)
    return item


# ----------------------------------------------------------------------------------------------- the finished sound
def tile(pieces: list[np.ndarray], length: int) -> np.ndarray:
    """The room's quiet to any length: its silences one after another, each fading into the next."""
    cross = int(0.1 * RATE)
    pieces = [piece for piece in pieces if len(piece) >= 4 * cross]
    out = np.zeros(length + cross, dtype=np.float32)
    if not pieces or length <= 0:
        return out[:max(length, 0)]
    rise = np.sin(np.linspace(0.0, np.pi / 2, cross)).astype(np.float32)
    at = index = 0
    while at < length:
        piece = pieces[index % len(pieces)].copy()
        index += 1
        piece[:cross] *= rise
        piece[-cross:] *= rise[::-1]
        count = min(len(piece), len(out) - at)
        out[at:at + count] += piece[:count]
        at += len(piece) - cross
    return out[:length]


def write_wav(path: Path, samples: np.ndarray) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", str(path)],
                   input=samples.astype("<f4").tobytes(), check=True)


def loudness(path: Path, chain: str) -> tuple[float, float]:
    """A sound's loudness in LUFS and its highest peak in dBTP, after a chain of ffmpeg filters."""
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", f"{chain},loudnorm=print_format=json",
                             "-f", "null", "-"], capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(result.stderr[-600:])
    found = json.loads(result.stderr[result.stderr.rindex("{"):result.stderr.rindex("}") + 1])
    return float(found["input_i"]), float(found["input_tp"])


def even(raw: Path, out: Path, level: float, plain: bool) -> dict:
    """The voice at one loudness. The whole sound is moved to the level first, so that the compression (left out
    with `plain`) meets every recording alike; then it is moved again by what the compression took, and the peaks
    still over -2 dB are held there. The light compression is tried first and the firmer one only if the peaks would
    otherwise be held back by more than HELD; if even that is not enough, the whole voice stays that much quieter
    instead. Nothing here follows the loudness from moment to moment except the compressor."""
    both = "pan=stereo|c0=c0|c1=c0,highpass=f=70"                         # measured as the film carries it: the one
    before, _ = loudness(raw, both)                                      # voice in both channels, 3 dB louder than in one
    chain, squeeze = f"{both},volume={level - before:.2f}dB", "no"
    for squeeze, pressed in () if plain else SQUEEZE:
        chain = f"{both},volume={level - before:.2f}dB,{pressed}"
        chain += f",volume={level - loudness(raw, chain)[0]:.2f}dB"
        if loudness(raw, chain)[1] + 2.0 <= HELD:
            break
    held = loudness(raw, chain)[1] + 2.0                                 # how far the highest peak is over -2 dB
    if held > HELD:                                                      # rather a little quieter than a squashed voice
        level -= held - HELD
        chain += f",volume={HELD - held:.2f}dB"
    for _ in range(3):
        result = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(raw), "-af",
                                 f"{chain},alimiter=limit={10 ** (-2.0 / 20):.4f}:attack=5:release=60:level=false",
                                 "-ar", str(RATE), "-c:a", "pcm_s24le", str(out)], capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(result.stderr[-600:])
        after, top = loudness(out, "anull")
        if abs(level - after) <= 0.2:
            break
        chain += f",volume={level - after:.2f}dB"                        # what the limiter took
    return {"before": before, "after": after, "peak": top, "held": max(0.0, min(held, HELD)), "short": max(0.0, held - HELD),
            "squeeze": squeeze}


def lay(script, short: bool, parts, takes: dict, heard: dict, gap: float, pace: float):
    """The film's clock, and the voice on it. `takes` holds each paragraph that was found, as its part's number and
    its Cut; `heard` holds each part's sound. A paragraph that was not found keeps the time its words take at `pace`.
    Returns the spans as film.py --recorded reads them, where every part and paragraph starts on the clock, the
    film's length, the sound, and the decibels each part's sound was moved by to bring the parts to one level."""
    silences = SHORT if short else LONG
    middle = float(np.median([sound.level for sound in heard.values()]))
    gains = {number: float(np.clip(middle - sound.level, -9.0, 9.0)) for number, sound in heard.items()}

    # ---- the film's clock, by the same sums as narration.Timing
    spans, words, clock, starts = {"gap": gap}, {}, 0.0, {}
    for number in sorted(parts):
        starts[number] = clock
        clock += silences["lead"]
        for paragraph in parts[number]:
            clock += silences["before"].get(paragraph.key, 0.0)
            seconds = paragraph.words / pace * 60.0
            if paragraph.key in takes:
                item = takes[paragraph.key][1]
                seconds = item.seconds
                spans[paragraph.key] = [round(clock, 4), round(clock + seconds, 4)]
                for index, (a, b, _) in enumerate(item.sentences, 1):
                    spans[f"{paragraph.key}.{index}"] = [round(clock + item.clock(a), 4), round(clock + item.clock(b), 4)]
                words[paragraph.key] = [[at, round(clock + item.clock(moment), 4)] for at, moment in item.words]
            starts[paragraph.key] = clock
            clock += seconds + gap + silences["after"].get(paragraph.key, 0.0)
    starts[max(parts) + 1] = clock
    spans["words"] = words
    times = timing(script, short, pace, spans)
    assert abs(times.length - clock) < 1e-3, (times.length, clock)
    assert all(abs(times.at(key) - starts[key]) < 1e-3 for key in takes), "the film's clock and this one disagree"

    # ---- the sound on that clock: each paragraph with a little of its own room, and the room's quiet between
    total = int(math.ceil(clock * RATE))
    voice, cover, bed = np.zeros(total, dtype=np.float32), np.zeros(total, dtype=np.float32), np.zeros(total, dtype=np.float32)
    for key, (number, item) in takes.items():
        samples, gain, at = heard[number].samples, 10.0 ** (gains[number] / 20.0), starts[key]
        for index, (a, b) in enumerate(item.pieces):
            first, last = index == 0, index == len(item.pieces) - 1
            # its own room on either side, and never so much that two paragraphs' rooms lie on top of each other
            lead = min(item.pre, 0.4 * gap) if first else CROSS / 2
            tail = min(item.post, 0.55 * gap) if last else CROSS / 2
            clip = samples[max(int(round((a - lead) * RATE)), 0):int(round((b + tail) * RATE))] * gain
            shape = np.ones(len(clip), dtype=np.float32)
            # the fades take the outer part of that room only: a weak first or last sound just outside what was
            # found keeps its full level
            rise = max(int(0.4 * lead * RATE), int(0.015 * RATE)) if first else int(CROSS * RATE)
            fall = max(int(0.5 * tail * RATE), int(0.03 * RATE)) if last else int(CROSS * RATE)
            rise, fall = min(rise, len(clip) // 2), min(fall, len(clip) // 2)
            shape[:rise] = np.sin(np.linspace(0.0, np.pi / 2, rise))
            shape[len(clip) - fall:] = np.cos(np.linspace(0.0, np.pi / 2, fall))
            where = max(int(round((at - lead) * RATE)), 0)
            count = min(len(clip), total - where)
            voice[where:where + count] += clip[:count] * shape[:count]
            cover[where:where + count] += shape[:count] ** 2
            at += b - a
    edge = int(0.2 * RATE)
    for number in sorted(parts):
        source = number if number in heard else min(heard, key=lambda other: abs(other - number))
        gain = 10.0 ** (gains[source] / 20.0)
        pieces = [heard[source].samples[int(a * RATE):int(b * RATE)] * gain for a, b in heard[source].quiet if b - a >= 0.4]
        a, b = max(int(starts[number] * RATE) - edge // 2, 0), min(int(starts[number + 1] * RATE) + edge // 2, total)
        room = tile(pieces, b - a)
        if len(room) > 2 * edge:
            room[:edge] *= np.sin(np.linspace(0.0, np.pi / 2, edge))
            room[-edge:] *= np.cos(np.linspace(0.0, np.pi / 2, edge))
        bed[a:b] += room
    return spans, starts, clock, voice + bed * np.sqrt(np.clip(1.0 - cover, 0.0, 1.0)), gains


def fit(args) -> int:
    short = args.short
    gap = args.gap if args.gap is not None else (0.35 if short else 0.6)
    parts = read_script(args.script, SECTIONS[short])
    folder, out = Path(args.recordings), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for number in parts:
        stem = "short" if short else f"part{number}"
        found = sorted(path for path in folder.iterdir() if path.is_file() and path.stem.lower() == stem and path.suffix.lower() in SOUNDS)
        if len(found) > 1:
            raise SystemExit(f"more than one recording for {stem}: {', '.join(path.name for path in found)}")
        if found:
            files[number] = found[0]
    if not files:
        raise SystemExit(f"no recording named {'short' if short else 'part0, part1, ...'} in {folder}")

    heard = {number: listen(decode(path)) for number, path in files.items()}
    chosen = {number: choose(parts[number], heard[number]) for number in files}
    if len(files) >= 3:                                  # a part's pace is held near the pace of the others
        paces = {number: found[2] for number, found in chosen.items()}
        for number in files:
            usual = float(np.median([pace for other, pace in paces.items() if other != number]))
            chosen[number] = choose(parts[number], heard[number], usual)
    told, deaf = {}, "it was left out (--deaf)" if args.deaf else ""
    for number in files:                                 # a second pair of ears, where there is one
        if not deaf:
            told[number], deaf = recognise(heard[number], spoken_words(parts[number])[0], out / "words", files[number].stem)
    takes = {}
    for number in files:
        for item in fit_part(parts[number], heard[number], chosen[number][0], chosen[number][2], told.get(number)):
            takes[item.key] = (number, item)
    spans, starts, clock, raw, gains = lay(args.script, short, parts, takes, heard, gap, args.pace)
    write_wav(out / "narration_raw.wav", raw)
    loud = even(out / "narration_raw.wav", out / "narration.wav", args.level, args.plain)
    (out / "spans.json").write_text(json.dumps(spans), encoding="utf-8")
    sources = {key: {"file": files[number].name, "start": round(item.start, 4), "end": round(item.end, 4),
                     "pieces": [[round(a, 4), round(b, 4)] for a, b in item.pieces],
                     "sentences": [[round(a, 4), round(b, 4), bool(found)] for a, b, found in item.sentences],
                     "words": [[at, round(moment, 4)] for at, moment in item.words]}
               for key, (number, item) in takes.items()}
    (out / "sources.json").write_text(json.dumps(sources), encoding="utf-8")

    # ---- the report
    name = "The Short" if short else "The long video"
    report = [f"{name}: {len(files)} of {len(parts)} parts recorded. Film length {stamp(clock)}, {gap} s between paragraphs.",
              f"Loudness {loud['before']:.1f} LUFS before, {loud['after']:.1f} after, highest peak {loud['peak']:.1f} dBTP; "
              f"{loud['squeeze']} compression; "
              + (f"the loudest peaks were held back by up to {loud['held']:.1f} dB." if loud["held"] > 0.05 else "no peak had to be held back.")
              + (f" That is {loud['short']:.1f} dB short of {args.level:.0f} LUFS: the peaks would have had to be held back by more than {HELD:.0f} dB."
                 if loud["short"] > 0.05 else "")]
    if short and clock > 60.0:
        report.append(f"THE SHORT RUNS {stamp(clock)}, OVER A MINUTE: read it faster, or its title cannot say \"under a minute\".")
    if deaf:
        report.append(f"No speech recogniser was asked: {deaf}. The paragraphs were found by their silences alone, and the words "
                      "inside them are placed by their letters.")
    else:
        by_ear = sum(1 for _, item in takes.values() if item.heard)
        report.append(f"Windows' speech recogniser heard the words of {by_ear} of {len(takes)} paragraphs where the silences had "
                      "placed them; in those, every word has the time it was heard at.")
    listen_to = []
    for number in sorted(parts):
        if number not in files:
            report.append(f"\npart {number}: NOT RECORDED. Its time in the film is its words at {args.pace:.0f} a minute.")
            continue
        sound, mine = heard[number], [item for key, (n, item) in takes.items() if n == number]
        said = sum(item.seconds for item in mine)
        report.append(f"\npart {number}: {files[number].name}, {stamp(len(sound.samples) / RATE)} long. "
                      f"{sum(paragraph.words for paragraph in parts[number]) / said * 60.0:.0f} words a minute; "
                      f"speech at {sound.level:.0f} dB over a room at {sound.floor:.0f} dB; level moved by {gains[number]:+.1f} dB.")
        if sound.level - sound.floor < 25.0:
            report.append("  THE ROOM IS LOUD against the voice: the pauses may be found wrongly, and the hiss will be heard.")
        if not sound.quiet:
            report.append("  No clean silence of a second was found, so the pauses between paragraphs are digital silence.")
        for paragraph in parts[number]:
            item = takes[paragraph.key][1]
            guessed = sum(1 for _, _, found in item.sentences if not found)
            flags = []
            if abs(item.off) > 2.0:
                flags.append(f"{'LONG' if item.ratio > 1 else 'SHORT'} for its words ({item.ratio:.2f} of the speech expected)")
            if item.note:
                flags.append(item.note)
            if guessed and not item.heard:
                flags.append(f"{guessed} of {len(item.sentences)} sentence ends reckoned, not heard")
            if item.unsure:
                flags.append("the recogniser was unsure of: " + ", ".join(item.unsure))
            report.append(f"  {paragraph.key:5s} {stamp(item.start)} to {stamp(item.end)} in the file, {item.seconds:5.1f} s, "
                          f"film {stamp(starts[paragraph.key])}" + ("   <- " + "; ".join(flags) if flags else ""))
            if (item.note and not item.heard) or (flags and "for its words" in flags[0]):
                listen_to.append(f"{paragraph.key} at {stamp(starts[paragraph.key])}")
        home = spoken_words(parts[number])[1]
        for take in chosen[number][1]:
            a, b = sound.span(take)
            measure = sound.unlike[take]
            if sound.again[take] > 0.5:
                why = f"its first words are heard again right after it ({measure:.2f}): a false start or an earlier reading"
            elif measure is None:
                why = "too short to compare with what follows: by its length a false start or a noise"
            else:
                why = f"it does NOT start like what follows ({measure:.2f}): LISTEN, it was left out by its length alone"
                listen_to.append(f"what was left out of part {number} at {stamp(a)} in the file")
            if told.get(number):
                said = [named(parts[number], home, first, first + len(phrase) - 1) for first, phrase in told[number][take]]
                why += "; the recogniser heard " + ("; then ".join(said) if said else "no words of this part in it")
            report.append(f"  NOT USED: {stamp(a)} to {stamp(b)} in the file ({b - a:.1f} s); {why}.")
        for a, b in sound.noises:
            report.append(f"  A noise, {stamp(a)} in the file ({b - a:.2f} s), was passed over.")
    report.append("\nListen to: " + (", ".join(listen_to) if listen_to else "nothing was flagged") + ". "
                  + ("The fitting hears no words, so play the result once through." if deaf else
                     "A recogniser can mishear, and it was asked only about this script's words, so play the result once through."))
    kind = " --short" if short else ""
    report.append(f"\nNext: python -I video/film.py {args.script} data out/film.mp4{kind} --recorded {(out / 'spans.json').as_posix()} --jobs 8")
    report.append(f"then: python -I video/voice.py join out/film.mp4 {(out / 'narration.wav').as_posix()} out/final.mp4")
    (out / "report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    return 0


# ------------------------------------------------------------------------------------------------- under the film
def seconds_of(path: Path, stream: str) -> float:
    result = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", "stream=duration", "-of", "csv=p=0", str(path)],
                            capture_output=True, text=True)
    return float(result.stdout.strip().splitlines()[0])


def join(args) -> int:
    film, sound, out = Path(args.film), Path(args.sound), Path(args.out)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(film), "-i", str(sound), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "384k", "-ac", "2", "-ar", str(RATE), "-movflags", "+faststart", str(out)], check=True)
    picture, voice = seconds_of(out, "v:0"), seconds_of(out, "a:0")
    print(f"{out}: picture {picture:.2f} s, sound {voice:.2f} s")
    if abs(picture - voice) > 0.1:
        print("THE TWO LENGTHS DIFFER: the film was not drawn with this voice's spans.json")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("sheet")
    one.add_argument("script")
    one.add_argument("out")
    one.add_argument("--new")
    two = commands.add_parser("fit")
    two.add_argument("script")
    two.add_argument("recordings")
    two.add_argument("out")
    two.add_argument("--short", action="store_true")
    two.add_argument("--gap", type=float, default=None)
    two.add_argument("--pace", type=float, default=145.0)
    two.add_argument("--level", type=float, default=-14.0)
    two.add_argument("--plain", action="store_true")
    two.add_argument("--deaf", action="store_true")
    three = commands.add_parser("join")
    three.add_argument("film")
    three.add_argument("sound")
    three.add_argument("out")
    args = parser.parse_args()
    return {"sheet": sheet, "fit": fit, "join": join}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
