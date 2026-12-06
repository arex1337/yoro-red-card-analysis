"""The narration spoken by the voice service (video/speak.py), laid on this film's own clock.

Usage:
    python -I liverpool-sunderland/record.py <SCRIPT.md> <out_dir> --voice VOICE_ID [--short] [speak.py's other options]

video/speak.py lays a recording on the first video's clock: `LONG` and `SHORT` in video/narration.py, which `lay` in
video/voice.py reads. This film's silences are the ones in cut.py: 1.0 s after paragraph 6.4 and none after 4.6 in
the long video, and 2.5 s after the Short's last paragraph, 1.5, for its end card. Here cut.py's replace the first
video's before speak.py runs, so its spans.json and narration.wav are on this film's clock for `cut.py --recorded`
and `video/voice.py join`, with no second layout (the second film needed schade/relay.py for that). Everything else,
the options included, is speak.py's. Its report's last two lines name the first film's driver; this film's is cut.py.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _path in (ROOT, ROOT / "video"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
if "lvs" not in sys.modules:           # the folder's name holds a hyphen: loaded as the package `lvs`, as cut.py does
    _spec = importlib.util.spec_from_file_location("lvs", HERE / "__init__.py", submodule_search_locations=[str(HERE)])
    sys.modules["lvs"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["lvs"])

import narration  # noqa: E402
import speak  # noqa: E402
import voice  # noqa: E402
from lvs.cut import LONG, SHORT  # noqa: E402

# `lay` sums the clock with voice's names, then checks it against narration.timing, which reads narration's: both
# take cut.py's (with voice's alone, the check stopped the Short's first run, 3 December: 48.45 s against 50.95 s)
narration.LONG, narration.SHORT = LONG, SHORT
voice.LONG, voice.SHORT = LONG, SHORT

if __name__ == "__main__":
    sys.exit(speak.main())
