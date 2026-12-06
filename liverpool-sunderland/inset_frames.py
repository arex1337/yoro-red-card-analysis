"""Find the distinct pictures inside the VAR graphic's inset, and save each one once.

Usage:
    python -I inset_frames.py <video> <out_dir> <first> <last> [--box x0,y0,x1,y1] [--min-change 1.5]

The VAR segment plays a replay slowly and steps back and forth, so one source picture is shown for several output
frames. A frame counts as new when its inset differs from the last saved one by more than --min-change (mean absolute
difference of grey levels). Each saved picture is named by the first output frame that shows it (f_001700.png and so
on, as var_ratio.py reads them), and a table of every output frame and the saved picture it shows is written beside
them. The video is only opened, never executed.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("video")
    parser.add_argument("out_dir")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("--box", default="68,262,1256,896")
    parser.add_argument("--min-change", type=float, default=1.5)
    args = parser.parse_args()
    x0, y0, x1, y1 = (int(v) for v in args.box.split(","))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    capture = cv2.VideoCapture(str(Path(args.video).resolve()))
    number, saved, shown, change_log = 0, [], {}, {}
    last_grey = None
    while number <= args.last:
        ok, frame = capture.read()
        if not ok:
            break
        if number >= args.first:
            inset = frame[y0:y1, x0:x1]
            grey = cv2.cvtColor(inset, cv2.COLOR_BGR2GRAY).astype(np.float32)
            change = float(np.abs(grey - last_grey).mean()) if last_grey is not None else 1e9
            if change > args.min_change:
                cv2.imwrite(str(out / f"f_{number:06d}.png"), inset, [cv2.IMWRITE_PNG_COMPRESSION, 3])
                saved.append(number)
                last_grey = grey
            shown[number] = saved[-1]
            change_log[number] = round(min(change, 999.0), 2)
        number += 1
    (out / "shown.json").write_text(json.dumps({"saved": saved, "shown": shown, "change": change_log}), encoding="utf-8")
    print(f"{len(saved)} distinct pictures in output frames {args.first} to {min(number - 1, args.last)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
