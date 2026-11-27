"""The style tests back to back in one file, each behind a card that names it, so they can be judged in one viewing.

Usage:
    python -I video/style_reel.py <folder holding style_a_*.mp4, style_b_*.mp4, ...> <out.mp4>

Prints where each look starts in the reel.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from engine import H, W, Canvas, Writer, font  # noqa: E402

CARDS = (("a", "A", "MATCHDAY", "The pitch as a television graphic: playing pieces on the grass, and a camera that moves in."),
         ("b", "B", "BLUEPRINT", "An engineer's plan from straight above: everything to scale, with its dimensions."),
         ("c", "C", "EDITORIAL", "A newspaper graphic: a plan of the pitch beside a chart of the distance against time."))
SECONDS, FPS = 1.6, 50
BACK, INK, SOFT = (17, 19, 23), (240, 240, 238), (150, 154, 162)


def card(letter: str, name: str, line: str):
    c = Canvas(background=BACK)
    c.spaced((W / 2, H / 2 - 150), "STYLE TEST", font("bahnschrift.ttf", 24, "SemiBold"), (*SOFT, 255), tracking=8.0, anchor="m")
    c.text((W / 2, H / 2 - 20), letter, font("bahnschrift.ttf", 190, "Bold"), INK, anchor="mm")
    c.spaced((W / 2, H / 2 + 130), name, font("bahnschrift.ttf", 44, "SemiBold SemiCondensed"), INK, tracking=10.0, anchor="m")
    c.text((W / 2, H / 2 + 196), line, font("bahnschrift.ttf", 26, "Regular"), (*SOFT, 255), anchor="mm")
    return c.finish()


def seconds_of(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True,
                         text=True, check=True)
    return float(out.stdout.strip())


def main() -> int:
    folder, target = Path(sys.argv[1]), Path(sys.argv[2])
    with tempfile.TemporaryDirectory() as scratch:
        pieces, starts, clock = [], [], 0.0
        for key, letter, name, line in CARDS:
            found = sorted(folder.glob(f"style_{key}_*.mp4"))
            if not found:
                print(f"look {key}: no clip in {folder}, left out")
                continue
            title = Path(scratch) / f"card_{key}.mp4"
            writer = Writer(title, FPS)
            frame = card(letter, name, line)
            for _ in range(int(round(SECONDS * FPS))):
                writer.add(frame)
            writer.close()
            starts.append((letter, name, clock, clock + SECONDS))
            clock += SECONDS + seconds_of(found[0])
            pieces += [title, found[0].resolve()]
        if not pieces:
            print("nothing to join")
            return 1
        listing = Path(scratch) / "pieces.txt"
        listing.write_text("".join(f"file '{piece.as_posix()}'\n" for piece in pieces), encoding="utf-8")
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                        "-movflags", "+faststart", str(target)], check=True)
    for letter, name, shown, begins in starts:
        print(f"{letter} {name}: card at {shown:.1f} s, look from {begins:.1f} s")
    print(f"{target}: {seconds_of(target):.2f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
