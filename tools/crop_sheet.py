"""Cut the same window out of several frames, enlarge it and stack the cuts on one sheet with a pixel grid.

Usage:
    python -I tools/crop_sheet.py <frames_dir> <out.jpg> --frames 240,250,260 --box x0,y0,x1,y1
                                  [--scale 2] [--cols 1] [--grid 50] [--follow track.json]

The grid's labels are the full picture's pixel coordinates, so a position can be read off the sheet.
With --follow, the box is centred on the tracked point of each frame (json: {"frame": [x, y]}), and --box gives
only the window's size as 0,0,width,height.
With --marks (json: {"frame": [[x, y, kind], ...]}), small marks are drawn at those picture positions: kind 0 a
magenta cross, 1 a cyan ring, 2 a yellow diamond, 3 a white square.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np


COLOURS = [(255, 0, 255), (255, 255, 0), (0, 255, 255), (255, 255, 255)]


def draw_marks(big, marks, box, scale):
    for x, y, kind in marks:
        px, py = int(round((x - box[0]) * scale)), int(round((y - box[1]) * scale))
        colour = COLOURS[int(kind) % len(COLOURS)]
        if int(kind) == 0:
            cv2.line(big, (px - 6, py), (px + 6, py), colour, 1, cv2.LINE_AA)
            cv2.line(big, (px, py - 6), (px, py + 6), colour, 1, cv2.LINE_AA)
        elif int(kind) == 1:
            cv2.circle(big, (px, py), 5, colour, 1, cv2.LINE_AA)
        elif int(kind) == 2:
            cv2.drawMarker(big, (px, py), colour, cv2.MARKER_DIAMOND, 10, 1, cv2.LINE_AA)
        else:
            cv2.rectangle(big, (px - 4, py - 4), (px + 4, py + 4), colour, 1)


def cut(bgr, box, scale, grid, label, marks=()):
    x0, y0, x1, y1 = box
    height, width = bgr.shape[:2]
    canvas = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, width), min(y1, height)
    if sx1 > sx0 and sy1 > sy0:
        canvas[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = bgr[sy0:sy1, sx0:sx1]
    big = cv2.resize(canvas, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    if grid:
        for gx in range((x0 // grid + 1) * grid, x1, grid):
            px = int(round((gx - x0) * scale))
            cv2.line(big, (px, 0), (px, big.shape[0] - 1), (255, 255, 255), 1)
            cv2.putText(big, str(gx), (px + 2, 11), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1, cv2.LINE_AA)
        for gy in range((y0 // grid + 1) * grid, y1, grid):
            py = int(round((gy - y0) * scale))
            cv2.line(big, (0, py), (big.shape[1] - 1, py), (255, 255, 255), 1)
            cv2.putText(big, str(gy), (2, py - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1, cv2.LINE_AA)
    draw_marks(big, marks, box, scale)
    cv2.rectangle(big, (0, big.shape[0] - 16), (130, big.shape[0] - 1), (0, 0, 0), -1)
    cv2.putText(big, label, (3, big.shape[0] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
    return big


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("out")
    parser.add_argument("--frames", required=True, help="list a,b,c or range first:last:step")
    parser.add_argument("--box", required=True)
    parser.add_argument("--scale", type=float, default=2.0)
    parser.add_argument("--cols", type=int, default=1)
    parser.add_argument("--grid", type=int, default=50)
    parser.add_argument("--follow", default=None)
    parser.add_argument("--marks", default=None)
    args = parser.parse_args()

    if ":" in args.frames:
        first, last, step = (int(v) for v in args.frames.split(":"))
        numbers = list(range(first, last + 1, step))
    else:
        numbers = [int(v) for v in args.frames.split(",")]
    box = [int(v) for v in args.box.split(",")]
    follow = json.loads(Path(args.follow).read_text(encoding="utf-8")) if args.follow else None
    marks = json.loads(Path(args.marks).read_text(encoding="utf-8")) if args.marks else {}
    tiles = []
    for number in numbers:
        bgr = cv2.imread(str(Path(args.frames_dir) / f"f_{number:06d}.png"), cv2.IMREAD_COLOR)
        if bgr is None:
            print(f"frame {number} missing", file=sys.stderr)
            continue
        this = list(box)
        if follow is not None:
            if str(number) not in follow:
                continue
            cx, cy = follow[str(number)][:2]
            w, h = box[2] - box[0], box[3] - box[1]
            this = [int(round(cx - w / 2)), int(round(cy - h / 2)), 0, 0]
            this[2], this[3] = this[0] + w, this[1] + h
        tiles.append(cut(bgr, this, args.scale, args.grid, f"f{number} t={number / 50:.2f}s", marks.get(str(number), ())))
    if not tiles:
        return 1
    rows = []
    for start in range(0, len(tiles), args.cols):
        row = tiles[start:start + args.cols]
        while len(row) < args.cols:
            row.append(np.zeros_like(tiles[0]))
        rows.append(np.hstack(row))
    sheet = np.vstack(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(args.out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{args.out}: {sheet.shape[1]}x{sheet.shape[0]}, {len(tiles)} tiles")
    return 0


if __name__ == "__main__":
    sys.exit(main())
