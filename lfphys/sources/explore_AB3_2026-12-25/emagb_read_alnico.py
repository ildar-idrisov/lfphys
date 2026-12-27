# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""How the points of ``core.data_alloys.ALNICO5_CAST["demag"]`` were read (AB3, step E-MAG-B). Input: page 5 of the PDF of
Arnold Magnetic Technologies, «Cast Alnico Permanent Magnets» (p. 6.5 of the brochure, sha256 3a2fab513ad436a6...), turned into
an SVG by poppler's ``pdftocairo -svg -f 5 -l 5``. The figure is not copied: its curve «ALNICO 5» is followed along the stroke's
centre line, the figure's own grid lines give the scale, and what is printed here are single readings (H, B): B at round
fields on the flat part, H at round inductions on the steep part. Then the readings' own check: how far a monotone cubic
through them leaves the drawn line, against the line's half-width, and the curve's characteristic numbers against the
numbers printed above the figure."""
import argparse
import math
import re

import numpy as np

OE = 1e3 / (4 * math.pi)            # A/m per oersted


def subpaths(d):
    """The subpaths of an SVG path as densified polylines (moves, lines and cubic curves only)."""
    tok = re.findall(r"[MLCZ]|-?[\d.]+(?:e-?\d+)?", d)
    out, i, cmd, p = [], 0, None, None
    while i < len(tok):
        if tok[i] in "MLCZ":
            cmd = tok[i]
            i += 1
            if cmd == "Z":
                continue
        n = {"M": 2, "L": 2, "C": 6}[cmd]
        v = np.array([float(x) for x in tok[i:i + n]]).reshape(-1, 2)
        i += n
        if cmd == "M":
            out.append([v[0]])
        elif cmd == "L":
            out[-1].append(v[0])
        else:
            t = np.linspace(0, 1, 400)[1:, None]
            out[-1].extend((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * v[0] + 3 * (1 - t) * t * t * v[1] + t ** 3 * v[2])
        p = v[-1]
    return [np.array(q) for q in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("svg", help="the page as an SVG")
    a = ap.parse_args()
    s = open(a.svg, encoding="utf-8").read()
    paths = [(m[1], [float(x) for x in m[2].split(",")], m[0]) for m in re.finditer(r'<path [^>]*? d="([^"]*)" transform="matrix\(([^)]*)\)"/>', s)]

    def page(p, t):                 # the transform is (1, 0, 0, -1, dx, dy): to the page's points, y upwards
        return p[:, 0] + t[4], 792 - (t[5] - p[:, 1])
    # the axes: the frame's rectangle is 1000...0 Oe wide; the horizontal grid lines are 1 kG apart, the lowest B = 0
    frame = next(subpaths(d)[0] for d, t, m in paths if "101.023438 145.269531 L 505.5" in d)
    x0, x1, y0 = frame[:, 0].min(), frame[:, 0].max(), frame[:, 1].min()
    grid = max((subpaths(d) for d, t, m in paths if d.count(" M ") > 8 and "404.477005" in d), key=len)
    lines = np.array(sorted(q[0, 1] for q in grid))
    step = float(np.median(np.diff(lines)))                     # the line of 13 kG is drawn 0.5 pt too low: not the mean
    blue = [(q, t) for d, t, m in paths if "60.00061%" in m for q in subpaths(d)]
    print(f"the scale: 1000 Oe = {x1 - x0:.3f} pt, 1 kG = {step:.3f} pt (the grid lines lie off it by {np.abs(lines - lines[0] - step * np.arange(len(lines))).round(2).tolist()} pt); {len(blue)} blue curves")
    curve = None
    for q, t in blue:
        x, y = page(q, t)
        H, B = -(x1 - x) / (x1 - x0) * 1000 * OE, (y - y0) / step * 0.1
        k = np.argsort(H)
        print(f"  B = 0 at {H.min() / 1e3:7.2f} kA/m, B at H = 0 {B[k][-1]:.4f} T" + (f", ends at H {H.max() / 1e3:.2f}" if H.max() < -1 else ""))
        if abs(H.min() / 1e3 + 51) < 0.6:                       # «Alnico 5 ... 640 51», «12500 1250»: the curve labelled ALNICO 5
            curve = H, B
    H, B = curve
    half = 0.5 / (x1 - x0) * 1e3 * OE, 0.5 / step * 0.1         # the stroke is 1 pt wide
    print(f"the line's half-width: {half[0]:.0f} A/m, {half[1]:.4f} T")
    k = np.argsort(H)
    H, B = H[k], B[k]
    pts = [(float(np.interp(b, B, H)), b) for b in (0.0, 0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0)]
    pts += [(1e3 * h, float(np.interp(1e3 * h, H, B))) for h in (-42.5, -40, -37.5, -35, -30, -25, -20, -15, -10, -5, 0)]
    pts = [(round(h / 1e3, 2), round(b, 4)) for h, b in pts]
    print("H (kA/m), B (T):", ", ".join(f"({h:g}, {b:g})" for h, b in pts))
    from scipy.interpolate import PchipInterpolator
    p = PchipInterpolator([1e3 * h for h, _ in pts], [b for _, b in pts])
    ok = H >= 1e3 * pts[0][0]
    d = p(H[ok]) - B[ok]
    slope = np.gradient(B[ok], H[ok])
    w = np.abs(d) / np.hypot(half[1], np.abs(slope) * half[0])
    print(f"a monotone cubic through the points against the drawn line: at most {np.abs(d[H[ok] > -45e3]).max():.4f} T above -45 kA/m, {w.max():.2f} of the line's half-width anywhere")
    h = np.linspace(1e3 * pts[0][0], 0, 20001)
    e = -h * p(h)
    j = int(np.argmax(e))
    print(f"B_r {p(0.0):.4f} T (printed 1250 mT), H_c {-pts[0][0]:.2f} kA/m (printed 51), (BH)max {e[j] / 1e3:.2f} kJ/m3 (printed 43.8) at B {float(p(h[j])):.3f} T (printed 1000 mT)")


if __name__ == "__main__":
    main()
