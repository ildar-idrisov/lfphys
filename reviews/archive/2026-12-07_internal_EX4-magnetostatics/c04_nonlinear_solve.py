# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c04: the nonlinear solve.

(1) The gapped 1-D column of the module's test, against my own 1-D solution: B(H) by mpmath (refs.curve_B), the
    circuit H_i (l - g) + B g/mu0 = N I by bisection to 1e-15, W = A [(l - g)(B H_i - int_0^Hi B dH) + g B^2/(2 mu0)]
    with the integral by mpmath quadrature (split at the kinks), L_inc by a central difference of my own circuit.
    Wider range than the test: N I from 1e-4 A to 1e5 A (H up to 1e6 A/m, far beyond the fitted 3000 A/m).
(2) Newton's method on LD's U-core (562 14 + 562 15, 5 mm cells) from phi = 0 at currents from 1 mA to 2.5 A (the
    coil's rating) and at 25 A (ten times it): steps, line-search factors, the coenergy history (must not increase),
    and from a hostile start (a random phi0 of the size of N I).
(3) Failure modes: NaN and inf currents, a 5000-step cap on CG, a material whose curve is not monotone (custom eval).
"""
import math
import os
import sys
import time

import mpmath
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

args = refs.cli(__doc__)
from lfphys.codes import code_of  # noqa: E402
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_field_problem, ld_winding  # noqa: E402

kap, aa, Js = refs.ld_cells()
curve = ms.LangevinCurve(kap, aa, Js)
MU0 = refs.MU0


def Bm(H):
    return refs.curve_B(H, kap, aa, Js)


def solve_1d(NI, ell, g):
    lo, hi = 0.0, NI / (ell - g)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if mid * (ell - g) + Bm(mid) / MU0 * g - NI > 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def int_B(H):
    pts = sorted({0.0, H} | {k for k in kap if 0 < k < H})
    with mpmath.workdps(25):
        return float(sum(mpmath.quad(lambda x: Bm(float(x)), [p0, p1]) for p0, p1 in zip(pts[:-1], pts[1:])))


print("== (1) 1-D gapped column (N 200, l 0.1 m, g 0.5 mm, A 4 cm^2)")
N, ell, a, g = 200, 0.1, 0.02, 0.5e-3
A = a * a
zg = 0.03
gx = np.linspace(0, a, 6)
gz = np.unique(np.concatenate([np.linspace(0, zg, 8), np.linspace(zg, zg + g, 3), np.linspace(zg + g, ell, 15)]))
grid = ms.Grid(gx, gx, gz)
iron = [(ms.Box(-1, 1, -1, 1, 0, zg), curve), (ms.Box(-1, 1, -1, 1, zg + g, ell), curve)]
w = ms.Winding(2, (a / 2, a / 2), (0.0, ell), (a, a), 0.0, N)
bnd = {"x-": "neumann", "x+": "neumann", "y-": "neumann", "y+": "neumann", "z-": "dirichlet", "z+": "dirichlet"}
prob = ms.Magnetostatics(grid, iron=iron, sources=[w], boundary=bnd)
for I in (5e-7, 1e-3, 0.05, 0.3, 2.0, 40.0, 500.0):
    Hi = solve_1d(N * I, ell, g)
    B = Bm(Hi)
    psi = N * A * B
    W = A * ((ell - g) * (B * Hi - int_B(Hi)) + g * B * B / (2 * MU0))
    d = 1e-6 * I
    Linc = (N * A * Bm(solve_1d(N * (I + d), ell, g)) - N * A * Bm(solve_1d(N * (I - d), ell, g))) / (2 * d)
    t0 = time.time()
    s = prob.solve([I], tol=1e-10)
    Li = s.inductance("incremental")[0][0, 0]
    print("NI %9.2e A: B %.4f T H_i %.4e  Psi %+.1e  L_inc %+.1e  W %+.1e  Newton %2d  alphas<1: %d  %.2f s" % (
        N * I, B, Hi, s.psi[0] / psi - 1, Li / Linc - 1, s.W / W - 1, len(s.history),
        sum(hh["alpha"] < 1 for hh in s.history), time.time() - t0))

print("\n== (2) Newton on LD's U-core, 562 14 (left) + 562 15 (right), 5 mm cells")
p = ld_field_problem([ld_winding("562_14"), ld_winding("562_15", leg="right")], h=0.005)
print("nodes", p.grid.n_nodes)
for I in (1e-3, 0.05, 0.3, 1.0, 2.5, 25.0):
    t0 = time.time()
    s = p.solve([I, 0.0])
    Wh = [hh["W'"] for hh in s.history]
    mono = all(Wh[i + 1] <= Wh[i] * (1 + 1e-13) for i in range(len(Wh) - 1))
    Bc = s.cell_B()
    print("I1 %6.3f A: Newton %2d, alphas %s, CG %5d, W' non-increasing %s, |B|max %.3f T, %.1f s" % (
        I, len(s.history), [round(hh["alpha"], 4) for hh in s.history], s.cg_iterations, mono,
        float(np.max(np.linalg.norm(Bc, axis=-1))), time.time() - t0))
rng = np.random.default_rng(3)
phi0 = rng.standard_normal(p.grid.n_nodes) * 500.0
phi0[~p.free] = 0.0
t0 = time.time()
try:
    s = p.solve([1.0, 0.0], phi0=phi0)
    ref = p.solve([1.0, 0.0], tol=1e-10)
    print("hostile start: Newton %d steps, alphas %s; Psi vs the start from 0: %s (%.1f s)" % (
        len(s.history), [round(hh["alpha"], 4) for hh in s.history], s.psi / ref.psi - 1, time.time() - t0))
except Exception as e:  # noqa: BLE001
    print("hostile start: %s %s" % (code_of(e), e))

print("\n== (3) failure modes")
small = ld_field_problem([ld_winding("562_14")], h=0.02, ext=0.1)
for cur in ([float("nan")], [float("inf")]):
    t0 = time.time()
    try:
        s = small.solve(cur)
        print("current %s: returned, psi %s (%.1f s)" % (cur, s.psi, time.time() - t0))
    except Exception as e:  # noqa: BLE001
        print("current %s: %s %s: %s (%.1f s)" % (cur, type(e).__name__, code_of(e), str(e)[:100], time.time() - t0))


class Bad:
    """B(H) that falls above 500 A/m: not a physical single-valued static curve (mu_d < 0)."""
    linear = False

    def eval(self, H):
        H = np.asarray(H, float)
        B = np.where(H < 500, 1e-3 * H, 0.5 - 1e-4 * (H - 500))
        mus = np.where(H > 0, B / np.where(H > 0, H, 1), 1e-3)
        mud = np.where(H < 500, 1e-3, -1e-4)
        wp = np.where(H < 500, 0.5e-3 * H * H, 125 + 0.5 * (H - 500) - 0.5e-4 * (H - 500) ** 2)
        return B, mus, mud, wp


bad = ms.u_core_problem([ld_winding("562_14")], Bad(), 0.02, ext=0.1)
t0 = time.time()
try:
    s = bad.solve([3.0])
    print("non-monotone curve: returned after %d steps (%.1f s)" % (len(s.history), time.time() - t0))
except Exception as e:  # noqa: BLE001
    print("non-monotone curve: %s %s: %s (%.1f s)" % (type(e).__name__, code_of(e), str(e)[:100], time.time() - t0))
