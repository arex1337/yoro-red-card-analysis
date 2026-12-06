"""Write the film's drawing data, data/*.json, from the measurement's files in data/cams, data/fits and data/check.

Usage:
    python -I liverpool-sunderland/drawing_data.py [--out DIR]

cams.json, ball.json and low_camera.json are the measurement's own figures, reshaped for drawing. check.json is the
independent check's series for frames 370 to 390, as its report printed it (two decimals, then one, half up).
spare.json is the spare ball's place and predicted size. players.json was read by eye and is written as it stands.
--out writes the files elsewhere, to compare them with the published ones.
"""
import argparse
import json
import statistics
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=str(DATA))
args = ap.parse_args()
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)


def read(*parts):
    return json.loads(DATA.joinpath(*parts).read_text(encoding="utf-8"))


def save(name, data, newline=""):
    (out / name).write_text(json.dumps(data, indent=1) + newline, encoding="utf-8")
    print(out / name, (out / name).stat().st_size // 1024, "KB")


track = read("cams", "track_k1.json")
save("cams.json", {
    "about": "The main camera fitted to every frame from 300 to 460 of Liverpool FC's upload VKA8pnZ0Mic (50 a second): "
             "position X, Y, Z in pitch metres (analysis/pitch.py's axes, the end markings mirrored by ground.py), "
             "pan, tilt, roll (radians), focal length (pixels) and k1. From data/cams/track_k1.json.",
    "names": track["names"],
    "frames": {k: v["cam"] for k, v in sorted(track["frames"].items(), key=lambda kv: int(kv[0]))},
})

path = read("fits", "path_320_400.json")
path = path.get("frames", path)
frames = {}
for k in sorted(path, key=int):
    r = path[k]
    frames[k] = {
        "px": r["ball_px"]["centre"], "r_px": r["ball_px"]["radius_px"], "model_r_px": r["model_radius_px"],
        "world": r["ball_world"], "edge_y": r["outer_edge_y"], "past_cm": r["past_outer_edge_m"] * 100.0,
        "line_cm": r["line_width_m"] * 100.0, "cm_per_px_down": r["past_per_px_down_m"] * 100.0,
        "cm_per_cm_lower": r["past_per_m_lower"], "rays": r["ball_px"]["rays"], "rays_kept": r["ball_px"]["ray_inliers"],
        "dropped_deg": r["ball_px"]["outliers_at_deg"],
    }
save("ball.json", {
    "about": "The ball in each main-camera frame from 320 to 400: its centre and traced radius in the picture (pixels), "
             "the radius the camera predicts for a ball of 11 cm there, its centre on the pitch (metres, 11 cm up), "
             "the touchline's outer edge (Y, metres) and how far the centre was past it (cm). ball_line.py with "
             "--outline-scale 0.953 --edges rays-model --signal luma --skip 30,150 --threshold 0.1114 "
             "(data/fits/path_320_400.json); frames 356 to 396 equal data/fits/bm_luma_c0953.json.",
    "frames": frames,
})

held = read("fits", "var_freeze_1700_luma_box.json")["1700"]
steps = read("fits", "var_steps_luma_box.json")


def pick(first, last):
    rows = {k: v for k, v in steps.items() if first <= int(k) <= last}
    middle = statistics.median(v["past_outer_edge_cm"] for v in rows.values())
    best = min(rows, key=lambda k: abs(rows[k]["past_outer_edge_cm"] - middle))
    return {"frames": [first, last], "median_cm": middle, "shown": int(best), "fit": rows[best]}


save("low_camera.json", {
    "about": "The VAR replay's low camera, as the broadcast held it during the check: pictures cut from the graphic's "
             "inset (upload frames, box x0 y0 x1 y1 below), in the inset's own pixels. Lines are x = a + b * y. "
             "var_ratio.py with --line-method box --width 12 --radius 11 --threshold 11.14 "
             "(data/fits/var_freeze_1700_luma_box.json and var_steps_luma_box.json). The post was read by eye.",
    "inset_box": [68, 262, 1256, 896],
    "held": held,
    "steps": [pick(2291, 2310), pick(2311, 2337)],
    "post": [[1091.0, 205.0], [1091.0, 293.0]],
})

save("players.json", {
    "about": "Where players stood, read by eye from the main camera's frames: the point on the grass under each "
             "(pixels). For drawing their pieces only; no figure in the film comes from these.",
    "8": {"334": [1335, 777], "357": [1435, 782], "379": [1550, 783], "400": [1600, 746]},
    "27": {"334": [1305, 758], "357": [1352, 762], "379": [1435, 752], "400": [1452, 745]},
    "other": {"334": [1448, 678], "357": [1465, 662], "379": [1505, 672], "400": [1520, 662]},
})

main = read("check", "main_final.json")


def as_reported(metres):
    """The report's table: the log's two decimals of a centimetre, then one, half up."""
    return float(Decimal(f"{metres * 100.0:.2f}").quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


save("check.json", {
    "about": ("The independent measurement of the main camera, written separately with its own code (check/, 3 December "
              "2026): how far the ball's centre was past the touchline's outer edge, in cm, per main-camera frame, on "
              "its k1 camera with the centre at 11 cm (past_outer_fit in data/check/main_final.json). Its figure for "
              "frame 379 is 15.4 cm (k0 15.41, k1 15.46), give or take 0.9."),
    "at_379": 15.4, "error": 0.9,
    "frames": {str(n): as_reported(main[str(n)]["pitch"]["past_outer_fit"]) for n in range(370, 391)},
}, "\n")

shape = read("check", "shape_spare.json")
half = read("check", "hw_spare_k0.json")
keys = [str(n) for n in range(341, 357)]
cx = statistics.fmean(shape[k]["cx"] for k in keys)
cy = statistics.fmean(shape[k]["cy"] for k in keys)
model = statistics.fmean(half[k]["rho_model"] for k in keys)
save("spare.json", {
    "about": ("A spare ball lying still by the boards in main-camera frames 341 to 356. Its outline, traced the way the "
              "match ball's is, comes out at 0.953 (plus or minus 0.004) of the size the fitted camera predicts for a "
              "ball 11 cm in radius, so the match ball's outline is held at 0.953 too. Centre: the mean of the traced "
              "ellipses (data/check/shape_spare.json); predicted radius: the mean of rho_model on the first camera "
              "fit (data/check/hw_spare_k0.json); the ratio from spare_ball.py."),
    "frames": [341, 356], "shown": 348,
    "centre_px": [round(cx, 2), round(cy, 2)], "model_r_px": round(model, 3), "ratio": 0.953,
}, "\n")
sys.exit(0)
