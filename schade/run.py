"""Run one of the first video's scripts for this incident: Old Trafford's pitch, this clip's graphics, this
incident's landmark names (`schade/ground.py`).

Usage:
    python -I schade/run.py scripts/fit_keyframe.py <its arguments...>
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from schade import ground  # noqa: E402

ground.install()
script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
