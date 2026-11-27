"""Find the yellow ball in every frame of a shot and follow it from a seed position.

Usage:
    python -I scripts/track_ball.py <frames_dir> <cams.json> <out.json> --seed frame,x,y --first A --last B
                                    [--threshold 110] [--gate 28] [--debug-frame N]

Each frame: candidate blobs are where "yellowness" (min(red, green) - blue) is high and the blob is ball-sized.
The ball's centre is the yellowness-weighted centre of the chosen blob. Frames are linked by predicting the next
position on the grass at constant velocity and taking the nearest candidate inside the gate.
The output keeps the pixel centre, the blob's area and its long and short extent (motion blur stretches it).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from analysis import pitch  # noqa: E402
from analysis.shot import Shot, yellowness  # noqa: E402


def candidates(bgr: np.ndarray, threshold: float, min_area: int = 18, max_area: int = 520):
    yellow = yellowness(bgr)
    mask = (yellow > threshold).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    found = []
    for index in range(1, count):
        x, y, w, h, area = stats[index]
        if not (min_area <= area <= max_area):
            continue
        pad = 5
        x0, y0, x1, y1 = max(x - pad, 0), max(y - pad, 0), min(x + w + pad, bgr.shape[1]), min(y + h + pad, bgr.shape[0])
        window = yellow[y0:y1, x0:x1]
        near = cv2.dilate((labels[y0:y1, x0:x1] == index).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
        other = (labels[y0:y1, x0:x1] != index) & (labels[y0:y1, x0:x1] != 0)
        base = float(np.median(window[~near])) if (~near).sum() > 10 else 60.0
        weight = np.clip(window - base - 0.35 * (float(window[near].max()) - base), 0.0, None) * near * ~other
        total = float(weight.sum())
        if total <= 0:
            continue
        ys, xs = np.mgrid[y0:y1, x0:x1]
        cx, cy = float((weight * xs).sum() / total), float((weight * ys).sum() / total)
        dx, dy = xs - cx, ys - cy
        cov = np.array([[(weight * dx * dx).sum(), (weight * dx * dy).sum()],
                        [(weight * dx * dy).sum(), (weight * dy * dy).sum()]]) / total
        values, vectors = np.linalg.eigh(cov)
        found.append({"x": cx, "y": cy, "area": int(area), "long": float(2 * np.sqrt(max(values[1], 0))),
                      "short": float(2 * np.sqrt(max(values[0], 0))),
                      "angle": float(np.degrees(np.arctan2(vectors[1, 1], vectors[0, 1]))),
                      "peak": float(window[near].max()), "base": base})
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("cams")
    parser.add_argument("out")
    parser.add_argument("--seed", required=True)
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--threshold", type=float, default=110.0)
    parser.add_argument("--gate", type=float, default=28.0)
    parser.add_argument("--debug-frame", type=int, default=None)
    args = parser.parse_args()

    shot = Shot(args.frames_dir, args.cams)
    if args.debug_frame is not None:
        for c in candidates(shot.image(args.debug_frame), args.threshold):
            print({k: round(v, 1) if isinstance(v, float) else v for k, v in c.items()})
        return 0
    seed_frame, seed_x, seed_y = (float(v) for v in args.seed.split(","))
    seed_frame = int(seed_frame)
    results: dict[int, dict] = {}

    def run(order):
        last_world, velocity, misses = None, np.zeros(2), 0
        for number in order:
            found = candidates(shot.image(number), args.threshold)
            if last_world is None:
                guess = np.array([seed_x, seed_y])
            else:
                step = 1 if order[1] > order[0] else -1
                ahead = last_world + velocity * (misses + 1) * step
                guess = shot.pixels(number, [[ahead[0], ahead[1], pitch.BALL_RADIUS]])[0]
            best, best_distance = None, args.gate * (1 + 0.5 * misses)
            for c in found:
                distance = float(np.hypot(c["x"] - guess[0], c["y"] - guess[1]))
                if distance < best_distance:
                    best, best_distance = c, distance
            if best is None:
                misses += 1
                results[number] = {"found": False, "guess": [float(guess[0]), float(guess[1])]}
                if misses > 12:
                    print(f"lost the ball at frame {number}")
                    break
                continue
            here = shot.world(number, [[best["x"], best["y"]]], pitch.BALL_RADIUS)[0, :2]
            if last_world is not None:
                step = 1 if order[1] > order[0] else -1
                velocity = (here - last_world) / ((misses + 1) * step)
            last_world, misses = here, 0
            results[number] = {"found": True, **best, "ground": [float(here[0]), float(here[1])],
                               "jump_px": best_distance}

    run(list(range(seed_frame, args.last + 1)))
    forward = dict(results)
    results.clear()
    run(list(range(seed_frame, args.first - 1, -1)))
    results.update(forward)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({str(k): results[k] for k in sorted(results)}, indent=0), encoding="utf-8")
    found = [k for k in sorted(results) if results[k]["found"]]
    print(f"{len(found)} of {len(results)} frames have the ball; frames {min(results)} to {max(results)}")
    print("missing:", [k for k in sorted(results) if not results[k]["found"]])
    print("frame   x       y      area long short  X(m)    Y(m)   jump")
    for k in found:
        if k % 5 == 0:
            r = results[k]
            print(f"{k:5d}  {r['x']:7.2f} {r['y']:7.2f} {r['area']:4d} {r['long']:5.1f} {r['short']:5.1f} "
                  f"{r['ground'][0]:7.2f} {r['ground'][1]:7.2f} {r['jump_px']:5.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
