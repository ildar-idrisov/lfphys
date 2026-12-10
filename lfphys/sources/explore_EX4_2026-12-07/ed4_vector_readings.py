# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-D4 (review R-E4a C3): the curves of the PR02 and MKS 4 data sheets that ``theories.models.circuit_parts``
uses, read from their vector drawings.

Inputs (not in the repository): the data sheets (``ed4_quotes_check.py`` lists their URLs and sha256) and their
pages as SVG, made with poppler's ``pdftocairo -svg -f N -l N``:
  p5.svg  page 5 of pr010203.pdf (Vishay 28729): «Derating»
  p7.svg  page 7 of pr010203.pdf: «PR02 Hot-spot temperature rise (ΔT) as a function of dissipated power» (Cu leads)
  p6.svg  page 6 of e_WIMA_MKS_4.pdf (catalogue p. 45): «Impedance change with frequency (general guide).»
(sha256 of the SVGs this step read: printed below). The stroke's half-width (0.72 pt on WIMA's page) is the reading's
resolution: about ±1.2 % in |Z| and ±1 % in f on these panels; where one minimum is drawn by two vertices, the lower
|Z| is printed with their spread (the module's PCM 15 value, 0.0583 Ω, is the other vertex: within it). Coordinates
are the page's points (y down). A curve is a stroked
path (width 2 or 1.5 for Vishay's curves, 1.44 for WIMA's); the axes are the panels' grid lines (thin strokes), whose
values the printed tick labels give (the labels' values are written in the tables below, read from the pages).

Output: ``ed4_vector_readings.txt`` (run: ``python ed4_vector_readings.py --dir <folder> > ed4_vector_readings.txt``).
"""
import argparse
import hashlib
import math
import os
import re
import sys

import numpy as np


def strokes(path):
    """Stroked paths of an SVG page as (width, [(x, y), …]) in page points (M/L/C vertices, transforms applied)."""
    svg = open(path, encoding="utf-8").read()
    out = []
    for m in re.finditer(r"<path ([^>]*)/>", svg):
        a = m.group(1)
        st = re.search(r'style="([^"]*)"', a)
        if not st or "stroke:none" in st.group(1):
            continue
        d = re.search(r' d="([^"]*)"', a).group(1)
        tr = re.search(r'transform="matrix\(([^)]*)\)"', a)
        M = np.eye(3)
        if tr:
            p = [float(v) for v in tr.group(1).replace(",", " ").split()]
            M = np.array([[p[0], p[2], p[4]], [p[1], p[3], p[5]], [0, 0, 1]])
        toks = re.findall(r"[MLCZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
        pts, i, cmd = [], 0, None
        while i < len(toks):
            t = toks[i]
            if t in "MLCZ":
                cmd = t
                i += 1
                continue
            n = 6 if cmd == "C" else 2
            v = [float(x) for x in toks[i:i + n]]
            i += n
            q = M @ np.array([v[-2], v[-1], 1.0])
            pts.append((float(q[0]), float(q[1])))
        w = re.search(r"stroke-width:([\d.]+)", st.group(1))
        if pts:
            out.append((float(w.group(1)) if w else 1.0, pts))
    return out


def inside(pts, box):
    x0, x1, y0, y1 = box
    return all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts)


def grid(sk, box, vertical):
    """The positions of the thin straight grid lines (both ends on one x for vertical, one y for horizontal)."""
    pos = set()
    for w, pts in sk:
        if w > 0.6 or not inside(pts, box):
            continue
        for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):      # every straight segment of a thin path (the frame too)
            if vertical and abs(xa - xb) < 1e-3 and abs(ya - yb) > 20:
                pos.add(round(xa, 3))
            if not vertical and abs(ya - yb) < 1e-3 and abs(xa - xb) > 20:
                pos.add(round(ya, 3))
    return sorted(pos)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, help="the folder with p5.svg, p7.svg, p6.svg")
    a = ap.parse_args()
    for f in ("p5.svg", "p7.svg", "p6.svg"):
        print(f"{f}: sha256 {hashlib.sha256(open(os.path.join(a.dir, f), 'rb').read()).hexdigest()[:16]}…")

    # --- Vishay «Derating» (p. 5): frame x 165.5–474.8, y 122.1–254.4; the x ticks every 10 °C, the dashed line at
    # «70» and the frame's right edge at «200» (°C); the y ticks every 10 % from 0 (bottom) to 100 % (top)
    sk = strokes(os.path.join(a.dir, "p5.svg"))
    box = (160, 480, 115, 260)
    xs = grid(sk, box, True)
    ys = grid(sk, box, False)
    dx = np.median(np.diff(xs))
    x70 = [p[0][0] for w, p in sk if 0.9 < w < 1.1 and inside(p, box)][0]          # the dashed 70 °C line
    T = lambda x: 70.0 + (x - x70) / dx * 10.0                                    # noqa: E731
    y_top, y_bot = 122.121, 254.398
    curve = [p for w, p in sk if w >= 2 and inside(p, box)][0]
    print(f"\n== PR02 derating: {len(xs)} vertical grid lines {dx:.4f} pt per 10 °C, {len(ys)} horizontal; the curve's "
          "vertices (°C, % of P70):")
    for x, y in sorted(curve):
        print(f"  {T(x):7.2f} °C  {100 * (y_bot - y) / (y_bot - y_top):6.2f} %")

    # --- Vishay PR02 hot-spot rise, Cu leads (p. 7, first panel): x 0 … 2.0 W, y 0 … 160 K on the grid's ends
    sk = strokes(os.path.join(a.dir, "p7.svg"))
    box = (105, 255, 95, 240)
    xs, ys = grid(sk, box, True), grid(sk, box, False)
    x0, x1, y1, y0 = xs[0], xs[-1], ys[0], ys[-1]
    line = [p for w, p in sk if w >= 1.4 and inside(p, box)][0]
    (xa, ya), (xb, yb) = line
    P_end = (xb - x0) / (x1 - x0) * 2.0
    dT_end = (y0 - yb) / (y0 - y1) * 160.0
    P_0 = (xa - x0) / (x1 - x0) * 2
    print(f"\n== PR02 hot-spot rise (Cu leads): grid {len(xs)} × {len(ys)}; line from ({P_0:.4f} W, "
          f"{(y0 - ya) / (y0 - y1) * 160:.3f} K) to ({P_end:.5f} W, {dT_end:.3f} K): {dT_end / P_end:.3f} K/W "
          "(printed R_th 75 K/W)")

    # --- WIMA «Impedance change with frequency (general guide)» (p. 6): per panel the grid frame (x0, x1, y_bottom,
    # y_top), its decades (log10 f at the left and right edge, log10 |Z| at the bottom and top, from the tick labels)
    # and the capacitances the drawing names at the two curves' minima (left, right; None: not legible)
    panels = {"PCM 7.5": ((77.461, 212.16, 289.918, 155.184), (6, 8, -2, 1), (0.68e-6, 0.015e-6)),
              "PCM 10": ((77.754, 212.434, 443.473, 309.789), (6, 8, -2, 1), (0.33e-6, 1.5e-9)),
              "PCM 15": ((242.09, 376.66, 289.555, 155.18), (5, 8, -2, 1), (10e-6, None)),
              "PCM 22.5": ((242.086, 376.738, 444.844, 309.875), (5, 7, -3, 0), (1.5e-6, 0.1e-6)),
              "PCM 27.5": ((406.016, 540.785, 289.621, 155.121), (5, 7, -3, 0), (47e-6, 0.1e-6)),
              "PCM 37.5": ((405.871, 540.687, 444.527, 310.082), (5, 7, -3, 0), (None, 0.47e-6))}
    sk = strokes(os.path.join(a.dir, "p6.svg"))
    print("\n== MKS 4 impedance curves: each panel's curve vertices that are local minima of |Z| (largest y), left to "
          "right")
    for name, ((x0, x1, yb, yt), (lf0, lf1, lz0, lz1), caps) in panels.items():
        cur = [p for w, p in sk if 1.3 < w < 1.6 and inside(p, (x0 - 1, x1 + 1, yt - 3, yb + 3))]
        mins = []
        for pts in cur:
            for k in range(1, len(pts) - 1):
                if pts[k][1] > pts[k - 1][1] and pts[k][1] > pts[k + 1][1]:
                    mins.append(pts[k])
        cl = []                                         # one minimum may be two vertices (two sub-paths): clustered
        for x, y in sorted(mins):
            if cl and abs(x - cl[-1][-1][0]) < 1.0:
                cl[-1].append((x, y))
            else:
                cl.append([(x, y)])
        for pts, C in zip(cl, caps):
            x, y = max(pts, key=lambda q: q[1])         # the lowest |Z| of the cluster
            spread = max(q[1] for q in pts) - min(q[1] for q in pts)
            f = 10 ** (lf0 + (x - x0) / (x1 - x0) * (lf1 - lf0))
            z = 10 ** (lz0 + (yb - y) / (yb - yt) * (lz1 - lz0))
            esl = 1 / ((2 * math.pi * f) ** 2 * C) if C else float("nan")
            dz = spread / (yb - yt) * (lz1 - lz0) * math.log(10)
            print(f"  {name:8s} C {C if C else '—'!s:8}  f_r {f:.4g} Hz  |Z|_min {z:.4g} Ω (vertices {len(pts)}, "
                  f"spread {100 * dz:.1f} % in |Z|)  ESL {esl * 1e9:.3g} nH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
