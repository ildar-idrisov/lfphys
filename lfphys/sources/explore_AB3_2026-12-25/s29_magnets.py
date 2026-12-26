# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Two bar magnets of the school's cupboard (AB3 design, S29): AlNiCo5 60 x 15 x 6 mm (supermagnete EDU-7) with its real
demagnetisation curve, the same shape in ferrite (with its knee) and NdFeB, against a uniform magnetisation. Prints the
operating points, the fields, combining and splitting, the force against the gap in attraction and repulsion on the first
approach and after the bars were pushed together, the lowest field met against each material's coercivity, the balance's load,
and the bands of the materials (a sintered Alnico 5, ferrite's printed range). Cells 48 x 8 x 4, graded to the poles (cells.py:
within 0.2 % of 72 x 12 x 6)."""
import argparse
import math

import numpy as np

from cells import FINE, Bar, force_x, solve
from emag import MU0, Block, force_on_poles
from magnet_data import (ALNICO5, ALNICO5_SINTERED, FERRITE, FERRITE_HIGH, FERRITE_LINE, FERRITE_LOW, NDFEB, Material)

S = (0.060, 0.015, 0.006)
AX = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)
GAPS = np.array([0.1, 0.07, 0.05, 0.03, 0.02, 0.015, 0.01, 0.007, 0.005, 0.003, 0.002, 0.0015, 0.001])
G = 9.81


def uniform(c, J, L=S[0]):
    return Block((S[1] / 2, S[2] / 2, L / 2), J, centre=c, axes=AX)


def fresh(c, u, mat, L=S[0], sym=(1, 1), nx=FINE[0]):
    """A bar alone in open air after magnetising in a closed circuit; only the halves that the arrangement keeps even are folded."""
    b = Bar(c, u, L, S[1], S[2], mat, (nx, FINE[1] * (2 - sym[0]), FINE[2] * (2 - sym[1])), sym, 0.95)
    solve([b])
    return b


def curve(mat, u2, gaps=GAPS):
    """Force (N, > 0) pole to pole on closing the gap step by step and on opening it again; the lowest H (A/m) met; the moment
    of one bar alone afterwards over its first."""
    a, c = fresh((0, 0, 0), 1, mat), fresh((0, 0, 0), u2, mat)
    m0 = a.moment
    F, low, back = [], [], []

    def at(g):
        a.c, c.c = np.array([-0.03 - g / 2, 0, 0]), np.array([0.03 + g / 2, 0, 0])
        solve([a, c])
        return abs(force_x(c, a))
    for g in gaps:
        F.append(at(g))
        low.append(min(a.H.min(), c.H.min()))
    for g in gaps[::-1]:
        back.append(at(g))
    solve([a])
    return np.array(F), np.array(back)[::-1], np.array(low), a.moment / m0


def row(name, x, f="8.4f"):
    print(f"    {name:12s}" + " ".join(format(v, f) for v in x), flush=True)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    V = np.prod(S)
    print("(1) one bar in open air (magnetised to saturation in a closed circuit, then taken out)")
    for mat in (ALNICO5, FERRITE, NDFEB):
        b = fresh((0, 0, 0), 1, mat)
        J = b.J.reshape(b.n).mean((1, 2))
        x = np.array([0.0005, 0.005, 0.01, 0.02, 0.05, 0.1])
        P = np.stack([0.03 + x, 0 * x, 0 * x], -1)
        B = b.B(P)[:, 0]
        Ju = b.moment * MU0 / V
        Bu = uniform((0, 0, 0), Ju).B(P)[:, 0]
        print(f"  {mat.name}: Br {mat.Br:.3f} T; mean J {Ju:.4f} T ({Ju / mat.Br:.3f} Br), J middle {J[len(J) // 2]:.3f} T, pole layer ({2e3 * b.hx[-1]:.2f} mm) {J[-1] / mat.Br:.3f} Br; "
              f"H middle {b.H.reshape(b.n)[24].mean() / 1e3:.1f}, lowest {b.H.min() / 1e3:.1f} kA/m; moment {b.moment:.4f} A m2")
        print("     B on the axis at " + ", ".join(f"{1e3 * v:g}" for v in x) + " mm: " + ", ".join(f"{1e3 * v:.4g}" for v in B) + " mT")
        print("     a uniform bar of the same moment: " + ", ".join(f"{100 * (q / p - 1):+.1f}" for p, q in zip(B, Bu)) + " %; uniform J = Br: "
              + ", ".join(f"{100 * (q / p * mat.Br / Ju - 1):+.1f}" for p, q in zip(B, Bu)) + " %", flush=True)

    print("\n(2) combining and splitting: the moment and B 50 mm before the end pole; «alone»: one of the pair taken out again")
    probe = lambda bs, x: 1e3 * float(sum(b.B(np.array([[x, 0, 0.0]]))[0, 0] for b in bs))
    for mat in (ALNICO5, ALNICO5_SINTERED, FERRITE, NDFEB):
        b = fresh((0, 0, 0), 1, mat)
        m1 = b.moment
        print(f"  {mat.name}: one bar {m1:.4f} A m2, B {probe([b], .08):.4f} mT")
        for nm, p1, p2, u2, sym in (("end to end, N to S", (-0.03, 0, 0), (0.03, 0, 0), 1, (1, 1)), ("side by side, like poles together", (0, -.0075, 0), (0, .0075, 0), 1, (0, 1)),
                                    ("side by side, opposite", (0, -.0075, 0), (0, .0075, 0), -1, (0, 1)), ("flat on flat, like poles together", (0, 0, -.003), (0, 0, .003), 1, (1, 0)),
                                    ("flat on flat, opposite", (0, 0, -.003), (0, 0, .003), -1, (1, 0))):
            a, c = fresh(p1, 1, mat, sym=sym), fresh(p2, u2, mat, sym=sym)
            solve([a, c])
            Bp, mt, low = probe([a, c], (0.06 if p1[0] else 0.03) + .05), a.moment + c.moment, a.H.min()
            solve([a])
            print(f"    {nm:34s} {mt / m1 + 0:.3f} bars, B {abs(Bp):.4f} mT; lowest H {low / 1e3:.0f} kA/m; alone {a.moment / m1:.4f}", flush=True)
        for k in (2, 4):
            L = S[0] / k
            h = fresh((0, 0, 0), 1, mat, L=L, nx=32)
            line = f"    cut in {k}: each piece {h.moment / m1:.3f} of the bar's moment (1/{k} = {1 / k:.3f}), B 50 mm before its pole {probe([h], L / 2 + .05):.4f} mT, lowest H {h.H.min() / 1e3:.0f} kA/m"
            hs = [fresh(((i - (k - 1) / 2) * L, 0, 0), 1, mat, L=L, nx=32) for i in range(k)]
            solve(hs)
            print(line + f"; put together again {sum(q.moment for q in hs) / m1:.3f}", flush=True)

    print("\n(3) force of two bars pole to pole against the gap, N; N to N on the first approach and on the way back from 1 mm")
    for mat in (ALNICO5, FERRITE, NDFEB, ALNICO5_SINTERED, FERRITE_LOW, FERRITE_HIGH, FERRITE_LINE):
        Ju = fresh((0, 0, 0), 1, mat).moment * MU0 / V
        full = mat in (ALNICO5, FERRITE, NDFEB)
        print(f"  {mat.name}")
        row("gap, mm", 1e3 * GAPS, "8.1f")
        if full or mat is ALNICO5_SINTERED:
            A, Ab, La, ma = curve(mat, 1)
            row("N to S", A)
            row("  and back", Ab)
            row("  in grams", A / G * 1e3, "8.1f")
        R, Rb, Lr, mr = curve(mat, -1)
        row("N to N", R)
        row("  and back", Rb)
        row("  back/first", Rb / R)
        row("  lowest H", Lr / 1e3, "8.0f")
        row("  in grams", R / G * 1e3, "8.1f")
        if full:
            U = np.array([force_on_poles(uniform((0.03 + g / 2, 0, 0), Ju), uniform((-0.03 - g / 2, 0, 0), Ju))[0][0] for g in GAPS])
            row("uniform", np.abs(U))
            s = np.diff(np.log(A)) / np.diff(np.log(GAPS))
            print("    log slope of N to S between neighbours: " + " ".join(f"{q:.2f}" for q in s))
            print(f"    after N to S: {ma:.4f} of its first moment")
        print(f"    after N to N: {mr:.4f} of its first moment")
        if mat is ALNICO5:
            gj = np.exp(np.interp(-math.log(37e-3 * G), -np.log(A[::-1]), np.log(GAPS[::-1])))
            print(f"    the attraction equals the bar's weight, {37e-3 * G:.3f} N, at {1e3 * gj:.1f} mm")
            m1 = Ju * V / MU0
            print(f"    two dipoles 3 mu0 m^2/(2 pi r^4) at 100 mm of gap (r 160 mm): {3 * MU0 * m1 ** 2 / (2 * math.pi * 0.16 ** 4):.5f} N")

    print("\n(4) against the Earth: where the AlNiCo bar's field on its axis equals 17 / 28 uT")
    b = fresh((0, 0, 0), 1, ALNICO5)
    x = np.linspace(0.05, 0.6, 1101)
    B = b.B(np.stack([0.03 + x, 0 * x, 0 * x], -1))[:, 0]
    print("  " + ", ".join(f"{h} uT at {1e2 * np.interp(-h * 1e-6, -B, x):.1f} cm from the pole" for h in (17, 28)))

    print("\n(5) the assumed recoil permeability: the attraction at 10 mm, N (no knee is met in attraction)")
    for nm, Br, mus in (("ferrite", 0.380, (1.05, 1.1, 1.2)), ("NdFeB", 1.30, (1.03, 1.05, 1.1))):
        F = []
        for m in mus:
            mt = Material(nm, m, Br=Br)
            a, c = fresh((-.035, 0, 0), 1, mt), fresh((.035, 0, 0), 1, mt)
            solve([a, c])
            F.append(abs(force_x(c, a)))
        print(f"  {nm}: " + ", ".join(f"mu_rec {m}: {f:.4f} ({100 * (f / F[1] - 1):+.1f} %)" for m, f in zip(mus, F)))


if __name__ == "__main__":
    main()
