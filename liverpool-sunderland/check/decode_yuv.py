"""Decode frames straight from the footage to their YUV planes, without any RGB conversion.

Usage: python -I decode_yuv.py <video.mp4> <first> <last> <out.npz> [x0 y0 x1 y1]

Frame n is the n-th decoded frame from the file's first frame (time n/50 s at 50 fps). Saves the luma plane
(full resolution) and the two chroma planes (half resolution) for every frame in [first, last], cropped to the
optional box (luma coordinates; the box is snapped to even numbers so the chroma crop matches).
"""
import subprocess
import sys

import numpy as np

W, H = 1920, 1080


def main() -> int:
    video, first, last, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    box = [int(v) for v in sys.argv[5:9]] if len(sys.argv) >= 9 else [0, 0, W, H]
    x0, y0, x1, y1 = (box[0] // 2) * 2, (box[1] // 2) * 2, (box[2] // 2) * 2, (box[3] // 2) * 2
    command = ["ffmpeg", "-v", "error", "-i", video, "-vf", f"select='between(n\,{first}\,{last})'",
               "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]
    size = W * H * 3 // 2
    proc = subprocess.Popen(command, stdout=subprocess.PIPE)  # streamed, so long ranges fit in memory
    ys, us, vs = [], [], []
    count = 0
    while True:
        raw = proc.stdout.read(size)
        if len(raw) < size:
            break
        count += 1
        frame = np.frombuffer(raw, dtype=np.uint8)
        y = frame[: W * H].reshape(H, W)
        u = frame[W * H: W * H + W * H // 4].reshape(H // 2, W // 2)
        v = frame[W * H + W * H // 4:].reshape(H // 2, W // 2)
        ys.append(y[y0:y1, x0:x1].copy())
        us.append(u[y0 // 2:y1 // 2, x0 // 2:x1 // 2].copy())
        vs.append(v[y0 // 2:y1 // 2, x0 // 2:x1 // 2].copy())
    proc.wait()
    if count != last - first + 1:
        raise SystemExit(f"expected {last - first + 1} frames, decoded {count}")
    np.savez_compressed(out, frames=np.arange(first, last + 1), box=np.array([x0, y0, x1, y1]),
                        y=np.stack(ys), u=np.stack(us), v=np.stack(vs))
    print(f"saved {count} frames, box {x0},{y0},{x1},{y1} to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
