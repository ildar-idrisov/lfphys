# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c10: what the tests do not check.

(1) The solver's mutual inductance (the off-diagonal entry every leakage result rests on) is never compared with a
    closed form in the tests. Here: two coaxial windings of sharp-cornered square turns in air (562 14's section,
    shape "rect"), the second 1.5 cm above the first on the same leg's axis, M at 5, 3.33, 2.5 mm against Neumann's
    formula integrated over both windings (offsets and axial positions by Gauss-Legendre, 10 points per dimension and
    per coil: the integrand is smooth because the windings do not overlap).
(2) The gapped-frame test is qualitative (L/L_c > 1, decreasing with g). A textbook fringing factor for a gap g in a
    limb of side sqrt(A) inside a winding of length G, F = 1 + g/sqrt(A) ln(2G/g) (McLyman, Transformer and Inductor
    Design Handbook; quoted from memory, a rough estimate), against the module's measured ratios 1.700, 1.284, 1.178
    (docstring). Only a check of size; the frame also has the winding's own air flux.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_winding  # noqa: E402

c = ld_winding("562_14", shape="rect")
p, t = c["p"], c["t"]
s1 = c["span"]
s2 = (s1[1] + 0.015, s1[1] + 0.015 + 0.07)
N = 500
n = 10
x, w = np.polynomial.legendre.leggauss(n)


def gl(a, b):
    return a + (b - a) * 0.5 * (x + 1), (b - a) * 0.5 * w


d1, wd1 = gl(0, t)
za, wza = gl(*s1)
zb, wzb = gl(*s2)
tot = 0.0
for di, wi in zip(d1, wd1):
    for dj, wj in zip(d1, wd1):
        for zi, wzi in zip(za, wza):
            u = np.abs(zb - zi)
            m = np.array([refs.sq_M(p + di, p + dj, uu) for uu in u])
            tot += wi * wj * wzi * float(np.sum(wzb * m))
Mneu = N * N / (t * 0.07) ** 2 * tot
print("Neumann M (two 562 14 sections, 1.5 cm apart, coaxial): %.6f mH" % (Mneu * 1e3))
for h in [0.005, 0.0033333333] + ([] if args.quick else [0.0025]):
    t0 = time.time()
    coils = [dict(c, span=s1), dict(c, span=s2, name="upper")]
    prob = ms.u_core_problem(coils, None, h)
    L, _ = prob.solve([1.0, 0.0]).inductance()
    print("h %.2f mm: nodes %7d  M %.6f mH  M/Neumann - 1 = %+.5f  (%.1f s)" % (h * 1e3, prob.grid.n_nodes,
                                                                                L[0, 1] * 1e3, L[0, 1] / Mneu - 1,
                                                                                time.time() - t0))

print("\n== (2) gapped frame: rough fringing factor against the module's L/L_c")
for g, mod in ((4e-3, 1.700), (1e-3, 1.284), (0.5e-3, 1.178)):
    F = 1 + g / 0.02 * math.log(2 * 0.05 / g)
    print("g %.1f mm: McLyman F %.3f   module L/L_c %.3f   ratio %.3f" % (g * 1e3, F, mod, mod / F))
