# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""How the example demagnetisation curves of Eclipse Magnetics were read (AB3, step E-MAG-B; the points of
``core.data_alloys.FERRITE_Y30["example"]`` and ``ALNICO5_EXAMPLE["demag"]``). Input: page 1 of the two data sheets «Ferrite Magnets /
Ceramic Magnets» (sha256 144bd3906f2f3854...; the figure «Example of a BH curve (second quadrant demagnetisation)») and «Alnico
Magnets» (sha256 ac9ec4ee3c3c3898...; «Example Alnico second quadrant demagnetisation BH curve»), rendered by poppler's
``pdftoppm -r 600 -f 1 -l 1 file.pdf name`` to a PPM. Neither figure names a grade. The figures are not copied: the line «+20 °C
Normal» is found by its colour, the figure's own grid lines give the scale, and what is printed here are single readings (H, B): the
middle of the line in a column on the flat part, in a row on the steep part. In the Alnico figure the lines of the higher temperatures
cover the normal line from -31 to -8 kA/m; there B = J + µ₀H is taken from the thick line «+20 °C Intrinsic», whose upper edge is free
(plus half its width). Then the readings' own checks: against the thick
line «+20 °C Intrinsic» (B = J + µ₀H), the characteristic numbers against the rows of the same sheet, the shapes that
``core.data_alloys`` assumes against the drawn one."""
import argparse
import math

import numpy as np

OE = 1e3 / (4 * math.pi)            # A/m per oersted; 1 kOe is 0.1 T of µ₀H
#: the figure's place on the page at 600 dpi (left, top, right, bottom; pixels), H in kOe and B in kG between the grid lines
FIGURE = {"ferrite": ((2640, 3360, 4600, 4480), 0.5, 0.5), "alnico": ((2715, 4900, 4470, 5910), 0.1, 1.0)}
NORMAL, INTRINSIC = (146, 208, 80), (0, 176, 80)          # the two lines of +20 °C


def ppm(name):
    raw = open(name, "rb").read()
    f = raw.split(maxsplit=4)
    assert f[0] == b"P6" and f[3] == b"255", "a binary PPM of 8 bits"
    w, h = int(f[1]), int(f[2])
    return np.frombuffer(raw[-3 * w * h:], np.uint8).reshape(h, w, 3).astype(int)


def runs(mask):
    """(first, last) of the runs of True."""
    d = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(int), [0]])))
    return list(zip(d[::2], d[1::2] - 1))


def middles(mask, widest):
    """The middle of a row's only run between 3 pixels (narrower: half covered by another line) and ``widest``, or None."""
    r = runs(mask)
    return 0.5 * (r[0][0] + r[0][1]) if len(r) == 1 and 2 <= r[0][1] - r[0][0] < widest else None


def read(im, which):
    (x0, y0, x1, y1), dH, dB = FIGURE[which]
    im = im[y0:y1, x0:x1]
    R, G, B = im[..., 0], im[..., 1], im[..., 2]
    upright = (R > 170) & (G < 130) & (B > 200)                      # the purple lines of H
    level = (R < 170) & (G > 180) & (B > 230)                        # the cyan lines of B
    gx = [0.5 * (a + b) for a, b in runs(upright.mean(0) > 0.5)]
    gy = [0.5 * (a + b) for a, b in runs(level.mean(1) > 0.4)]
    sx, cx = np.polyfit(dH * (np.arange(len(gx)) - len(gx)), gx, 1)       # the lines −4.5 ... −0.5 (−0.9 ... −0.1) kOe
    sy, cy = np.polyfit(dB * np.arange(len(gy), 0, -1), gy, 1)            # the lines 0.5 ... (1 ...) kG from below
    off = max(np.abs(gx - (cx + sx * dH * (np.arange(len(gx)) - len(gx)))).max(), np.abs(gy - (cy + sy * dB * np.arange(len(gy), 0, -1))).max())
    print(f"{which}: {len(gx)} upright and {len(gy)} level grid lines, {sx:.1f} px a kOe, {-sy:.1f} px a kG, none more than {off:.1f} px off its place")
    H = lambda x: (x - cx) / sx * OE                                       # kA/m
    b = lambda y: (y - cy) / sy / 10                                       # T
    lines = {}
    for name, c, w in (("normal", NORMAL, 14), ("intrinsic", INTRINSIC, 30)):
        m = np.all(np.abs(im - np.array(c)) <= 30, axis=-1)
        m[:, :int(cx - 0.72 * (sx * (4 if which == "ferrite" else 1)))] = False           # the legend
        up, along = [], []
        for x in range(im.shape[1]):                                       # by columns
            y = middles(m[:, x], w)
            if y is not None:
                up.append((H(x), b(y)))
        for y in range(im.shape[0]):                                       # by rows
            x = middles(m[y], w)
            if x is not None:
                along.append((H(x), b(y)))
        lines[name] = np.array(up), np.array(along)
    r = [(x, runs(m[:, x])) for x in range(im.shape[1])]                   # the intrinsic line's upper edge
    r = [(x, v[0]) for x, v in r if v and v[0][1] - v[0][0] < 12]
    w = max(b - a for x, (a, b) in r if -30 < H(x) < -10)
    lines["edge"] = np.array([(H(x), b(a + 0.5 * w)) for x, (a, _) in r])
    return lines, (OE / sx, 0.1 / -sy)


def at(points, k, v, tol):
    """The other coordinate at v of coordinate k: the mean of a straight line through the readings within ``tol``."""
    p = points[np.abs(points[:, k] - v) <= tol]
    if len(p) < 4:
        return math.nan
    q = np.polyfit(p[:, k] - v, p[:, 1 - k], 1)
    return float(q[1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ferrite", help="page 1 of the ferrite sheet, 600 dpi, PPM")
    ap.add_argument("alnico", help="page 1 of the Alnico sheet, 600 dpi, PPM")
    a = ap.parse_args()
    from lfphys.core import data_alloys as A
    mu0 = 4e-7 * math.pi

    lines, px = read(ppm(a.ferrite), "ferrite")
    (up, along), (iup, ialong) = lines["normal"], lines["intrinsic"]
    print(f"  a pixel: {px[0]:.2f} kA/m, {1e3 * px[1]:.2f} mT")
    pts = [(at(along, 1, v, .012), v) for v in (0.01, 0.05, 0.10)] + [(h, at(up, 0, h, 3.0)) for h in (-180., -160., -140., -120., -100., -80., -60., -40., -20.)]
    print("  the line «+20 °C Normal»: H (kA/m), B (T):", ", ".join(f"({h:.1f}, {v:.3f})" for h, v in pts))
    for name, p, extra in (("normal", up, 0.0), ("intrinsic", iup, 1.0)):
        q = p[(p[:, 0] > -145) & (p[:, 0] < -2)]
        s, r = np.polyfit(q[:, 0] * 1e3, q[:, 1], 1)
        print(f"  {name}, a straight line from -145 kA/m to 0: B_r {r:.4f} T, mu_rec {s / mu0 + extra:.4f}, the line within {1e3 * np.abs(q[:, 1] - r - s * 1e3 * q[:, 0]).max():.1f} mT")
    j = [at(iup, 0, h, 3.0) + mu0 * 1e3 * h - at(up, 0, h, 3.0) for h in (-140., -100., -60., -20.)]
    print(f"  J + mu0 H of the intrinsic line less the normal one: {', '.join(f'{1e3 * v:.1f}' for v in j)} mT at -140, -100, -60, -20 kA/m")
    zero = lambda p: float(np.polyval(np.polyfit(p[p[:, 1] < 0.03][:, 1], p[p[:, 1] < 0.03][:, 0], 1), 0.0))
    q = up[(up[:, 0] > -145) & (up[:, 0] < -2)]
    s, r = np.polyfit(q[:, 0] * 1e3, q[:, 1], 1)
    c = r, -1e3 * zero(along), -1e3 * zero(ialong), s / mu0
    print(f"  H_cB {c[1] / 1e3:.1f}, H_cJ {c[2] / 1e3:.1f} kA/m (the row C5: 191, 199)")
    f = np.interp([1e3 * h for h, _ in pts], *A.ferrite_curve(*c))
    print("  the drawn line less data_alloys.ferrite_curve of these four numbers (mT):", ", ".join(f"{1e3 * (v - w):+.0f} at {h:.0f}" for (h, v), w in zip(pts, f)))
    for n, i in (("C5", None), ("Y30's lower end", 0), ("Y30's upper end", 1)):
        br, bh = (A.FERRITE_Y30[k] if i is None else A.FERRITE_Y30[k + "_band"][i] for k in ("Br", "BHmax"))
        print(f"  {n}: B_r^2/(4 mu0 (BH)max) of the printed row = {br * br / (4 * mu0 * bh):.3f}")

    lines, px = read(ppm(a.alnico), "alnico")
    up, along = lines["normal"]
    print(f"  a pixel: {px[0]:.3f} kA/m, {1e3 * px[1]:.2f} mT")
    J = lines["edge"]
    B = lambda h: at(J, 0, h, 1.0) + mu0 * 1e3 * h
    both = [(h, 1e3 * (B(h) - at(up, 0, h, 1.0))) for h in (-34., -32., -7., -5.)]
    print("  J + mu0 H of the intrinsic line less the normal one where both are free:", ", ".join(f"{d:+.1f} mT at {h:g}" for h, d in both), "kA/m")
    lo, hi = along[along[:, 1] < 0.12], up[up[:, 0] > -5]
    H0, B0 = np.polyval(np.polyfit(lo[:, 1], lo[:, 0], 1), 0.0), np.polyval(np.polyfit(hi[:, 0], hi[:, 1], 1), 0.0)
    pts = [(H0, 0.0)] + [(at(along, 1, v, .025), v) for v in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8)]
    pts += [(h, at(up, 0, h, 1.0)) for h in (-42.5, -40., -37.5, -34.)] + [(h, B(h)) for h in (-30., -25., -20., -15., -10.)] + [(-5.0, at(up, 0, -5.0, 1.0)), (0.0, B0)]
    pts = [(round(float(h), 2), round(float(v), 3)) for h, v in pts]
    print("  the line «+20 °C Normal»: H (kA/m), B (T):", ", ".join(f"({h:g}, {v:g})" for h, v in pts))
    from scipy.interpolate import PchipInterpolator
    p = PchipInterpolator(*np.array(pts).T)
    h = np.linspace(pts[0][0], 0.0, 20001)
    e = -h * p(h)
    k = int(np.argmax(e))
    print(f"  B_r {pts[-1][1]:.3f} T, H_cB {-pts[0][0]:.2f} kA/m, (BH)max {e[k]:.2f} kJ/m3 at H {h[k]:.1f} kA/m, B {float(p(h[k])):.3f} T")
    s = A.ALNICO5_SINTERED
    print(f"  the shape scaled to the sheet's sintered row ({s['Br']} T, {s['HcB'] / 1e3:g} kA/m): (BH)max {e[k] * s['Br'] / pts[-1][1] * s['HcB'] / 1e3 / -pts[0][0]:.2f} kJ/m3, printed {s['BHmax'] / 1e3:g}")

if __name__ == "__main__":
    main()
