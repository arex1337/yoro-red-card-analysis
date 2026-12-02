"""Contact sheet of crops whose centre and width are interpolated between keys "n:x:y:w,..."; tiles are resized
to a fixed size (height = 0.8 width). Usage: python sheet2.py <frames_dir> <first> <last> <keys> <tile_w> <cols> <out.jpg>"""
import sys
import cv2
import numpy as np
frames_dir, first, last, keys, tile_w, cols, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
pts = sorted(tuple(float(v) for v in k.split(":")) for k in keys.split(","))
arr = np.array(pts)
tile_h = int(tile_w * 0.8)
tiles = []
for n in range(first, last + 1):
    img = cv2.imread(f"{frames_dir}/f_{n:06d}.png")
    if img is None:
        continue
    cx, cy, w = (np.interp(n, arr[:, 0], arr[:, i]) for i in (1, 2, 3))
    h = w * 0.8
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    x0 = max(0, min(img.shape[1] - int(w), x0)); y0 = max(0, min(img.shape[0] - int(h), y0))
    crop = cv2.resize(img[y0:y0 + int(h), x0:x0 + int(w)], (tile_w, tile_h), interpolation=cv2.INTER_AREA)
    cv2.rectangle(crop, (0, tile_h - 18), (48, tile_h), (0, 0, 0), -1)
    cv2.putText(crop, str(n), (3, tile_h - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    tiles.append(crop)
rows = []
for i in range(0, len(tiles), cols):
    row = tiles[i:i + cols]
    while len(row) < cols:
        row.append(np.zeros_like(tiles[0]))
    rows.append(np.hstack(row))
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
print(len(tiles), "tiles")
