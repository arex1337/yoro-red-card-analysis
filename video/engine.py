"""Drawing tools shared by every picture in the video.

  Canvas   a picture drawn at twice its final size and shrunk at the end, which smooths every edge;
  Plan     the map from pitch metres to the screen seen from straight above;
  View     the map from pitch metres to the screen through a camera (analysis/camera.py's camera vector);
  pitch_*  the markings as shapes on the grass, in metres;
  Timeline the measured scene (video/build_scene.py), read at any moment between its fiftieths;
  Writer   pipes finished frames to ffmpeg.

Fonts are read from the Windows font folder and never copied into the project.
"""
from __future__ import annotations

import itertools
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis import camera, pitch  # noqa: E402

W, H = 1920, 1080
FONT_DIR = Path("C:/Windows/Fonts")
_FONTS: dict = {}


def font(name: str, size: float, variation: str | None = None, scale: int = 2) -> ImageFont.FreeTypeFont:
    key = (name, round(size * scale), variation)
    if key not in _FONTS:
        loaded = ImageFont.truetype(str(FONT_DIR / name), key[1])
        if variation:
            loaded.set_variation_by_name(variation)
        _FONTS[key] = loaded
    return _FONTS[key]


class Canvas:
    """A picture in final-size pixel coordinates, held `scale` times larger. An RGB canvas blends colours that
    carry an alpha; a layer (see `layer`) is transparent and takes colours as given, to be stamped on later."""

    def __init__(self, width: int = W, height: int = H, scale: int = 2, background=(0, 0, 0),
                 image: Image.Image | None = None, origin=(0.0, 0.0)):
        self.w, self.h, self.s = width, height, scale
        self.ox, self.oy = origin
        self.image = image if image is not None else Image.new("RGB", (width * scale, height * scale), background)
        self._refresh()

    def _refresh(self):
        self.draw = ImageDraw.Draw(self.image, "RGBA") if self.image.mode == "RGB" else ImageDraw.Draw(self.image)

    def copy(self) -> "Canvas":
        return Canvas(self.w, self.h, self.s, image=self.image.copy(), origin=(self.ox, self.oy))

    def _x(self, x) -> float:
        return (float(x) - self.ox) * self.s

    def _y(self, y) -> float:
        return (float(y) - self.oy) * self.s

    def _p(self, points):
        return [(self._x(x), self._y(y)) for x, y in points]

    def _w(self, width: float) -> int:
        return max(1, int(round(width * self.s)))

    # ---- shapes
    def line(self, points, fill, width: float = 2.0, round_caps: bool = True):
        points = self._p(points)
        if len(points) < 2:
            return
        w = self._w(width)
        self.draw.line(points, fill=fill, width=w, joint="curve")
        if round_caps and w >= 4:
            r = w / 2.0 - 0.5
            for x, y in (points[0], points[-1]):
                self.draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)

    def dashed(self, points, fill, width: float = 2.0, dash: float = 10.0, gap: float = 8.0, phase: float = 0.0):
        points = np.asarray(points, dtype=float)
        if len(points) < 2:
            return
        steps = np.hypot(*np.diff(points, axis=0).T)
        along = np.concatenate([[0.0], np.cumsum(steps)])
        total = float(along[-1])
        start = -(phase % (dash + gap))
        while start < total:
            a, b = max(start, 0.0), min(start + dash, total)
            if b > a:
                inside = (along > a) & (along < b)
                ends = [np.array([np.interp(v, along, points[:, 0]), np.interp(v, along, points[:, 1])]) for v in (a, b)]
                self.line([ends[0], *points[inside], ends[1]], fill, width, round_caps=False)
            start += dash + gap

    def polygon(self, points, fill=None, outline=None, width: float = 0.0):
        points = self._p(points)
        if len(points) >= 3:
            self.draw.polygon(points, fill=fill, outline=outline, width=self._w(width) if outline else 0)

    def circle(self, centre, radius: float, fill=None, outline=None, width: float = 1.0):
        self.ellipse(centre, radius, radius, fill, outline, width)

    def ellipse(self, centre, rx: float, ry: float, fill=None, outline=None, width: float = 1.0):
        x, y = self._x(centre[0]), self._y(centre[1])
        self.draw.ellipse((x - rx * self.s, y - ry * self.s, x + rx * self.s, y + ry * self.s), fill=fill, outline=outline,
                          width=self._w(width) if outline else 0)

    def rect(self, box, fill=None, outline=None, width: float = 1.0, radius: float = 0.0):
        x0, y0, x1, y1 = self._x(box[0]), self._y(box[1]), self._x(box[2]), self._y(box[3])
        if x1 <= x0 or y1 <= y0:
            return
        if radius > 0:
            self.draw.rounded_rectangle((x0, y0, x1, y1), radius=min(radius * self.s, (x1 - x0) / 2, (y1 - y0) / 2), fill=fill,
                                        outline=outline, width=self._w(width) if outline else 0)
        else:
            self.draw.rectangle((x0, y0, x1, y1), fill=fill, outline=outline, width=self._w(width) if outline else 0)

    def arrow(self, a, b, fill, width: float = 3.0, head: float = 14.0):
        a, b = np.array(a, dtype=float), np.array(b, dtype=float)
        length = float(np.linalg.norm(b - a))
        if length < 1e-6:
            return
        along = (b - a) / length
        across = np.array([-along[1], along[0]])
        neck = b - along * min(head, length)
        self.line([a, neck], fill, width, round_caps=False)
        self.polygon([b, neck + across * head * 0.45, neck - across * head * 0.45], fill=fill)

    # ---- words
    def text(self, xy, string: str, face, fill, anchor: str = "la", spacing: float = 4.0):
        x, y, alpha = self._x(xy[0]), self._y(xy[1]), (fill[3] if len(fill) == 4 else 255)
        if alpha <= 0:
            return
        if alpha >= 255 or self.image.mode != "RGB":
            self.draw.text((x, y), string, font=face, fill=fill, anchor=anchor, spacing=spacing * self.s)
            return
        # Pillow writes words on an RGB picture at full strength whatever the colour's alpha: blend them by hand
        box = self.draw.textbbox((x, y), string, font=face, anchor=anchor, spacing=spacing * self.s)
        left, top = math.floor(box[0]) - 2, math.floor(box[1]) - 2
        mask = Image.new("L", (math.ceil(box[2]) - left + 2, math.ceil(box[3]) - top + 2), 0)
        ImageDraw.Draw(mask).text((x - left, y - top), string, font=face, fill=int(alpha), anchor=anchor, spacing=spacing * self.s)
        self.image.paste(tuple(fill[:3]), (left, top), mask)

    def text_width(self, string: str, face) -> float:
        return face.getlength(string) / self.s

    def spaced(self, xy, string: str, face, fill, tracking: float = 2.0, anchor: str = "l") -> float:
        """Letter-spaced text on one baseline (xy is its left, middle or right end). Returns its width."""
        widths = [face.getlength(ch) / self.s for ch in string]
        total = sum(widths) + tracking * (len(string) - 1)
        x = xy[0] - {"l": 0.0, "m": total / 2, "r": total}[anchor]
        for ch, w in zip(string, widths):
            self.text((x, xy[1]), ch, face, fill, anchor="ls")
            x += w + tracking
        return total

    def plate(self, xy, string: str, face, fill, back, pad=(12.0, 7.0), anchor: str = "mm", outline=None, width: float = 1.5,
              radius: float | None = None, nudge: float = -0.04):
        """Words on a rounded plate. `anchor` says which point of the plate xy is: l/m/r then t/m/b."""
        ascent, descent = face.getmetrics()
        tw, th = face.getlength(string) / self.s, (ascent + descent) / self.s * 0.74
        w, h = tw + 2 * pad[0], th + 2 * pad[1]
        x = xy[0] - {"l": 0.0, "m": w / 2, "r": w}[anchor[0]]
        y = xy[1] - {"t": 0.0, "m": h / 2, "b": h}[anchor[1]]
        self.rect((x, y, x + w, y + h), fill=back, outline=outline, width=width, radius=h / 2 if radius is None else radius)
        self.text((x + w / 2, y + h / 2 + nudge * face.size / self.s), string, face, fill, anchor="mm")
        return x, y, x + w, y + h

    # ---- whole pictures
    def layer(self, box) -> "Canvas":
        """A transparent sheet over the box (x0, y0, x1, y1), drawn with the same coordinates as this canvas."""
        x0, y0 = math.floor(box[0]), math.floor(box[1])
        w, h = max(1, math.ceil(box[2]) - x0), max(1, math.ceil(box[3]) - y0)
        return Canvas(w, h, self.s, image=Image.new("RGBA", (w * self.s, h * self.s), (0, 0, 0, 0)), origin=(x0, y0))

    def stamp(self, layer: "Canvas", opacity: float = 1.0):
        image = layer.image
        if opacity < 0.999:
            image = image.copy()
            image.putalpha(image.getchannel("A").point(lambda v: int(v * opacity)))
        self.image.paste(image, (int(round(self._x(layer.ox))), int(round(self._y(layer.oy)))), image)

    def paste(self, image: Image.Image, xy, opacity: float = 1.0):
        """A ready-made RGBA picture (already at this canvas's inner size) with its top-left corner at xy."""
        if opacity < 0.999:
            image = image.copy()
            image.putalpha(image.getchannel("A").point(lambda v: int(v * opacity)))
        self.image.paste(image, (int(round(self._x(xy[0]))), int(round(self._y(xy[1])))), image)

    def multiply(self, shade: Image.Image):
        self.image = ImageChops.multiply(self.image, shade)
        self._refresh()

    def finish(self) -> np.ndarray:
        small = self.image.resize((self.w, self.h), Image.LANCZOS) if self.s != 1 else self.image
        return np.asarray(small.convert("RGB"))


def vignette(width: int, height: int, strength: float = 0.45, inner: float = 0.30, power: float = 1.7) -> Image.Image:
    """A picture that darkens the corners when multiplied on: 255 in the middle, less towards the edges."""
    x = (np.arange(width, dtype=np.float32) - width / 2) / (width / 2)
    y = (np.arange(height, dtype=np.float32) - height / 2) / (height / 2)
    r = np.sqrt(x[None, :] ** 2 + y[:, None] ** 2) / math.sqrt(2.0)
    fall = np.clip((r - inner) / (1.0 - inner), 0.0, 1.0) ** power
    plane = Image.fromarray((255.0 * (1.0 - strength * fall)).astype(np.uint8))
    return Image.merge("RGB", [plane, plane, plane])


def fade_strip(width: int, height: int, colour, top_alpha: int, bottom_alpha: int, power: float = 1.0) -> Image.Image:
    """An RGBA strip of one colour whose alpha runs from top_alpha to bottom_alpha."""
    ramp_ = np.linspace(0.0, 1.0, height, dtype=np.float32) ** power
    alpha = (top_alpha + (bottom_alpha - top_alpha) * ramp_).astype(np.uint8)
    data = np.empty((height, width, 4), dtype=np.uint8)
    data[..., 0], data[..., 1], data[..., 2] = colour
    data[..., 3] = alpha[:, None]
    return Image.fromarray(data, "RGBA")


class Plan:
    """Straight down on the pitch: X to the right, Y up the screen, `scale` pixels to a metre."""

    def __init__(self, centre_world, centre_px, scale: float):
        self.cw, self.cp, self.scale = np.array(centre_world, dtype=float), np.array(centre_px, dtype=float), float(scale)

    def to(self, point) -> tuple[float, float]:
        return (self.cp[0] + (point[0] - self.cw[0]) * self.scale, self.cp[1] - (point[1] - self.cw[1]) * self.scale)

    def many(self, points) -> list[tuple[float, float]]:
        return [self.to(p) for p in points]

    def polygon(self, points) -> list[tuple[float, float]]:
        return self.many(points)

    def metres(self, value: float, at=None) -> float:
        return value * self.scale


class View:
    """Through a camera. `cam` is analysis/camera.py's vector (position, pan, tilt, roll, focal length, distortion);
    a made-up camera has no distortion."""

    def __init__(self, cam):
        self.cam = np.array(cam, dtype=float)
        self.rotation = camera.axes(self.cam[3], self.cam[4], self.cam[5])

    @staticmethod
    def look(position, target, focal: float) -> "View":
        position, target = np.array(position, dtype=float), np.array(target, dtype=float)
        forward = (target - position) / np.linalg.norm(target - position)
        pan = math.atan2(-forward[0], forward[1])
        tilt = math.asin(-forward[2])
        return View([*position, pan, tilt, 0.0, focal, 0.0])

    @staticmethod
    def _three(points) -> np.ndarray:
        points = np.atleast_2d(np.asarray(points, dtype=float))
        return points if points.shape[1] == 3 else np.column_stack([points, np.zeros(len(points))])

    def to(self, point) -> tuple[float, float]:
        pixel, _ = camera.project(self._three(point), self.cam)
        return float(pixel[0, 0]), float(pixel[0, 1])

    def many(self, points) -> list[tuple[float, float]]:
        pixels, _ = camera.project(self._three(points), self.cam)
        return [(float(x), float(y)) for x, y in pixels]

    def depth(self, point) -> float:
        _, depth = camera.project(self._three(point), self.cam)
        return float(depth[0])

    def metres(self, value: float, at) -> float:
        """How many pixels `value` metres across the view are worth at the pitch point `at`."""
        return float(value * self.cam[6] / self.depth(at))

    def lean(self, at) -> float:
        """How flat a circle on the grass looks at `at`: its height on screen over its width (0 edge-on, 1 from above)."""
        ray = self._three(at)[0] - self.cam[:3]
        return float(-ray[2] / np.linalg.norm(ray))

    def ground(self, pixel) -> np.ndarray:
        """The place on the grass (X, Y) seen at a pixel."""
        ray = np.array([(pixel[0] - camera.CX) / self.cam[6], (pixel[1] - camera.CY) / self.cam[6], 1.0]) @ self.rotation
        return (self.cam[:3] - ray * (self.cam[2] / ray[2]))[:2]

    @staticmethod
    def fit(eye, points, box, most: float | None = None) -> tuple[np.ndarray, float]:
        """Where a camera at `eye` should look, and with what focal length, to hold every point inside the screen
        box (x0, y0, x1, y1) as large as it will go. `most` caps the pixels per metre at the place looked at.
        Returns the target on the grass (X, Y, 0) and the focal length."""
        eye, points = np.array(eye, dtype=float), View._three(points)
        target, focal = np.array([*points[:, :2].mean(axis=0), 0.0]), 2000.0
        middle = np.array([(box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0])
        for _ in range(24):
            pixels = np.array(View.look(eye, target, focal).many(points))
            low, high = pixels.min(axis=0), pixels.max(axis=0)
            focal *= min((box[2] - box[0]) / max(high[0] - low[0], 1e-6), (box[3] - box[1]) / max(high[1] - low[1], 1e-6))
            if most is not None:
                focal = min(focal, most * float(np.linalg.norm(target - eye)))
            view = View.look(eye, target, focal)
            pixels = np.array(view.many(points))
            centre = (pixels.min(axis=0) + pixels.max(axis=0)) / 2.0
            target = np.array([*view.ground((camera.CX + centre[0] - middle[0], camera.CY + centre[1] - middle[1])), 0.0])
        return target, float(focal)

    def polygon(self, points, near: float = 0.5) -> list[tuple[float, float]]:
        """A shape's outline on screen, cut where it passes behind the camera."""
        local = (self._three(points) - self.cam[:3]) @ self.rotation.T
        kept = []
        for i in range(len(local)):
            a, b = local[i], local[(i + 1) % len(local)]
            if a[2] >= near:
                kept.append(a)
            if (a[2] >= near) != (b[2] >= near):
                kept.append(a + (b - a) * ((near - a[2]) / (b[2] - a[2])))
        f = self.cam[6]
        return [(camera.CX + f * x / z, camera.CY + f * y / z) for x, y, z in kept]


def pitch_quads(half_width: float = pitch.LINE / 2.0) -> list[np.ndarray]:
    """Every straight marking as a four-cornered shape on the grass (metres)."""
    quads = []
    for (x0, y0), (x1, y1) in pitch.segments().values():
        along = np.array([x1 - x0, y1 - y0], dtype=float)
        length = float(np.linalg.norm(along))
        along /= length
        across = np.array([-along[1], along[0]]) * half_width
        a, b = np.array([x0, y0]) - along * half_width, np.array([x1, y1]) + along * half_width
        quads.append(np.array([a - across, a + across, b + across, b - across]))
    return quads


def pitch_arcs(step_deg: float = 2.0, half_width: float = pitch.LINE / 2.0) -> list[np.ndarray]:
    """The penalty arc and the centre circle as closed strips (metres)."""
    strips = []
    for cx, cy, radius, a0, a1 in pitch.arcs().values():
        angles = np.linspace(a0, a1, max(8, int(abs(a1 - a0) / math.radians(step_deg))))
        outer = [(cx + (radius + half_width) * math.cos(a), cy + (radius + half_width) * math.sin(a)) for a in angles]
        inner = [(cx + (radius - half_width) * math.cos(a), cy + (radius - half_width) * math.sin(a)) for a in angles[::-1]]
        strips.append(np.array(outer + inner))
    return strips


def disc(centre, radius: float, count: int = 48) -> np.ndarray:
    angles = np.linspace(0, 2 * math.pi, count, endpoint=False)
    return np.array([(centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)) for a in angles])


def ring_points(centre, radius: float, count: int = 72) -> np.ndarray:
    """A closed circle as a path (first point repeated at the end), for outlines and dashes."""
    angles = np.linspace(0, 2 * math.pi, count + 1)
    return np.array([(centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)) for a in angles])


def arc_points(centre, radius: float, heading: float, half_angle: float, count: int = 32) -> np.ndarray:
    angles = np.linspace(heading - half_angle, heading + half_angle, count)
    return np.array([(centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)) for a in angles])


def sector(centre, r0: float, r1: float, heading: float, half_angle: float, count: int = 32) -> np.ndarray:
    """A band between two radii, `half_angle` either side of `heading` (radians, in pitch X-Y)."""
    return np.vstack([arc_points(centre, r1, heading, half_angle, count), arc_points(centre, r0, heading, half_angle, count)[::-1]])


def capsule(a, b, radius: float, count: int = 28) -> np.ndarray:
    """The outline of everything within `radius` of the stretch from a to b, as a closed path (a circle when a is b)."""
    a, b = np.asarray(a, dtype=float)[:2], np.asarray(b, dtype=float)[:2]
    heading = math.atan2(b[1] - a[1], b[0] - a[0]) if np.hypot(*(b - a)) > 1e-9 else 0.0
    front = [(b[0] + radius * math.cos(t), b[1] + radius * math.sin(t)) for t in np.linspace(heading - math.pi / 2, heading + math.pi / 2, count)]
    back = [(a[0] + radius * math.cos(t), a[1] + radius * math.sin(t)) for t in np.linspace(heading + math.pi / 2, heading + 3 * math.pi / 2, count)]
    return np.array(front + back + [front[0]])


class Timeline:
    """The measured scene, readable at any moment (positions are joined straight between fiftieths)."""

    def __init__(self, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.data = data
        self.t = np.array(data["t"])
        self.events = data["events"]
        self.tracks = {name: self._array(data[name]) for name in ("ball", "isak", "yoro", "lammens")}
        self.tracks.update({f"ghost_{k}": self._array(v) for k, v in data["ghost"].items()})
        self.tracks["isak_speed"] = np.array([[np.nan] if v is None else [v] for v in data["isak_speed"]], dtype=float)
        self.span = {}
        for name, track in self.tracks.items():
            have = np.flatnonzero(~np.isnan(track[:, 0]))
            self.span[name] = (float(self.t[have[0]]), float(self.t[have[-1]]))

    @staticmethod
    def _array(rows):
        width = max(len(r) for r in rows if r is not None)
        return np.array([[np.nan] * width if r is None else r for r in rows], dtype=float)

    def at(self, name: str, t: float):
        track = self.tracks[name]
        if t < self.t[0] - 1e-9 or t > self.t[-1] + 1e-9:
            return None
        t = min(max(t, self.t[0]), self.t[-1])
        i = min(int(np.searchsorted(self.t, t, side="right") - 1), len(self.t) - 1)
        j = min(i + 1, len(self.t) - 1)
        w = 0.0 if j == i else (t - self.t[i]) / (self.t[j] - self.t[i])
        a, b = track[i], track[j]
        if np.isnan(a[0]):
            return None
        if np.isnan(b[0]):
            return a.copy()
        return a + (b - a) * w

    def hold(self, name: str, t: float):
        """Like `at`, but before a track starts or after it ends the nearest known place is kept."""
        first, last = self.span[name]
        return self.at(name, min(max(t, first), last))

    def trail(self, name: str, t0: float, t1: float) -> np.ndarray:
        """The path between two moments, starting exactly at t0 and ending exactly at t1."""
        first, last = self.span[name]
        t0, t1 = max(t0, first), min(t1, last)
        if t1 <= t0:
            return np.empty((0, self.tracks[name].shape[1]))
        inside = (self.t > t0 + 1e-9) & (self.t < t1 - 1e-9)
        return np.vstack([self.at(name, t0), self.tracks[name][inside], self.at(name, t1)])

    def speed(self, name: str, t: float, span: float = 0.08) -> float | None:
        """Speed over the grass around t, from the places `span` seconds apart."""
        first, last = self.span[name]
        a, b = max(t - span / 2, first), min(t + span / 2, last)
        if b - a < 1e-6:
            return None
        pa, pb = self.at(name, a), self.at(name, b)
        return float(np.hypot(pb[0] - pa[0], pb[1] - pa[1]) / (b - a))


class Writer:
    def __init__(self, path, fps: int = 50, width: int = W, height: int = H, crf: int = 16):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        # A film of this size is BT.709, and says so. Left to itself ffmpeg turns RGB into BT.601 and tags nothing;
        # a player then reads the untagged film as BT.709 (YouTube does), and its reds come out lighter and its
        # greens darker than they were drawn. `setparams` marks the frames themselves: the encoder takes its
        # primaries and its transfer curve from them, not from the options after it.
        self.process = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
             "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
             "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv",
             "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
             "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)

    def add(self, frame: np.ndarray):
        self.process.stdin.write(np.ascontiguousarray(frame, dtype=np.uint8).tobytes())

    def close(self):
        self.process.stdin.close()
        if self.process.wait() != 0:
            raise RuntimeError("ffmpeg failed")


UNITS = ("m", "s", "km/h", "m/s", "metres", "METRES")


def wrap(string: str, face, width: float, scale: int = 2) -> list[str]:
    """A line of words broken so that every piece fits `width` final pixels: in as few lines as that takes, as even
    in length as they can be, and never between a figure and its unit."""
    words: list[str] = []
    for word in string.split():
        if words and word.rstrip(".,;:") in UNITS and words[-1][-1].isdigit():
            words[-1] += " " + word
        else:
            words.append(word)

    def wide(first: int, last: int) -> float:
        return face.getlength(" ".join(words[first:last])) / scale

    if not words:
        return []
    edges = [0]                                           # the fewest lines: fill each before starting the next
    for index in range(1, len(words) + 1):
        if index - edges[-1] > 1 and wide(edges[-1], index) > width:
            edges.append(index - 1)
    edges.append(len(words))
    if 3 <= len(edges) <= 4:                              # two or three lines: even them out
        best = max(wide(a, b) for a, b in zip(edges, edges[1:]))
        for cuts in itertools.combinations(range(1, len(words)), len(edges) - 2):
            trial = [0, *cuts, len(words)]
            widest = max(wide(a, b) for a, b in zip(trial, trial[1:]))
            if widest < best:
                best, edges = widest, trial
    return [" ".join(words[a:b]) for a, b in zip(edges, edges[1:])]


def ease(x: float) -> float:
    """Smooth start and stop between 0 and 1."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ramp(value: float, start: float, end: float) -> float:
    """0 before start, 1 after end, eased between."""
    if end <= start:
        return 1.0 if value >= end else 0.0
    return ease((value - start) / (end - start))


def mix(a, b, w: float):
    return tuple(int(round(a[i] + (b[i] - a[i]) * w)) for i in range(len(a)))


def lerp(a, b, w: float):
    return np.asarray(a, dtype=float) + (np.asarray(b, dtype=float) - np.asarray(a, dtype=float)) * w
