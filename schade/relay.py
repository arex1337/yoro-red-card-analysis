"""The long video's recorded voice laid again on this film's own clock, without asking the service for anything.

Usage:
    python -I schade/relay.py <SCRIPT.md> <voice_dir> <out_dir> [--drop 8.1]

`video/speak.py` lays a recording on the first video's clock (`LONG` in video/narration.py): 5.0 s of silence after
paragraph 7.3 and nothing after 7.6 or 8.4. This film's clock (`LONG` in schade/cut.py) has nothing after 7.3, 3.0 s
after 7.6 (the answer card) and 5.0 s after its last paragraph (the end cards). Drawn on speak.py's spans, part 7 held
5.6 s of dead air and part 8's pictures started 2.5 s after its voice (found on 2 December, when `voice.py join`
reported the film 5 s longer than its sound).

Here every paragraph keeps its own sound, words and length, and only the silences between paragraphs change: a run of
paragraphs that keeps its distances is copied as it is, and the sound is cut only in the digital silence between two
paragraphs whose distance changes, where each side's sound starts and ends. The new spans are the old ones moved by
each paragraph's shift, and narration.wav is as long as the film. Writes spans.json, narration.wav and report.txt
into <out_dir> for `schade/cut.py --recorded` and `video/voice.py join`.

--drop leaves out a paragraph that was recorded but has since been cut from the script (part 8's first, a correction
about the club camera's speed, cut on 2 December). Its sound, one block between two stretches of digital silence, is
silenced before anything moves, and the later paragraphs of its part take the numbers the script now gives them
(8.2 becomes 8.1, and so on).
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _path in (ROOT, ROOT / "video"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import numpy as np  # noqa: E402

from narration import Timing, read_script, stamp  # noqa: E402
from schade.cut import LONG, SECTIONS  # noqa: E402

RATE = 48000
REACH = 0.5        # how far past a paragraph's last word (or before its first) its own sound is looked for
QUIET = 0.1        # the shortest digital silence that can part a dropped paragraph's sound from its neighbours'


def read(path: Path) -> np.ndarray:
    result = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
                            capture_output=True, check=True)
    return np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2).copy()


def write(path: Path, sound: np.ndarray) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", str(path)], input=sound.astype("<f4").tobytes(), check=True)


def drop(spans: dict, sound: np.ndarray, key: str) -> tuple[dict, str]:
    """`key`'s paragraph left out of a recording: its sound silenced in place, and the later paragraphs of its part
    numbered down by one, as the script numbers them once the paragraph is gone."""
    if key not in spans or key.count(".") != 1:
        raise SystemExit(f"--drop {key}: no such paragraph in the recording")
    a, b = spans[key]
    silent = np.concatenate(([False], np.abs(sound).max(axis=1) == 0.0, [False])).astype(np.int8)
    edges = np.diff(silent)
    quiet = [(s, e) for s, e in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)) if e - s >= QUIET * RATE]
    before = [e for s, e in quiet if e <= a * RATE]
    after = [s for s, e in quiet if s >= b * RATE]
    if not before or not after:
        raise SystemExit(f"--drop {key}: no digital silence on both sides of its sound")
    start, end = int(before[-1]), int(after[0])
    order = sorted((value[0], name) for name, value in spans.items() if name not in ("gap", "words") and name.count(".") == 1)
    names = [name for _, name in order]
    place = names.index(key)
    if place > 0 and spans[names[place - 1]][1] > start / RATE:
        raise SystemExit(f"--drop {key}: its sound reaches back into {names[place - 1]}")
    if place + 1 < len(names) and spans[names[place + 1]][0] < end / RATE:
        raise SystemExit(f"--drop {key}: its sound runs on into {names[place + 1]}")
    sound[start:end] = 0.0

    part, number = (int(bit) for bit in key.split("."))

    def renamed(name: str) -> str | None:
        bits = name.split(".")
        if int(bits[0]) != part or int(bits[1]) < number:
            return name
        if int(bits[1]) == number:
            return None
        return ".".join([bits[0], str(int(bits[1]) - 1)] + bits[2:])

    kept = {"gap": spans["gap"]}
    for name, value in spans.items():
        if name not in ("gap", "words") and renamed(name):
            kept[renamed(name)] = value
    kept["words"] = {renamed(name): value for name, value in spans["words"].items() if renamed(name)}
    moved = [f"{name} as {renamed(name)}" for name in names if name.split(".")[0] == str(part) and renamed(name) not in (None, name)]
    return kept, (f"{key} left out: its sound, {stamp(start / RATE)} to {stamp(end / RATE)} of the recording "
                  f"({(end - start) / RATE:.2f} s), silenced; " + (", ".join(moved) or "nothing renumbered") + ".")


def main() -> int:
    arguments = sys.argv[1:]
    dropped = None
    if "--drop" in arguments:
        at = arguments.index("--drop")
        dropped = arguments[at + 1]
        del arguments[at:at + 2]
    script, voice, out = arguments[0], Path(arguments[1]), Path(arguments[2])
    spans = json.loads((voice / "spans.json").read_text(encoding="utf-8"))
    old = read(voice / "narration.wav")
    notes = []
    if dropped:
        spans, note = drop(spans, old, dropped)
        notes.append(note)
    parts = read_script(script, SECTIONS[False])
    order = [paragraph for number in sorted(parts) for paragraph in parts[number]]
    missing = [paragraph.key for paragraph in order if paragraph.key not in spans]
    if missing:
        raise SystemExit(f"not recorded: {', '.join(missing)}")
    extra = sorted(set(name for name in spans if name.count(".") == 1) - set(paragraph.key for paragraph in order))
    if extra:
        raise SystemExit(f"recorded but not in the script: {', '.join(extra)} (leave it out with --drop)")
    gap = spans["gap"]

    # ---- this film's clock, by the sums of narration.Timing, with each paragraph as long as its recording
    clock, start = 0.0, {}
    for number in sorted(parts):
        clock += LONG["lead"]
        for paragraph in parts[number]:
            clock += LONG["before"].get(paragraph.key, 0.0)
            a, b = spans[paragraph.key]
            start[paragraph.key] = clock
            clock += (b - a) + gap + LONG["after"].get(paragraph.key, 0.0)
    length = clock
    shift = {key: int(round((start[key] - spans[key][0]) * RATE)) for key in start}   # in samples

    # ---- runs of paragraphs that move together
    runs = []
    for paragraph in order:
        if runs and shift[runs[-1][-1]] == shift[paragraph.key]:
            runs[-1].append(paragraph.key)
        else:
            runs.append([paragraph.key])

    loud = np.abs(old).max(axis=1) > 0.0
    total = int(math.ceil(length * RATE))
    new = np.zeros((total, 2), dtype=np.float32)
    lines = []

    def last_sound(after: float, before: float) -> int:
        a, b = int(after * RATE), min(int(before * RATE), len(old))
        found = np.nonzero(loud[a:b])[0]
        return a + int(found[-1]) + 1 if found.size else a

    def first_sound(after: float, before: float) -> int:
        a, b = max(int(after * RATE), 0), int(before * RATE)
        found = np.nonzero(loud[a:b])[0]
        return a + int(found[0]) if found.size else b

    placed_end = 0
    for index, run in enumerate(runs):
        first, last = run[0], run[-1]
        if index == 0:
            a = 0
        else:
            before = runs[index - 1][-1]
            middle = (spans[before][1] + spans[first][0]) / 2.0
            a = first_sound(max(spans[first][0] - REACH, middle), spans[first][0])
        if index == len(runs) - 1:
            b = len(old)
        else:
            after = runs[index + 1][0]
            middle = (spans[last][1] + spans[after][0]) / 2.0
            b = last_sound(spans[last][1], min(spans[last][1] + REACH, middle))
        where = a + shift[first]
        if where < placed_end:
            raise SystemExit(f"{first} would start over the sound before it")
        count = min(b - a, total - where)
        new[where:where + count] = old[a:a + count]
        placed_end = where + count
        moved = shift[first] / RATE
        lines.append(f"{first} to {last}: " + ("in place" if shift[first] == 0 else
                                               f"{'later' if moved > 0 else 'earlier'} by {abs(moved):.2f} s") +
                     f", film {stamp(spans[first][0] + moved)} to {stamp(spans[last][1] + moved)}")
    if placed_end < len(old) + shift[runs[-1][0]] and placed_end < total:
        raise SystemExit("the end of the voice did not fit")
    if np.abs(old).sum() and abs(float(np.abs(new).sum()) - float(np.abs(old).sum())) > 1e-3 * float(np.abs(old).sum()):
        raise SystemExit("some of the voice was lost in the move")

    # ---- the spans, moved with their paragraphs
    moved = {"gap": gap}
    for key, value in spans.items():
        if key in ("gap", "words"):
            continue
        home = ".".join(key.split(".")[:2])
        moved[key] = [round(value[0] + shift[home] / RATE, 4), round(value[1] + shift[home] / RATE, 4)]
    moved["words"] = {key: [[at, round(moment + shift[key] / RATE, 4)] for at, moment in times]
                      for key, times in spans["words"].items()}
    times = Timing(parts, recorded=moved, **LONG)
    assert abs(times.length - length) < 1e-3, (times.length, length)
    assert all(abs(times.at(paragraph.key) - moved[paragraph.key][0]) < 1e-3 for paragraph in order), "clocks disagree"

    out.mkdir(parents=True, exist_ok=True)
    (out / "spans.json").write_text(json.dumps(moved, indent=1), encoding="utf-8")
    write(out / "narration.wav", new)
    report = [f"The long video's voice from {voice}, laid on this film's clock (LONG in schade/cut.py); nothing sent.",
              f"Film length {stamp(length)} (the recording runs {stamp(len(old) / RATE)} on the first video's clock)."]
    report += notes + [""] + lines
    (out / "report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
