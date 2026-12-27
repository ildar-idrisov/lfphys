# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Numerical tools shared by the engine (no physics): bracketed root finding on monotone functions, composite
Gauss-Legendre panels, Hankel asymptotics, the real roots of many cubics and quartics at once.

**Polynomials** (``real_roots``, ``first_root``; AB3 step E-OPT, for the torus of ``core.optics.rays`` and the bends of
``core.optics.light_guide``). The turning points of p (the real roots of p', found the same way one degree lower, a
quadratic's in closed form) cut the interval asked for into pieces on which p is monotone; each piece whose ends have
opposite signs holds exactly one root, found by Newton's steps kept inside their bracket (a bisection where a step
leaves it or halves too slowly). No root can be taken for its neighbour, which the closed forms (Cardano, Ferrari) and
the companion matrix's eigenvalues do not promise near a double root. The sign test is p > 0 against p <= 0, which
settles two cases. At the ends of [lo, hi]: a root at which p rises counts at lo and not at hi, one at which p falls at
hi and not at lo. A double root (p touches zero without crossing) is left out, or comes out as a close pair where
round-off carries p across zero. The tests compare them with the companion matrix's eigenvalues."""

from __future__ import annotations

import math

import numpy as np
from scipy import optimize

from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "numerics",
    "title": T("Numerical tools"),
    "statement": T("Root finding of a monotonic function with bracket doubling (brentq), composite Gauss–Legendre "
                   "quadratures, the real roots of many cubics and quartics at once (between their turning points)."),
    "validity": T("mathematics; the accuracy is stated in each function"),
    "basis": [],
    "conflicts": [],
}

class Lost(Exception):
    pass


def moving_root(dt_of, t0, t_from, wl):
    """Arrival at a moving receiver: the root of F(t) = t0 + dt(x_R(t)) - t for t > max(t0, t_from).
    F is strictly decreasing for a subluminal receiver (review 2026-10-22 R1: a fixed-point iteration cannot
    converge for receivers faster than ~0.6c); a doubling bracket and brentq always converge. Returns t or None
    (the front has already passed the start, or the image is lost on the way)."""
    lo = max(t0, t_from)

    def F(t):
        d = dt_of(wl.pos(t))
        if d is None:
            raise Lost
        return t0 + d - t

    try:
        f_lo = F(lo)
        if f_lo <= 0.0:
            return None  # strict: an arrival at exactly the start time was the past (R2)
        step = f_lo
        hi = lo + step
        for _ in range(400):
            f_hi = F(hi)
            if f_hi <= 0.0:
                break
            lo = hi
            step *= 2.0
            hi = lo + step
        else:
            return None
        return optimize.brentq(F, lo, hi, xtol=1e-15 * max(1.0, abs(hi)), rtol=1e-15, maxiter=500)
    except Lost:
        return None




def gl_panels(a: float, b: float, panels: int, order: int = 32):
    """Nodes and weights of a composite Gauss-Legendre rule: ``panels`` equal panels of ``order`` nodes on [a, b]."""
    t, w = np.polynomial.legendre.leggauss(order)
    edges = np.linspace(a, b, panels + 1)
    h = 0.5 * (edges[1:] - edges[:-1])
    mid = 0.5 * (edges[1:] + edges[:-1])
    return (mid[:, None] + h[:, None] * t[None, :]).ravel(), (h[:, None] * w[None, :]).ravel()


# --- the real roots of many cubics and quartics (AB3, step E-OPT) ---------------------------------------------------
def _horner(c, t):
    """(p, p') of the monic polynomials t^n + c[n-1] t^(n-1) + ... + c[0] (c: (n, N)) at t (N,)."""
    p, dp = 1.0, 0.0
    for ck in c[::-1]:
        dp = dp * t + p
        p = p * t + ck
    return p, dp


def _bracketed(c, a, b, rising):
    """The one root of each monotone piece (a, b] on whose ends p has opposite signs (``rising``: p(b) > 0): Newton's
    steps inside the bracket, a bisection where a step leaves it or shrinks too slowly (as Numerical Recipes' "rtsafe"
    describes the idea; written anew), until a Newton step is below 1e-9 of the root (the error after it is of the
    order of its square) or a bisection's below 4 units of rounding."""
    out = 0.5 * (a + b)
    neg, pos = np.where(rising, a, b), np.where(rising, b, a)  # the ends where p <= 0 and p > 0
    k = np.arange(len(out))
    t, last, before = out.copy(), np.abs(b - a), np.abs(b - a)
    for it in range(200):
        p, dp = _horner(c, t)
        up = p > 0
        pos, neg = np.where(up, t, pos), np.where(up, neg, t)
        with np.errstate(divide="ignore", invalid="ignore"):
            new = t - p / dp
            newton = ((new - pos) * (new - neg) <= 0) & (np.abs(2.0 * p) <= np.abs(before * dp))
        new = np.where(p == 0, t, np.where(newton, new, 0.5 * (pos + neg)))
        before, last = last, np.abs(new - t)
        t = new
        going = last > np.where(newton, 1e-9, 8.9e-16) * np.abs(t)
        if it < 4:  # most rows need four to seven steps: no sorting out before that
            continue
        done = ~going
        out[k[done]] = t[done]
        if done.all():
            return out
        k, t, pos, neg, last, before, c = (k[going], t[going], pos[going], neg[going], last[going], before[going],
                                           c[:, going])
    out[k] = t
    return out


def _monotone_nodes(c, lo, hi):
    """The points lo = x_0 <= ... <= x_n = hi (n + 1, N) between which each monic polynomial of degree n >= 2 is
    monotone: its turning points clipped to [lo, hi] (a missing one doubles a neighbour)."""
    n = len(c)
    if n == 2:
        return np.stack([lo, np.clip(-0.5 * c[1], lo, hi), hi])
    d = np.stack([c[k] * (k / n) for k in range(1, n)])  # p' / n, monic of degree n - 1
    if n == 3:  # the quadratic's two roots in closed form, without cancellation
        h = 0.5 * d[1]
        disc = h * h - d[0]
        s = -h - np.where(h >= 0, 1.0, -1.0) * np.sqrt(np.maximum(disc, 0.0))
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.where(s != 0, d[0] / s, 0.0)
        r1, r2 = np.where(disc > 0, np.minimum(s, r), hi), np.where(disc > 0, np.maximum(s, r), hi)
        return np.stack([lo, np.clip(r1, lo, hi), np.clip(r2, lo, hi), hi])
    x = _monotone_nodes(d, lo, hi)
    up = np.stack([_horner(d, xi)[0] > 0 for xi in x])
    turn = x[1:].copy()  # a piece of p' without a sign change: its upper end stands for the missing turning point
    i, j = np.nonzero(up[1:] != up[:-1])
    if len(i):
        turn[i, j] = _bracketed(d[:, j], x[i, j], x[i + 1, j], up[i + 1, j])
    return np.concatenate([lo[None], turn, hi[None]])


def _poly_args(c, lo, hi):
    c = np.asarray(c, float)
    if c.ndim != 2 or not 2 <= len(c) <= 4:
        raise ValueError("the coefficients of N monic polynomials of degree n = 2, 3 or 4 are an (n, N) array")
    lo, hi = (np.broadcast_to(np.asarray(v, float), c.shape[1:]) for v in (lo, hi))
    return c, lo, np.maximum(lo, hi)


def real_roots(c, lo, hi) -> np.ndarray:
    """The simple real roots between lo and hi of the N monic polynomials t^n + c[n-1] t^(n-1) + ... + c[0], n = 2, 3 or
    4 (c: (n, N); lo, hi numbers or (N,)): an (n, N) array, each column increasing, NaN where there is none. Those at
    which p rises lie in [lo, hi), those at which it falls in (lo, hi]; a double root is left out or comes out as a
    close pair (module docstring)."""
    c, lo, hi = _poly_args(c, lo, hi)
    x = _monotone_nodes(c, lo, hi)
    up = np.stack([_horner(c, xi)[0] > 0 for xi in x])
    out = np.full(c.shape, np.nan)
    i, j = np.nonzero(up[1:] != up[:-1])
    if len(i):
        out[i, j] = _bracketed(c[:, j], x[i, j], x[i + 1, j], up[i + 1, j])
    return out


def first_root(c, lo, hi, rising) -> np.ndarray:
    """The smallest root at which p changes its sign upwards (``rising`` True: from p <= 0 to p > 0; in [lo, hi)) or
    downwards (False; in (lo, hi]), one per polynomial (``rising`` a bool or (N,)); NaN where there is none. The
    arguments, and what becomes of a double root, as ``real_roots``."""
    c, lo, hi = _poly_args(c, lo, hi)
    x = _monotone_nodes(c, lo, hi)
    up = np.stack([_horner(c, xi)[0] > 0 for xi in x])
    turn = (up[1:] != up[:-1]) & (up[1:] == np.asarray(rising, bool))
    i = np.argmax(turn, axis=0)
    j = np.flatnonzero(turn.any(axis=0))
    out = np.full(c.shape[1], np.nan)
    if len(j):
        i = i[j]
        out[j] = _bracketed(c[:, j], x[i, j], x[i + 1, j], up[i + 1, j])
    return out
