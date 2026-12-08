"""What's still blacked out? in look A, cut to its narration script, and with --short the upright Short.

Usage:
    python -I city-redactions/cut.py <SCRIPT.md> <out> [--short] [--fps 50] [--from S] [--to S] [--stills T,T,...]
                                     [--sentences] [--captions] [--jobs N] [--keep-pieces] [--pace 160]
                                     [--recorded spans.json] [--timing] [--work FOLDER]

The fourth video's driver (`city-proof/cut.py`) for this film: the same beats, dissolves, captions and options. <out>
is the MP4 to write; with --stills, the folder for single pictures at those seconds of the film; with --sentences, the
folder for one picture per spoken sentence, taken two thirds of the way through it. --captions writes the narration
under the picture, for watching a cut that has no voice yet. Until the voice is recorded the times come from the word
count at --pace words a minute (the script's timings assume 160); --recorded gives the real times, as
`video/voice.py` writes them. --jobs splits the film between that many processes and joins their pieces;
--keep-pieces renders only the pieces that are missing or short. --timing prints when every part and beat falls and
stops. --work is the folder with the inventories (by default work/city-redactions/).

The beats of part N are in partN.py and the Short's in vertical.py; the pages are drawn by sheets.py from what
decision.py reads. The folders' names hold a hyphen, which Python cannot import, so this one is loaded here as the
package `crd` and the fourth video's, whose look and cards it shares, as `cpf`.
"""
from __future__ import annotations

import argparse
import bisect
import importlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _path in (ROOT, ROOT / "video"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
for _name, _folder in (("cpf", ROOT / "city-proof"), ("crd", HERE)):
    if _name not in sys.modules:
        _spec = importlib.util.spec_from_file_location(_name, _folder / "__init__.py",
                                                       submodule_search_locations=[str(_folder)])
        sys.modules[_name] = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(sys.modules[_name])

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from crd.decision import WORK, Decision  # noqa: E402
from crd.drawing import Drawing  # noqa: E402
from engine import W, H, Writer, ease  # noqa: E402
from narration import Timing, read_script, stamp  # noqa: E402

PARTS = 8
SHORT_SIZE = (1080, 1920)
# Seconds without a voice: at the start of each part, before a paragraph (the long video's title card) and after one
# (the black landing in the cold open, and the film's last picture, which ends it as the Short's end card does). The
# Short's end card holds a second less than the earlier Shorts', so that with the recorded voice it ends at 59.8 s, not
# 1:00.8 (chosen on 8 December).
LONG = {"lead": 0.5, "before": {"1.1": 3.0}, "after": {"0.2": 0.8, "7.2": 3.0}}
SHORT = {"lead": 0.3, "before": {}, "after": {"1.5": 1.5}}
SECTIONS = {False: "The long video", True: "The Short"}


class Cut:
    def __init__(self, script, captions: bool = False, pace: float = 160.0, recorded: dict | None = None,
                 short: bool = False, work=WORK):
        self.short = short
        self.size = SHORT_SIZE if short else (W, H)
        self.K = Drawing(size=self.size)
        self.D = Decision(work)
        self.T = Timing(read_script(script, SECTIONS[short]), pace=pace, recorded=recorded, **(SHORT if short else LONG))
        self.captions = captions
        self.caption = self.K.caption
        self.dark = self.K.dark
        self.length = self.T.length
        self.beats = []
        for name in ["crd.vertical"] if short else [f"crd.part{number}" for number in range(PARTS)]:
            self.beats += importlib.import_module(name).beats(self)
        self.beats.sort(key=lambda beat: beat[0])
        self.starts = [beat[0] for beat in self.beats]
        self._held = (None, None)

    def frame(self, t: float) -> np.ndarray:
        t = min(max(t, 0.0), self.length - 1e-6)
        index = max(0, bisect.bisect_right(self.starts, t) - 1)
        start, draw, fade = self.beats[index]
        picture = draw(t)
        if index > 0 and fade > 0 and t - start < fade:
            if self._held[0] != index:
                self._held = (index, self.beats[index - 1][1](start - 1e-3).astype(np.float32))
            k = ease((t - start) / fade)
            picture = (self._held[1] * (1.0 - k) + picture.astype(np.float32) * k + 0.5).astype(np.uint8)
        if self.captions:
            picture = self.caption(picture, self.T.said(t))
        return picture


def frames_in(path: Path) -> int:
    """How many pictures a finished piece holds (0 if it is missing or cannot be read)."""
    if not path.exists() or path.stat().st_size == 0:
        return 0
    result = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                             "stream=nb_read_packets", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    count = result.stdout.strip()
    return int(count) if result.returncode == 0 and count.isdigit() else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("out")
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--fps", type=int, default=50)
    parser.add_argument("--from", dest="start", type=float, default=0.0)
    parser.add_argument("--to", dest="end", type=float, default=None)
    parser.add_argument("--stills")
    parser.add_argument("--sentences", action="store_true")
    parser.add_argument("--captions", action="store_true")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--keep-pieces", action="store_true")
    parser.add_argument("--pace", type=float, default=160.0)
    parser.add_argument("--recorded")
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--work", default=str(WORK))
    parser.add_argument("--first-frame", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--last-frame", type=int, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()
    began = time.time()
    out = Path(args.out)

    recorded = json.loads(Path(args.recorded).read_text(encoding="utf-8")) if args.recorded else None
    cut = Cut(args.script, captions=args.captions, pace=args.pace, recorded=recorded, short=args.short,
              work=Path(args.work))

    if args.timing:
        for number, (a, b) in cut.T.parts.items():
            print(f"part {number}: {stamp(a)} to {stamp(b)}")
        for start, draw, fade in cut.beats:
            print(f"  {stamp(start)}  {draw.__module__}.{draw.__name__}")
        print(f"length {stamp(cut.length)}")
        return 0

    if args.stills or args.sentences:
        out.mkdir(parents=True, exist_ok=True)
        if args.sentences:
            moments = [(f"s{index:03d}", a + (b - a) * 0.67) for index, (a, b, _) in enumerate(cut.T.sentences, 1)]
        else:
            moments = [(None, float(v)) for v in args.stills.split(",")]
        for name, second in moments:
            target = out / (f"{name}_{second:07.2f}.jpg" if name else f"cut_{second:07.2f}.jpg")
            Image.fromarray(cut.frame(second)).save(target, quality=90)
            print(target)
        print(f"{time.time() - began:.1f} s")
        return 0

    first = int(round(args.start * args.fps)) if args.first_frame is None else args.first_frame
    last = (int(round((cut.length if args.end is None else min(args.end, cut.length)) * args.fps))
            if args.last_frame is None else args.last_frame)
    if args.jobs > 1:
        folder = out.parent / f"{out.stem}_pieces"
        folder.mkdir(parents=True, exist_ok=True)
        edges = np.linspace(first, last, args.jobs + 1).round().astype(int)
        common = [sys.executable, "-I", str(Path(__file__).resolve()), args.script]
        extra = ["--fps", str(args.fps), "--pace", str(args.pace), "--work", args.work]
        extra += ["--short"] if args.short else []
        extra += ["--captions"] if args.captions else []
        extra += ["--recorded", args.recorded] if args.recorded else []
        pieces, running = [], []
        for index, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
            piece = folder / f"piece_{index:03d}.mp4"
            pieces.append(piece)
            if args.keep_pieces and frames_in(piece) == b - a:
                continue
            log = piece.with_suffix(".log").open("w", encoding="utf-8")
            running.append((piece, log, subprocess.Popen(
                [*common, str(piece), *extra, "--first-frame", str(a), "--last-frame", str(b)], stdout=log,
                stderr=subprocess.STDOUT)))
        failed = []
        for piece, log, process in running:
            if process.wait():
                failed.append(piece.name)
            log.close()
        if failed:
            print("failed, see the .log beside each:", ", ".join(failed))
            return 1
        listing = folder / "pieces.txt"
        listing.write_text("".join(f"file '{piece.resolve().as_posix()}'\n" for piece in pieces), encoding="utf-8")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                        "-movflags", "+faststart", str(out)], check=True)
        print(f"{out}: frames {first} to {last} at {args.fps} a second, {time.time() - began:.0f} s")
        return 0

    writer = Writer(out, args.fps, *cut.size)
    for index in range(first, last):
        writer.add(cut.frame(index / args.fps))
    writer.close()
    print(f"{out}: frames {first} to {last}, {time.time() - began:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
