"""Finding a player in the picture: what is not grass, which patch is his kit, and where his feet meet the grass.

The grass here has two mown tones that differ a little in colour and brightness. Anything else differs from both
in at least one way: in colour (red and yellow kit, skin), by being much brighter (white kit, pale boots, the ball,
the markings) or much darker (black socks and boots). "Objectness" is a number from 0 (grass) to 1 (not grass)
built from those three differences, soft at the edges so that an outline's edge can be placed between pixels.
"""
from __future__ import annotations

import cv2
import numpy as np

from analysis import lines, pitch
from analysis.shot import redness, yellowness

# The two grass tones in OpenCV's 8-bit Lab (a and b after subtracting 128), measured on the frames.
GRASS_DARK = np.array([-24.5, 49.0])
GRASS_LIGHT = np.array([-20.5, 36.0])


def bright_yellow(bgr: np.ndarray) -> np.ndarray:
    """How yellow and bright a pixel is: about 170 on the keeper's kit and the ball, about 50 on the grass.

    Plain yellowness (red and green without blue) is not enough here: the darker, saturated mowing stripe has
    almost no blue either and reaches 104. It is far dimmer than the kit, so the red channel tells them apart."""
    return np.minimum(yellowness(bgr).astype(np.float32), bgr[:, :, 2].astype(np.float32) - 60.0)


def objectness(bgr: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    lightness, a, b = lab[:, :, 0], lab[:, :, 1] - 128.0, lab[:, :, 2] - 128.0
    # distance in colour from the line that joins the two grass tones
    axis = GRASS_LIGHT - GRASS_DARK
    along = np.clip(((a - GRASS_DARK[0]) * axis[0] + (b - GRASS_DARK[1]) * axis[1]) / float(axis @ axis), -0.35, 1.35)
    colour = np.hypot(a - (GRASS_DARK[0] + along * axis[0]), b - (GRASS_DARK[1] + along * axis[1]))
    grassy = (colour < 6.0) & (lightness > 100) & (lightness < 170)
    level = float(np.median(lightness[grassy])) if grassy.sum() > 50 else 138.0
    by_colour = np.clip((colour - 6.0) / 8.0, 0.0, 1.0)
    brighter = np.clip((lightness - level - 15.0) / 30.0, 0.0, 1.0)
    darker = np.clip((level - lightness - 25.0) / 30.0, 0.0, 1.0)
    return np.maximum(by_colour, np.maximum(brighter, darker))


def marking_mask(cam: np.ndarray, shape, x0: int, y0: int, x1: int, y1: int, half: float = 6.0) -> np.ndarray:
    """Where the pitch markings are inside a window of the frame, from the fitted camera.

    The band is wider than a marking: while the camera pans, a marking that is not level in the picture is smeared
    across several pixels."""
    mask = np.zeros((y1 - y0, x1 - x0), np.uint8)
    points, tangents, _ = pitch.samples(0.2)
    pixels, _, seen = lines.predict(cam, points, tangents)
    for (x, y), ok in zip(pixels, seen):
        if ok and x0 - 5 <= x < x1 + 5 and y0 - 5 <= y < y1 + 5:
            cv2.circle(mask, (int(round(x - x0)), int(round(y - y0))), int(round(half)), 1, -1)
    return mask


def kit_mask(bgr: np.ndarray, kit: str, markings: np.ndarray) -> np.ndarray:
    if kit == "red":
        return (redness(bgr) > 55).astype(np.uint8)
    if kit == "yellow":
        return (bright_yellow(bgr) > 110).astype(np.uint8)
    if kit == "white":
        low = bgr.min(axis=2).astype(np.int16)
        spread = bgr.max(axis=2).astype(np.int16) - low
        return ((low > 150) & (spread < 60) & (markings == 0)).astype(np.uint8)
    raise ValueError(kit)


def _low_points(columns: np.ndarray, edge: np.ndarray, x0: int, y0: int) -> list:
    """Up to three flat low runs of an outline's lower edge: where a foot could be."""
    feet = []
    valid = ~np.isnan(edge)
    if not valid.any():
        return feet
    filled = np.where(valid, edge, -1e9)
    lowest = float(filled.max())
    used = np.zeros(len(columns), bool)
    for _ in range(3):
        candidate = np.where(used, -1e9, filled)
        peak = int(candidate.argmax())
        top = float(candidate[peak])
        if top < lowest - 34.0:
            break
        left = right = peak
        while left - 1 >= 0 and filled[left - 1] > top - 1.2:
            left -= 1
        while right + 1 < len(columns) and filled[right + 1] > top - 1.2:
            right += 1
        run = slice(left, right + 1)
        if right - left + 1 >= 3:
            feet.append({"x": float(columns[run].mean() + x0), "y": float(np.nanmean(edge[run]) + y0),
                         "width": int(right - left + 1)})
        used[max(left - 7, 0):right + 8] = True
    return feet


def find(bgr: np.ndarray, cam: np.ndarray, kit: str, guess, gate: float = 60.0, min_area: int = 120,
         half_w: int = 120, half_h: int = 140, whole: bool = False, blank=None):
    """The player's trunk patch, whole outline and foot candidates near `guess` (pixels), or None.

    `whole` is for a player dressed in one colour from shoulders to ankles (the goalkeeper): the kit-coloured
    pieces are joined into one figure first, so that an arm or a glove across the body cannot split the patch and
    make its centre jump. `blank` is (x, y, radius) of something to leave out of the kit colour: the ball."""
    height, width = bgr.shape[:2]
    gx, gy = guess
    x0, y0 = int(max(gx - half_w, 0)), int(max(gy - half_h, 0))
    x1, y1 = int(min(gx + half_w, width)), int(min(gy + half_h + 40, height))
    if x1 - x0 < 30 or y1 - y0 < 30:
        return None
    window = bgr[y0:y1, x0:x1]
    markings = marking_mask(cam, bgr.shape, x0, y0, x1, y1)
    kit_pixels = kit_mask(window, kit, markings)
    if blank is not None:
        cv2.circle(kit_pixels, (int(round(blank[0] - x0)), int(round(blank[1] - y0))), int(round(blank[2])), 0, -1)
    if whole:
        kit_pixels = cv2.morphologyEx(kit_pixels, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    else:
        kit_pixels = cv2.morphologyEx(kit_pixels, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    count, labels, stats, centroids = cv2.connectedComponentsWithStats(kit_pixels, connectivity=8)
    best, best_score = None, None
    for index in range(1, count):
        area = stats[index, cv2.CC_STAT_AREA]
        if area < min_area:
            continue
        cx, cy = centroids[index]
        distance = float(np.hypot(cx + x0 - gx, cy + y0 - gy))
        if distance > gate:
            continue
        score = float(area)  # the largest kit-coloured patch inside the gate is the player's trunk
        if best_score is None or score > best_score:
            best, best_score = index, score
    if best is None:
        return None
    bx, by, bw, bh, area = (int(v) for v in stats[best])
    cx, cy = centroids[best]

    soft = objectness(window)
    soft[markings > 0] = 0.0
    if blank is not None:
        cv2.circle(soft, (int(round(blank[0] - x0)), int(round(blank[1] - y0))), int(round(blank[2])), 0.0, -1)
    if kit != "yellow":
        soft[cv2.dilate((bright_yellow(window) > 110).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0.0  # the ball
    solid = (soft > 0.5).astype(np.uint8)
    band0, band1 = max(bx - 26, 0), min(bx + bw + 26, x1 - x0)
    rows0, rows1 = max(by - 30, 0), min(by + bh + 100, y1 - y0)
    region = np.zeros_like(solid)
    region[rows0:rows1, band0:band1] = solid[rows0:rows1, band0:band1]
    joined = cv2.dilate(region, np.ones((5, 5), np.uint8))
    _, labels2 = cv2.connectedComponents(joined, connectivity=8)
    trunk_labels = np.unique(labels2[labels == best])
    trunk_labels = trunk_labels[trunk_labels > 0]
    body = (region > 0) & np.isin(labels2, trunk_labels)
    ys, xs = np.nonzero(body)
    if len(ys) < 30:
        return None

    # the outline's lower edge, column by column, placed between pixels where objectness crosses one half
    columns = np.arange(xs.min(), xs.max() + 1)
    edge = np.full(len(columns), np.nan)
    for i, x in enumerate(columns):
        rows = np.nonzero(body[:, x])[0]
        if len(rows) == 0:
            continue
        y = int(rows.max())
        if markings[min(y + 1, markings.shape[0] - 1):y + 4, x].any():
            continue  # the outline is cut off by a marking here: this is the mask's edge, not the body's own
        here = float(soft[y, x])
        below = float(soft[y + 1, x]) if y + 1 < soft.shape[0] else 0.0
        fraction = (here - 0.5) / (here - below) if here > below else 0.5
        edge[i] = y + float(np.clip(fraction, 0.0, 1.0))
    feet = _low_points(columns, edge, x0, y0)
    by_height = soft[body]
    return {"trunk": [float(cx + x0), float(cy + y0)], "box": [bx + x0, by + y0, bw, bh], "area": int(area),
            "body": [float(xs.mean() + x0), float(ys.mean() + y0)], "body_area": int(len(ys)),
            "body_box": [int(xs.min() + x0), int(ys.min() + y0), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)],
            "feet": feet, "solidity": float(by_height.mean())}
