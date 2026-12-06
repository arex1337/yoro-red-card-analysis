"""The ball's furthest point past the line: straight lines through the run-in and the run-out, and where they cross.

Usage:
    python -I peak.py --approach 370:378 --departure 382:392 <name=result.json> [...]

For each ball_line.py result: a straight line fitted (least squares) to the distance past the outer edge over the
approach frames, another over the departure frames, their crossing (frame and distance), the scatter of the frames
about the lines, and the crossing's standard error from that scatter (the two fits' covariances, propagated). The
crossing is the peak of a ball turned round in an instant; a turn that takes T frames peaks lower, by about
v1 * v2 * T / (2 * (v1 + v2)) with v1 and v2 the two speeds, which is printed for T = 1 and 2 frames.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def line_fit(t, y):
    design = np.column_stack([np.ones_like(t), t])
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ coef
    dof = max(len(t) - 2, 1)
    s2 = float(resid @ resid) / dof
    cov = s2 * np.linalg.inv(design.T @ design)
    return coef, cov, float(np.sqrt(s2))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--approach", required=True)
    parser.add_argument("--departure", required=True)
    parser.add_argument("--needed", type=float, default=11.0, help="cm past the outer edge for the whole ball (r)")
    parser.add_argument("runs", nargs="+")
    args = parser.parse_args()
    a0, a1 = (int(v) for v in args.approach.split(":"))
    d0, d1 = (int(v) for v in args.departure.split(":"))
    rng = np.random.default_rng(1)
    for arg in args.runs:
        name, path = arg.split("=", 1)
        data = json.loads(Path(path).read_text(encoding="utf-8"))

        def series(lo, hi):
            t = np.array([n for n in range(lo, hi + 1) if str(n) in data], float)
            y = np.array([data[str(int(n))]["past_outer_edge_m"] * 100 for n in t])
            return t, y

        ta, ya = series(a0, a1)
        td, yd = series(d0, d1)
        ca, cova, sa = line_fit(ta, ya)
        cd, covd, sd = line_fit(td, yd)
        t_star = (cd[0] - ca[0]) / (ca[1] - cd[1])
        y_star = ca[0] + ca[1] * t_star
        # Propagate both fits' uncertainty by sampling their coefficients.
        sa_draw = rng.multivariate_normal(ca, cova, 20000)
        sd_draw = rng.multivariate_normal(cd, covd, 20000)
        ts = (sd_draw[:, 0] - sa_draw[:, 0]) / (sa_draw[:, 1] - sd_draw[:, 1])
        ys = sa_draw[:, 0] + sa_draw[:, 1] * ts
        v1, v2 = ca[1], -cd[1]
        turn = v1 * v2 / (2 * (v1 + v2))
        observed = {int(n): data[str(n)]["past_outer_edge_m"] * 100 for n in range(int(np.floor(t_star)) - 1,
                                                                                    int(np.ceil(t_star)) + 2)
                    if str(n) in data}
        print(f"{name}: approach {v1:+.2f} cm/frame (scatter {sa:.2f}), departure {-v2:+.2f} cm/frame "
              f"(scatter {sd:.2f}); lines cross at frame {t_star:.2f}, {y_star:.1f} cm past the edge "
              f"(standard error {np.std(ys):.1f}); a turn of 1 or 2 frames peaks {turn:.1f} or {2 * turn:.1f} cm "
              f"lower; margin over {args.needed:.1f} cm: {y_star - args.needed:+.1f}; seen nearby: "
              + ", ".join(f"{n}: {v:.1f}" for n, v in observed.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
