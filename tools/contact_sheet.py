"""Make contact sheets of a video so a moment can be found by eye.

Usage:
    python -I tools/contact_sheet.py <video> <out_dir> [--start S] [--end E] [--step SEC]
                                     [--cols N] [--rows N] [--tile-width PX] [--prefix NAME]

ffmpeg decodes one small frame every --step seconds; Pillow lays them out with their timestamps.
The video is untrusted input: it is only ever handed to ffmpeg as an argument.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def clock(seconds: float) -> str:
    minutes, rest = divmod(seconds, 60.0)
    return f"{int(minutes)}:{rest:05.2f}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("video")
    parser.add_argument("out_dir")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float, default=None)
    parser.add_argument("--step", type=float, default=2.0)
    parser.add_argument("--cols", type=int, default=6)
    parser.add_argument("--rows", type=int, default=5)
    parser.add_argument("--tile-width", type=int, default=384)
    parser.add_argument("--prefix", default="sheet")
    args = parser.parse_args()

    video = Path(args.video).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    if not video.is_file():
        print(f"no such video: {video}", file=sys.stderr)
        return 2

    tmp = Path(tempfile.mkdtemp(prefix="sheet_"))
    try:
        command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{args.start}", "-i", str(video)]
        if args.end is not None:
            command += ["-t", f"{args.end - args.start}"]
        command += ["-vf", f"fps=1/{args.step},scale={args.tile_width}:-2", "-q:v", "3", str(tmp / "f_%05d.jpg")]
        done = subprocess.run(command, capture_output=True, text=True)
        if done.returncode != 0:
            print(done.stderr, file=sys.stderr)
            return 1

        tiles = sorted(tmp.glob("f_*.jpg"))
        if not tiles:
            print("ffmpeg produced no frames", file=sys.stderr)
            return 1
        font = ImageFont.load_default()
        per_sheet = args.cols * args.rows
        first = Image.open(tiles[0])
        tile_w, tile_h = first.size
        label_h = 14
        written = []
        for sheet_index in range(0, len(tiles), per_sheet):
            batch = tiles[sheet_index:sheet_index + per_sheet]
            rows = (len(batch) + args.cols - 1) // args.cols
            sheet = Image.new("RGB", (args.cols * tile_w, rows * (tile_h + label_h)), (20, 20, 20))
            draw = ImageDraw.Draw(sheet)
            for offset, tile_path in enumerate(batch):
                index = sheet_index + offset
                # The fps filter emits frame n at about start + (n + 0.5) * step.
                stamp = args.start + (index + 0.5) * args.step
                col, row = offset % args.cols, offset // args.cols
                x, y = col * tile_w, row * (tile_h + label_h)
                sheet.paste(Image.open(tile_path), (x, y + label_h))
                draw.text((x + 3, y + 1), f"#{index}  {clock(stamp)}  ({stamp:.1f}s)", fill=(255, 255, 0), font=font)
            name = out_dir / f"{args.prefix}_{sheet_index // per_sheet:02d}.jpg"
            sheet.save(name, quality=88)
            written.append(name)
        for name in written:
            print(name)
        print(f"{len(tiles)} tiles, step {args.step}s, from {clock(args.start)}")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
