"""Schade's planted boots in the pitchside clip: the low points of his white socks and boots, carried into the
reference frame by the background homography (a camera that only turns and zooms moves everything static by
one homography), chained while they stay put.
Usage: python pitch_steps.py <frames_dir> <homog.json> <first> <last> <keys n:x:ytop:ybot:halfw,...> <out.json>"""
import json, sys
import cv2
import numpy as np
sys.path.insert(0, sys.argv[7]) if len(sys.argv) > 7 else None
frames_dir, hpath, first, last, keys, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
T = {int(k): np.array(v) for k, v in json.load(open(hpath))["to_ref"].items()}
arr = np.array(sorted(tuple(float(v) for v in k.split(":")) for k in keys.split(",")))
def to_ref(n, x, y):
    p = T[n] @ np.array([x, y, 1.0]); return p[:2] / p[2]
def low_points(edge, cols):
    pts, used = [], np.zeros(len(cols), bool)
    filled = np.where(np.isnan(edge), -1e9, edge)
    lowest = filled.max()
    for _ in range(3):
        cand = np.where(used, -1e9, filled); i = int(cand.argmax()); top = cand[i]
        if top < lowest - 60:
            break
        l = r = i
        while l - 1 >= 0 and filled[l - 1] > top - 2.0: l -= 1
        while r + 1 < len(cols) and filled[r + 1] > top - 2.0: r += 1
        if r - l + 1 >= 4:
            pts.append((float(cols[l:r + 1].mean()), float(top)))
        used[max(l - 12, 0):r + 13] = True
    return pts
per = {}
for n in range(first, last + 1):
    if n not in T:
        continue
    img = cv2.imread(f"{frames_dir}/f_{n:06d}.png").astype(np.int16)
    cx, yt, yb, hw = (np.interp(n, arr[:, 0], arr[:, i]) for i in (1, 2, 3, 4))
    x0, x1, y0, y1 = int(max(cx - hw, 0)), int(min(cx + hw, 1920)), int(max(yt, 0)), int(min(yb, 1080))
    win = img[y0:y1, x0:x1]
    mn = win.min(axis=2); sp = win.max(axis=2) - mn
    white = ((mn > 120) & (sp < 40)).astype(np.uint8)
    white[max(960 - y0, 0):max(1020 - y0, 0), max(100 - x0, 0):max(400 - x0, 0)] = 0  # watermark
    white = cv2.morphologyEx(white, cv2.MORPH_OPEN, np.ones((9, 3), np.uint8))  # drop thin pitch lines
    count, labels, stats, _ = cv2.connectedComponentsWithStats(white)
    keep = np.zeros_like(white)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] >= 120 and stats[i, cv2.CC_STAT_HEIGHT] >= 25:
            keep[labels == i] = 1
    cols = np.arange(keep.shape[1])
    edge = np.full(len(cols), np.nan)
    for c in cols:
        rows = np.nonzero(keep[:, c])[0]
        if len(rows):
            edge[c] = rows.max()
    pts = low_points(edge, cols) if not np.all(np.isnan(edge)) else []
    a, b = to_ref(n, 960, 540), to_ref(n, 970, 540)
    scale = float(np.hypot(*(b - a)) / 10.0)
    per[n] = [{"x": px + x0, "y": py + y0, "ref": to_ref(n, px + x0, py + y0).tolist(), "scale": scale} for px, py in pts]
# chain: a planted boot stays within `r` frame pixels in reference coordinates
chains, open_ = [], []
for n in sorted(per):
    taken, still = set(), []
    for ch in open_:
        if ch["frames"][-1] < n - 2:
            chains.append(ch); continue
        c = np.mean(ch["ref"][-3:], axis=0)
        best, bd = None, None
        for i, p in enumerate(per[n]):
            if i in taken: continue
            d = np.hypot(*(np.array(p["ref"]) - c)) / p["scale"]
            if d < 5.0 and (bd is None or d < bd): best, bd = i, d
        if best is not None:
            taken.add(best); ch["frames"].append(n); ch["ref"].append(per[n][best]["ref"]); ch["px"].append([per[n][best]["x"], per[n][best]["y"]]); still.append(ch)
        elif ch["frames"][-1] == n - 1:
            still.append(ch)
        else:
            chains.append(ch)
    for i, p in enumerate(per[n]):
        if i not in taken:
            still.append({"frames": [n], "ref": [p["ref"]], "px": [[p["x"], p["y"]]]})
    open_ = still
chains += open_
steps = [c for c in chains if len(c["frames"]) >= 3]
steps.sort(key=lambda c: c["frames"][0])
json.dump({"per_frame": {str(k): v for k, v in per.items()}, "steps": steps}, open(out, "w"))
print("first last  n   ref_x   ref_y   frame_x frame_y")
for s in steps:
    r = np.mean(s["ref"], axis=0); p = s["px"][0]
    print(f"{s['frames'][0]:5d} {s['frames'][-1]:4d} {len(s['frames']):2d}  {r[0]:7.1f} {r[1]:7.1f}  {p[0]:7.1f} {p[1]:7.1f}")
