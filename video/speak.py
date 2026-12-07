"""The narration spoken by a voice from ElevenLabs, and laid out on the film's clock.

Usage:
    python -I video/speak.py <SCRIPT.md> <out_dir> --voice VOICE_ID [--short] [--model eleven_v4] [--key-file FILE]
                             [--format mp3_44100_192] [--stability S] [--again 3,6] [--gap S] [--pace 145]
                             [--level -14] [--plain] [--deaf]

It sends the script's spoken lines to ElevenLabs' text-to-speech service and asks for the time of every character
along with the sound: one request for each part of the long video, one for the Short (--short), a part's
paragraphs with an empty line between them and its figures written out as they are said ("1.9" goes as "one point
nine"). Then it writes into <out_dir> what video/voice.py fit writes for a recorded voice, so the rest is the same:
    spans.json          when each paragraph, sentence and word is spoken, on the film's clock (for film.py --recorded)
    narration.wav       the voice laid out on that clock, at an even level (two channels, the same voice in both)
    narration_raw.wav   the same before the level was evened (one channel)
    sources.json        where in each answer every paragraph lies
    report.txt          what was sent, what came back, and what to listen to
    speech/             every answer as it came: the sound, and the times with what was asked
    words/              what the speech recogniser was given and what it heard (see below)

The service is paid by the character, so an answer is kept and never asked for twice: a second run sends only the
parts whose text, voice, model or settings have changed. --again 3,6 has those parts spoken afresh (the Short is
part 1); the reading they replace is kept beside the new one under another name. --model is the service's name for
the model; --format the sound it sends (the default needs their Creator plan, mp3_44100_128 none). --stability
(0 to 1) overrides the voice's own setting: higher is steadier, lower livelier.
The key is read from the environment variable ELEVENLABS_API_KEY, or from a file of NAME=value lines given with
--key-file. It is sent to api.elevenlabs.io and nowhere else, and it is never written or printed. What goes to the
service is the text of the spoken lines, the voice, the model and the settings.

How an answer becomes the film's sound. The service's times say where each paragraph lies in the sound of its
part: the paragraphs are cut apart at the widest silence between the last word of one and the first word of the
next (looking a little further back where the service puts that last word late), and laid on the film's clock with
the film's own silences between them (--gap: 0.6 s, 0.35 s in the Short), each with a little of what surrounds it.
A sound that the end of an answer breaks off is left out first. --gap, --pace, --level and --plain mean what they
mean in voice.py fit.

A second pair of ears, as for a recording. A voice model can leave a word out, say one twice or add a sound that
is in no script, and the times it reports are its own account. So on Windows the speech recogniser the system
carries (System.Speech, through voice_words.ps1; it runs on this computer) is asked which words of the part's
script each paragraph's sound holds, and when each begins. A word it hears takes the moment it was heard at, as for
a recorded voice; the first word after a pause starts where the sound itself rises. The service's own times are not
used for that because they run late: on the one voice measured, by about 60 ms for the middle word and by up to
half a second, which a picture tied to the word would show. They are used for a word the recogniser did not hear,
or heard more than 0.6 s from where the service puts it (it misses a short first word after a pause, and it cannot
get into a sentence that opens on a name it would say differently): such a word takes the service's time less how
late those run in its part, kept between the words that were heard around it, and the report names the paragraph
and the words. With --deaf, or on another system, every word has the service's time. The recogniser cannot judge
how a name is said: the report lists when each name is first spoken, to be listened to.
"""
from __future__ import annotations

import argparse
import base64
import dataclasses
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from narration import SECTIONS, read_script, spoken, stamp, weight  # noqa: E402
from voice import RATE, UNSURE, cut, decode, even, lay, listen, named, recognise, settle, spoken_words, tokens, write_wav  # noqa: E402

API = "https://api.elevenlabs.io"
KINDS = ("mp3", "pcm", "wav", "opus")
PAD = 0.5                     # silence put before and after an answer, so that its first and last sound have room
SLACK = 0.25                  # how far after the moment the service gives a word its sound may be found to begin
STRAY = 0.6                   # sound this long before a paragraph's first word or after its last is named in the report
AGREE = 0.6                   # a word the recogniser puts further than this from the service's time for it was not heard
QUIET = -80.0                 # dBFS: a millisecond of an answer quieter than this is silence (see `finished`)
BROKEN = (0.05, 0.05)         # the longest sound at an answer's very end taken as broken off, and the silence before it
SECRET = re.compile(r"sk_[A-Za-z0-9]+")


# -------------------------------------------------------------------------------------------------- the service
def key_from(path: str | None) -> str:
    """The key, from the file named or from the environment."""
    if path:
        for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            found = re.match(r"\s*(?:export\s+)?ELEVENLABS_API_KEY\s*=\s*(.*?)\s*$", line)
            if found and found.group(1).strip("\"'"):
                return found.group(1).strip("\"'")
        raise SystemExit(f"no ELEVENLABS_API_KEY in {path}")
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"]
    raise SystemExit("no key: set ELEVENLABS_API_KEY, or name a file that holds it with --key-file")


def call(key: str, path: str, body: dict | None = None):
    """One request to the service: its answer as data, or the reason it gave for refusing."""
    request = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode("utf-8"),
                                     headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json",
                                              "User-Agent": "narration-tool/1.0"}, method="GET" if body is None else "POST")
    try:
        with urllib.request.urlopen(request, timeout=900) as response:
            return json.loads(response.read().decode("utf-8")), dict(response.headers)
    except urllib.error.HTTPError as error:
        reason = SECRET.sub("sk_...", error.read().decode("utf-8", errors="replace"))
        raise SystemExit(f"ElevenLabs refused {path.split('?')[0]} ({error.code}): {' '.join(reason.split())[:500]}")
    except urllib.error.URLError as error:
        raise SystemExit(f"ElevenLabs could not be reached: {error.reason}")


def wording(paragraphs) -> tuple[str, list[list[tuple[int, int]]]]:
    """A part as it is sent: its paragraphs with an empty line between them and the figures written out. Also, for
    every paragraph, where each of its written words lies in that text (first character, one past the last)."""
    text, places = "", []
    for order, paragraph in enumerate(paragraphs):
        text += "\n\n" if order else ""
        row = []
        for index, match in enumerate(re.finditer(r"\S+", paragraph.text)):
            text += " " if index else ""
            said = spoken(match.group())
            row.append((len(text), len(text) + len(said)))
            text += said
        places.append(row)
    return text, places


def moments(text: str, alignment: dict) -> tuple[list[float | None], list[float | None]]:
    """When each letter or digit of the text sent starts and ends, as the service reports it. Its characters are
    matched to ours by the letters and digits alone, so that a quotation mark or a space it wrote differently does
    not matter."""
    theirs = [(character.lower(), a, b)
              for piece, a, b in zip(alignment["characters"], alignment["character_start_times_seconds"], alignment["character_end_times_seconds"])
              for character in piece if character.isalnum()]
    ours = [index for index, character in enumerate(text) if character.isalnum()]
    if [character for character, _, _ in theirs] != [text[index].lower() for index in ours]:
        said = "".join(character for character, _, _ in theirs)
        sent = "".join(text[index].lower() for index in ours)
        at = next((index for index, (a, b) in enumerate(zip(said, sent)) if a != b), min(len(said), len(sent)))
        raise SystemExit(f"the times that came back are not of the text that was sent: after {sent[max(at - 30, 0):at]!r} "
                         f"they go on {said[at:at + 30]!r}, the text {sent[at:at + 30]!r}")
    starts, ends = [None] * len(text), [None] * len(text)
    for index, (_, a, b) in zip(ours, theirs):
        starts[index], ends[index] = a, b
    return starts, ends


def answer_for(args, stem: str, text: str, settings: dict | None, kept: Path, afresh: bool, key_of, name_of) -> tuple[dict, Path, bool]:
    """The service's answer for one part: the one kept from an earlier run if nothing that was asked has changed,
    and otherwise a new one, which is paid for. Returns what is kept with it, the sound's file, and whether it is
    new."""
    asked = {"text": text, "voice": args.voice, "model": args.model, "format": args.format, "settings": settings}
    mark = hashlib.sha1(json.dumps(asked, sort_keys=True).encode("utf-8")).hexdigest()
    note = kept / f"{stem}.json"
    if note.exists() and not afresh:
        saved = json.loads(note.read_text(encoding="utf-8"))
        if saved.get("mark") == mark and (kept / saved["sound"]).exists():
            return saved, kept / saved["sound"], False
    kind = args.format.split("_")[0]
    seed = random.SystemRandom().randrange(2 ** 32)
    body = {"text": text, "model_id": args.model, "seed": seed}
    if settings:
        body["voice_settings"] = settings
    print(f"sending {stem}: {len(text)} characters to {args.model} ...", flush=True)
    answer, headers = call(key_of(), f"/v1/text-to-speech/{args.voice}/with-timestamps?output_format={args.format}", body)
    sound = base64.b64decode(answer["audio_base64"])
    if note.exists():                                    # the reading this one replaces stays, under another name
        old = json.loads(note.read_text(encoding="utf-8"))
        count = len(list(kept.glob(f"{stem}.earlier*.json"))) + 1
        note.replace(kept / f"{stem}.earlier{count}.json")
        if (kept / old["sound"]).exists():
            (kept / old["sound"]).replace(kept / f"{stem}.earlier{count}{Path(old['sound']).suffix}")
    file = kept / f"{stem}.{'wav' if kind == 'pcm' else kind}"
    if kind == "pcm":                                    # bare samples, 16 bits, one channel: given a header
        with wave.open(str(file), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(int(args.format.split("_")[1]))
            out.writeframes(sound)
    else:
        file.write_bytes(sound)
    lower = {name.lower(): value for name, value in headers.items()}
    saved = {"mark": mark, "asked": asked, "seed": seed, "sound": file.name, "made": time.strftime("%Y-%m-%d %H:%M"),
             "voice_name": name_of(), "characters": int(lower["character-cost"]) if lower.get("character-cost", "").isdigit() else len(text),
             "request": lower.get("request-id"), "alignment": answer.get("alignment"),
             "normalized_alignment": answer.get("normalized_alignment")}
    note.write_text(json.dumps(saved), encoding="utf-8")
    return saved, file, True


# ------------------------------------------------------------------------------------- an answer, cut into paragraphs
def finished(samples: np.ndarray) -> tuple[np.ndarray, float]:
    """An answer less a sound that the end of its stream broke off, and how long that sound was (0.0 for none). The
    fourth film's part 6 ends 8 ms into a sound that rises to -37 dBFS, 0.1 s after its last word has died away: the
    room kept after its last paragraph ran into it, and the jump to the silence laid after it was a click in the film
    (7 December 2026). So a sound at an answer's very end, no longer than BROKEN[0] and after at least BROKEN[1] of
    silence, is left out. An answer that ends in silence, or in a longer sound, is kept whole."""
    step, longest, before = RATE // 1000, round(BROKEN[0] * 1000), round(BROKEN[1] * 1000)
    count, width = len(samples) // step, longest + before + 1
    if count < width:
        return samples, 0.0
    tail = samples[(count - width) * step:count * step].astype(np.float64).reshape(width, step)
    loud = 20.0 * np.log10(np.sqrt(np.mean(tail ** 2, axis=1)) + 1e-12) > QUIET
    ends = 0                                             # the loud milliseconds the answer ends in
    while ends < width and loud[width - 1 - ends]:
        ends += 1
    if not ends or ends > longest or loud[width - ends - before:width - ends].any():
        return samples, 0.0
    keep = (count - ends) * step
    return samples[:keep], (len(samples) - keep) / RATE


def share(runs: list[tuple[float, float]], firsts: list[float], lasts: list[float]):
    """Which runs of sound hold which paragraph of a part: the runs, for each paragraph the index of its last run,
    and for each paragraph what the report should say of how it was parted from the one before ("" for nothing).
    Two paragraphs are parted at the widest silence that lies after the moment the earlier one's last word starts
    and ends by the moment the later one's first word starts (or SLACK after it). The service can put a last word
    later than it was said: the fourth film's "hidden." (4.3) ended at 58.14 s, before a pause of 0.75 s, and the
    service has it start at 58.32, so the pause lay inside the word by its account and 4.4 was cut 40 ms into its
    first word (7 December 2026). So where no silence lies there, one is looked for from AGREE before that word.
    Where there is still none, the run both are in is split at the later one's first word."""
    runs, ends, parted, low = list(runs), [], [""] * len(firsts), 0
    for order in range(len(firsts) - 1):
        after, before = lasts[order], firsts[order + 1]
        for back in (0.0, AGREE):
            between = [index for index in range(low, len(runs) - 1)
                       if runs[index][1] > after - back and runs[index + 1][0] <= before + SLACK]
            if between:
                break
        if between:
            last = max(between, key=lambda index: runs[index + 1][0] - runs[index][1])
            if back:
                parted[order + 1] = "parted from the paragraph before at a silence that the service's times put inside its last word"
        else:
            last = max([index for index in range(low, len(runs)) if runs[index][0] <= before] or [low])
            a, b = runs[last]
            at = min(max(before - 0.01, a + 0.02), b - 0.02)
            runs[last:last + 1] = [(a, at), (at, b)]
            parted[order + 1] = "NO SILENCE BEFORE IT: it was cut from the paragraph before inside the sound"
        ends.append(last)
        low = last + 1
    ends.append(len(runs) - 1)
    return runs, ends, parted


def names(parts) -> list[tuple[str, str, int]]:
    """The names in a script, each with the paragraph it is first met in and its place in that paragraph's text. A
    name is a run of words that are written with a capital somewhere inside a sentence."""
    def bare(word: str) -> str:
        return re.sub(r"'s$|[^A-Za-z]", "", word.replace("’", "'").rstrip(".,;:?!\"')"))

    inside = set()
    for paragraphs in parts.values():
        for paragraph in paragraphs:
            for sentence in paragraph.sentences:
                words = sentence.split()
                for before, word in zip(words, words[1:]):
                    quoted = word[0] in "\"'“‘" or before.endswith(":")       # the first word of a quotation is no name
                    if len(bare(word)) > 1 and word[0].isupper() and not quoted:
                        inside.add(bare(word))
    found, seen = [], set()
    for paragraphs in parts.values():
        for paragraph in paragraphs:
            run: list[tuple[int, str]] = []
            for match in [*re.finditer(r"\S+", paragraph.text), None]:
                if match and bare(match.group()) in inside:
                    run.append((match.start(), bare(match.group())))
                    if not re.search(r"[.,;:?!][\"')]*$", match.group()):
                        continue                         # a name runs on until a mark or another kind of word
                name = " ".join(word for _, word in run)
                if run and name not in seen:
                    seen.add(name)
                    found.append((name, paragraph.key, run[0][0]))
                run = []
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("script")
    parser.add_argument("out")
    parser.add_argument("--voice", required=True)
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--model", default="eleven_v4")
    parser.add_argument("--key-file")
    parser.add_argument("--format", default="mp3_44100_192")
    parser.add_argument("--stability", type=float, default=None)
    parser.add_argument("--again", default="")
    parser.add_argument("--gap", type=float, default=None)
    parser.add_argument("--pace", type=float, default=145.0)
    parser.add_argument("--level", type=float, default=-14.0)
    parser.add_argument("--plain", action="store_true")
    parser.add_argument("--deaf", action="store_true")
    args = parser.parse_args()
    short = args.short
    gap = args.gap if args.gap is not None else (0.35 if short else 0.6)
    parts = read_script(args.script, SECTIONS[short])
    out = Path(args.out)
    kept = out / "speech"
    kept.mkdir(parents=True, exist_ok=True)
    afresh = {int(number) for number in args.again.split(",") if number.strip()}
    if afresh - set(parts):
        raise SystemExit(f"--again names parts that are not in the script: {sorted(afresh - set(parts))}")
    if args.format.split("_")[0] not in KINDS:
        raise SystemExit(f"--format {args.format}: use one of the service's {', '.join(KINDS)} formats")

    held: dict = {}

    def key_of() -> str:                                 # read only once something has to be asked
        if "key" not in held:
            held["key"] = key_from(args.key_file)
        return held["key"]

    def name_of() -> str | None:                         # what the service calls the voice
        if "name" not in held:
            held["name"] = call(key_of(), f"/v1/voices/{args.voice}")[0].get("name")
        return held["name"]

    settings = None
    if args.stability is not None:                       # the voice's own settings, with the one that was asked for
        settings, _ = call(key_of(), f"/v1/voices/{args.voice}/settings")
        settings = {**{name: value for name, value in settings.items() if value is not None}, "stability": args.stability}

    # ---- every part's answer, and its paragraphs in it
    heard, takes, facts, sent, deaf = {}, {}, {}, 0, "it was left out (--deaf)" if args.deaf else ""
    unheard = 0                                          # words the recogniser did not hear
    later: list[tuple[float, str, str]] = []             # the service's time for a word, less the time the recogniser heard it at
    for number, paragraphs in parts.items():
        stem = "short" if short else f"part{number}"
        text, places = wording(paragraphs)
        saved, file, new = answer_for(args, stem, text, settings, kept, number in afresh, key_of, name_of)
        if not saved.get("alignment"):
            raise SystemExit(f"{stem}: the service sent the sound without the times of its characters")
        sent += saved["characters"] if new else 0
        samples, broken = finished(decode(file))
        pad = np.zeros(int(PAD * RATE), dtype=np.float32)
        sound = listen(np.concatenate([pad, samples, pad]))
        starts, ends = moments(text, saved["alignment"])
        rows = [tokens(paragraph) for paragraph in paragraphs]
        said, done = [], []                              # for every written word: when it starts, and when its last letter ends
        for row in places:
            said.append([next((starts[at] + PAD for at in range(a, b) if starts[at] is not None), None) for a, b in row])
            done.append([next((ends[at] + PAD for at in range(b - 1, a - 1, -1) if ends[at] is not None), None) for a, b in row])
        firsts = [next(moment for moment in row if moment is not None) for row in said]
        lasts = [next(moment for moment in reversed(row) if moment is not None) for row in said]
        used = [sound.runs[index] for take in sound.takes for index in take]     # a noise on its own is left out
        runs, last_run, parted = share(used, firsts, lasts)
        first_run = [0] + [index + 1 for index in last_run[:-1]]
        rate = sum(weight(paragraph.text) for paragraph in paragraphs) / sum(b - a for a, b in runs)
        words, home = spoken_words(paragraphs)
        told = None
        if not deaf:                                     # a second pair of ears, where there is one: each paragraph's sound
            ears = dataclasses.replace(sound, runs=runs, takes=[list(range(a, b + 1)) for a, b in zip(first_run, last_run)],
                                       again=[0.0] * len(paragraphs), unlike=[None] * len(paragraphs))
            told, deaf = recognise(ears, words, out / "words", stem)
        # what the recogniser heard of each paragraph: its time for every written word that it heard where the service
        # says the word is, and how late the service's times run against those in this part
        ear: list[list[float | None]] = [[None] * len(row) for row in rows]
        found_in = []
        for order in range(len(paragraphs) if told is not None else 0):
            wanted = [index for index, (o, _) in enumerate(home) if o == order]
            seen = {first + k: found for first, phrase in told[order] for k, found in enumerate(phrase)}
            lead: dict = {}                              # the first spoken word of each written one
            for index in wanted:
                lead.setdefault(home[index][1], index)
            for at, (row, theirs) in enumerate(zip(rows[order], said[order])):
                found = seen.get(lead.get(row[0], -1))
                if found and (theirs is None or abs(found[0] - theirs) <= AGREE):
                    ear[order][at] = found[0]
            found_in.append((wanted, seen, lead))
        both = [theirs - own for order in range(len(paragraphs)) for theirs, own in zip(said[order], ear[order])
                if theirs is not None and own is not None]
        usual = float(np.median(both)) if both else 0.0
        for order, paragraph in enumerate(paragraphs):
            mine, letters = runs[first_run[order]:last_run[order] + 1], [row[1] for row in rows[order]]
            by_ear, unsure, notes = False, (), []
            if parted[order]:
                notes.append(parted[order])
            end = next(moment for moment in reversed(done[order]) if moment is not None)
            if firsts[order] - mine[0][0] > STRAY:
                notes.append(f"{firsts[order] - mine[0][0]:.1f} s of sound before its first word")
            if mine[-1][1] - end > STRAY:
                notes.append(f"{mine[-1][1] - end:.1f} s of sound after its last word")
            if told is None:
                times, taken = settle(said[order], letters, mine)                # by the service's account
            else:
                wanted, seen, lead = found_in[order]
                first_of = {index: at for at, row in enumerate(rows[order]) for index in [lead.get(row[0])] if index is not None}
                lost = [index for index in wanted if index not in seen or (index in first_of and ear[order][first_of[index]] is None)]
                others = sorted(index for index in seen if not wanted or not wanted[0] <= index <= wanted[-1])
                guess = list(ear[order])
                for at, theirs in enumerate(said[order]):                        # a word it did not hear: where the service puts
                    if guess[at] is None and theirs is not None and rows[order][at][0] in lead:     # it, less its usual lateness,
                        before = next((moment for moment in reversed(ear[order][:at]) if moment is not None), None)     # and between
                        after = next((moment for moment in ear[order][at + 1:] if moment is not None), None)    # the words it heard
                        moment = theirs - usual if before is None else max(theirs - usual, before)
                        guess[at] = moment if after is None else min(moment, after)
                times, taken = settle(guess, letters, mine)
                if others:
                    notes.append(f"THE RECOGNISER HEARD OTHER WORDS HERE: {named(paragraphs, home, others[0], others[-1])}")
                if lost:
                    notes.append(f"THE RECOGNISER DID NOT HEAR {len(lost)} OF ITS {len(wanted)} WORDS (" + " ".join(words[index] for index in lost[:6])
                                 + (" ..." if len(lost) > 6 else "") + "): those have the service's times, less how late they usually run")
                    unheard += len(lost)
                elif wanted and not others:
                    weak = sorted((seen[index][1], words[index]) for index in wanted if seen[index][1] < UNSURE)
                    by_ear, unsure = True, tuple(word for _, word in weak[:4])
                    later += [(moment - used_, paragraph.key, paragraph.text[row[0]:].split()[0])
                              for row, moment, used_ in zip(rows[order], said[order], times) if moment is not None]
            around =(runs[first_run[order] - 1][1] if first_run[order] else 0.0,
                      runs[last_run[order] + 1][0] if last_run[order] + 1 < len(runs) else len(sound.samples) / RATE)
            takes[paragraph.key] = (number, cut(paragraph, rows[order], mine, times, taken, around, rate, notes, by_ear, unsure))
        heard[number] = sound
        facts[number] = {"saved": saved, "file": file, "new": new, "seconds": len(samples) / RATE, "broken": broken}

    spans, starts, clock, raw, gains = lay(args.script, short, parts, takes, heard, gap, args.pace)
    write_wav(out / "narration_raw.wav", raw)
    loud = even(out / "narration_raw.wav", out / "narration.wav", args.level, args.plain)
    (out / "spans.json").write_text(json.dumps(spans), encoding="utf-8")
    sources = {key: {"file": f"speech/{facts[number]['file'].name}", "start": round(item.start - PAD, 4), "end": round(item.end - PAD, 4),
                     "pieces": [[round(a - PAD, 4), round(b - PAD, 4)] for a, b in item.pieces],
                     "sentences": [[round(a - PAD, 4), round(b - PAD, 4), bool(found)] for a, b, found in item.sentences],
                     "words": [[at, round(moment - PAD, 4)] for at, moment in item.words]}
               for key, (number, item) in takes.items()}
    (out / "sources.json").write_text(json.dumps(sources), encoding="utf-8")

    # ---- the report
    name = "The Short" if short else "The long video"
    voice_name = next((fact["saved"].get("voice_name") for fact in facts.values() if fact["saved"].get("voice_name")), None)
    fresh = sum(1 for fact in facts.values() if fact["new"])
    report = [f"{name}, spoken by the voice {voice_name or ''} ({args.voice}) with the model {args.model}, sound as {args.format}, ".replace("  ", " ")
              + (f"settings {settings}." if settings else "the voice's own settings."),
              f"{sent} characters were sent and paid for in this run ({fresh} of {len(facts)} parts)"
              + ("." if fresh == len(facts) else "; the other parts' answers were kept from earlier runs."),
              f"Film length {stamp(clock)}, {gap} s between paragraphs.",
              f"Loudness {loud['before']:.1f} LUFS before, {loud['after']:.1f} after, highest peak {loud['peak']:.1f} dBTP; "
              f"{loud['squeeze']} compression; "
              + (f"the loudest peaks were held back by up to {loud['held']:.1f} dB." if loud["held"] > 0.05 else "no peak had to be held back.")
              + (f" That is {loud['short']:.1f} dB short of {args.level:.0f} LUFS: the peaks would have had to be held back by more than that."
                 if loud["short"] > 0.05 else "")]
    if fresh:
        try:
            plan, _ = call(key_of(), "/v1/user/subscription")
            reset = plan.get("next_character_count_reset_unix")
            report.insert(2, f"The account has used {plan.get('character_count')} of {plan.get('character_limit')} characters"
                             + (f"; the count starts again on {time.strftime('%d %B %Y', time.localtime(reset))}." if reset else "."))
        except SystemExit:
            pass
    if short and clock > 60.0:
        report.append(f"THE SHORT RUNS {stamp(clock)}, OVER A MINUTE: its title cannot say \"under a minute\".")
    listen_to = []
    for number in sorted(parts):
        fact, paragraphs = facts[number], parts[number]
        mine = [takes[paragraph.key][1] for paragraph in paragraphs]
        report.append(f"\npart {number}: {fact['file'].name}, {stamp(fact['seconds'])} long, made {fact['saved']['made']} (seed {fact['saved']['seed']}). "
                      f"{sum(paragraph.words for paragraph in paragraphs) / sum(item.seconds for item in mine) * 60.0:.0f} words a minute; "
                      f"level moved by {gains[number]:+.1f} dB."
                      + (f" Its sound ended {fact['broken'] * 1000:.0f} ms into a new sound, which was left out." if fact["broken"] else ""))
        for paragraph, item in zip(paragraphs, mine):
            flags = []
            if abs(item.off) > 2.0:
                flags.append(f"{'SLOW' if item.ratio > 1 else 'FAST'} for its words ({item.ratio:.2f} of the part's pace)")
            if item.note:
                flags.append(item.note)
                listen_to.append(f"{paragraph.key} at {stamp(starts[paragraph.key])}")
            if item.unsure:
                flags.append("the recogniser was unsure of: " + ", ".join(item.unsure))
            report.append(f"  {paragraph.key:5s} {stamp(item.start - PAD)} to {stamp(item.end - PAD)} in the file, {item.seconds:5.1f} s, "
                          f"film {stamp(starts[paragraph.key])}" + ("   <- " + "; ".join(flags) if flags else ""))
    if deaf:
        report.append(f"\nNo speech recogniser was asked: {deaf}. Every word has the time the service gave it, and nothing but the "
                      "service's own account says that every word is there.")
    else:
        by_ear = sum(1 for _, item in takes.values() if item.heard)
        far = max(later, key=lambda row: abs(row[0])) if later else None
        report.append(f"\nWindows' speech recogniser heard every word, in order, of {by_ear} of {len(takes)} paragraphs; in those, every "
                      "word has the time it was heard at."
                      + (f" In the other {len(takes) - by_ear} it missed {unheard} words in all, each named above: the words it did hear "
                         "there have its times too." if by_ear < len(takes) else "")
                      + (f" In the paragraphs heard whole, the service's own times lie {np.median([d for d, _, _ in later]) * 1000:+.0f} ms "
                         f"from the heard ones (middle), within {np.percentile([abs(d) for d, _, _ in later], 90) * 1000:.0f} ms for nine words in ten, and "
                         f"{far[0] * 1000:+.0f} ms at most (\"{far[2]}\" in {far[1]})." if far else ""))
    when = {key: {int(at): moment for at, moment in rows} for key, rows in spans["words"].items()}
    called = [f"{known} {stamp(when[key][at])}" for known, key, at in names(parts) if at in when.get(key, {})]
    report.append("\nNames, at their first mention (listen to how each is said): " + (", ".join(called) if called else "none") + ".")
    report.append("Listen to: " + (", ".join(listen_to) if listen_to else "nothing was flagged") + ". "
                  "No check here hears how a word is said or how the voice carries a sentence, so play the result once through.")
    kind = " --short" if short else ""
    report.append(f"\nNext: python -I video/film.py {args.script} data out/film.mp4{kind} --recorded {(out / 'spans.json').as_posix()} --jobs 8")
    report.append(f"then: python -I video/voice.py join out/film.mp4 {(out / 'narration.wav').as_posix()} out/final.mp4")
    (out / "report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
