# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-E4b: the reviewer's own closed forms and second methods, written without the module's helpers
(``nagaoka``, ``square_coil``, ``toroid``, ``sphere_in_field`` are not used here). Imported by the c*.py checks."""
import argparse
import math

import mpmath
import numpy as np
from scipy.integrate import quad

from scipy.constants import mu_0 as MU0  # the same constant as the module (SciPy's CODATA)


def cli(doc):
    """Every check accepts --help (the repository's rule for documented scripts)."""
    ap = argparse.ArgumentParser(description=doc)
    ap.add_argument("--quick", action="store_true", help="fewer/coarser grids")
    return ap.parse_args()


# --- air coils ----------------------------------------------------------------------------------------------------

def maxwell_M(a, b, d):
    """Coaxial circles (mpmath, 30 digits): mu0 sqrt(ab) [(2/k - k) K - 2/k E], m = k^2."""
    with mpmath.workdps(30):
        d = max(float(d), 1e-12)            # tanh-sinh nodes near 0 (the log end contributes < 1e-22 there)
        m = mpmath.mpf(4 * a * b) / ((a + b) ** 2 + mpmath.mpf(d) ** 2)
        k = mpmath.sqrt(m)
        return float(MU0 * mpmath.sqrt(a * b) * ((2 / k - k) * mpmath.ellipk(m) - 2 / k * mpmath.ellipe(m)))


def sheet_solenoid_L(a, ell):
    """Circular current sheet, 1 turn: 2/l^2 int_0^l (l-u) M(a,a,u) du (mpmath tanh-sinh, the log end)."""
    with mpmath.workdps(25):
        f = lambda u: (ell - u) * maxwell_M(a, a, float(u))
        v = mpmath.quad(f, [0, 1e-4 * ell, 1e-2 * ell, ell])
    return float(2 * v / ell ** 2)


def sheet_axis_B(a, ell, z, NI=1.0):
    """B_z on the axis of a circular current sheet (length l centred at 0, n = NI/l)."""
    n = NI / ell
    zp, zm = z + ell / 2, z - ell / 2
    return MU0 * n / 2 * (zp / np.hypot(a, zp) - zm / np.hypot(a, zm))


def _F(x, d):
    return x * np.arcsinh(x / d) - np.sqrt(x * x + d * d)


def par_M(a1, a2, b1, b2, d):
    """Two parallel straight filaments [a1,a2] and [b1,b2] (same direction) at distance d (Grover/Campbell)."""
    return MU0 / (4 * math.pi) * (_F(a2 - b1, d) + _F(a1 - b2, d) - _F(a1 - b1, d) - _F(a2 - b2, d))


def sq_M(s1, s2, u):
    """Coaxial square loops (parallel sides), half-sides s1, s2, axial distance u."""
    same = par_M(-s1, s1, -s2, s2, math.hypot(s1 - s2, u) if (s1 != s2 or u > 0) else 1e-300)
    opp = par_M(-s1, s1, -s2, s2, math.hypot(s1 + s2, u))
    return 4 * (same - opp)


def sq_M_brute(s1, s2, u, n=200):
    """Neumann's double line integral mu0/4pi oint oint dl.dl'/r by Gauss-Legendre on every side (second method)."""
    x, w = np.polynomial.legendre.leggauss(n)

    def loop(s, z):
        P, T, Wt = [], [], []
        for (p0, p1) in (((-s, -s), (s, -s)), ((s, -s), (s, s)), ((s, s), (-s, s)), ((-s, s), (-s, -s))):
            p0, p1 = np.array(p0), np.array(p1)
            t = 0.5 * (x + 1)
            P.append(np.c_[p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1]), np.full(n, z)])
            T.append(np.tile(np.r_[p1 - p0, 0.0], (n, 1)))
            Wt.append(0.5 * w)
        return np.vstack(P), np.vstack(T), np.concatenate(Wt)
    P1, T1, W1 = loop(s1, 0.0)
    P2, T2, W2 = loop(s2, u)
    r = np.linalg.norm(P1[:, None, :] - P2[None, :, :], axis=-1)
    return MU0 / (4 * math.pi) * float(np.sum(W1[:, None] * W2[None, :] * (T1 @ T2.T) / r))


def square_winding_L(p, t, ell, N, n=16):
    """Thick winding of sharp-cornered square turns (half-sides p + d, 0 <= d <= t, uniform density) by Neumann:
    (N/(t l))^2 int int dd1 dd2 2 int_0^l (l-u) M(u) du; the inner offset integral split at d1 (the log kink), both by
    Gauss-Legendre with n points per piece."""
    x, w = np.polynomial.legendre.leggauss(n)

    def gl(a, b):
        return a + (b - a) * 0.5 * (x + 1), (b - a) * 0.5 * w

    def axial(s1, s2):
        f = lambda u: (ell - u) * sq_M(s1, s2, u)
        e = abs(s1 - s2)
        pts = [v for v in (e, 10 * e) if 0 < v < ell]
        return 2 * quad(f, 0, ell, limit=500, epsabs=0, epsrel=1e-11, points=pts or None)[0]
    d1s, w1s = gl(0, t)
    tot = 0.0
    for d1, w1 in zip(d1s, w1s):
        for (a, b) in ((0, d1), (d1, t)):
            d2s, w2s = gl(a, b)
            for d2, w2 in zip(d2s, w2s):
                tot += w1 * w2 * axial(p + d1, p + d2)
    return (N / (t * ell)) ** 2 * tot


def wheeler_multilayer(a_mean, length, depth, N):
    """Wheeler (1928) short multilayer coil, ~1 %: L[uH] = 0.8 a^2 N^2 / (6a + 9b + 10c), inches."""
    a, b, c = (v / 0.0254 for v in (a_mean, length, depth))
    return 0.8 * a * a * N * N / (6 * a + 9 * b + 10 * c) * 1e-6


# --- iron -------------------------------------------------------------------------------------------------------

def langevin_mp(x):
    with mpmath.workdps(30):
        X = mpmath.mpf(x)
        if X == 0:
            return 0.0
        return float(mpmath.coth(X) - 1 / X)


def curve_B(H, kappa, a, Js):
    """B(H) of the cells' initial curve, by mpmath (second implementation)."""
    H = float(H)
    return MU0 * H + sum(J * langevin_mp(max(H - k, 0.0) / aa) for k, aa, J in zip(kappa, a, Js))


def ld_cells():
    from lfphys.theories.models.iron_core import ld_material
    m = ld_material()
    return list(m.kappa), list(m.a), list(m.Js)
