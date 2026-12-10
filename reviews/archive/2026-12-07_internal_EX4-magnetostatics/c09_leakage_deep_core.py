# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c09: the module's leakage against my 2-D field (c07) where 2-D is exact: a deep core.

c07's Rogowski sum of two 2-D sections gives L_sc = 88 mH for 562 14 -> 562 14 on the yoked core, the module 126 mH.
To separate the solver from the 3-D geometry: the same U-core and coils, but the core D deep (z) and the coils'
bores stretched with it (half-sides p across x, q = D/2 + (p - 2 cm) along z, sharp-cornered «rect» turns), at
D = 0.2, 0.4 and 0.6 m. In the core's mid-section the field is then the 2-D field of c07 (1); the growth of L_sc
with D is then dL_sc/dD = 2 W'_xy / I^2 (c07's W'_xy, per metre, covers both coils' window and outer sides; D
lengthens each of the four z-sides by dD, since 2q = D + const). Half model on the mid-plane, linear mu_r 2500, 5 mm cells.
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_winding  # noqa: E402

c = ld_winding("562_14")
p, t = c["p"], c["t"]
y0, y1 = c["span"]
mat = ms.Linear(2500.0)
W2D = 3.4863e-01          # c07 (2): J/m for 500 A-turns per coil, both coils, mu_r 2500, 2 mm cells, box 1 m (c07 (3): ~0.355 for an infinite box)
h = 0.005
out = []
for D in (0.2, 0.4) + (() if args.quick else (0.6,)):
    t0 = time.time()
    zc = D / 2
    q = zc + (p - 0.02)
    wins = []
    xs, ys, zs = [0.0, 0.04, 0.11, 0.15], [0.0, 0.04, 0.13, 0.17, y0, y1], [zc, D, zc + q, zc + q + t]
    for xc in (0.02, 0.13):
        xs += [xc - p, xc + p, xc - p - t, xc + p + t]
        wins.append(ms.Winding(1, (xc, zc), (y0, y1), (p, q), t, 500, shape="rect"))
    gx = ms.axis(xs, h, -0.4, 0.55)
    gy = ms.axis(ys, h, -0.4, 0.57)
    gz = ms.axis(zs + [zc - (max(zs) - zc)], h, zc - 0.4 - D, max(zs) + 0.4)
    gz = gz[gz >= zc - 1e-12]
    grid = ms.Grid(gx, gy, gz)
    iron = [(b, mat) for b in ms.u_core(0.15, 0.13, 0.04, D, True, 0.0)]
    bnd = {f: "dirichlet" for f in ms._FACES}
    bnd["z-"] = "neumann"
    prob = ms.Magnetostatics(grid, iron=iron, sources=wins, boundary=bnd, symmetry=2.0)
    L, _ = prob.solve([1.0, 0.0]).inductance()
    Lsc = L[0, 0] - L[0, 1] ** 2 / L[1, 1]
    out.append((D, Lsc))
    print("D %.2f m: nodes %7d  L11 %.4f H  M %+.4f H  L_sc %.2f mH  (%.1f s)" % (D, grid.n_nodes, L[0, 0], L[0, 1],
                                                                              Lsc * 1e3, time.time() - t0))
for (Da, La), (Db, Lb) in zip(out[:-1], out[1:]):
    print("slope dL_sc/dD between %.1f and %.1f m: %.4f H/m;  2-D (c07): 2 W'_xy / I^2 = %.4f H/m;  ratio %.4f" % (
        Da, Db, (Lb - La) / (Db - Da), 2 * W2D, (Lb - La) / (Db - Da) / (2 * W2D)))
