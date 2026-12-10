# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c11: the other half of c09: the coils' front and back sides (parallel to x) against c07's (y, z) section.

The U-core's legs made W wide along x (the window between them kept 7 cm, the bars spanning the whole width, depth
4 cm), the coils' bores stretched with them (half-sides W/2 + (p - 2 cm) along x, p along z, «rect» turns), W = 0.12,
0.24, 0.36 m, linear mu_r 2500, 5 mm cells, half model. Each coil's two x-sides then grow by dW each, and in the legs'
middle the field is c07's (y, z) field, so dL_sc/dW = 2 x 2 W'_yz / I^2 with W'_yz the energy per metre of one coil's
front and back sides (c07 (2), box 1 m: 2.2446e-01 J/m at 500 A-turns). Together with c09 this splits the module's
L_sc = 126 mH into its 2-D parts and the 3-D remainder (corners and the sides' ends).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_winding  # noqa: E402

c = ld_winding("562_14")
p, t = c["p"], c["t"]
y0, y1 = c["span"]
mat = ms.Linear(2500.0)
WYZ = 2.2446e-01
h, D, zc = 0.005, 0.04, 0.02
out = []
for Wl in (0.12, 0.24) + (() if args.quick else (0.36,)):
    t0 = time.time()
    width = 2 * Wl + 0.07
    px = Wl / 2 + (p - 0.02)
    xs, ys, zs = [0.0, Wl, Wl + 0.07, width], [0.0, 0.04, 0.13, 0.17, y0, y1], [zc, D, zc + p, zc + p + t]
    wins = []
    for xc in (Wl / 2, width - Wl / 2):
        xs += [xc - px, xc + px, xc - px - t, xc + px + t]
        wins.append(ms.Winding(1, (xc, zc), (y0, y1), (px, p), t, 500, shape="rect"))
    gx = ms.axis(xs, h, min(xs) - 0.4, max(xs) + 0.4)
    gy = ms.axis(ys, h, -0.4, 0.57)
    gz = ms.axis(zs + [zc - (max(zs) - zc)], h, zc - 0.4, max(zs) + 0.4)
    gz = gz[gz >= zc - 1e-12]
    grid = ms.Grid(gx, gy, gz)
    iron = [(ms.Box(0, Wl, 0, 0.17, 0, D), mat), (ms.Box(width - Wl, width, 0, 0.17, 0, D), mat),
            (ms.Box(0, width, 0, 0.04, 0, D), mat), (ms.Box(0, width, 0.13, 0.17, 0, D), mat)]
    bnd = {f: "dirichlet" for f in ms._FACES}
    bnd["z-"] = "neumann"
    prob = ms.Magnetostatics(grid, iron=iron, sources=wins, boundary=bnd, symmetry=2.0)
    L, _ = prob.solve([1.0, 0.0]).inductance()
    Lsc = L[0, 0] - L[0, 1] ** 2 / L[1, 1]
    out.append((Wl, Lsc))
    print("W %.2f m: nodes %7d  L_sc %.2f mH  (%.1f s)" % (Wl, grid.n_nodes, Lsc * 1e3, time.time() - t0))
for (a, La), (b, Lb) in zip(out[:-1], out[1:]):
    print("slope dL_sc/dW %.2f-%.2f m: %.4f H/m;  2-D (c07): 4 W'_yz / I^2 = %.4f H/m;  ratio %.4f" % (
        a, b, (Lb - La) / (b - a), 4 * WYZ, (Lb - La) / (b - a) / (4 * WYZ)))
