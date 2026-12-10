# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c05: the identities the tests pin, and how much of their margin survives rounding changes (CI on another CPU).

The module's fixture ``ld_pair`` (562 14 + 562 15 on the U-core with yoke, LD's curve, 1 cm cells, I = 0.1, -0.03 A):
(1) W + W' = Psi.I: the module defines W = Psi.I - W', so the test of it cannot fail; c01 (d) checks W directly;
(2) test_incremental_inductance_against_differences (rtol 1e-8 at dI = 1e-5 I, both solves started from the solution):
    the same with independent starts (phi0 = None), with other dI, and with the default tol;
(3) Psi's sensitivity to the Newton tolerance (default tol 1e-8 against 1e-12);
(4) a one-ulp change of the currents and a different BLAS thread count: the change of Psi, of the Newton step count,
    of the CG iteration count (the tests pin len(history) <= 12 and orderings of grid sequences).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_field_problem, ld_winding  # noqa: E402

p = ld_field_problem([ld_winding("562_14"), ld_winding("562_15", leg="right")], h=0.01, ext=0.3)
I = np.array([0.1, -0.03])
s = p.solve(I, tol=1e-10)
print("(1) W + W' - Psi.I = %.3e (W is defined as Psi.I - W')" % (s.W + s.Wco - float(s.psi @ I)))

Li, _ = s.inductance("incremental")
print("(2) incremental matrix (H):", Li.ravel())
for label, rel, tol, start in (("test as written", 1e-5, 1e-12, "sol"), ("independent starts", 1e-5, 1e-12, None),
                               ("independent, dI 1e-4", 1e-4, 1e-12, None), ("independent, dI 1e-3", 1e-3, 1e-12, None),
                               ("default tol, from sol", 1e-5, 1e-8, "sol"), ("default tol, independent", 1e-5, 1e-8,
                                                                               None)):
    errs = []
    for l in range(2):
        d = np.zeros(2)
        d[l] = rel * abs(I[l])
        phi0 = s.phi if start == "sol" else None
        a = p.solve(I + d, tol=tol, phi0=phi0)
        b = p.solve(I - d, tol=tol, phi0=phi0)
        fd = (a.psi - b.psi) / (2 * d[l])
        errs.append(np.max(np.abs(fd / Li[:, l] - 1)))
    print("    %-26s max rel err %.2e  (test tolerance 1e-8)" % (label, max(errs)))

s8 = p.solve(I)
s12 = p.solve(I, tol=1e-12)
print("(3) Psi(tol 1e-8)/Psi(tol 1e-12) - 1 = %s; Newton steps %d / %d" % (s8.psi / s12.psi - 1, len(s8.history),
                                                                        len(s12.history)))
I2 = I * (1 + 2.0 ** -52)
su = p.solve(I2, tol=1e-10)
print("(4) one ulp in I: Psi change %s, steps %d -> %d, CG %d -> %d" % (su.psi / s.psi - 1, len(s.history),
                                                                       len(su.history), s.cg_iterations,
                                                                       su.cg_iterations))
try:
    from threadpoolctl import threadpool_limits
    with threadpool_limits(1):
        s1 = p.solve(I, tol=1e-10)
    print("    BLAS 1 thread: Psi change %s, steps %d, CG %d" % (s1.psi / s.psi - 1, len(s1.history),
                                                                   s1.cg_iterations))
except ImportError:
    print("    threadpoolctl not in the image: thread count not varied")
