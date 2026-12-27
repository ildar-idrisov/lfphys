# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""How far the pull and the flux linkage of a gapped U-core depend on the 3-D grid (AB3, step E-MAG-B; the numbers of
``u_core_problem``'s docstring). LD's core 562 11 with the yoke lifted by a gap, coil 562 14 at 1 A, on three kinds of grid: the default
one (``h`` everywhere), the pole faces' edges refined (``h_edge``), everything finer. Second methods, free of the edge: (a) two flush
faces of area A and perimeter P at a magnetomotive force U pull with (mu0 U^2 A/2 g^2)(1 + P g/(pi A)), U read at each pole's middle (the
corners, of order g^2/A, are left out: good to a per cent below 2 mm, not at 5 mm); (b) the coenergy's difference between two gaps."""
import argparse
import math

from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic

A, P = 0.0016, 0.16


def run(gap, h, edge=None, layer=None, I=1.0):
    p = ic.ld_field_problem([ic.ld_winding("562_14")], h=h, gap=gap, h_edge=edge, h_gap=layer)
    s = p.solve([I])
    F = [s.pull(1, 0.13 + q * gap) for q in (0.5, 0.05)]
    U = [abs(s.B_at([x, 0.13 + gap / 2, 0.02])[1]) for x in (0.02, 0.13)]
    Fc = sum(u * u for u in U) * A / 2 / ms.MU0 * (1 + P * gap / (math.pi * A))
    return p.grid.n_nodes, F, Fc, 1e3 * float(s.psi[0]), s.Wco, s.cpu


#: the spacings of the convergence study by gap (mm): (at the poles' edges, across the gap), halved together where the memory allows
STUDY = {5.0: ((2.5, 2.5), (1.25, 1.25), (0.625, 0.625)), 2.0: ((1.0, 1.0), (0.5, 0.5), (0.25, 0.25)), 1.0: ((0.5, 0.5), (0.25, 0.25), (0.125, 0.125)),
         0.5: ((0.5, 0.25), (0.25, 0.25), (0.125, 0.125)), 0.1: ((0.5, 0.05), (0.25, 0.05), (0.125, 0.05))}


def edges(gaps):
    """The pull at 1 A against the spacing at the poles' edges. A 90 degree edge of iron leaves a field like r^(-1/3), so the energy's
    error falls like the 4/3 power of the spacing: the limit from the last two grids with that order, and the order that three show."""
    for g in gaps:
        F = []
        for e, layer in STUDY[g]:
            n, f, Fc, *_ = run(1e-3 * g, 5e-3, 1e-3 * e, 1e-3 * layer)
            F.append(f[0])
            print(f"gap {g:g} mm, 1 A, edges {e:g} mm, across the gap {layer:g} mm: pull {f[0]:.4f} N, closed form {Fc:.4f} N ({n} nodes)", flush=True)
        lim = F[2] - (F[1] - F[2]) / (2 ** (4 / 3) - 1)
        r = (F[0] - F[1]) / (F[1] - F[2])
        print(f"  order seen {math.log2(r) if r > 0 else math.nan:.2f}; limit {lim:.4f} N, {lim / Fc:.4f} of the closed form; the three grids "
              + ", ".join(f"{100 * (f / lim - 1):+.2f}" for f in F) + " % off", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gap", type=float, nargs="*", default=[0.5, 1.0, 2.0, 5.0], help="gaps, mm")
    ap.add_argument("--fine", action="store_true", help="also h 2.5 mm with refined edges (minutes, 2 GB)")
    ap.add_argument("--edges", action="store_true", help="only the pull against the edges' spacing (STUDY), with its limit")
    a = ap.parse_args()
    if a.edges:
        return edges(a.gap)
    for g in a.gap:
        gap = 1e-3 * g
        e = 0.5e-3 if g <= 1 else 1e-3 if g <= 2 else 2.5e-3
        rows = [("h 5 mm", 5e-3, None), ("h 2.5 mm (the default)", 2.5e-3, None), (f"h 5 mm, edges {1e3 * e:g} mm", 5e-3, e)]
        rows += [(f"h 2.5 mm, edges {1e3 * e:g} mm", 2.5e-3, e)] if a.fine else []
        print(f"gap {g:g} mm, 1 A", flush=True)
        for name, h, edge in rows:
            n, F, Fc, psi, W, cpu = run(gap, h, edge)
            print(f"  {name:28s} pull {F[0]:9.4f} N ({F[1]:9.4f} N in the layer at the pole), closed form {Fc:9.4f} N, ratio {F[0] / Fc:.4f}; "
                  f"flux linkage {psi:.3f} mWb   ({n} nodes, {cpu:.0f} s)", flush=True)
        d = 0.05 * gap
        for name, h, edge in rows[1:3]:
            W = [run(gap + s * d, h, edge)[4] for s in (1, -1)]
            print(f"  -dW'/dgap, {name}: {(W[1] - W[0]) / (2 * d):.4f} N", flush=True)


if __name__ == "__main__":
    main()
