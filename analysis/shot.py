"""One filmed shot: its frames on disk and the fitted camera of each frame."""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

from analysis import camera

FPS = 50.0


class Shot:
    def __init__(self, frames_dir: str | Path, cams_json: str | Path):
        self.frames_dir = Path(frames_dir)
        data = json.loads(Path(cams_json).read_text(encoding="utf-8"))
        self.cams = {int(k): np.array(v["cam"], dtype=float) for k, v in data["frames"].items()}
        self.first, self.last = min(self.cams), max(self.cams)

    def image(self, number: int) -> np.ndarray:
        bgr = cv2.imread(str(self.frames_dir / f"f_{number:06d}.png"), cv2.IMREAD_COLOR)
        if bgr is None:
            raise FileNotFoundError(f"frame {number} missing in {self.frames_dir}")
        return bgr

    def cam(self, number: int) -> np.ndarray:
        return self.cams[number]

    def world(self, number: int, pixels, height=0.0) -> np.ndarray:
        """Pixels (N, 2) of frame `number` to pitch points (N, 3) at `height` metres above the grass."""
        return camera.backproject(pixels, self.cams[number], height)

    def pixels(self, number: int, points) -> np.ndarray:
        return camera.project(np.atleast_2d(np.asarray(points, dtype=float)), self.cams[number])[0]

    @staticmethod
    def time(number: int) -> float:
        return number / FPS


def yellowness(bgr: np.ndarray) -> np.ndarray:
    """High on the yellow ball and the keeper's kit, near zero on white lines and red shirts, about 60 on grass."""
    b, g, r = (bgr[:, :, i].astype(np.float32) for i in range(3))
    return np.minimum(r, g) - b


def redness(bgr: np.ndarray) -> np.ndarray:
    """High on Liverpool's red, low on grass, white and yellow."""
    b, g, r = (bgr[:, :, i].astype(np.float32) for i in range(3))
    return r - np.maximum(g, b)
