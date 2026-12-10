# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-E4b, r02: N1 (the graded far grid's floor) and V1 (the mutual inductance against Neumann).

(1) LD's 562 15 alone in air, sharp-cornered square turns (rect, against ``square_coil``: Neumann's formula, split at
    the kink) and the wound shape: Richardson (p = 2) from 5 and 3.33 mm cells with the far grid graded by 1.3 (the
    default), 1.15 and 1.08 per cell: what Richardson leaves is the far grid's floor.
(2) The circular current sheet (a = 1, l = 2, box +-20 a) at a/5 and a/10 with growth 1.3 and 1.15 (test values).
(3) Two coaxial windings of 562 14's section in air, 1.5 cm apart: the solver's M and L11 against ``square_mutual``
    and ``square_coil`` at 5 and 3.33 mm (growth 1.3) and 5 mm (growth 1.15).
"""
import argparse
import sys
import time

argparse.ArgumentParser(description=__doc__).parse_args()
sys.path.insert(0, "/lf/lfphys/tests")
from lfphys.core.em import magnetostatics as ms  # noqa: E402
import test_magnetostatics as tm  # noqa: E402

H = (0.005, 0.0033333333)


def rich(L0, L1):
    return L1 + (L1 - L0) * H[1] ** 2 / (H[0] ** 2 - H[1] ** 2)


print("== (1) 562 15 alone: Richardson(5, 3.33 mm) by the far grid's growth")
for shape in ("rect", "wound"):
    c = tm._ld_coil(shape=shape)
    neu = ms.square_coil(c["p"], c["t"], 0.07, 1000, n=12) if shape == "rect" else None
    if neu:
        print("Neumann (square_coil, n = 12): %.7f mH" % (neu * 1e3))
    for growth in (1.3, 1.15, 1.08):
        t0 = time.time()
        L = [ms.u_core_problem([c], None, h, growth=growth).solve([1.0]).psi[0] for h in H]
        R = rich(*L)
        print("%-5s growth %.2f: L %.5f / %.5f mH  Richardson %.5f mH%s  (%.1f s)" % (
            shape, growth, L[0] * 1e3, L[1] * 1e3, R * 1e3, ("  vs Neumann %+.2e" % (R / neu - 1)) if neu else "",
            time.time() - t0), flush=True)

print("\n== (2) circular current sheet against Lorenz")
ref = ms.lorenz_solenoid(1.0, 2.0, 1.0)
for h, growth in ((0.2, 1.3), (0.1, 1.3), (0.1, 1.15)):
    g = ms.Grid(ms.axis([-1, 0, 1], h, -20, 20, growth), ms.axis([-1, 0, 1], h, -20, 20, growth),
                ms.axis([-1, 0, 1], h, -20, 20, growth))
    w = ms.Winding(2, (0, 0), (-1, 1), (1, 1), 0.0, 1.0, shape="circle")
    print("a/%d growth %.2f: nodes %7d  L/L_Lorenz - 1 = %+.5f" % (round(1 / h), growth, g.n_nodes,
                                                                    ms.Magnetostatics(g, sources=[w]).solve([1.0]).psi[0] / ref - 1), flush=True)

print("\n== (3) coaxial windings (562 14's section, 1.5 cm apart) against Neumann")
c = tm._ld_coil("562_14", shape="rect")
s1 = c["span"]
s2 = (s1[1] + 0.015, s1[1] + 0.085)
for n in (6, 8, 10):
    print("square_mutual n = %2d: %.9f mH" % (n, ms.square_mutual(c["p"], c["t"], s1, 500, c["p"], c["t"], s2, 500,
                                                                  n=n) * 1e3))
Mn = ms.square_mutual(c["p"], c["t"], s1, 500, c["p"], c["t"], s2, 500, n=10)
Ln = ms.square_coil(c["p"], c["t"], 0.07, 500, n=10)
for h, growth in ((0.005, 1.3), (0.0033333333, 1.3), (0.005, 1.15)):
    t0 = time.time()
    p = ms.u_core_problem([dict(c, span=s1), dict(c, span=s2, name="upper")], None, h, growth=growth)
    L, asym = p.solve([1.0, 0.0]).inductance()
    print("h %.2f mm growth %.2f nodes %6d: M %.6f mH (%+.2e)  L11 %.5f mH (%+.2e)  asym %.1e  %.1f s" % (
        h * 1e3, growth, p.grid.n_nodes, L[0, 1] * 1e3, L[0, 1] / Mn - 1, L[0, 0] * 1e3, L[0, 0] / Ln - 1, asym,
        time.time() - t0), flush=True)
