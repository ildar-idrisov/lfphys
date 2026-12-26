# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The electromagnet (AB3 design, S29): LD's U-core 562 11 with its yoke and coil 562 14 (500 turns, 2.5 A), the iron the
engine's fitted hysteresis model. (1) the magnetic circuit with hysteresis and an air gap: the rising and the falling current,
the remanent hold after 2.5 A and by LD's printed loop itself, the backward current at which the yoke falls, the path length that LD
does not print. (2) the 3-D field of the gapped core: the yoke's force by Maxwell's stress in the gap against the
derivative of the coenergy, and against B^2 A/mu0. (3) a straight iron bar in the same coil against air."""
import argparse
import math

import numpy as np
from scipy.optimize import brentq

from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic

MU0 = ms.MU0
A = 0.04 * 0.04
LE = 0.48


def circuit(path_NI, gap, k=1.0, le=LE):
    """B along a path of mmf N I (A) in the closed frame with two gaps ``gap`` (m) in series, H le + 2 gap B/(mu0 k) = N I;
    k >= 1 the gaps' permeance over mu0 A/gap (fringing)."""
    m = ic.ld_material()
    h = m.demagnetised()
    out = []
    for F in path_NI:
        f = lambda H: H * le + 2 * gap * m.B_of_H(H, h)[0] / (MU0 * k) - F
        a = max(abs(F) / le, 200.0) + 200.0
        while f(a) < 0 or f(-a) > 0:
            a *= 2
        H = brentq(f, -a, a, xtol=1e-9)
        B, _, h = m.B_of_H(H, h)
        out.append((H, float(B)))
    return np.array(out)


def stress(sol, y):
    """The pull (N) through the plane of the cell layer nearest y: the sum of (By^2 - Bx^2 - Bz^2)/(2 mu0) dA."""
    g = sol.grid
    j = int(np.argmin(np.abs(g.yc - y)))
    # the stress of each cell from its octants' products (By and Bx, Bz live on different edges)
    B = sol.octant_B().reshape(g.cell_shape + (8, 3))[:, j]
    s = (B[..., 1] ** 2 - B[..., 0] ** 2 - B[..., 2] ** 2).mean(-1) / (2 * MU0)
    return sol.prob.symmetry * float(np.sum(s * np.outer(g.dx, g.dz)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--h", type=float, default=0.005, help="the 3-D grid's spacing in the parts, m")
    p.add_argument("--fine", action="store_true", help="only the 3-D check at gap 2 mm, 1 A (use with --h 0.0025)")
    a = p.parse_args()
    N = 500
    if a.fine:
        w = ic.ld_winding("562_14", "left")
        s = ic.ld_field_problem([w], h=a.h, gap=2e-3).solve([1.0])
        e = 0.2e-3
        W = [ic.ld_field_problem([w], h=a.h, gap=2e-3 + q).solve([1.0]).Wco for q in (e, -e)]
        print(f"gap 2 mm, 1 A, h {1e3 * a.h:g} mm: stress {stress(s, 0.131):.3f} N, -dW'/dgap {(W[1] - W[0]) / (2 * e):.3f} N ({s.cpu:.0f} s a solve)")
        return
    print("(1) the circuit with hysteresis: 0 -> I -> 0, coil 562 14 (500 turns); B (T) and the pull of both poles B^2 A/mu0 (N)")
    for gap in (0.0, 0.05e-3, 0.1e-3, 0.5e-3, 1e-3, 2e-3, 5e-3):
        up = np.linspace(0, 2.5, 101)
        path = N * np.concatenate([up, up[::-1][1:]])
        r = circuit(path, gap)
        at = {i: r[int(round(i / 0.025))][1] for i in (0.1, 0.25, 0.5, 1.0, 2.5)}
        B0 = r[-1][1]
        print(f"  gap {1e3 * gap:4.2f} mm: " + "  ".join(f"{i:g} A {b:.3f} T {b * b * A / MU0:7.1f} N" for i, b in at.items())
              + f" | off: {B0:.4f} T {B0 * B0 * A / MU0:.2f} N")
    print("  the falling current after 2.5 A over the rising one at the same current, the pull N (ratio)")
    up = np.linspace(0, 2.5, 101)
    for gap in (0.0, 0.1e-3, 0.5e-3, 1e-3, 2e-3, 5e-3):
        F = circuit(N * np.concatenate([up, up[::-1][1:]]), gap)[:, 1] ** 2 * A / MU0
        print(f"  gap {1e3 * gap:4.2f} mm: " + "; ".join(f"{i:g} A {F[int(round(i / .025))]:.2f} / {F[200 - int(round(i / .025))]:.2f} ({F[200 - int(round(i / .025))] / F[int(round(i / .025))]:.2f})"
                                                      for i in (0.1, 0.25, 0.5, 1.0)))
    d = np.array(sorted(ic.LD_LOOP["descending"]))
    print("  LD's printed descending branch itself (its tip 0.99 T, 979 A/m = 0.94 A), no fitted model, cut by the load line H l_e = -2 gap B/mu0: "
          + ", ".join(f"gap {1e3 * g:g} mm {np.interp(0.0, d[:, 1] + 2 * g * d[:, 0] / (MU0 * LE), d[:, 0]) ** 2 * A / MU0:.1f} N" for g in (0, .1e-3, .5e-3)))
    print("  the iron's path length, not printed by LD (0.48 m the centre line; 0.41, 0.56 the engine's band): after 2.5 A and off, N: "
          + "; ".join(f"gap {1e3 * g:g} mm " + " / ".join(f"{circuit(N * np.concatenate([up, up[::-1][1:]]), g, le=q)[-1][1] ** 2 * A / MU0:.3g}" for q in (.41, .48, .56)) for g in (0, .1e-3, .5e-3))
          + "; at 1 A rising, contact " + " / ".join(f"{circuit(N * up[:41], 0.0, le=q)[-1][1] ** 2 * A / MU0:.0f}" for q in (.41, .48, .56)))
    # what current backwards releases the yoke
    W = 7850 * A * .15 * 9.81
    back = np.linspace(0, -0.4, 401)
    print(f"  the yoke 4 x 4 x 15 cm of iron: {7850 * A * .15:.2f} kg, weight {W:.1f} N")
    for I0 in (0.94, 2.5):
        r = circuit(N * np.concatenate([np.linspace(0, I0, 101), np.linspace(I0, 0, 101)[1:], back[1:]]), 0.0)
        B = r[200:, 1]
        P = B * np.abs(B) * A / MU0
        print(f"  the closed core after {I0:g} A: holds {P[0]:.0f} N; backwards the pull is down to the yoke's weight at {1e3 * np.interp(-W, -P, -back):.1f} mA and B passes 0 at "
              f"{1e3 * np.interp(0.0, -B, -back):.1f} mA (H_c l_e/N = {1e3 * 77.91 * LE / N:.0f} mA)")
    r = circuit(N * np.concatenate([up, up[::-1][1:], back[1:]]), 0.1e-3)
    P = r[200:, 1] * np.abs(r[200:, 1]) * A / MU0
    print(f"  through paper (0.1 mm) after 2.5 A: holds {P[0]:.1f} N, falls at {1e3 * np.interp(-W, -P, -back):.1f} mA backwards")

    print(f"\n(2) the gapped U-core in 3-D (h = {1e3 * a.h:g} mm): force by the stress in the gap, by dW'/d gap, B^2 A/mu0 with the gap's "
          "mean B under the poles, the circuit without fringing")
    w = ic.ld_winding("562_14", "left")
    for gap in (1e-3, 2e-3, 5e-3, 10e-3):
        for I in (1.0, 2.5):
            pr = ic.ld_field_problem([w], h=a.h, gap=gap)
            s = pr.solve([I])
            F = stress(s, 0.13 + gap / 2)
            e = 0.1 * gap
            Wp = ic.ld_field_problem([w], h=a.h, gap=gap + e).solve([I]).Wco
            Wm = ic.ld_field_problem([w], h=a.h, gap=gap - e).solve([I]).Wco
            g = s.grid
            j = int(np.argmin(np.abs(g.yc - 0.13 - gap / 2)))
            Bc = s.cell_B()[:, j, :, 1]
            dA = np.outer(g.dx, g.dz)
            L = (g.xc > 0) & (g.xc < .04)
            R = (g.xc > .11) & (g.xc < .15)
            Z = (g.zc > 0) & (g.zc < .04)
            bl = abs(np.sum((Bc * dA)[np.ix_(L, Z)]) / np.sum(dA[np.ix_(L, Z)]))
            br = abs(np.sum((Bc * dA)[np.ix_(R, Z)]) / np.sum(dA[np.ix_(R, Z)]))
            c = circuit(np.linspace(0, N * I, 60), gap)[-1][1]
            print(f"  gap {1e3 * gap:4.1f} mm, {I:3.1f} A: stress {F:8.3f} N, -dW'/dgap {-(Wp - Wm) / (2 * e):8.3f} N; under the poles {bl:.4f} / {br:.4f} T "
                  f"-> {(bl ** 2 + br ** 2) * A / 2 / MU0:8.3f} N; circuit {c:.4f} T -> {c * c * A / MU0:8.3f} N   (Psi/N in the coil {s.psi[0] / N / A:.4f} T, "
                  f"{s.cpu:.0f} s, {g.n_nodes} nodes)", flush=True)

    print("\n(3) coil 562 14 alone, with a straight bar 4 x 4 x 15 cm through it, h as above: B (mT) on the axis before the bar's end")
    p_, t_ = w["p"], w["t"]
    for core in (False, True):
        ys = [-.075, -.035, .035, .075]
        gx = ms.axis([-p_ - t_, -p_, -.02, 0, .02, p_, p_ + t_], a.h, -.6, .6)
        gy = ms.axis(ys + [0.0], a.h, -.7, .7)
        gx = gx[gx >= -1e-12]
        win = ms.Winding(1, (0, 0), (-.035, .035), (p_, p_), t_, N, shape="wound")
        mat = ic.ld_material()
        mat = ms.LangevinCurve(mat.kappa, mat.a, mat.Js)
        pr = ms.Magnetostatics(ms.Grid(gx, gy, gx), iron=[(ms.Box(-.02, .02, -.075, .075, -.02, .02), mat)] if core else [],
                               sources=[win], boundary={"x-": "neumann", "z-": "neumann"}, symmetry=4.0)
        for I in (0.5, 1.0, 2.5):
            s = pr.solve([I])
            B = s.cell_B()[0, :, 0, 1]
            yc = s.grid.yc
            print(f"  {'bar' if core else 'air'} {I:.1f} A: centre {1e3 * B[np.argmin(abs(yc))]:8.2f}; " + "  ".join(
                f"{1e3 * d:.0f} mm {1e3 * np.interp(.075 + d, yc, B):7.3f}" for d in (.01, .02, .05, .10)) + f"   ({s.cpu:.0f} s)")
    print("  (the bar's demagnetising factor keeps it linear and almost without remanence: H_c against N M)")
    m = ic.ld_material()
    # a slender-body estimate of the bar's factor from the 3-D solve is in the text; the remanent B of a bar of factor Nd
    for Nd in (0.08, 0.10, 0.12):
        h = m.demagnetised()
        for F in np.concatenate([np.linspace(0, 12e3, 200), np.linspace(12e3, 0, 200)[1:]]):
            f = lambda H: H + Nd * (m.B_of_H(H, h)[0] / MU0 - H) - F
            H = brentq(f, -2e3, 2e4, xtol=1e-9)
            B, _, h = m.B_of_H(H, h)
        print(f"  factor {Nd}: after 12 kA/m and off, B in the bar {1e3 * B:.2f} mT")


if __name__ == "__main__":
    main()
