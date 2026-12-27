# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.numerics.real_roots`` and ``first_root`` (AB3, step E-OPT): the real roots of many quadratics, cubics and
quartics in an interval, against polynomials built from known roots, against the companion matrix's eigenvalues
(``numpy.roots``, another method) and against bisection."""

import numpy as np
import pytest

from lfphys.core import numerics as N


def _coef(roots):
    """Coefficients low to high (without the leading 1) of monic polynomials with the given roots (N, n)."""
    c = np.ones((1, len(roots)))
    for j in range(roots.shape[1]):
        c = np.vstack([np.zeros((1, len(roots))), c]) - np.vstack([c * roots[:, j], np.zeros((1, len(roots)))])
    return c[:-1]


@pytest.mark.parametrize("n", [2, 3, 4])
def test_known_roots(n):
    rng = np.random.default_rng(n)
    r = np.sort(rng.uniform(-3.0, 3.0, (5000, n)), 1)
    r = r[np.min(np.diff(r, axis=1), 1) > 1e-2]
    got = N.real_roots(_coef(r), -4.0, 4.0)
    assert got.shape == (n, len(r)) and np.max(np.abs(np.sort(got, 0) - r.T)) < 1e-9
    inside = N.real_roots(_coef(r), 0.0, 4.0)  # only those in the interval
    assert np.array_equal(np.isfinite(inside).sum(0), (r > 0).sum(1))


@pytest.mark.parametrize("n", [3, 4])
def test_random_polynomials_against_numpy_roots(n):
    rng = np.random.default_rng(10 + n)
    c = rng.normal(size=(n, 1500)) * np.array([3.0, 2.0, 2.0, 1.0])[:n, None]
    got = N.real_roots(c, -20.0, 20.0)
    counts = set()
    for i in range(c.shape[1]):
        z = np.roots(np.r_[1.0, c[::-1, i]])
        ref = np.sort(z.real[np.abs(z.imag) < 1e-9 * (1 + np.abs(z))])
        mine = np.sort(got[np.isfinite(got[:, i]), i])
        assert len(mine) == len(ref), i
        assert np.max(np.abs(mine - ref), initial=0.0) < 1e-7
        counts.add(len(ref))
    assert counts == ({1, 3} if n == 3 else {0, 2, 4})


def test_first_root_is_the_nearest_crossing_of_the_asked_direction():
    """``rising``: from below to above (a ray leaving a wall outwards), else from above to below."""
    r = np.array([[0.5, 1.0, 1.7, 2.5], [-1.0, 0.2, 0.9, 3.0]])
    c = _coef(r)  # a monic quartic: falling, rising, falling, rising at its roots
    assert N.first_root(c, 0.0, 5.0, True) == pytest.approx([1.0, 0.2], abs=1e-13)
    assert N.first_root(c, 0.0, 5.0, False) == pytest.approx([0.5, 0.9], abs=1e-13)
    assert N.first_root(c, 0.3, 5.0, True) == pytest.approx([1.0, 3.0], abs=1e-13)
    assert np.isnan(N.first_root(c, 3.5, 5.0, True)).all()


def test_roots_at_the_interval_s_ends_and_double_roots():
    """As the docstrings say: a rising root counts at lo and not at hi, a falling one at hi and not at lo; a double root
    is left out, or two roots close to it come out."""
    c = _coef(np.array([[-1.0, 1.0]]))  # t^2 - 1: falling at -1, rising at 1
    has = lambda lo, hi: [v for v in N.real_roots(c, lo, hi)[:, 0].tolist() if v == v]
    assert (has(0.0, 1.0), has(1.0, 5.0)) == ([], [1.0]) and (has(-5.0, -1.0), has(-1.0, 0.0)) == ([-1.0], [])
    first = lambda lo, hi, rising: N.first_root(c, lo, hi, rising)[0]
    assert first(1.0, 5.0, True) == 1.0 and np.isnan(first(0.0, 1.0, True))
    assert first(-5.0, -1.0, False) == -1.0 and np.isnan(first(-1.0, 0.0, False))
    for r in (0.0, 1.0, -0.7):
        got = N.real_roots(_coef(np.array([[r, r], [r, r]])), -2.0, 3.0)[:, 0]
        got = got[np.isfinite(got)]
        assert len(got) in (0, 2) and np.all(np.abs(got - r) < 1e-7)


def test_first_root_against_bisection():
    rng = np.random.default_rng(3)
    c = rng.normal(size=(4, 400)) * np.array([1.0, 2.0, 2.0, 1.0])[:, None]
    got = N.first_root(c, 0.0, 6.0, True)
    t = np.linspace(0.0, 6.0, 60001)
    for i in range(c.shape[1]):
        v = (((t + c[3, i]) * t + c[2, i]) * t + c[1, i]) * t + c[0, i]
        k = np.flatnonzero((v[:-1] < 0) & (v[1:] >= 0))
        if not len(k):
            assert np.isnan(got[i])
            continue
        lo, hi = t[k[0]], t[k[0] + 1]
        for _ in range(60):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if (((m + c[3, i]) * m + c[2, i]) * m + c[1, i]) * m + c[0, i] < 0 else (lo, m)
        assert got[i] == pytest.approx(lo, abs=1e-10), i


def test_intervals_per_polynomial_and_bad_shapes():
    c = _coef(np.array([[-1.0, 2.0, 5.0], [-1.0, 2.0, 5.0]]))
    got = N.real_roots(c, np.array([0.0, -2.0]), np.array([3.0, 6.0]))
    assert np.isfinite(got).sum(0).tolist() == [1, 3]
    with pytest.raises(ValueError):
        N.real_roots(np.zeros((5, 3)), 0.0, 1.0)
