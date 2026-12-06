"""Run one of the first video's scripts for this clip, with Anfield's markings turned to the right-hand end
(`ground.py`), as the cameras here were fitted.

Usage:
    python -I liverpool-sunderland/run.py scripts/track_camera.py <its arguments...>
"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # the repository root, for analysis/
sys.path.insert(0, str(HERE))
import ground  # noqa: E402

ground.install()
script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
