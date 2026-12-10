# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c03: staircased iron against closed forms written here, on three grids each, the order measured.

(1) mu_r = 1000 sphere in a uniform field (B inside = 3 mu_r/(mu_r + 2) mu0 H0): B at the centre at R/8, R/16, R/24
    (the module's test uses R/8 and R/16 and assumes first order for its Richardson step);
(2) mu_r = 1000 toroid of rectangular section, N = 100: mu0 mu_r N^2 h ln(b/a)/2pi at 8, 16, 24 cells per unit;
(3) LD's curve on a ring, 500 turns at 1 A: N h int_a^b B(NI/2 pi r) dr with B by mpmath (refs.curve_B), at 4, 8, 12
    cells across the ring's width; Newton's coenergy history checked to be non-increasing.
"""
import math
import os
import sys
import time

import numpy as np
from scipy.integrate import quad

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402


def report(name, ns, r):
    print("%s: ratios %s" % (name, " ".join("%.5f" % v for v in r)))
    e = [v - 1 for v in r]
    print("   orders vs closed form:", " ".join("%.2f" % (math.log(abs(e[i] / e[i + 1])) / math.log(ns[i + 1] / ns[i]))
                                           for i in range(len(e) - 1)))
    print("   Richardson p=1 (last two): %.5f; (first two, the module's): %.5f" % (
        r[-1] + (r[-1] - r[-2]) * ns[-2] / (ns[-1] - ns[-2]), 2 * r[1] - r[0]))


mur, R = 1000.0, 1.0
Bin = 3 * mur / (mur + 2) * refs.MU0
ns = [8, 16] + ([] if args.quick else [24])
r = []
for n in ns:
    t0 = time.time()
    ax = ms.axis([-R, 0.0, R], R / n, -10, 10, growth=1.25)
    g = ms.Grid(ax, ax, ax)
    s = ms.Magnetostatics(g, iron=[(ms.Sphere((0, 0, 0), R), ms.Linear(mur))],
                          sources=[ms.UniformField((0, 0, 1.0))]).solve([1.0])
    i0 = int(np.argmin(np.abs(g.xc)))
    r.append(s.cell_B()[i0, i0, i0, 2] / Bin)
    print("sphere R/%d: nodes %d, %.1f s" % (n, g.n_nodes, time.time() - t0))
report("sphere B_centre / closed form", ns, r)

a, b, hh, N = 1.0, 2.0, 1.0, 100.0
Lt = refs.MU0 * mur * N * N * hh * math.log(b / a) / (2 * math.pi)
r = []
for n in ns:
    t0 = time.time()
    ax = ms.axis([-b, -a, 0, a, b], 1.0 / n, -8, 8)
    g = ms.Grid(ax, ax, ms.axis([-hh / 2, 0, hh / 2], 1.0 / n, -8, 8))
    s = ms.Magnetostatics(g, iron=[(ms.Ring(0, 0, a, b, -hh / 2, hh / 2), ms.Linear(mur))],
                          sources=[ms.ToroidalWinding(0, 0, a, b, -hh / 2, hh / 2, N)]).solve([1.0])
    r.append(s.psi[0] / Lt)
    print("toroid %d/unit: nodes %d, %.1f s" % (n, g.n_nodes, time.time() - t0))
report("toroid L / closed form", ns, r)

kap, aa, Js = refs.ld_cells()
curve = ms.LangevinCurve(kap, aa, Js)
a, b, hh, N, I = 0.05, 0.10, 0.05, 500, 1.0
ref = N * hh * quad(lambda rr: refs.curve_B(N * I / (2 * math.pi * rr), kap, aa, Js), a, b, epsrel=1e-11, limit=200,
                    points=[N * I / (2 * math.pi * k) for k in kap if a < N * I / (2 * math.pi * max(k, 1e-9)) < b])[0]
ns = [4, 8] + ([] if args.quick else [12])
r = []
for n in ns:
    t0 = time.time()
    hc = (b - a) / n
    ax = ms.axis([-b, -a, 0, a, b], hc, -0.6, 0.6)
    g = ms.Grid(ax, ax, ms.axis([-hh / 2, 0, hh / 2], hc, -0.6, 0.6))
    s = ms.Magnetostatics(g, iron=[(ms.Ring(0, 0, a, b, -hh / 2, hh / 2), curve)],
                          sources=[ms.ToroidalWinding(0, 0, a, b, -hh / 2, hh / 2, N)]).solve([I])
    W = [hst["W'"] for hst in s.history]
    mono = all(W[i + 1] <= W[i] * (1 + 1e-14) for i in range(len(W) - 1))
    r.append(s.psi[0] / ref)
    print("ring %d cells: nodes %d, Newton %d steps, alphas %s, W' non-increasing: %s, %.1f s" % (
        n, g.n_nodes, len(s.history), [hst["alpha"] for hst in s.history], mono, time.time() - t0))
report("nonlinear ring Psi / N h int B dr", ns, r)
