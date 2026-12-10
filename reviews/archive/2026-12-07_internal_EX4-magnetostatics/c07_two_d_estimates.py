# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c07: a second method for LD's U-core quantities: my own 2-D vector-potential finite differences (A_z, five-point,
reluctivity averaged over the two cells beside each link, A = 0 on a far box, sparse LU), no code shared with the
module.

(1) The frame's effective magnetic path (linear iron, the question behind «the 3-D model carries 9-25 % more flux
    than the 1-D circuit»): the U-core with yoke in its own plane (x across, y up), extruded through its 4 cm depth,
    one coil (562 15's bundles on the left leg) at mu_r = 500, 2500, 1e4: the leg's flux per ampere-turn against
    mu A / l_e with l_e = 0.48 m (the 1-D model's path). In 2-D the iron is exact in shape, so the ratio is the frame's
    own (no staircase, no third dimension).
(2) The short-circuit (leakage) inductance of 562 14 -> 562 14 with the yoke (N1 I1 = -N2 I2), Rogowski's way: the
    field energy per unit length of two 2-D cross-sections, each times the length of the turn's sides it represents:
    (a) the plane of the core (x, y), extruded: the sides of both coils parallel to z (the window side and the outer
    side), length 2(p + t/2) each; (b) the plane (y, z) through a leg's axis, extruded along x: the iron the strip
    z in [0, 4 cm] over the core's full height, the coil's sides parallel to x (front and back), length 2(p + t/2),
    for each coil. L_sc = 2 W / I1^2 against the module's L_sigma1 + a^2 L_sigma2 (the notes: 63.7 + 63.6 mH).
    The corners of the turns and the sides' ends are approximated (expected uncertainty ~20 %).
"""
import math
import os
import sys
import time

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.theories.models.iron_core import ld_winding  # noqa: E402

MU0 = refs.MU0


def solve2d(x0, x1, y0, y1, hh, iron, bundles, mur):
    """iron: list of rectangles (xa, xb, ya, yb); bundles: list of (xa, xb, ya, yb, current A·turns along +z).
    Returns (A at nodes (nx, ny), xs, ys, energy per unit length W' = 1/2 sum I_node A_node)."""
    xs = np.arange(x0, x1 + hh / 2, hh)
    ys = np.arange(y0, y1 + hh / 2, hh)
    nx, ny = xs.size, ys.size
    xc, yc = 0.5 * (xs[1:] + xs[:-1]), 0.5 * (ys[1:] + ys[:-1])
    X, Y = np.meshgrid(xc, yc, indexing="ij")
    nu = np.full(X.shape, 1 / MU0)
    for (xa, xb, ya, yb) in iron:
        nu[(X > xa) & (X < xb) & (Y > ya) & (Y < yb)] = 1 / (MU0 * mur)
    Jc = np.zeros(X.shape)
    for (xa, xb, ya, yb, cur) in bundles:
        m = (X > xa) & (X < xb) & (Y > ya) & (Y < yb)
        Jc[m] += cur / (m.sum() * hh * hh)           # exact total current per bundle
    # node currents: each cell's current split over its four corners
    In = np.zeros((nx, ny))
    q = Jc * hh * hh / 4
    In[:-1, :-1] += q; In[1:, :-1] += q; In[:-1, 1:] += q; In[1:, 1:] += q
    idx = np.arange(nx * ny).reshape(nx, ny)
    rows, cols, vals = [], [], []
    # x-links between (i, j) and (i+1, j): cells (i, j-1) and (i, j)
    nupad = np.pad(nu, ((0, 0), (1, 1)), constant_values=1 / MU0)
    cx = 0.5 * (nupad[:, :-1] + nupad[:, 1:])          # (nx-1, ny)
    nupad2 = np.pad(nu, ((1, 1), (0, 0)), constant_values=1 / MU0)
    cy = 0.5 * (nupad2[:-1, :] + nupad2[1:, :])        # (nx, ny-1)
    for (a, b, c) in ((idx[:-1, :], idx[1:, :], cx), (idx[:, :-1], idx[:, 1:], cy)):
        a, b, c = a.ravel(), b.ravel(), c.ravel()
        rows += [a, b, a, b]; cols += [a, b, b, a]; vals += [c, c, -c, -c]
    K = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nx * ny,) * 2)
    bnd = np.zeros((nx, ny), bool)
    bnd[0, :] = bnd[-1, :] = bnd[:, 0] = bnd[:, -1] = True
    free = ~bnd.ravel()
    A = np.zeros(nx * ny)
    A[free] = spsolve(K[free][:, free].tocsc(), In.ravel()[free])
    return A.reshape(nx, ny), xs, ys, 0.5 * float(In.ravel() @ A)


c14 = ld_winding("562_14")
c15 = ld_winding("562_15")
hh = 0.002 if args.quick else 0.001

print("== (1) effective path of the frame (2-D, extruded through the 4 cm depth)")
iron_xy = [(0, 0.04, 0, 0.17), (0.11, 0.15, 0, 0.17), (0, 0.15, 0, 0.04), (0, 0.15, 0.13, 0.17)]
p, t = c15["p"], c15["t"]
y0, y1 = c15["span"]
xc = 0.02
coil1 = [(xc + p, xc + p + t, y0, y1, +1.0), (xc - p - t, xc - p, y0, y1, -1.0)]
for mur in (500.0, 2500.0, 1e4):
    t0 = time.time()
    A, xs, ys, W = solve2d(-0.3, 0.45, -0.3, 0.47, hh, iron_xy, coil1, mur)
    j = int(np.argmin(np.abs(ys - 0.085)))
    i0, i1 = int(np.argmin(np.abs(xs - 0.0))), int(np.argmin(np.abs(xs - 0.04)))
    phi_leg = abs(A[i0, j] - A[i1, j]) * 0.04             # Wb per ampere-turn through the left leg's middle
    phi_1d = MU0 * mur * 0.04 * 0.04 / 0.48
    print("mu_r %6.0f: leg flux / (mu A / l_e) = %.4f  -> effective path %.4f m  (%.1f s)" % (
        mur, phi_leg / phi_1d, 0.48 * phi_1d / phi_leg, time.time() - t0))

print("\n== (2) short-circuit inductance of 562 14 -> 562 14, yoke on (N1 I1 = -N2 I2 = 500 A-turns per A)")
p, t = c14["p"], c14["t"]
y0, y1 = c14["span"]
side = 2 * (p + t / 2)
N = 500
xl, xr = 0.02, 0.13
both = [(xl + p, xl + p + t, y0, y1, +N), (xl - p - t, xl - p, y0, y1, -N),
        (xr - p - t, xr - p, y0, y1, -N), (xr + p, xr + p + t, y0, y1, +N)]
res = {}
M2 = 1.0                                          # the 2-D box's margin (m): the field of the outer sides is a 2-D
hh2 = 0.002                                       # dipole pair, whose energy converges only as 1/R^2 (see (3))
for mur in (2500.0, 1e5):
    A, xs, ys, Wxy = solve2d(-M2, 0.15 + M2, -M2, 0.17 + M2, hh2, iron_xy, both, mur)
    iron_yz = [(0.0, 0.04, 0.0, 0.17)]               # (z, y) strip: the leg and both bars at x = leg axis
    zc = 0.02
    front = [(zc + p, zc + p + t, y0, y1, +N), (zc - p - t, zc - p, y0, y1, -N)]
    A2, _, _, Wyz = solve2d(-M2, 0.04 + M2, -M2, 0.17 + M2, hh2, iron_yz, front, mur)
    Wtot = Wxy * side + 2 * Wyz * side
    res[mur] = 2 * Wtot
    print("2 mm cells, box %.1f m beyond the core; " % M2 + "mu_r %6.0f: W'_xy %.4e J/m (both coils), W'_yz %.4e J/m (one coil);  side %.4f m;  L_sc = %.2f mH "
          "(xy part %.2f, yz part %.2f)" % (mur, Wxy, Wyz, side, 2 * Wtot * 1e3, 2 * Wxy * side * 1e3,
                                             4 * Wyz * side * 1e3))
print("module's notes: L_sigma1 + L_sigma2 = 63.69 + 63.62 = 127.3 mH (562 14 -> 14, 2.5 mm)")
print("window-only Rogowski estimate (H = NI/h_w across the window, h_w = 9 cm, both coils' sides facing it):")
d = (xr - p - t) - (xl + p + t)
eff = d + 2 * t / 3
Lw = MU0 * N ** 2 * eff * side / 0.09
print("   gap between the coils %.4f m, effective width %.4f m: %.2f mH" % (d, eff, Lw * 1e3))

print("\n== (3) the xy section's energy per metre (562 14 -> 14, mu_r 2500): grid and box")
for hh3, m3 in ((0.002, 0.3), (0.0015, 0.3), (0.001, 0.3), (0.002, 0.8), (0.002, 1.0), (0.003, 1.5)):
    A, xs, ys, Wxy = solve2d(-m3, 0.15 + m3, -m3, 0.17 + m3, hh3, iron_xy, both, 2500.0)
    print("cell %.1f mm, box %.1f m beyond the core: W'_xy %.5e J/m" % (hh3 * 1e3, m3, Wxy))
