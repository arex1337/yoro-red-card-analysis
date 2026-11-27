"""Render the style tests: the same key scene in each look, for choosing between them.

Usage:
    python -I video/style_tests.py <scene.json> <race.json> <out_dir> [--look a,b,c] [--stills 0.5,3.0,...]
                                   [--fps 50]

Without --stills one MP4 is written per look. With it, single pictures at those seconds of screen time (for
checking a look by eye before a full render).
"""
import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from PIL import Image  # noqa: E402

from engine import Writer  # noqa: E402
from story import Story  # noqa: E402


def looks() -> dict:
    found = {}
    for key, module, name in (("a", "look_matchday", "Matchday"), ("b", "look_blueprint", "Blueprint"), ("c", "look_editorial", "Editorial")):
        if (HERE / f"{module}.py").exists():
            found[key] = getattr(__import__(module), name)
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("scene")
    parser.add_argument("race")
    parser.add_argument("out")
    parser.add_argument("--look", default="a,b,c")
    parser.add_argument("--stills", default=None)
    parser.add_argument("--fps", type=int, default=50)
    args = parser.parse_args()

    story = Story(args.scene, args.race)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    available = looks()
    print(f"the scene runs {story.length:.2f} s on screen: " + ", ".join(f"{p[0]} {p[3]:.2f} s" for p in story.parts))
    for key in args.look.split(","):
        if key not in available:
            print(f"look {key}: not written yet, skipped")
            continue
        look = available[key](story)
        began = time.time()
        if args.stills:
            for second in (float(v) for v in args.stills.split(",")):
                target = out / f"style_{key}_{second:05.2f}.jpg"
                Image.fromarray(look.frame(story.at(second))).save(target, quality=93)
                print(f"  {target}")
        else:
            target = out / f"style_{key}_{look.title.lower()}.mp4"
            writer = Writer(target, args.fps)
            count = int(round(story.length * args.fps))
            for index in range(count):
                writer.add(look.frame(story.at(index / args.fps)))
            writer.close()
            print(f"  {target}: {count} frames")
        print(f"look {key} took {time.time() - began:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
