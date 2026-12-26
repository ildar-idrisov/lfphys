# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""How far the pull of the gapped U-core (S29, AB3 design) depends on the 3-D grid. The field at the pole faces' edges is
singular; a grid of 5 mm beside a gap of 1-5 mm does not resolve it. The same problem as iron_core.ld_field_problem
(U-core 562 11, coil 562 14) with the grid refined across the gap and, across the poles, at their edges. Second method,
free of the grid: two flush faces of area A and perimeter P at a magnetomotive force U pull with
(mu0 U^2 A/2 g^2)(1 + P g/(pi A)): the plane term, and the fringe between two flush sides, whose permeance per length
grows as (1/pi) ln(h/g) (the field between them is U/(pi r)); U is read as B g/mu0 at the middle of each pole. It leaves
out the corners (order g^2/A)."""
import argparse
import math

import numpy as np

from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic
from s29_electromagnet import A, circuit, stress

MU0 = ms.MU0


def problem(gap, h, edge=None, layer=None, growth=1.3):
    """The gapped U-core; ``edge``: the spacing at the poles' edges (x and z), ``layer``: across the gap."""
    w = ic.ld_winding("562_14", "left")
    m = ic.ld_material()
    mat = ms.LangevinCurve(m.kappa, m.a, m.Js)
    zc, W, H, l, p, t = .02, .15, .13, .04, w["p"], w["t"]
    xs = [0, l, W - l, W, l / 2 - p, l / 2 + p, l / 2 - p - t, l / 2 + p + t]
    zs = [zc, 2 * zc, zc + p, zc + p + t]
    ys = [0, l, H, H + gap, H + gap + l, *w["span"]]
    e = [] if edge is None else [((x, x), edge) for x in (0, l, W - l, W)]
    ez = [] if edge is None else [((2 * zc, 2 * zc), edge), ((0, 0), edge)]
    ey = [((H, H + gap), layer or min(h, gap / 2))]
    gx = ms.axis(xs, h, min(xs) - .6, max(xs) + .6, growth, refine=e)
    gy = ms.axis(ys, h, min(ys) - .6, max(ys) + .6, growth, refine=ey)
    gz = ms.axis(zs + [2 * zc - max(zs)], h, zc - .6, max(zs) + .6, growth, refine=ez)
    gz = gz[gz >= zc - 1e-12]
    win = ms.Winding(1, (l / 2, zc), tuple(w["span"]), (p, p), t, w["turns"], shape="wound")
    b = {f: "dirichlet" for f in ("x-", "x+", "y-", "y+", "z-", "z+")}
    b["z-"] = "neumann"
    return ms.Magnetostatics(ms.Grid(gx, gy, gz), iron=[(q, mat) for q in ms.u_core(W, H, l, l, True, gap)],
                             sources=[win], boundary=b, symmetry=2.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--current", type=float, default=1.0, help="the coil's current, A")
    ap.add_argument("--h", type=float, default=0.005, help="the spacing in the parts away from the poles' edges, m")
    a = ap.parse_args()
    I = a.current
    P = 0.16
    n = None
    for gap, levels in ((2e-3, (n, 1, 2, 4)), (5e-3, (n, 1, 2)), (1e-3, (n, 1, 2)), (0.5e-3, (n, 1))):
        c = circuit(np.linspace(0, 500 * I, 60), gap)[-1][1]
        F0 = c * c * A / MU0
        print(f"gap {1e3 * gap:g} mm, {I:g} A; the circuit without fringing {F0:.3f} N, times 1 + P g/(pi A) = {1 + P * gap / (math.pi * A):.4f}: {F0 * (1 + P * gap / (math.pi * A)):.3f} N", flush=True)
        h = a.h
        for q in levels:
            edge, layer = (None, None) if q is None else (gap / q, gap / 2 if q == 1 else gap / 4)
            s = problem(gap, h, edge, layer).solve([I])
            g = s.grid
            F = stress(s, .13 + gap / 2)
            j = int(np.argmin(np.abs(g.yc - .13 - gap / 2)))
            Bc = s.cell_B()[:, j, 0, 1]
            U = [abs(np.interp(x, g.xc, Bc)) for x in (.02, .13)]
            Fc = sum(u * u for u in U) * A / 2 / MU0 * (1 + P * gap / (math.pi * A))
            print(f"  h {1e3 * h:3.1f} mm, edges {'-' if edge is None else format(1e3 * edge, '.3f')}, across the gap {1e3 * (layer or gap / 2):.3f} mm: stress {F:9.3f} N; "
                  f"mid-pole B {U[0]:.4f} / {U[1]:.4f} T -> closed form {Fc:9.3f} N; ratio {F / Fc:.4f}   ({g.n_nodes} nodes, {s.cpu:.0f} s)", flush=True)
        e = 0.1 * gap
        if gap == 2e-3:
            W = [problem(gap + d, h, gap, gap / 2).solve([I]).Wco for d in (e, -e)]
            print(f"  -dW'/dgap, edges {1e3 * gap:g} mm: {(W[1] - W[0]) / (2 * e):.3f} N", flush=True)


if __name__ == "__main__":
    main()
