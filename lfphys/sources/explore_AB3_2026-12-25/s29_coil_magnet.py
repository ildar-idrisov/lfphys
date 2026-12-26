# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The force between a coil with current and a magnet (AB3 design, S29; FRP 8 lab): an NdFeB N42 cylinder 15 x 30 mm (S31's)
or the AlNiCo5 bar EDU-7 fastened on a KERN EMB 2000-2 balance under LD's coils 562 13 / 14 / 15. F = I dPsi/dz (the engine's
core.em.induction.dlinkage_dz) against the pole charges in the coil's field; what LD does not print about the winding; the
balance's load; the AlNiCo bar's loss in an opposing coil; an iron bar left in the coil, in the bench's own geometry (3-D). There
the iron's part of the force is the difference of two solutions on one grid, with the bar and without it, so the error of the
magnet's own field on the grid drops out; by the pole charges in that difference field, and by Maxwell's stress."""
import argparse
import math

import numpy as np

from cells import FINE, Bar, solve
from emag import MU0, Path, gl
from magnet_data import ALNICO5
from lfphys.core.em import induction as ind
from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic

G = 9.81


def winding(coil):
    w = ic.ld_winding(coil)
    return ind.Winding("wound", w["p"], w["t"], 0.07, w["turns"]), w


def coil_B(coil, P, I=1.0, nt=6, nz=16):
    """B of the coil's turns as octagons-free squares with rounded corners by chords (24 chords a corner)."""
    wnd, w = winding(coil)
    xt, wt = gl(0, w["t"], nt)
    xz, wz = gl(-.035, .035, nz)
    out = np.zeros(P.shape)
    for d, a in zip(xt, wt):
        c = []
        for k in range(4):
            s = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]][k]) * w["p"]
            t = math.pi / 2 * (k + np.linspace(0, 1, 9))
            c.append(s + d * np.stack([np.cos(t), np.sin(t)], -1))
        c = np.concatenate(c)
        for z, b in zip(xz, wz):
            pts = np.concatenate([c, np.full((len(c), 1), z)], -1)
            out += Path(pts, I * w["turns"] * a * b / (w["t"] * 0.07), closed=True).B(P)
    return out


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    a, h, Br = 0.0075, 0.030, 1.30
    cyl = ind.Cylinder(a, h, Br)
    print("(1) N42 15 x 30 mm on the coil's axis: F/I (N/A) against the distance of centres; F = I dPsi/dz against pole charges in the coil's B")
    for coil in ("562_13", "562_14", "562_15"):
        wnd, w = winding(coil)
        z = np.array([0.0, .01, .02, .03, .036, .04, .05, .06, .07, .08, .10, .15])
        F = np.array([ind.dlinkage_dz(cyl, wnd, zz) for zz in z])
        X, W = disc(a, Br)
        F2 = []
        for zz in (.02, .036, .06):
            f = 0.0
            for s in (1, -1):
                P = np.concatenate([X, np.full((len(X), 1), zz + s * h / 2)], -1)
                f += s * np.sum(W * coil_B(coil, P)[:, 2])
            F2.append(f)
        c = np.interp((.02, .036, .06), z, F)
        print(f"  {coil} ({w['turns']} turns, {ic.LD_COILS[coil]['I_max']} A): " + " ".join(f"{1e3 * q:.0f}:{f:+.4f}" for q, f in zip(z, F)))
        print(f"      by the pole charges at 20 / 36 / 60 mm: " + " / ".join(f"{f:+.4f} ({abs(f / g) - 1:+.1e})" for f, g in zip(F2, c)))

    print("\n(2) the balance (EMB 2000-2: 2000 g, d = 0.01 g, linearity +-0.05 g): the magnet is fastened on the pan, the coil hangs over it; "
          "centres 60 mm apart, coil 562 14")
    wnd, w = winding("562_14")
    k = abs(ind.dlinkage_dz(cyl, wnd, .06))
    kp = [abs(ind.dlinkage_dz(cyl, wnd, .06 + d)) for d in (-1e-3, 1e-3)]
    print(f"  {k:.4f} N/A = {k / G * 1e3:.2f} g/A; I 0.5 ... 2.5 A: " + ", ".join(f"{i:g} A {k * i / G * 1e3:.2f} g" for i in (.5, 1, 1.5, 2, 2.5))
          + f"; 1 mm nearer or farther {100 * (kp[0] / k - 1):+.2f} / {100 * (kp[1] / k - 1):+.2f} %")
    i_lift = 39.8e-3 * G / k
    print(f"  the magnet weighs 39.8 g; loose, it leaves the pan at {i_lift:.3f} A of attraction; fastened, the pan's load must exceed {k * 2.5 / G * 1e3:.0f} g at 2.5 A")
    print("  what LD does not print (iron_core.LD_WINDING assumes a winding 70 mm long, filled to 0.6), the change of N/A at 60 mm:")
    for nm, kw in (("60 mm long", dict(length=.060)), ("65 mm", dict(length=.065)), ("75 mm", dict(length=.075)), ("78 mm", dict(length=.078)), ("fill 0.5", dict(fill=.5)), ("fill 0.7", dict(fill=.7))):
        q = ic.ld_winding("562_14", **kw)
        v = abs(ind.dlinkage_dz(cyl, ind.Winding("wound", q["p"], q["t"], kw.get("length", .07), q["turns"]), .06))
        print(f"    {nm}: {v / G * 1e3:.2f} g/A ({100 * (v / k - 1):+.1f} %)")
    print("    B_r 1.29 / 1.32 T: " + " / ".join(f"{100 * (q / 1.30 - 1):+.1f} %" for q in (1.29, 1.32)))

    print("\n(3) the AlNiCo bar EDU-7 (60 x 15 x 6 mm, 37 g) instead, centres 60 and 70 mm apart, coil 562 14")
    for zz in (.07, .06, .05):
        b = Bar((0, 0, 0), 1, .06, .015, .006, ALNICO5, FINE, (1, 1), .95)
        solve([b])
        J0 = b.J.copy()
        P, q = b.charges(6)
        lab = np.stack([P[:, 1], P[:, 2], P[:, 0] - zz], -1)          # the bar's axis along the coil's
        f = float(np.sum(q * coil_B("562_14", lab)[:, 2]))
        print(f"  {1e3 * zz:.0f} mm: {f:+.4f} N/A = {f / G * 1e3:+.2f} g/A (moment {b.moment:.4f} A m2)")
        cz = coil_B("562_14", np.stack([b.x[:, 1], b.x[:, 2], b.x[:, 0] - zz], -1))[:, 2] / MU0
        for I in (2.5, -2.5):
            b.J, b.hmin = J0.copy(), np.minimum(b.hmin, b.H)
            m0 = b.moment
            c = Bar((0, 0, 0), 1, .06, .015, .006, ALNICO5, FINE, (1, 1), .95)
            solve([c])
            solve([c], Hext=I * cz)
            m1 = c.moment
            solve([c], Hext=0.0)
            print(f"     in {I:+.1f} A its moment is {m1 / m0:.4f} of its own, afterwards {c.moment / m0:.4f}")

    print("\n(4) an iron bar 4 x 4 x 15 cm (LD's yoke) left in the coil: coil and magnet 60 mm apart as above, the bar's end the given distance "
          "from the magnet's pole; pull towards the coil and the bar, N")
    wl = ic.ld_winding("562_14")
    p, t = wl["p"], wl["t"]
    m = ic.ld_material()
    mat = ms.LangevinCurve(m.kappa, m.a, m.Js)
    pole = round(.060 - h / 2, 6)
    X, W = disc(a, Br)
    for gap in (.005, .010, .020, .030):
        top = round(pole - gap, 6)                                   # exact nodes: no sliver where the bar's end meets the winding's
        plane = (max(top, .035) + pole) / 2                          # between the winding and the bar on one side, the magnet on the other
        gx = ms.axis([-p - t, -p, -.02, -a, 0, a, .02, p, p + t], .003, -.5, .5, refine=[((-a, a), .00125)])
        gx = gx[gx >= -1e-12]
        gz = ms.axis(sorted({round(top - .15, 6), -.035, .035, top, pole, round(pole + h, 6)}), .003, -.7, .7, refine=[((max(top, .035), pole), .00125), ((pole + h, pole + h), .00125)])
        src = [ms.Winding(2, (0, 0), (-.035, .035), (p, p), t, 500, shape="wound"), ms.Winding(2, (0, 0), (pole, pole + h), (a, a), 0.0, 1.0, shape="circle")]
        pr = {k: ms.Magnetostatics(ms.Grid(gx, gx, gz), iron=[(ms.Box(-.02, .02, -.02, .02, top - .15, top), mat)] if k else [], sources=src,
                                   boundary={"x-": "neumann", "y-": "neumann"}, symmetry=4.0) for k in (False, True)}
        cf = -ind.dlinkage_dz(cyl, wnd, .06)                         # the coil alone, closed form (N/A, + towards the coil)
        out, two, own = {}, {}, 0.0
        for I in (0.0, 1.0, -1.0, 2.5, -2.5):
            s1, s0 = pr[True].solve([I, Br / MU0 * h]), pr[False].solve([I, Br / MU0 * h])
            g = s1.grid
            q = lambda s: s.octant_B().reshape(g.cell_shape + (8, 3))
            b1, b0 = q(s1), q(s0)
            # the pole charges in the bar's own field (the difference): B_z at the two faces, from the cells above and below
            dBz = (b1 - b0)[..., 2].mean(-1)
            f = 0.0
            for z, sg in ((pole + h, 1.0), (pole, -1.0)):
                j = int(np.argmin(np.abs(g.z - z)))
                face = 0.5 * (dBz[:, :, j - 1] + dBz[:, :, j])
                f += sg * np.sum(W * interp2(g.xc, g.yc, face, np.abs(X[:, 0]), np.abs(X[:, 1])))
            k3 = int(np.argmin(np.abs(g.zc - plane)))
            st = [4 * np.sum((B[:, :, k3, :, 2] ** 2 - B[:, :, k3, :, 0] ** 2 - B[:, :, k3, :, 1] ** 2).mean(-1) * np.outer(g.dx, g.dy)) / (2 * MU0) for B in (b1, b0)]
            out[I], two[I] = -f + cf * I, st[0] - st[1] + cf * I
            own = st[1] if I == 0 else own
        F0, slope = out[0.0], (out[1.0] - out[-1.0]) / 2
        i0 = np.interp(0, [out[-2.5], out[-1.0], out[0.0], out[1.0]], [-2.5, -1.0, 0.0, 1.0]) if out[-2.5] < 0 else float("nan")
        print(f"  the bar's end at {1e3 * gap:.0f} mm: " + ", ".join(f"{I:+g} A {out[I]:+.3f} ({two[I]:+.3f} by the stress)" for I in (0.0, 1.0, -1.0, 2.5, -2.5))
              + f"; slope {slope:.3f} N/A against {cf:.3f} without the bar; zero at {i0:.2f} A; the grid's own error at 0 A that is subtracted {own:+.3f} N [{g.n_nodes} nodes]", flush=True)


def disc(a, Br):
    """Quadrature nodes over a pole face with the charge sigma dS (A m)."""
    r, wr = gl(0, a, 8, 2)
    ph = (np.arange(16) + .5) / 16 * 2 * math.pi
    return np.stack([np.outer(r, np.cos(ph)).ravel(), np.outer(r, np.sin(ph)).ravel()], -1), np.repeat(wr * r, 16) * 2 * math.pi / 16 * Br / MU0


def interp2(xc, yc, f, x, y):
    """Bilinear in the cells' centres; constant from the first centre to the plane of symmetry (f is even there)."""
    i = np.clip(np.searchsorted(xc, x) - 1, 0, len(xc) - 2)
    j = np.clip(np.searchsorted(yc, y) - 1, 0, len(yc) - 2)
    u = np.clip((x - xc[i]) / (xc[i + 1] - xc[i]), 0, 1)
    v = np.clip((y - yc[j]) / (yc[j + 1] - yc[j]), 0, 1)
    return (1 - u) * (1 - v) * f[i, j] + u * (1 - v) * f[i + 1, j] + (1 - u) * v * f[i, j + 1] + u * v * f[i + 1, j + 1]


if __name__ == "__main__":
    main()
