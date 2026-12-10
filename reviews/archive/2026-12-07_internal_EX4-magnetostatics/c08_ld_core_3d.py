# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c08: LD's U-core in the module, reproduced and stressed (to set beside c07's 2-D second method).

(1) 562 15 alone on the closed core, linear mu_r = 2500: L_3D / L_1D (L_1D = N^2 mu A / l_e, l_e = 0.48 m) at 5, 3.33,
    2.5 mm: the geometric part of the «9-25 % more flux»;
(2) 562 14 -> 562 14, yoke on: the short-circuit inductance L_sc = L11 - M^2/L22 (= L_sigma1 + a^2 L_sigma2 exactly
    for the T-equivalent) and k, linear mu_r 2500 and LD's curve (incremental at N I = 20 A), at 5, 3.33, 2.5 mm;
(3) its sensitivity to the assumptions: the winding 6.3 cm long (the length at which 562 15's air inductance would
    match the printed 36 mH, the notes' §4.2) and fill 0.5, at 3.33 mm, linear;
(4) yoke off, 562 13 -> 562 13: k and L11 at 5, 3.33, 2.5 mm, and the box bracket (Dirichlet / Neumann) at 5 mm;
    yoke off the field is mostly in air, so the box matters more than for the closed core.
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_field_problem, ld_winding  # noqa: E402

MU0 = refs.MU0
hs = [0.005, 0.0033333333] + ([] if args.quick else [0.0025])


def lsc(L):
    return L[0, 0] - L[0, 1] ** 2 / L[1, 1], abs(L[0, 1]) / np.sqrt(L[0, 0] * L[1, 1])


print("== (1) 562 15 alone, closed core, linear mu_r 2500: L_3D / L_1D")
L1d = 1000 ** 2 * MU0 * 2500 * 0.04 * 0.04 / 0.48
for h in hs:
    t0 = time.time()
    p = ld_field_problem([ld_winding("562_15")], h=h, material=ms.Linear(2500.0))
    L = p.solve([1.0]).psi[0]
    print("h %.2f mm: nodes %7d  L_3D %.4f H  L_1D %.4f H  ratio %.4f  (%.1f s)" % (h * 1e3, p.grid.n_nodes, L, L1d,
                                                                                  L / L1d, time.time() - t0))

print("\n== (2) 562 14 -> 562 14, yoke on")
for label, mat, I in (("linear 2500", ms.Linear(2500.0), 1.0), ("LD curve, incr. at NI 20 A", None, 0.04)):
    for h in hs:
        t0 = time.time()
        p = ld_field_problem([ld_winding("562_14"), ld_winding("562_14", leg="right")], h=h, material=mat)
        s = p.solve([I, 0.0])
        L, _ = s.inductance("incremental")
        a, k = lsc(L)
        lk = ms.leakage(L, (500, 500))
        print("%-27s h %.2f mm: L11 %.4f H  M %+.4f H  k %.4f  L_sc %.2f mH  (Ls1 %.2f, Ls2 %.2f)  %.1f s" % (
            label, h * 1e3, L[0, 0], L[0, 1], k, a * 1e3, lk["Ls1"] * 1e3, lk["Ls2"] * 1e3, time.time() - t0))

print("\n== (3) sensitivity of L_sc (562 14 -> 14, linear 2500, 3.33 mm)")
for kw in ({}, {"length": 0.063}, {"fill": 0.5}, {"length": 0.063, "fill": 0.5}):
    p = ld_field_problem([ld_winding("562_14", **kw), ld_winding("562_14", leg="right", **kw)], h=0.0033333333,
                         material=ms.Linear(2500.0))
    L, _ = p.solve([1.0, 0.0]).inductance()
    a, k = lsc(L)
    print("%-32s L_sc %.2f mH  k %.4f" % (kw or "assumed (7 cm, fill 0.6)", a * 1e3, k))

print("\n== (4) 562 13 -> 562 13, yoke off (LD curve, incremental at N I = 20 A)")
for h in hs:
    t0 = time.time()
    p = ld_field_problem([ld_winding("562_13"), ld_winding("562_13", leg="right")], h=h, yoke=False)
    s = p.solve([0.08, 0.0])
    L, _ = s.inductance("incremental")
    a, k = lsc(L)
    print("h %.2f mm: L11 %.3f mH  M %+.3f mH  k %.4f  (%.1f s)" % (h * 1e3, L[0, 0] * 1e3, L[0, 1] * 1e3, k,
                                                                   time.time() - t0))
for bc in ("dirichlet", "neumann"):
    p = ld_field_problem([ld_winding("562_13"), ld_winding("562_13", leg="right")], h=0.005, yoke=False, boundary=bc)
    L, _ = p.solve([0.08, 0.0]).inductance("incremental")
    a, k = lsc(L)
    print("box %-9s (5 mm): L11 %.4f mH  M %+.4f mH  k %.5f" % (bc, L[0, 0] * 1e3, L[0, 1] * 1e3, k))
