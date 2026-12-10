# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-E4b, r01: the fixed module's behaviour on N2, N3, T1, T2, V3, L4 (numbers for RESPONSE.md).

(1) N2: NaN/inf currents and a NaN starting potential: the error's type and code.
(2) N3: the review's falling curve (c04): refused; the same curve below its fall: solved.
(3) T2: W from the octants' B·H − w' against ``Solution.W``; W + W' against Σ Ψ I at a solved field (LD's pair, 1 cm,
    the tests' fixture; the gapped column at three currents) and at a field off the solution (φ × 1.001).
(4) T1: the Langevin functions' error against mpmath in units of ε κ (κ the branch's condition number), as computed
    and with every exp/log/log1p result moved by ±1 and ±2 ulp (the review's c13 method), against the test's 8 ε κ.
(5) V3: ``square_coil`` for 562 15 (sharp corners) at n = 4 … 16 Gauss points, split at the kink.
(6) L4: ``coupling`` against ``leakage``'s k (round trip).
"""
import argparse
import itertools
import os
import sys

import mpmath
import numpy as np

argparse.ArgumentParser(description=__doc__).parse_args()
sys.path.insert(0, "/lf/lfphys/tests")
from lfphys.codes import code_of  # noqa: E402
from lfphys.core.em import magnetostatics as ms  # noqa: E402
import test_magnetostatics as tm  # noqa: E402

print("== (1) N2: non-finite inputs")
prob, _ = tm._column(0.5e-3)
for cur in ([float("nan")], [float("inf")]):
    try:
        prob.solve(cur)
        print("current", cur, "returned")
    except Exception as e:  # noqa: BLE001
        print("current %s: %s %s: %s" % (cur, type(e).__name__, code_of(e), e))
try:
    prob.solve([1.0], phi0=np.full(prob.grid.n_nodes, np.nan))
except Exception as e:  # noqa: BLE001
    print("phi0 NaN: %s %s" % (type(e).__name__, code_of(e)))

print("\n== (2) N3: a falling curve")
p = ms.u_core_problem([tm._ld_coil("562_14")], tm._FallingCurve(), 0.02, ext=0.1)
for I in (3.0, 1e-3):
    try:
        s = p.solve([I])
        print("I %.3g A: solved, Newton %d, psi %.6g Wb" % (I, len(s.history), s.psi[0]))
    except Exception as e:  # noqa: BLE001
        print("I %.3g A: %s %s" % (I, type(e).__name__, code_of(e)))

print("\n== (3) T2: the field's energy")


def octant_energy(p, s):
    H = p._octant_H(s.h, np.arange(p.mat.size))
    Bo = s.octant_B()
    wp = 0.5 * p.mu_lin * np.sum(H * H, axis=-1)
    for m in np.unique(p.mat[p.nl]):
        o = p.nl[p.mat[p.nl] == m]
        wp[o] = p.materials[m].eval(np.sqrt(np.sum(H[o] ** 2, axis=-1)))[3]
    return p.symmetry * float(np.sum(p._V8 * (np.sum(Bo * H, axis=-1) - wp)))


curve, _ = tm._ld_curve()
pair = ms.u_core_problem([tm._ld_coil("562_14"), tm._ld_coil("562_15", leg="right")], curve, 0.01, ext=0.3)
cases = [("LD pair 1 cm, I = (0.1, -0.03) A", pair, pair.solve([0.1, -0.03], tol=1e-10))]
for I in (0.05, 2.0, 40.0):
    cases.append(("column I = %g A" % I, prob, prob.solve([I], tol=1e-10)))
for name, p, s in cases:
    Wo = octant_energy(p, s)
    PI = float(s.psi @ s.currents)
    off = ms.Solution(p, 1.001 * s.phi, p.source(s.currents)[0], s.currents, [])
    print("%-34s W_oct/W - 1 %+.1e   (W + W')/(Psi I) - 1 %+.1e   off the solution (phi x 1.001): %+.1e" % (
        name, Wo / s.W - 1, (s.W + s.Wco) / PI - 1, (off.W + off.Wco) / float(off.psi @ off.currents) - 1))

print("\n== (4) T1: Langevin errors in units of eps * kappa (the test allows 8)")
eps = np.finfo(float).eps
xs = np.concatenate([np.geomspace(1e-8, 1e4, 400), np.linspace(0.45, 2.0, 156)])
with mpmath.workdps(40):
    ref = []
    for x in xs:
        X = mpmath.mpf(float(x))
        coth, csch2 = mpmath.coth(X), 1 / mpmath.sinh(X) ** 2
        Le, dLe, Ge = coth - 1 / X, 1 / X ** 2 - csch2, mpmath.log(mpmath.sinh(X) / X)
        if x < 0.5:
            k = (1.0, 1.0, 1.0)
        else:
            k = (float((coth + 1 / X) / Le), float((1 / X ** 2 + csch2) / dLe),
                 float((X + mpmath.log(2) + abs(mpmath.log(X)) + abs(mpmath.log(1 - mpmath.exp(-2 * X)))) / Ge))
        ref.append((float(Le), float(dLe), float(Ge)) + k)
ref = np.array(ref)
L, dL, G, _ = ms._langevin(xs)
worst = [np.max(np.abs(v / ref[:, j] - 1) / (eps * ref[:, 3 + j])) for j, v in enumerate((L, dL, G))]
print("as computed (this CPU): L %.2f, L' %.2f, G %.2f" % tuple(worst))


def move(v, k):
    for _ in range(abs(k)):
        v = np.nextafter(v, np.inf if k > 0 else -np.inf)
    return v


big = xs >= 0.5
x = xs[big]
for k in (1, 2):
    w = [0.0, 0.0, 0.0]
    for se, sl, s1 in itertools.product((-k, 0, k), repeat=3):
        e = move(np.exp(-2.0 * x), se)
        Lp = (1.0 + e) / (1.0 - e) - 1.0 / x
        dLp = 1.0 / (x * x) - 4.0 * e / (1.0 - e) ** 2
        Gp = x - np.log(2.0) - move(np.log(x), sl) + move(np.log1p(-e), s1)
        for j, v in enumerate((Lp, dLp, Gp)):
            w[j] = max(w[j], float(np.max(np.abs(v / ref[big, j] - 1) / (eps * ref[big, 3 + j]))))
    print("libm results moved by up to %d ulp (closed forms): L %.2f, L' %.2f, G %.2f" % ((k,) + tuple(w)))

print("\n== (5) V3: square_coil, 562 15 sharp corners, split at the kink")
c = tm._ld_coil(shape="rect")
for n in (4, 6, 8, 12, 16):
    print("n %2d: %.10f mH" % (n, ms.square_coil(c["p"], c["t"], 0.07, 1000, n=n) * 1e3))

print("\n== (6) L4: coupling(leakage(L)) against k")
Li, _ = cases[0][2].inductance("incremental")
lk = ms.leakage(Li, (500, 1000))
print("k %.15f  coupling %.15f  rel %.1e; with L_m1/1.24: %.4f" % (
    lk["k"], ms.coupling(lk["Ls1"], lk["Ls2"], lk["Lm1"], (500, 1000)),
    ms.coupling(lk["Ls1"], lk["Ls2"], lk["Lm1"], (500, 1000)) / lk["k"] - 1,
    ms.coupling(lk["Ls1"], lk["Ls2"], lk["Lm1"] / 1.24, (500, 1000))))
