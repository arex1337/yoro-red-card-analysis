"""Save chosen frames of a video as images named by their frame number counted from the file's first frame.

Usage:
    python -I extract.py <video> <out_dir> <first> <last> [--step N] [--jpg]

Frames are decoded in order with OpenCV, so a number is exact (no seeking). The names match what
tools/crop_sheet.py reads (f_000123.png). The video is untrusted input: it is only opened, never executed.
"""
import argparse
import sys
from pathlib import Path

import cv2


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("video")
    parser.add_argument("out_dir")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--jpg", action="store_true", help="JPEG at quality 95 instead of PNG")
    args = parser.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    capture = cv2.VideoCapture(str(Path(args.video).resolve()))
    if not capture.isOpened():
        print(f"cannot open {args.video}", file=sys.stderr)
        return 2
    number, saved = 0, 0
    while number <= args.last:
        ok, frame = capture.read()
        if not ok:
            break
        if number >= args.first and (number - args.first) % args.step == 0:
            if args.jpg:
                cv2.imwrite(str(out / f"f_{number:06d}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
            else:
                cv2.imwrite(str(out / f"f_{number:06d}.png"), frame, [cv2.IMWRITE_PNG_COMPRESSION, 3])
            saved += 1
        number += 1
    print(f"{saved} frames to {out}; read up to frame {number - 1}; "
          f"{capture.get(cv2.CAP_PROP_FPS):.3f} fps; {int(capture.get(3))}x{int(capture.get(4))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
