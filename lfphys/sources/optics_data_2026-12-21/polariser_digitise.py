# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: digitise the three curves of Knight Optical's data sheet «Linear Sheet Polariser, HN38 replacement -
Visible grade / 38% transmission, POL-HN38-R» from its vector drawing (``pdftocairo -svg``; no raster is read):
the single-film and parallel-pair transmittances (left chart, 0-50 %) and the crossed pair (right chart, 0-0.25 %),
all «in Unpolarized Light».

The axes are mapped by the charts' own tick marks (black 0.21 pt strokes): left x 400 nm at 48.58 pt, 25 nm per tick
(17.066 pt), y 0 % at 380.60 pt, 5 % per tick (15.571 pt); right x 400 nm at 336.73 pt, 25 nm per tick (16.663 pt),
y 0 at 382.90 pt, 0.05 % per tick (31.244 pt). The charts are category charts (Excel): the solid curves' vertices sit
at the centres of 1 nm categories, half a category right of the tick that carries the label (the label "400" is
centred 0.57 category right of the first tick), so a vertex at x maps to lambda = 400 + (x - x400)/step - 0.5; the
vertices then fall on whole nanometres 400 ... 760 (printed below as a check). The dashed curve (parallel) is drawn as
filled dashes: its centre line is the midpoints of each dash's two short sides (the legend's sample dash,
inside the legend box, left out).

Output: lambda (nm, every 5 nm from 400 to 760), T_single, T_parallel, T_crossed as fractions (linear interpolation
along the drawn polylines, which is what the chart draws), and the check T_single^2 = (T_parallel + T_crossed)/2 of two
identical sheets (k1, k2: T_s = (k1 + k2)/2, T_p = (k1^2 + k2^2)/2, T_c = k1 k2).

Usage: python -I polariser_digitise.py <page.svg> [--step 5] [--literal]
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svguse  # noqa: E402

GREEN, RED, CYAN = (0, 166, 81), (237, 29, 36), (0, 174, 239)
LEFT = dict(x400=48.58, xstep=(287.5 - 48.58) / 14, y0=380.60, ystep=(380.60 - 224.89) / 10, unit=0.05)
RIGHT = dict(x400=336.73, xstep=(569.99 - 336.73) / 14, y0=382.90, ystep=(382.90 - 226.68) / 5, unit=0.0005)


def to_data(q, ax):
    lam = 400.0 + (q[:, 0] - ax["x400"]) / ax["xstep"] * 25.0 - 0.5
    val = (ax["y0"] - q[:, 1]) / ax["ystep"] * ax["unit"]
    return lam, val


def curves(svg):
    P = svguse.paths(svg)
    solid = {}
    dashes = []
    for p in P:
        q = p["pts"]
        if p["stroke"] in (GREEN, RED) and len(q) > 10:
            solid[p["stroke"]] = q
        if p["fill"] == CYAN and p["stroke"] is None and 220 < q[:, 1].min() and q[:, 1].max() < 385 and q[:, 0].min() > 48 \
                and not (127 < q[:, 0].mean() < 200 and 325 < q[:, 1].mean() < 352):  # not the legend's sample
            pts = q[:4]
            e = [np.linalg.norm(pts[(i + 1) % 4] - pts[i]) for i in range(4)]
            i = int(np.argmin(e))  # the short sides are i and i + 2
            a = (pts[i] + pts[(i + 1) % 4]) / 2
            b = (pts[(i + 2) % 4] + pts[(i + 3) % 4]) / 2
            dashes += [a, b]
    d = np.array(sorted(dashes, key=lambda v: v[0]))
    return {"single": to_data(solid[GREEN], LEFT), "crossed": to_data(solid[RED], RIGHT),
            "parallel": to_data(d, LEFT)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg")
    ap.add_argument("--step", type=float, default=5.0)
    ap.add_argument("--literal", action="store_true", help="print the engine's table (no checks)")
    a = ap.parse_args(argv)
    c = curves(a.svg)
    for k in ("single", "crossed"):
        lam = c[k][0]
        print(f"# {k}: {len(lam)} vertices, {lam[0]:.3f}-{lam[-1]:.3f} nm, largest distance from a whole nm "
              f"{np.max(np.abs(lam - np.round(lam))):.3f} nm")
    lam_p = c["parallel"][0]
    print(f"# parallel: {len(lam_p)} dash ends, {lam_p[0]:.2f}-{lam_p[-1]:.2f} nm")
    grid = np.arange(400.0, 760.0 + 1e-9, a.step)
    out = {k: np.interp(grid, *c[k]) for k in c}
    if a.literal:  # the engine's table: lambda, T_single (4 decimals), T_parallel ("-" past the dashes' end), T_crossed
        for i, L in enumerate(grid):
            tp = f"{out['parallel'][i]:.4f}" if L <= lam_p[-1] else "-"
            print(f"{L:.0f} {out['single'][i]:.4f} {tp} {out['crossed'][i]:.3e}")
        return
    print("# lambda_nm  T_single  T_parallel  T_crossed  T_s^2-(T_p+T_c)/2  k1  k2")
    for i, L in enumerate(grid):
        ts, tp, tc = out["single"][i], out["parallel"][i], out["crossed"][i]
        r = np.sqrt(max(ts * ts - tc, 0.0))
        print(f"{L:.0f} {ts:.5f} {tp:.5f} {tc:.7f} {ts * ts - (tp + tc) / 2:+.5f} {ts + r:.5f} {ts - r:.3e}")


if __name__ == "__main__":
    sys.exit(main())
