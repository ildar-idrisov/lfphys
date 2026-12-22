# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review of AB4 step E-DATA: an independent re-digitisation of Knight Optical's POL-HN38-R data sheet (the page
converted by poppler's ``pdftocairo -svg``, done by the reviewer) at chosen wavelengths, against
``core.data_optics.KNIGHT_HN38R_T``.

Written without the builder's ``svguse.py``/``polariser_digitise.py``: the black tick strokes give the axes (the x
ticks are the category boundaries, one category per nanometre from 400 nm; a value sits at its category's centre),
the green (single) and red (crossed) polylines are read vertex by vertex, the cyan dashes (parallel) by the centre of
each dash's outline at the wavelength's x. Prints the reviewer's value, the module's and their difference.

Usage: python check.py SVG [--nm 400 450 ...]
"""
import argparse
import re

import numpy as np

from lfphys.core import data_optics as D

GREEN = "rgb(0%,65.098572%,31.764221%)"
RED = "rgb(92.941284%,11.372375%,14.117432%)"
CYAN = "rgb(0%,68.235779%,93.725586%)"
BLACK = "rgb(0%,0%,0%)"


def _paths(svg):
    for p in re.findall(r"<path\b([^>]*?)/?>", svg):
        a = dict(re.findall(r'([\w:-]+)="([^"]*)"', p))
        st = a.get("style", "").replace(" ", "")
        m = re.match(r"matrix\(([^)]*)\)", a.get("transform", ""))
        A, B, C, Dd, E, F = [float(v) for v in m.group(1).split(",")] if m else [1, 0, 0, 1, 0, 0]
        toks = re.findall(r"[MLCZ]|-?[\d.]+(?:e-?\d+)?", a.get("d", ""))
        pts, cmd, buf = [], None, []
        for t in toks:
            if t in "MLCZ":
                cmd = t
                continue
            buf.append(float(t))
            need = 6 if cmd == "C" else 2
            if len(buf) == need:
                x, y = buf[-2], buf[-1]
                pts.append((A * x + C * y + E, B * x + Dd * y + F))
                buf = []
        stroke = re.search(r"stroke:([^;]+)", st)
        fill = re.search(r"fill:([^;]+)", st)
        yield (stroke.group(1) if stroke else None), (fill.group(1) if fill else None), np.array(pts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg")
    ap.add_argument("--nm", nargs="*", type=float,
                    default=[400, 420, 450, 500, 550, 600, 632.8, 633, 650, 700, 750, 758])
    a = ap.parse_args()
    svg = open(a.svg, encoding="utf-8").read()
    paths = list(_paths(svg))
    ticks = [p for s, f, p in paths if s == BLACK and len(p) == 2]
    xt = sorted({round(p[0, 0], 3) for p in ticks if abs(p[0, 0] - p[1, 0]) < 1e-6 and abs(p[0, 1] - p[1, 1]) < 3})
    yt = sorted({round(p[0, 1], 3) for p in ticks if abs(p[0, 1] - p[1, 1]) < 1e-6 and abs(p[0, 0] - p[1, 0]) < 3})
    # two charts: the left (single/parallel, 0-50 %) starts near x 48.6, the right (crossed, 0-0.25 %) near x 336.7
    xl = [x for x in xt if x < 320]
    xr = [x for x in xt if x > 320]
    yl = [y for y in yt if y < 381]  # left chart's y ticks 223.9 ... 379.6
    yr = [y for y in yt if y > 380 or abs(y - 225.680) < 0.01 or y in (350.633, 319.422, 288.156, 256.945)]
    stepL = (xl[-1] - xl[0]) / ((len(xl) - 1) * 25)  # ticks every 25 categories
    stepR = (xr[-1] - xr[0]) / ((len(xr) - 1) * 25)
    y0L, y50L = max(yl), min(yl)  # 0 % and 50 %
    y0R, y25R = 381.898, 225.680  # 0 % and 0.25 %
    print(f"left chart: x0 {xl[0]} step/nm {stepL:.5f} ({len(xl)} ticks); y 0% {y0L} 50% {y50L}")
    print(f"right chart: x0 {xr[0]} step/nm {stepR:.5f} ({len(xr)} ticks); y 0% {y0R} 0.25% {y25R}")

    def lamL(x):
        return 400 + (x - xl[0]) / stepL - 0.5

    def lamR(x):
        return 400 + (x - xr[0]) / stepR - 0.5

    green = [p for s, f, p in paths if s == GREEN and len(p) > 50][0]
    red = [p for s, f, p in paths if s == RED and len(p) > 50][0]
    dashes = [p for s, f, p in paths if f == CYAN and len(p) >= 3]
    gl = lamL(green[:, 0])
    gT = (y0L - green[:, 1]) / (y0L - y50L) * 0.50
    rl = lamR(red[:, 0])
    rT = (y0R - red[:, 1]) / (y0R - y25R) * 0.0025
    print(f"green vertices {len(gl)}: {gl.min():.3f}-{gl.max():.3f} nm, max |lambda - round| "
          f"{np.max(np.abs(gl - np.round(gl))):.3f}")
    print(f"red vertices {len(rl)}: {rl.min():.3f}-{rl.max():.3f} nm, max |lambda - round| "
          f"{np.max(np.abs(rl - np.round(rl))):.3f}")
    dl = [(lamL(d[:, 0].min()), lamL(d[:, 0].max())) for d in dashes]
    print(f"cyan dashes {len(dashes)}, last ends at {max(b for _, b in dl):.2f} nm")

    def par(lam):
        x = xl[0] + (lam + 0.5 - 400) * stepL
        best = None
        for d in dashes:
            if d[:, 0].min() - 0.05 <= x <= d[:, 0].max() + 0.05:
                near = d[np.abs(d[:, 0] - x) < 0.6]
                if len(near) >= 2:
                    yc = (near[:, 1].min() + near[:, 1].max()) / 2
                    best = (y0L - yc) / (y0L - y50L) * 0.50
        return best

    print(f"{'nm':>6} {'single rev':>10} {'module':>8} {'diff':>8} | {'par rev':>8} {'module':>8} | "
          f"{'crossed rev':>11} {'module':>10} {'rel':>7}")
    for lam in a.nm:
        s = float(np.interp(lam, gl, gT))
        c = float(np.interp(lam, rl, rT))
        m = D.polariser_transmittances("knight_hn38r", lam)
        p = par(lam)
        ps = "gap" if p is None else f"{p:.4f}"
        print(f"{lam:6.1f} {s:10.4f} {m['single']:8.4f} {s - m['single']:8.4f} | {ps:>8} {m['parallel']:8.4f} | "
              f"{c:11.3e} {m['crossed']:10.3e} {c / m['crossed'] - 1:7.3f}")
    lam = np.arange(400.0, 761.0)
    s = np.interp(lam, gl, gT)
    c = np.interp(lam, rl, rT)
    m = D.polariser_transmittances("knight_hn38r", lam)
    print(f"400-760 nm every nm: max |single - module| {np.max(np.abs(s - m['single'])):.2e}, "
          f"max |crossed - module|/module {np.max(np.abs(c / m['crossed'] - 1)):.2e}")
    k1, k2 = D.polariser_principal("knight_hn38r", np.array([450.0, 550.0, 632.8, 700.0]))
    print("module k1, k2 at 450, 550, 632.8, 700 nm:", np.round(k1, 4), k2)


if __name__ == "__main__":
    main()
