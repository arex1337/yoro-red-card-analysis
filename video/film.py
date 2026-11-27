"""The long video in look A, cut to the narration script, and with --short the upright Short.

Usage:
    python -I video/film.py <SCRIPT.md> <data_dir> <out> [--short] [--frames DIR] [--fps 50] [--from S] [--to S]
                            [--stills T,T,...] [--captions] [--no-footage] [--jobs N] [--keep-pieces]
                            [--pace 145] [--recorded spans.json] [--timing]

<data_dir> is the repository's data/ folder. <out> is the MP4 to write, or with --stills the folder for single
pictures at those seconds of the film. --frames is the folder of the live shot's frames (see README.md); without
it, or with --no-footage, every still picture is our own drawing of the same moment. --captions writes the
narration under the picture, for watching a cut that has no voice yet. --jobs splits the film between that many
processes and joins their pieces; each piece writes a log beside itself, and a process needs about 2 GB of memory.
--keep-pieces renders only the pieces that are missing or short: use it after a piece has failed, and only if
nothing has changed since the others were made. --timing prints when every part and paragraph falls and stops.

The film is a list of beats. Each beat is a function from the film's clock to a finished picture, and takes
over from the one before it with a short dissolve. The beats of part N are in video/partN.py. --short makes the
Short instead: the script's section "The Short", 1080 x 1920, with its beats in video/short.py and no broadcast
picture in it.
"""
from __future__ import annotations

import argparse
import bisect
import importlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from engine import H, W, Writer, ease  # noqa: E402
from kit import Kit  # noqa: E402
from look_matchday import Matchday  # noqa: E402
from narration import stamp, timing  # noqa: E402
from story import Story  # noqa: E402

PARTS = 8
SHORT_SIZE = (1080, 1920)


class Film:
    def __init__(self, script, data, frames=None, captions: bool = False, footage: bool = True, pace: float = 145.0,
                 recorded: dict | None = None, short: bool = False):
        data = Path(data)
        self.data = data
        self.story = Story(data / "scene.json", data / "results" / "race.json")
        self.tl = self.story.tl
        self.look = Matchday(self.story)
        self.cams = self._cams(data / "cams" / "pass2.json")
        self.second = self._cams(data / "cams" / "l3_pass2.json")
        self.size = SHORT_SIZE if short else (W, H)
        self.kit = Kit(self.story, self.look, frames, self.cams, footage, size=self.size)
        self.T = timing(script, short, pace, recorded)       # video/narration.py holds the films' silences
        modules = ["short"] if short else [f"part{number}" for number in range(PARTS)]
        self.captions = captions
        self.caption = self.kit.caption       # how a review cut carries the narration; the Short brings its own
        self.length = self.T.length
        self.beats = []
        for name in modules:
            self.beats += importlib.import_module(name).beats(self)
        self.beats.sort(key=lambda beat: beat[0])
        self.starts = [beat[0] for beat in self.beats]
        self._held = (None, None)

    @staticmethod
    def _cams(path) -> dict:
        frames = json.loads(Path(path).read_text(encoding="utf-8"))["frames"]
        return {int(number): np.array(entry["cam"], dtype=float) for number, entry in frames.items()}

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


def build(args) -> Film:
    recorded = json.loads(Path(args.recorded).read_text(encoding="utf-8")) if args.recorded else None
    return Film(args.script, args.data, args.frames, captions=args.captions, footage=not args.no_footage, pace=args.pace,
                recorded=recorded, short=args.short)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("data")
    parser.add_argument("out")
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--frames")
    parser.add_argument("--fps", type=int, default=50)
    parser.add_argument("--from", dest="start", type=float, default=0.0)
    parser.add_argument("--to", dest="end", type=float, default=None)
    parser.add_argument("--stills")
    parser.add_argument("--captions", action="store_true")
    parser.add_argument("--no-footage", action="store_true")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--keep-pieces", action="store_true")
    parser.add_argument("--pace", type=float, default=145.0)
    parser.add_argument("--recorded")
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--first-frame", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--last-frame", type=int, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()
    began = time.time()
    film = build(args)
    out = Path(args.out)

    if args.timing:
        for number, (a, b) in film.T.parts.items():
            print(f"part {number}: {stamp(a)} to {stamp(b)}")
        for start, draw, fade in film.beats:
            print(f"  {stamp(start)}  {draw.__module__}.{draw.__name__}")
        print(f"length {stamp(film.length)}")
        return 0

    if args.stills:
        out.mkdir(parents=True, exist_ok=True)
        for second in (float(v) for v in args.stills.split(",")):
            target = out / f"film_{second:07.2f}.jpg"
            Image.fromarray(film.frame(second)).save(target, quality=92)
            print(target)
        print(f"{time.time() - began:.1f} s")
        return 0

    first = int(round(args.start * args.fps)) if args.first_frame is None else args.first_frame
    last = int(round((film.length if args.end is None else min(args.end, film.length)) * args.fps)) if args.last_frame is None else args.last_frame
    if args.jobs > 1:
        folder = out.parent / f"{out.stem}_pieces"
        folder.mkdir(parents=True, exist_ok=True)
        edges = np.linspace(first, last, args.jobs + 1).round().astype(int)
        common = [sys.executable, "-I", str(Path(__file__).resolve()), args.script, args.data]
        extra = ["--fps", str(args.fps), "--pace", str(args.pace)]
        extra += ["--frames", args.frames] if args.frames else []
        extra += ["--short"] if args.short else []
        extra += ["--captions"] if args.captions else []
        extra += ["--no-footage"] if args.no_footage else []
        extra += ["--recorded", args.recorded] if args.recorded else []
        pieces, running = [], []
        for index, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
            piece = folder / f"piece_{index:03d}.mp4"
            pieces.append(piece)
            if args.keep_pieces and frames_in(piece) == b - a:
                continue
            log = piece.with_suffix(".log").open("w", encoding="utf-8")
            running.append((piece, log, subprocess.Popen(
                [*common, str(piece), *extra, "--first-frame", str(a), "--last-frame", str(b)], stdout=log, stderr=subprocess.STDOUT)))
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

    writer = Writer(out, args.fps, *film.size)
    for index in range(first, last):
        writer.add(film.frame(index / args.fps))
    writer.close()
    print(f"{out}: frames {first} to {last}, {time.time() - began:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
