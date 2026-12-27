# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Permanent magnets in the 3-D solver (AB3, step E-MAG-B; the numbers of ``PermanentMagnet``'s docstring): (1) a bar of recoil
permeability 3.7 by its octants and by a current sheet, against the grid; (2) the spurious pull of a lone magnet on itself; (3) S30's
Westminster yoke with four Magnadur magnets and 3B's round magnets with pole pieces: the gap's field against the grid; (4) an iron bar in
LD's coil 562 14 against the coil alone (S29)."""
import argparse
import math

import numpy as np

from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic

QUARTER = {"x-": "neumann", "y-": "neumann", "z-": "dirichlet"}


def half(planes, h, hi, growth=1.3, edge=None):
    """An axis from the symmetry plane 0; ``edge``: (the plane, the spacing at it)."""
    r = [((s * edge[0], s * edge[0]), edge[1]) for s in (-1, 1)] if edge else []
    x = ms.axis(sorted({s * p for p in (0.0, *planes) for s in (-1, 1)}), h, -hi, hi, growth, refine=r)
    x = x[x > -1e-12]
    x[0] = 0.0
    return x


def bar(a):
    p, q, L, Br, mu = .0075, .003, .03, 0.6, 3.7
    print(f"(1) a bar 60 x 15 x 6 mm, Br {Br} T, mu_rec {mu}: the flux through its middle (uWb), B (mT) on the axis 10 and 30 mm before a pole; the box's "
          "two conditions weighted 1:2, the far cells growing by 1.12. Second method (the design's cells.txt, magnetised cells "
          "in open space, isotropic): 50.2115, 23.4926, 3.3407", flush=True)
    rows = {"octants": [], "sheet": []}
    for h in (3e-3, 1.5e-3, 0.75e-3):
        g = ms.Grid(half([p], h, .15, 1.12), half([q], h, .15, 1.12), half([L], h, .2, 1.12))
        body = ms.Box(-p, p, -q, q, -L, L)
        for name in rows:
            v = 0.0
            for bc, w in (("dirichlet", 1 / 3), ("neumann", 2 / 3)):
                b = QUARTER | {f: bc for f in ("x+", "y+", "z+")}
                if name == "octants":
                    s = ms.Magnetostatics(g, magnets=[ms.PermanentMagnet(body, 2, Br, mu)], boundary=b, symmetry=4).solve([])
                else:
                    s = ms.Magnetostatics(g, iron=[(body, ms.Linear(mu))], sources=[ms.Winding(2, (0, 0), (-L, L), (p, q), 0.0, 1.0)],
                                          boundary=b, symmetry=4).solve([Br * 2 * L / (ms.MU0 * mu)])
                B = s.cell_B()[:, :, 0, 2]
                flux = 4e6 * float(np.sum((B * np.outer(g.dx, g.dy))[np.ix_(g.xc < p, g.yc < q)]))
                v = v + w * np.array([flux, *(1e3 * s.B_at([[0, 0, L + .01], [0, 0, L + .03]])[:, 2])])
            rows[name].append(v)
            print(f"  h {1e3 * h:5.3f} mm, {name:7s}: " + "  ".join(f"{q:9.4f}" for q in v) + "   over the second method " + " ".join(f"{q:.4f}" for q in v / (50.2115, 23.4926, 3.3407))
                  + f"   ({g.n_nodes} nodes)", flush=True)


def lone(a):
    p, q, L = .0075, .003, .03
    print("(2) a lone N42 bar 60 x 15 x 6 mm (Br 1.30 T, mu_rec 1.05): the stress (N) through planes before its pole, which should be 0")
    for h in (3e-3, 1.5e-3):
        ax = lambda v: ms.axis([-v, v], h, -.15, .15)
        s = ms.Magnetostatics(ms.Grid(ax(p), ax(q), ms.axis([-L, L], h, -.2, .2)), magnets=[ms.PermanentMagnet(ms.Box(-p, p, -q, q, -L, L), 2, 1.3, 1.05)]).solve([])
        print(f"  h {1e3 * h:g} mm: " + "  ".join(f"{1e3 * d:g} mm {s.pull(2, L + d):+.4f}" for d in (5e-3, 1e-2, 2e-2, 3e-2)), flush=True)


def yoke(h, W=.050, t=.003, H=.050, D=.050, d=.012, my=.040, mz=.025, Br=.20, mu=1.0):
    zt, zb = mz / 2, mz / 2 - H
    g = ms.Grid(half([W / 2 - d, W / 2, W / 2 + t], h, .35), half([my / 2, D / 2], h, .35), ms.axis([zb, zb + t, -mz / 2, 0.0, mz / 2], h, zb - .35, zt + .35))
    iron = [(ms.Box(W / 2, W / 2 + t, -1, D / 2, zb, zt), ms.Linear(1000.0)), (ms.Box(-1, W / 2 + t, -1, D / 2, zb, zb + t), ms.Linear(1000.0))]
    m = ms.PermanentMagnet(ms.Box(W / 2 - d, W / 2, -my / 2, my / 2, -mz / 2, mz / 2), 0, Br, mu)
    return ms.Magnetostatics(g, iron=iron, magnets=[m], boundary={"y-": "neumann"}, symmetry=4).solve([])


def swing(h, Br=1.23, b=.050, bz=.020, g2=.005):
    X, Z = [g2, g2 + .010, g2 + .020, .060, .075], [-.110, -.095, -bz / 2, -.010, 0.0, .010, bz / 2, .020]
    g = ms.Grid(half(X, h, .35), half([.010, b / 2, .020], h, .35), ms.axis(sorted(set(Z)), h, -.40, .35))
    st = ms.Linear(1000.0)
    iron = [(ms.Box(g2, g2 + .010, -1, b / 2, -bz / 2, bz / 2), st), (ms.Box(g2 + .020, .075, -1, .010, -.010, .010), st),
            (ms.Box(.060, .075, -1, .020, -.110, .020), st), (ms.Box(-1, .075, -1, .020, -.110, -.095), st)]
    m = ms.PermanentMagnet(ms.Cylinder(0, (0.0, 0.0), .010, (g2 + .010, g2 + .020)), 0, Br)
    return ms.Magnetostatics(g, iron=iron, magnets=[m], boundary={"y-": "neumann"}, symmetry=4).solve([])


def gaps(a):
    y = np.linspace(-.12, .12, 2401)
    P = np.random.default_rng(0).uniform([-.010, -.018, -.011], [.010, .018, .011], (400, 3))
    for title, f, hs in (("(3a) the Westminster yoke (50 x 50 x 50 mm, wall 3), two Magnadur 40 x 25 x 6 mm a side, Br 0.20 T", yoke, (2e-3, 1.5e-3, 1e-3, .75e-3)),
                         ("(3b) 3B's swing: NdFeB discs 20 x 10 mm behind pole pieces 20 x 50 x 10 mm, gap 10 mm, Br 1.23 T", swing, (2e-3, 1.5e-3, 1e-3))):
        print(title, flush=True)
        R = []
        for h in hs:
            s = f(h)
            line = s.B_at(np.stack([0 * y, y, 0 * y], -1), mirror=("x-", "y-"))[:, 0]
            q = P * [0.4, 1.0, 0.8] if f is swing else P
            R.append((h, s.B_at(q, mirror=("x-", "y-")), 1e3 * float(np.interp(0.0, y, line)), 1e3 * float(np.trapezoid(line, y))))
            print(f"  h {1e3 * h:4.2f} mm: B in the middle {R[-1][2]:8.3f} mT, int B dy {R[-1][3]:8.4f} mT m, the magnet's scale {s.prob.magnet_scale[0]:.4f}   ({s.grid.n_nodes} nodes, {s.cpu:.1f} s)", flush=True)
        for h, B, b0, S in R[:-1]:
            e = np.linalg.norm(B - R[-1][1], axis=1) / abs(1e-3 * R[-1][2])
            print(f"    h {1e3 * h:4.2f} against {1e3 * R[-1][0]:.2f} mm, 400 points of the gap over its middle's field: r.m.s. {100 * np.sqrt(np.mean(e ** 2)):.2f} %, worst {100 * e.max():.2f} %", flush=True)


def iron_bar(a):
    print("(4) coil 562 14 at 1 A, an iron bar 4 x 4 x 15 cm in it: B (mT) on the axis 10, 20, 50 mm before the bar's end, with and without it")
    w, m = ic.ld_winding("562_14"), ic.ld_material()
    c = ms.Winding(2, (0, 0), (-.035, .035), (w["p"], w["p"]), w["t"], w["turns"], shape="wound")
    for h, e in ((5e-3, 2.5e-3), (5e-3, 1.25e-3), (3.3e-3, 1.25e-3)):
        x, z = half([.02, w["p"], w["p"] + w["t"]], h, .6, 1.15, (.02, e)), half([.035, .075], h, .7, 1.15, (.075, e))
        r = [ms.Magnetostatics(ms.Grid(x, x, z), iron=i, sources=[c], boundary=QUARTER, symmetry=4).solve([1.0]).B_at([[0, 0, .075 + d] for d in (.01, .02, .05)])[:, 2]
             for i in ([], [(ms.Box(-.02, .02, -.02, .02, -.075, .075), ms.LangevinCurve(m.kappa, m.a, m.Js))])]
        print(f"  h {1e3 * h:g} mm, the bar's edges {1e3 * e:g} mm: without " + " ".join(f"{1e3 * v:.4f}" for v in r[0]) + "; with " + " ".join(f"{1e3 * v:.3f}" for v in r[1])
              + "; ratio " + " ".join(f"{v:.2f}" for v in r[1] / r[0]), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--part", type=int, nargs="*", default=[1, 2, 3, 4])
    a = ap.parse_args()
    for k in a.part:
        (bar, lone, gaps, iron_bar)[k - 1](a)


if __name__ == "__main__":
    main()
