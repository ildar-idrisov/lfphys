# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c02: air coils against the reviewer's own closed forms, with the convergence order measured on 3-4 grids.

(1) Circular current sheet a = 1, l = 2 (the module's test case) at a/5, a/10, a/15, a/20 against the double integral
    of Maxwell's formula (mpmath, refs.py), the observed orders between successive grids; the on-axis field B_z at the
    centre and at the end against the closed form.
(2) My Neumann formula for square loops against a brute-force double line integral (Gauss 200 per side).
(3) LD's 562 15 as a winding of sharp-cornered square turns (the module's test geometry, from ld_winding with
    shape="rect") at 5, 3.33, 2.5, 2 mm against my thick-winding Neumann integral (refs.square_winding_L, the log
    kink split), orders; the same for the module's shape "wound" (no closed form: its own convergence), and Wheeler's
    multilayer formula (equal-area circle) as a third, rough (~2 %) estimate.
"""
import math
import os
import sys
import time

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_winding  # noqa: E402


def orders(hs, vals, ref=None):
    out = []
    for i in range(len(vals) - 2 + (ref is not None)):
        if ref is not None:
            e0, e1 = vals[i] - ref, vals[i + 1] - ref
            out.append(math.log(abs(e0 / e1)) / math.log(hs[i] / hs[i + 1]))
        else:
            e0, e1 = vals[i] - vals[i + 1], vals[i + 1] - vals[i + 2]
            # three-grid order: (h0^p - h1^p)/(h1^p - h2^p) = e0/e1
            f = lambda pp: (hs[i] ** pp - hs[i + 1] ** pp) / (hs[i + 1] ** pp - hs[i + 2] ** pp) - e0 / e1
            try:
                out.append(brentq(f, 0.2, 6))
            except ValueError:
                out.append(float("nan"))
    return out


print("== (1) circular current sheet a = 1, l = 2")
a, ell = 1.0, 2.0
Lref = refs.sheet_solenoid_L(a, ell)
print("Maxwell double integral %.12e H   module lorenz_solenoid %.12e  rel %.1e" %
      (Lref, ms.lorenz_solenoid(a, ell, 1.0), ms.lorenz_solenoid(a, ell, 1.0) / Lref - 1))
hs = [0.2, 0.1, 1 / 15] + ([] if args.quick else [0.05])
Ls = []
for h in hs:
    t0 = time.time()
    g = ms.Grid(ms.axis([-a, 0, a], h, -20, 20), ms.axis([-a, 0, a], h, -20, 20),
                ms.axis([-ell / 2, 0, ell / 2], h, -20, 20))
    w = ms.Winding(2, (0, 0), (-ell / 2, ell / 2), (a, a), 0.0, 1.0, shape="circle")
    s = ms.Magnetostatics(g, sources=[w]).solve([1.0])
    Ls.append(s.psi[0])
    # on-axis H_z on the z-edges at x = y = 0
    i0 = int(np.argmin(np.abs(g.x))); j0 = int(np.argmin(np.abs(g.y)))
    zc = 0.5 * (g.z[1:] + g.z[:-1])
    hz = s.h[g.edge_z(i0, j0, np.arange(g.shape[2] - 1))] / np.diff(g.z) * ms.MU0
    k0 = int(np.argmin(np.abs(zc))); k1 = int(np.argmin(np.abs(zc - ell / 2)))
    print("h = a/%g: nodes %7d  L/Lref - 1 = %+.5f   B_z(0) %+.5f  B_z(end) %+.5f  (rel. to closed form)  %.1f s" % (
        1 / h, g.n_nodes, Ls[-1] / Lref - 1, hz[k0] / refs.sheet_axis_B(a, ell, zc[k0]) - 1,
        hz[k1] / refs.sheet_axis_B(a, ell, zc[k1]) - 1, time.time() - t0))
print("observed orders vs the closed form:", ["%.2f" % o for o in orders(hs, Ls, Lref)])
print("Richardson (p=2) from the last two grids: %+.5f" % (
    (Ls[-1] + (Ls[-1] - Ls[-2]) * hs[-1] ** 2 / (hs[-2] ** 2 - hs[-1] ** 2)) / Lref - 1))

print("\n== (2) square loops: closed form against the brute-force line integral")
for s1, s2, u in ((0.03, 0.03, 0.01), (0.022, 0.031, 0.004), (0.025, 0.025, 0.07)):
    print("s1 %.3f s2 %.3f u %.3f: closed %.10e brute %.10e rel %.1e  module %.1e" % (
        s1, s2, u, refs.sq_M(s1, s2, u), refs.sq_M_brute(s1, s2, u),
        refs.sq_M(s1, s2, u) / refs.sq_M_brute(s1, s2, u) - 1,
        float(ms.square_loops_general(s1, s2, u)) / refs.sq_M(s1, s2, u) - 1))

print("\n== (3) LD 562 15, sharp-cornered square turns (shape rect), alone in air (half model, Dirichlet box)")
c = ld_winding("562_15", shape="rect")
print("winding: p %.5f m, t %.5f m, span %s, R_geometry %.3f ohm" % (c["p"], c["t"], c["span"], c["R_geometry"]))
Lneu = []
for n in (8, 12, 16):
    Lneu.append(refs.square_winding_L(c["p"], c["t"], 0.07, 1000, n=n))
    print("my Neumann, n = %2d per piece: %.7f mH" % (n, Lneu[-1] * 1e3))
Ln = Lneu[-1]
print("module square_coil(n=32): %.7f mH (rel to mine %.1e)" % (ms.square_coil(c["p"], c["t"], 0.07, 1000, n=32) * 1e3,
                                                               ms.square_coil(c["p"], c["t"], 0.07, 1000, n=32) / Ln - 1))
hs = [0.005, 0.0033333333, 0.0025] + ([] if args.quick else [0.002])
for shape in ("rect", "wound"):
    cc = ld_winding("562_15", shape=shape)
    Ls = []
    for h in hs:
        t0 = time.time()
        p = ms.u_core_problem([cc], None, h)
        Ls.append(p.solve([1.0]).psi[0])
        print("%s h = %.3f mm: nodes %7d  L = %.5f mH%s  %.1f s" % (
            shape, h * 1e3, p.grid.n_nodes, Ls[-1] * 1e3,
            ("  (L/Neumann - 1 = %+.5f)" % (Ls[-1] / Ln - 1)) if shape == "rect" else "", time.time() - t0))
    if shape == "rect":
        print("observed orders vs Neumann:", ["%.2f" % o for o in orders(hs, Ls, Ln)])
    print("three-grid observed orders:", ["%.2f" % o for o in orders(hs, Ls)])
    rich = Ls[-1] + (Ls[-1] - Ls[-2]) * hs[-1] ** 2 / (hs[-2] ** 2 - hs[-1] ** 2)
    rich1 = Ls[-1] + (Ls[-1] - Ls[-2]) * hs[-1] / (hs[-2] - hs[-1])
    print("%s Richardson p=2 (last two): %.5f mH; p=1: %.5f mH%s" % (
        shape, rich * 1e3, rich1 * 1e3, ("  (p=2 vs Neumann %+.5f)" % (rich / Ln - 1)) if shape == "rect" else ""))
    rich_mod = Ls[1] + (Ls[1] - Ls[0]) * hs[1] ** 2 / (hs[0] ** 2 - hs[1] ** 2)
    print("%s Richardson p=2 from 5 and 3.33 mm (the module's test): %.5f mH" % (shape, rich_mod * 1e3))
cw = ld_winding("562_15")
am = 2 * (cw["p"] + cw["t"] / 2) / math.sqrt(math.pi)
print("Wheeler (equal-area circle of the mean turn, wound): %.3f mH; printed 36 mH" % (
    refs.wheeler_multilayer(am, 0.07, cw["t"], 1000) * 1e3))
