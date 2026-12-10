# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c06: the graded far grid and the box.

``axis`` grows the spacing as s = h + (growth - 1) dist away from the parts: far from them the cells' size does not
depend on h, so refining h does not refine the far field. c02 found the circular sheet's error stalling at -0.3 %
between a/15 and a/20. Here:
(1) the circular sheet (a = 1, l = 2, box +-20) at a/10 and a/20 with growth 1.3, 1.15, 1.08: the floor's size;
(2) LD's 562 15 (shape wound, the module's LD case) at 3.33 and 2.5 mm with growth 1.3 and 1.15: how much of the
    Richardson value 33.60 mH is the far grid;
(3) the box bracket's weights: for a cube the module uses (L_D + 2 L_N)/3, the sphere's images (+2 delta, -delta).
    The ratio c_D/c_N = (L_D(small) - L_D(large)) / (L_N(large) - L_N(small)) for the same coil, boxes 0.3, 0.6,
    1.2 m beyond it, at 5 mm cells, growth 1.3.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_winding  # noqa: E402

a, ell = 1.0, 2.0
Lref = refs.sheet_solenoid_L(a, ell)
print("== (1) circular sheet: L/L_Lorenz - 1")
for h in (0.1, 0.05):
    for gr in (1.3, 1.15, 1.08):
        t0 = time.time()
        axs = [ms.axis([-a, 0, a], h, -20, 20, gr), ms.axis([-a, 0, a], h, -20, 20, gr),
               ms.axis([-ell / 2, 0, ell / 2], h, -20, 20, gr)]
        nn = axs[0].size * axs[1].size * axs[2].size
        if nn > 1_500_000:
            print("h a/%g growth %.2f: %d nodes, skipped (memory)" % (1 / h, gr, nn))
            continue
        g = ms.Grid(*axs)
        w = ms.Winding(2, (0, 0), (-ell / 2, ell / 2), (a, a), 0.0, 1.0, shape="circle")
        L = ms.Magnetostatics(g, sources=[w]).solve([1.0]).psi[0]
        print("h a/%g growth %.2f: nodes %7d  %+.5f  (%.1f s)" % (1 / h, gr, g.n_nodes, L / Lref - 1, time.time() - t0))

print("\n== (2) LD 562 15, wound shape, alone, Dirichlet box 0.6 m")
c = ld_winding("562_15")
for h in (0.0033333333, 0.0025):
    for gr in (1.3, 1.15):
        t0 = time.time()
        p = ms.u_core_problem([c], None, h, growth=gr)
        L = p.solve([1.0]).psi[0]
        print("h %.3f mm growth %.2f: nodes %7d  L %.5f mH  (%.1f s)" % (h * 1e3, gr, p.grid.n_nodes, L * 1e3,
                                                                          time.time() - t0))

print("\n== (3) box weights (5 mm cells, growth 1.3)")
res = {}
for ext in (0.3, 0.6, 1.2):
    for bc in ("dirichlet", "neumann"):
        res[(ext, bc)] = ms.u_core_problem([c], None, 0.005, ext=ext, boundary=bc).solve([1.0]).psi[0]
    print("ext %.1f: L_D %.6f mH  L_N %.6f mH  (L_D+2L_N)/3 %.6f mH" % (
        ext, res[(ext, "dirichlet")] * 1e3, res[(ext, "neumann")] * 1e3,
        (res[(ext, "dirichlet")] + 2 * res[(ext, "neumann")]) / 3 * 1e3))
for e0, e1 in ((0.3, 0.6), (0.3, 1.2), (0.6, 1.2)):
    cD = res[(e0, "dirichlet")] - res[(e1, "dirichlet")]
    cN = res[(e1, "neumann")] - res[(e0, "neumann")]
    print("ext %.1f -> %.1f: c_D/c_N = %.3f (sphere: 2)" % (e0, e1, cD / cN))
