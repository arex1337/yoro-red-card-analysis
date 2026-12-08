"""The narration spoken by the voice service (video/speak.py), laid on this film's own clock.

Usage:
    python -I city-redactions/record.py <SCRIPT.md> <out_dir> --voice VOICE_ID [--short] [speak.py's other options]

As the fourth film's `city-proof/record.py`: video/speak.py lays a recording on the first video's clock, `LONG` and
`SHORT` in video/narration.py, which `lay` in video/voice.py reads. This film keeps its own silences: three seconds
before 1.1 (the title card), 0.8 s after 0.2 (the black landing in the cold open) and three seconds after 7.2 (the
last picture), and 1.5 s after the Short's 1.5 (its last card). Here cut.py's replace the first video's in both
modules before speak.py runs, so its spans.json and narration.wav are on this film's clock for `cut.py --recorded` and
`video/voice.py join`. Everything else, the options included, is speak.py's. The last two lines of its report name the
first film's driver; this film's is city-redactions/cut.py.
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
for _name, _folder in (("cpf", ROOT / "city-proof"), ("crd", HERE)):
    if _name not in sys.modules:
        _spec = importlib.util.spec_from_file_location(_name, _folder / "__init__.py",
                                                       submodule_search_locations=[str(_folder)])
        sys.modules[_name] = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(sys.modules[_name])

import narration  # noqa: E402
import speak  # noqa: E402
import voice  # noqa: E402
from crd.cut import LONG, SHORT  # noqa: E402

# `lay` sums the clock with voice's names, then checks it against narration.timing, which reads narration's: both
# take cut.py's, as in the fourth film's record.py
narration.LONG, narration.SHORT = LONG, SHORT
voice.LONG, voice.SHORT = LONG, SHORT

if __name__ == "__main__":
    sys.exit(speak.main())
