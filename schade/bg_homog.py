"""Frame-to-frame homographies of the pitchside clip's background (stands, boards, grass), by SIFT features and
RANSAC, chained to a reference frame. A camera that only turns and zooms moves every static point by one
homography whatever its depth, so a planted boot moves exactly as the background does.
Usage: python bg_homog.py <frames_dir> <first> <last> <ref> <out.json>"""
import json, sys
import cv2
import numpy as np
frames_dir, first, last, ref, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
sift = cv2.SIFT_create(nfeatures=4000)
def load(n):
    g = cv2.imread(f"{frames_dir}/f_{n:06d}.png", cv2.IMREAD_GRAYSCALE)
    mask = np.full(g.shape, 255, np.uint8)
    mask[960:1020, 100:400] = 0  # the sponsor's watermark moves with the picture, not the world
    return g, sift.detectAndCompute(g, mask)
matcher = cv2.BFMatcher()
pair = {}
prev = load(first)
for n in range(first + 1, last + 1):
    cur = load(n)
    k1, d1 = prev[1]; k2, d2 = cur[1]
    m = matcher.knnMatch(d1, d2, k=2)
    good = [a for a, b in m if a.distance < 0.75 * b.distance]
    p1 = np.float32([k1[a.queryIdx].pt for a in good]); p2 = np.float32([k2[a.trainIdx].pt for a in good])
    H, inl = cv2.findHomography(p1, p2, cv2.RANSAC, 2.0)
    ninl = int(inl.sum()) if inl is not None else 0
    err = float("nan")
    if H is not None and ninl:
        q = cv2.perspectiveTransform(p1[inl.ravel() == 1].reshape(-1, 1, 2), H).reshape(-1, 2)
        err = float(np.median(np.hypot(*(q - p2[inl.ravel() == 1]).T)))
    pair[n] = {"H": H.tolist() if H is not None else None, "matches": len(good), "inliers": ninl, "med_err": err}
    print(n, len(good), ninl, round(err, 2), flush=True)
    prev = cur
# chain: T[n] maps frame n pixels to reference frame pixels
T = {ref: np.eye(3)}
for n in range(ref + 1, last + 1):      # H[n] maps n-1 -> n, so n -> ref is T[n-1] @ inv(H[n])
    T[n] = T[n - 1] @ np.linalg.inv(np.array(pair[n]["H"]))
for n in range(ref - 1, first - 1, -1):  # n -> ref is T[n+1] @ H[n+1]
    T[n] = T[n + 1] @ np.array(pair[n + 1]["H"])
json.dump({"ref": ref, "pairs": {str(k): v for k, v in pair.items()}, "to_ref": {str(k): T[k].tolist() for k in sorted(T)}},
          open(out, "w"))
