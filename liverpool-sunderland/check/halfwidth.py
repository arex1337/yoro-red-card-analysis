"""Horizontal half-width of a ball's luma silhouette along the rows through its centre (mean of rows -1, 0, +1),
and its image motion, against the camera's expected radius. Edges are half-level crossings between the ball's
interior (median of the row within 0.5 rho of the centre) and the grass beyond the edge (median 2.5-6 px out).

Usage: python -I halfwidth.py <repo_root> <decoded.npz> <track.json> <centres.json> <first> <last> <z_centre> <out.json>
centres.json: measure_main output (ball.cx, ball.cy) or ball_shape output (cx, cy).
Each frame also gets the ball outline projected through the camera (an 11 cm sphere at the backprojected
centre): its half-extents along x and y ("proj_x", "proj_y"), which include the off-axis stretch and k1."""
import json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_lib as ml
repo, dec, trk, cen_f, first, last, zc, out_f = sys.argv[1:9]
sys.path.insert(0, repo)
from analysis import camera
data = np.load(dec); frames = list(data["frames"])
track = json.loads(Path(trk).read_text(encoding="utf-8"))["frames"]
cen = json.loads(Path(cen_f).read_text(encoding="utf-8"))
zc = float(zc)

def centre(n):
    v = cen.get(str(n))
    if not v or ("ball" not in v and "cx" not in v):
        return None
    return (v["ball"]["cx"], v["ball"]["cy"]) if "ball" in v else (v["cx"], v["cy"])

res = {}
for n in range(int(first), int(last) + 1):
    c, cp, cn = centre(n), centre(n - 1), centre(n + 1)
    if c is None or n not in frames:
        continue
    cx, cy = c
    cam = np.array(track[str(n)]["cam"], float)
    p = camera.backproject(np.array([[cx, cy]]), cam, zc)[0]
    d = float(np.linalg.norm(p - cam[:3]))
    rho = cam[6] * 0.11 / math.sqrt(d * d - 0.0121)
    lum = data["y"][frames.index(n)].astype(np.float32)
    s = np.arange(-2.0 * rho, 2.0 * rho + 1e-9, 0.05)
    halves = []
    for dy in (-1.0, 0.0, 1.0):
        prof = ml.sample(lum, (cx + s)[None], np.full_like(s, cy + dy)[None])[0]
        lin = float(np.median(prof[np.abs(s) <= 0.5 * rho]))
        edges = []
        for sign in (-1, 1):
            m = (sign * s >= 0)
            ss, pp = sign * s[m], prof[m]
            order = np.argsort(ss); ss, pp = ss[order], pp[order]
            # first pass for the edge, then grass level placed beyond it
            lout = float(np.median(pp[(ss >= 1.3 * rho) & (ss <= 1.9 * rho)]))
            e = ml._crossing(pp, ss, 0.5 * (lin + lout), int(np.searchsorted(ss, 0.5 * rho)))
            if e == e:
                lout = float(np.median(pp[(ss >= e + 2.5) & (ss <= e + 6.0)]))
                e = ml._crossing(pp, ss, 0.5 * (lin + lout), int(np.searchsorted(ss, 0.5 * rho)))
            edges.append(e)
        if all(e == e for e in edges):
            halves.append((edges[0] + edges[1]) / 2.0)
    vx = vy = float("nan")
    if cp and cn:
        vx, vy = (cn[0] - cp[0]) / 2.0, (cn[1] - cp[1]) / 2.0
    if halves:
        O = cam[:3]; u = (p - O) / d
        cc = p - (0.0121 / d) * u; rs = 0.11 * math.sqrt(1 - 0.0121 / (d * d))
        ax = np.cross(u, [0.0, 0.0, 1.0]); ax /= np.linalg.norm(ax); bx = np.cross(u, ax)
        tt = np.linspace(0, 2 * math.pi, 1441)
        img, _ = camera.project(cc[None] + rs * (np.cos(tt)[:, None] * ax + np.sin(tt)[:, None] * bx), cam)
        px_, py_ = (img[:, 0].max() - img[:, 0].min()) / 2, (img[:, 1].max() - img[:, 1].min()) / 2
        res[n] = {"half": float(np.mean(halves)), "rho_model": rho, "ratio": float(np.mean(halves)) / rho, "vx": vx, "vy": vy,
                  "cx": cx, "cy": cy, "proj_x": float(px_), "proj_y": float(py_)}
        print(f"{n}: half {np.mean(halves):5.2f} model {rho:5.2f} proj_x {px_:5.2f} proj_y {py_:5.2f} "
              f"half/proj_x {np.mean(halves) / px_:5.3f}  v ({vx:5.2f},{vy:5.2f})")
Path(out_f).write_text(json.dumps(res, indent=1), encoding="utf-8")
