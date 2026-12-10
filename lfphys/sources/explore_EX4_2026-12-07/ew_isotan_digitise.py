# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-W (review R-E4a C3): the ISOTAN data sheet's page 4, Graph 1 and Graph 2, curve 1 («the ideal curve»),
digitised from the vector outlines of the drawing: the grid lines fix the axes, each curve's outline gives its centre
line; output ew_isotan_digitise.txt. The input: Isabellenhütte, ISOTAN data sheet (issue 04-October-2022), https://www.isabellenhuette.com/hubfs/Files/Data-sheets/LE/Resistor/ISOTAN.pdf, sha256 cd514615eb9817b8… (checked; the sheet is Isabellenhütte's and is not in the repository).
Usage: python -I ew_isotan_digitise.py <ISOTAN.pdf>"""
import argparse, hashlib, sys
import numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ew_isotan_paths import parse, page4

ORANGE = (0.0, 0.64, 1.0, 0.0)

def grid(out, xlo, xhi):
    """Centres of the thin filled rectangles (grid lines) inside the graph's x range."""
    v, h = [], []
    for o in out:
        p = o["pts"]
        if o["K"] != "fill" or len(p) != 5 or p[:, 1].min() < 640:
            continue
        if not (xlo - 2 < p[:, 0].min() and p[:, 0].max() < xhi + 2):
            continue
        wx, wy = np.ptp(p[:, 0]), np.ptp(p[:, 1])
        if wx < 1.0 < wy:
            v.append(float(p[:, 0].mean()))
        elif wy < 1.0 < wx:
            h.append(float(p[:, 1].mean()))
    return sorted(v), sorted(h)

def centre_line(polys, step=0.25):
    P = np.concatenate(polys)
    xs = np.arange(np.ceil(P[:, 0].min() / step) * step, P[:, 0].max(), step)
    xc, yc, wc = [], [], []
    for x in xs:
        ys = []
        for poly in polys:
            for a, b in zip(poly[:-1], poly[1:]):
                if (a[0] - x) * (b[0] - x) <= 0 and a[0] != b[0]:
                    s = (x - a[0]) / (b[0] - a[0])
                    ys.append(a[1] + s * (b[1] - a[1]))
        if len(ys) >= 2:
            xc.append(x); yc.append(0.5 * (min(ys) + max(ys))); wc.append(max(ys) - min(ys))
    return np.array(xc), np.array(yc), np.array(wc)

SHA256 = "cd514615eb9817b88f1e8c7fbea3ce0d9b006c4b26ea20a87a6566b2dd979ba1"


def main(path):
    raw = open(path, "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SHA256:
        sys.exit(f"{path}: sha256 {digest} is not the sheet read ({SHA256})")
    print("sha256", digest)
    out = parse(page4(raw))
    res = {}
    for name, (xlo, xhi), (Tlo, Tstep), (ylo_val, ystep) in (
            ("graph1", (88.0, 289.0), (-40.0, 20.0), (-0.2, 0.1)),
            ("graph2", (334.0, 535.5), (-100.0, 50.0), (-0.6, 0.2))):
        v, h = grid(out, xlo, xhi)
        # vertical lines: interior grid + the right border (black); left axis = first − spacing
        dx = np.mean(np.diff(v))
        xs = np.array([v[0] - dx] + v)
        Tg = Tlo + Tstep * np.arange(len(xs))
        ax, bx = np.polyfit(xs, Tg, 1)
        dy = np.mean(np.diff(h))
        ys = np.array([h[0] - dy] + h)
        Yg = ylo_val + ystep * np.arange(len(ys))
        ay, by = np.polyfit(ys, Yg, 1)
        rx = np.max(np.abs(np.polyval([ax, bx], xs) - Tg)); ry = np.max(np.abs(np.polyval([ay, by], ys) - Yg))
        print(f"{name}: x grid {len(xs)} lines, {1/ax:.4f} pt/°C, worst line off the fit {rx:.4f} °C; y grid {len(ys)} "
              f"lines {1/ay:.3f} pt per %, worst {ry:.5f} %")
        polys = [o["pts"] for o in out if o["K"] == "fill" and o["k"] == ORANGE and len(o["pts"]) > 40
                 and xlo - 2 < o["pts"][:, 0].min() and o["pts"][:, 0].max() < xhi + 2 and o["pts"][:, 1].min() > 640]
        x, y, w = centre_line(polys)
        T = np.polyval([ax, bx], x); dR = np.polyval([ay, by], y)
        print(f"  curve: {len(polys)} outlines, stroke thickness (vertical) median {np.median(w):.3f} pt; T {T.min():.2f} … {T.max():.2f} °C")
        res[name] = (T, dR, ax, ay)
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf")
    a = ap.parse_args()
    r = main(a.pdf)
    for name, (T, dR, ax, ay) in r.items():
        step = 5.0 if name == "graph1" else 10.0
        grid_T = np.arange(np.ceil(T.min() / step) * step, T.max() + 1e-9, step)
        print(name, "T °C, resistance change % (curve 1)")
        for t in grid_T:
            print(f"  {t:7.1f} {np.interp(t, T, dR):+.4f}")
