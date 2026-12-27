# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's magnets by theories.models.permanent_magnet: the school bar EDU-7 (60 x 15 x 6 mm) of AlNiCo 5, ferrite and NdFeB
alone, in pairs, cut and joined, in a coil (the design's §5.3 parts 2, 3 and 5), and how far the cells decide (--mesh)."""
import argparse
import math

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.core.em.induction import Cylinder, Winding
from lfphys.theories.models import iron_core as ic
from lfphys.theories.models.permanent_magnet import MU0, BarMagnet, MagnetMaterial, equilibrate, pull

SIZE, G = (0.006, 0.015, 0.060), 9.81
GAPS = np.array([100, 70, 50, 30, 20, 15, 10, 7, 5, 3, 2, 1.5, 1.0]) * 1e-3
NAMES = ("alnico5_cast", "alnico5_sintered", "alnico5_sintered_low", "ferrite_y30", "ferrite_y30_low", "ferrite_y30_high", "ndfeb_n42")


def bar(name, size=SIZE, **kw):
    return BarMagnet(size, MagnetMaterial.named(name) if isinstance(name, str) else name, **kw)


def on_axis(bars, d, top):
    """B (T) on the axis at d (m) before the pole at z = top."""
    return mf.Field(bars).B((0, 0, top + d))[2]


def pole_to_pole(a, b, g, u):
    """Two bars, a below, their near poles g (m) apart; u = 1: N to S, -1: N to N."""
    return equilibrate([a.at((0, 0, -0.030 - g / 2)), b.at((0, 0, 0.030 + g / 2), axis=(0, 0, u))])


def row(v, f="8.4f"):
    return " ".join(format(x, f) for x in v)


def alone(name):
    a, = equilibrate(bar(name))
    m = a.moment[2]
    print(f"  {name}: B_r {a.material.Br:.3f} T; mean J {a.mean_J / a.material.Br:.4f} B_r, pole layer {a.J[:, :, -1].mean() / a.material.Br:.4f}; lowest H {a.H.min() / 1e3:.1f} kA/m; "
          f"moment {m:.4f} A m2")
    print("    B before the pole at 0.5 5 10 20 50 100 mm: " + " ".join(f"{1e3 * on_axis([a], d, 0.03):.4g}" for d in (0.0005, 0.005, 0.01, 0.02, 0.05, 0.1)) + " mT")
    r = mf.Magnet(mf.Cuboid(SIZE, a.mean_J))
    print("    a rigid bar of the same moment: " + " ".join(f"{100 * (r.B((0, 0, 0.03 + d))[2] / on_axis([a], d, 0.03) - 1):+.1f}" for d in (0.0005, 0.005, 0.01, 0.02, 0.05, 0.1)) + " %")
    return a


def forces(name, a):
    print(f"  {name}; gap, mm   " + row(1e3 * GAPS, "8.1f"))
    for u, what in ((1, "N to S"), (-1, "N to N")):
        F = [abs(pull(*pole_to_pole(a, a, g, u)[::-1])[2]) for g in GAPS]
        near = pole_to_pole(a, a, GAPS[-1], u)
        back = [abs(pull(*pole_to_pole(*near, g, u)[::-1])[2]) for g in GAPS]
        c, = equilibrate(near[0])
        print(f"    {what:20s}" + row(F))
        print(f"    after 1 mm, over it " + row(np.array(back) / F))
        print(f"    alone again: {c.moment[2] / a.moment[2]:.4f} of its first moment; the lowest H at 1 mm {near[0].H.min() / 1e3:.1f} kA/m, the highest {near[0].H.max() / 1e3:+.1f}")


def level(a, b, g, u, e=(0.0, 1.0, 0.0)):
    """Two bars level beside each other, g (m) apart along ``e`` (y: their 15 mm sides in line); u = 1: alike, -1: opposite."""
    e = np.array(e)
    return equilibrate([a.at(-0.5 * (SIZE @ e + g) * e), b.at(0.5 * (SIZE @ e + g) * e, axis=(0, 0, u))])


def beside(name, a):
    gaps = np.array([100, 50, 20, 10, 5, 2, 1, 0]) * 1e-3
    print(f"  {name}; gap, mm              " + row(1e3 * gaps, "8.1f"))
    for what, e in (("side by side", (0.0, 1.0, 0.0)), ("flat on flat", (1.0, 0.0, 0.0))):
        for u, how in ((1, "alike"), (-1, "opposite")):
            F = [pull(*level(a, a, g, u, e)[::-1]) @ e for g in gaps]
            print(f"    {what + ', ' + how:24s}   " + row(F))
            if u == 1:
                near = level(a, a, 0.001, u, e)
                back = [pull(*level(*near, g, u, e)[::-1]) @ e for g in gaps[:-1]]
                print("    after 1 mm, over it        " + row(np.array(back) / F[:-1]))


def joined(name, a):
    m, w, t = a.moment[2], SIZE[1], SIZE[0]
    print(f"  {name}: moment in bars; B 50 mm before the pole; one of the pair taken out again")
    for what, places, u in (("end to end, N to S", ((0, 0, -0.03), (0, 0, 0.03)), 1), ("side by side, alike", ((0, -w / 2, 0), (0, w / 2, 0)), 1), ("side by side, opposite", ((0, -w / 2, 0), (0, w / 2, 0)), -1),
                            ("flat on flat, alike", ((-t / 2, 0, 0), (t / 2, 0, 0)), 1), ("flat on flat, opposite", ((-t / 2, 0, 0), (t / 2, 0, 0)), -1)):
        p = equilibrate([a.at(places[0]), a.at(places[1], axis=(0, 0, u))])
        c, = equilibrate(p[0])
        print(f"    {what:24s} {sum(b.moment[2] for b in p) / m:7.3f}  {1e3 * on_axis(p, 0.05, places[1][2] + 0.03):7.4f} mT  {c.moment[2] / m:.4f}")
    for n in (2, 4):
        L = SIZE[2] / n
        c, = equilibrate(bar(name, (*SIZE[:2], L)))
        z = (np.arange(n) - 0.5 * (n - 1)) * L
        again = equilibrate([c.at((0, 0, v)) for v in z])
        print(f"    cut in {n}: a piece {c.moment[2] / m:.4f} of the bar, {1e3 * on_axis([c], 0.05, L / 2):.4f} mT; put together again {sum(b.moment[2] for b in again) / m:.4f}")


def ld_coil(name, I):
    """LD's coil 562 13 ... 15 under iron_core.LD_WINDING's assumptions, its axis along z."""
    w = ic.ld_winding(name)
    return mf.Coil(Winding("wound", w["p"], w["t"], ic.LD_WINDING["length"], w["turns"]), I)


def in_coil():
    n42 = mf.Magnet(Cylinder(0.0075, 0.030, 1.30), (0, 0, -0.06))
    print("  N42, 15 x 30 mm, centres 60 mm apart, coils 562 13 14 15: " + " ".join(f"{mf.force_on_magnet(n42, ld_coil(c, 1.0)).F[2]:.4f}" for c in ("562_13", "562_14", "562_15")) + " N/A")
    a, = equilibrate(bar("alnico5_cast"))
    for z in (0.07, 0.06, 0.05):
        b, c1 = a.at((0, 0, -z)), ld_coil("562_14", 1.0)
        f = pull(b, c1)[2]
        out = []
        for I in (2.5, -2.5):
            c, = equilibrate(b, ld_coil("562_14", I))
            d, = equilibrate(c)
            out.append(f"{I:+.1f} A: {c.moment[2] / a.moment[2]:.4f}, afterwards {d.moment[2] / a.moment[2]:.4f}, pull {pull(c, ld_coil('562_14', I))[2]:+.4f} N")
        print(f"  the AlNiCo bar, centres {1e3 * z:.0f} mm apart: {f:.4f} N/A = {1e3 * f / G:.2f} g/A for its state alone; its moment in " + "; ".join(out))


def table(name, cells, grade=(0.9, 0.95)):
    """The bench's numbers with these cells: the moment (A m2); B 0.5 10 50 mm before the pole (mT); N to S at 10 and 1 mm,
    N to N at 10 and 1 mm and at 10 mm after 1 mm (N); side by side at 10 and 1 mm, alike and opposite (N)."""
    a, = equilibrate(bar(name, cells=cells, grade=grade))
    r = pole_to_pole(a, a, 0.001, -1)
    pairs = (pole_to_pole(a, a, 0.01, 1), pole_to_pole(a, a, 0.001, 1), pole_to_pole(a, a, 0.01, -1), r, pole_to_pole(*r, 0.01, -1))
    pairs += tuple(level(a, a, g, u) for u in (1, -1) for g in (0.01, 0.001))
    return np.array([a.moment[2], *(1e3 * on_axis([a], d, 0.03) for d in (0.0005, 0.01, 0.05)), *(np.linalg.norm(pull(*p[::-1])) for p in pairs)])


def mesh():
    print("cells (nx, ny, nz), grading: " + " ".join(table.__doc__.split()))
    show = lambda v: " ".join(f"{x:9.5g}" for x in v)                                 # noqa: E731
    for name in ("alnico5_cast", "alnico5_sintered", "alnico5_sintered_low", "ferrite_y30", "ndfeb_n42"):
        what = name
        if name == "ndfeb_n42":                          # with thin cells like poles 1 mm apart lie just beyond the end of its line
            m = MagnetMaterial.named(name)
            name, what = MagnetMaterial(m.Br, m.mu_rec, H_min=-math.inf), "ndfeb_n42, its line without an end"
        v = {c: table(name, c) for c in ((4, 8, 48), (6, 12, 48), (8, 16, 48), (6, 12, 72), (8, 16, 72))}
        x = (v[8, 16, 48] - v[6, 12, 48]) / (1 / 36 - 1 / 64)                         # errors ~ 1/nx^2 and 1/nz^2
        z = (v[6, 12, 72] - v[6, 12, 48]) / (1 / 48 ** 2 - 1 / 72 ** 2)
        limit = v[8, 16, 48] + x / 64 + z / 48 ** 2
        even = table(name, (4, 8, 48), (0.0, 0.95))
        print(f"  {what}")
        for c, r in v.items():
            print(f"    {str(c):12s} {show(r)}")
        print(f"    limit        {show(limit)}")
        for what, r in (("(4, 8, 48)", v[4, 8, 48]), ("(6, 12, 72)", v[6, 12, 72]), ("even across", even)):
            print(f"    {what:12s} " + " ".join(f"{100 * (q - 1):+8.2f}%" for q in r / limit))
        seen = v[8, 16, 72] - (limit - x / 64 - z / 72 ** 2)
        print(f"    (8, 16, 72) against the two errors' sum: {np.max(np.abs(seen / limit)) * 100:.2f} %")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", action="store_true", help="only the study of the cells")
    if ap.parse_args().mesh:
        mesh()
        raise SystemExit
    print("alone")
    A = {n: alone(n) for n in NAMES}
    a = A["alnico5_cast"]
    for b0 in (17e-6, 28e-6):
        lo, hi = 0.1, 1.0
        for _ in range(50):
            c = 0.5 * (lo + hi)
            lo, hi = (c, hi) if on_axis([a], c, 0.03) > b0 else (lo, c)
        print(f"  the AlNiCo bar's field is {1e6 * b0:.0f} uT at {100 * lo:.1f} cm before its pole")
    print("pole to pole, N")
    for n in NAMES:
        forces(n, A[n])
    r = [mf.Magnet(mf.Cuboid(SIZE, a.mean_J), (0, 0, s * (0.03 + 0.005))) for s in (-1, 1)]
    print(f"  two rigid bars of the AlNiCo bar's moment at 10 mm: {abs(mf.force_on_magnet(r[1], r[0]).F[2]):.4f} N, {100 * (abs(mf.force_on_magnet(r[1], r[0]).F[2] / pull(*pole_to_pole(a, a, 0.01, 1)[::-1])[2]) - 1):+.1f} % N to S, "
          f"{100 * (abs(mf.force_on_magnet(r[1], r[0]).F[2] / pull(*pole_to_pole(a, a, 0.01, -1)[::-1])[2]) - 1):+.1f} % N to N; two dipoles at 100 mm {3 * MU0 * a.moment[2] ** 2 / (2 * math.pi * 0.16 ** 4):.5f} N")
    lo, hi = 0.01, 0.05
    for _ in range(30):
        c = 0.5 * (lo + hi)
        lo, hi = (c, hi) if abs(pull(*pole_to_pole(a, a, c, 1)[::-1])[2]) > 0.037 * G else (lo, c)
    print(f"  the AlNiCo bars' attraction is their weight, 0.363 N, at {1e3 * lo:.1f} mm")
    line, = equilibrate(bar(MagnetMaterial(A["ferrite_y30"].material.Br, A["ferrite_y30"].material.mu_rec, H_min=-math.inf)))
    print("  ferrite as a line without an end, N to N: " + row([abs(pull(*pole_to_pole(line, line, g, -1)[::-1])[2]) for g in GAPS]))
    for name, Br, mus in (("ferrite", 0.380, (1.05, 1.06, 1.10)), ("NdFeB", 1.30, (1.03, 1.05, 1.10))):
        F = []
        for mu in mus:
            b, = equilibrate(bar(MagnetMaterial(Br, mu, H_min=-math.inf)))
            F.append(abs(pull(*pole_to_pole(b, b, 0.01, 1)[::-1])[2]))
        print(f"  {name}, N to S at 10 mm, mu_rec " + ", ".join(f"{m}: {f:.4f}" for m, f in zip(mus, F)))
    print("beside each other, N (above 0: they repel)")
    for n in ("alnico5_cast", "alnico5_sintered", "alnico5_sintered_low", "ferrite_y30", "ndfeb_n42"):
        beside(n, A[n])
    print("joining and splitting")
    for n in ("alnico5_cast", "alnico5_sintered", "alnico5_sintered_low", "ferrite_y30", "ndfeb_n42"):
        joined(n, A[n])
    print("in LD's coils")
    in_coil()
