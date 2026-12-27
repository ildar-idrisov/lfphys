# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB3 E-LOR: the bow of a clamped wire (theories.approx.clamped_wire) against closed forms (buckling, the cold sag, a taut
wire), an independent boundary-value solution, and the design's S30 §4.3 numbers."""
import math

import numpy as np
import pytest
from scipy.integrate import solve_bvp

from lfphys.codes import data_of
from lfphys.core.data import COPPER_IACS
from lfphys.core.data_alloys import CU_ETP
from lfphys.theories.approx import clamped_wire as CW

E = 1.2e11                    # the design's value (the annealed and hard ends of the sheet: 110 and 130 GPa)


def _raises(code, f, *a, **kw):
    with pytest.raises((ValueError, RuntimeError)) as e:
        f(*a, **kw)
    assert e.value.code == code
    return e.value


def test_the_bow_of_a_buckled_wire():
    """0.376 mm, 20 cm, a free strain of 1e-3 and a load of 1 µN/m: (2L/π)√(ε − ε_c) = 4.0087 mm (the design: 4.0088),
    N = −4π²EI/L²; the load's sign chooses the side; the shape (1 + cos 2πx/L)/2; at 0.9 ε_c it stays straight."""
    d, L, eps = 0.376e-3, 0.2, 1e-3
    ec = CW.buckling_strain(d, L)
    assert ec == pytest.approx(math.pi ** 2 * d ** 2 / (4 * L ** 2), rel=1e-14)
    want = 2 * L / math.pi * math.sqrt(eps - ec)
    assert want == pytest.approx(4.0087e-3, abs=5e-8)
    up, dn = (CW.bow(d, L, s * 1e-6, eps, E=E) for s in (1, -1))
    assert up.w.max() == pytest.approx(want, rel=1e-4) and np.allclose(dn.w, -up.w, rtol=1e-9)
    assert np.allclose(up.w, want * (1 + np.cos(2 * math.pi * up.x / L)) / 2, atol=1e-4 * want)
    assert up.N == pytest.approx(-4 * math.pi ** 2 * E * math.pi * d ** 4 / 64 / L ** 2, rel=1e-3)
    assert np.max(np.abs(CW.bow(d, L, 1e-9, 0.9 * ec, E=E).w)) < 1e-3 * d
    # a tiny load: the bow does not depend on it; the elements' error falls as h⁴
    err = [abs(CW.bow(d, L, 1e-12, eps, E=E, n=n).w.max() / want - 1) for n in (40, 80)]
    assert err[1] < 1e-5 and err[0] / err[1] == pytest.approx(16, rel=0.1)
    _raises("clamped_wire.no_solution", CW.bow, d, L, 0.0, eps, E=E)
    z = CW.bow(d, L, 0.0, 0.5 * ec, E=E)
    assert np.all(z.w == 0.0) and z.N == pytest.approx(-E * math.pi * d * d / 4 * 0.5 * ec, rel=1e-9)


def test_a_load_that_pushes_a_buckled_wire_to_neither_side():
    """As much load up as down on the two halves leaves a buckled wire both sides: refused at every number of elements (not
    answered by the round-off of the eigenvector, 5e-12 of the load at 80 elements and 5e-9 at 400: review R-ELOR
    S-6); 1e-8 of the load to one side chooses it. Below the buckling strain the same load has one answer, and so has a
    strong one above it, whose own odd bow takes up the strain: the compression stays below the buckling load."""
    d, L, eps = 0.376e-3, 0.2, 1e-3
    odd = [lambda x, w: 1e-2 * np.sign(x), lambda x, w: 1e-2 * np.sin(2 * math.pi * x / L), lambda x, w: 0.05 * x / L]
    for n in (4, 40, 80, 400):
        for q in odd if n in (40, 80) else odd[:1]:
            _raises("clamped_wire.no_solution", CW.bow, d, L, q, eps, E=E, n=n)
    side = [CW.bow(d, L, lambda x, w, s=s: 1e-2 * (np.sign(x) + s * 1e-8), eps, E=E) for s in (1, -1)]
    want = 2 * L / math.pi * math.sqrt(eps - CW.buckling_strain(d, L))
    for s, b in zip((1, -1), side):
        assert s * b.w[40] == pytest.approx(want, rel=0.02)
    ec = CW.buckling_strain(d, L)
    low = CW.bow(d, L, odd[0], 0.5 * ec, E=E)
    assert np.allclose(low.w, -low.w[::-1], rtol=0, atol=1e-9 * low.w.max()) and low.w.max() > 1e-6
    b = CW.bow(d, L, lambda x, w: 0.5 * np.sin(2 * math.pi * x / L), eps, E=E)
    top = b.w.max()
    assert top > 1.5e-3 and np.max(np.abs(b.w + b.w[::-1])) < 1e-9 * top and abs(b.w[40]) < 1e-9 * top
    EI = E * math.pi * d ** 4 / 64
    assert -4 * math.pi ** 2 < b.N * L ** 2 / EI < 0


def test_the_sag_of_a_cold_wire():
    """1.63 mm, 20 cm under its weight: qL⁴/(384 EI) = 18.236 µm (18.234 in the design), the shape (1 − 4x²/L²)²."""
    d, L = 1.63e-3, 0.2
    q = COPPER_IACS["density"] * math.pi * d * d / 4 * 9.81
    s = CW.bow(d, L, lambda x, w: 0 * x - q, 0.0, E=E)
    want = q * L ** 4 / (384 * E * math.pi * d ** 4 / 64)
    assert want == pytest.approx(18.236e-6, abs=2e-9)
    assert -s.w.min() == pytest.approx(want, rel=2e-4)
    assert np.allclose(s.w, -want * (1 - 4 * s.x ** 2 / L ** 2) ** 2, atol=2e-4 * want)


def test_a_taut_wire():
    """A pre-tension of 3e-4 (0.2 mm, 0.5 m): the clamped beam under tension in closed form, N = EA·3e-4 to the sag's
    stretching (240 elements: the clamps' zone √(EI/N) is 2.9 mm of 500)."""
    d, L, q = 0.2e-3, 0.5, 1e-2
    s = CW.bow(d, L, q, -3e-4, E=E, n=240)
    EI, N = E * math.pi * d ** 4 / 64, s.N
    assert N == pytest.approx(E * math.pi * d * d / 4 * 3e-4, rel=1e-2)
    k = math.sqrt(N / EI)
    u = k * L / 2
    mid = q / (N * k * k) * (u * u / 2 - u * (math.cosh(u) - 1) / math.sinh(u))
    assert s.w[s.w.size // 2] == pytest.approx(mid, rel=1e-5)
    assert mid == pytest.approx(q * L * L / (8 * N), rel=0.1)


def test_a_load_that_depends_on_the_place_and_the_bow_against_a_boundary_value_solver():
    """A gap's field that falls off along the wire and with the bow, a warm wire: scipy's ``solve_bvp`` on the full
    equations with the tension as an unknown (1e-6 of the bow), and the convergence with the elements."""
    d, L, eps = 0.376e-3, 0.15, 7e-4
    EI, EA = E * math.pi * d ** 4 / 64, E * math.pi * d * d / 4

    def q(x, w):
        return 0.6 * np.exp(-(x / 0.03) ** 2) / (1 + (w / 0.008) ** 2) - 9.7e-3

    s = CW.bow(d, L, q, eps, E=E, n=80)

    # states: w, w', w'', w''', ∫½w'² dx; the parameter N; all scaled by L
    def f(x, y, p):
        N = p[0] * EI / L ** 2
        return np.vstack([y[1], y[2], y[3], (N * y[2] * L ** 2 + q(x * L, y[0] * L) * L ** 3) / EI, 0.5 * y[1] ** 2])

    def bc(a, b, p):
        N = p[0] * EI / L ** 2
        return np.array([a[0], a[1], b[0], b[1], a[4], N / EA - (b[4] - eps)])

    x = np.linspace(-0.5, 0.5, 201)
    w0 = np.interp(x * L, s.x, s.w) / L * 0.9
    y0 = np.vstack([w0, np.gradient(w0, x), np.gradient(np.gradient(w0, x), x), 0 * x, 0 * x])
    b = solve_bvp(f, bc, x, y0, p=[s.N * L ** 2 / EI], tol=1e-9, max_nodes=50_000)
    assert b.status == 0
    W = b.sol(s.x / L)[0] * L
    top = np.max(np.abs(W))
    assert 2e-3 < top < 5e-3 and np.max(np.abs(s.w - W)) < 1e-6 * top
    assert s.N == pytest.approx(b.p[0] * EI / L ** 2, rel=1e-5)
    c = CW.bow(d, L, q, eps, E=E, n=20)
    assert c.w[10] == pytest.approx(s.w[40], rel=1e-4)


def test_the_sheet_s_moduli_bound_the_bow():
    """The buckled bow does not depend on E (a pure geometry); a cold sag goes as 1/E: 110 and 130 GPa."""
    a, b = (CW.bow(0.376e-3, 0.2, 1e-7, 1e-3, E=CU_ETP[k]).w.max() for k in ("E_soft", "E_hard"))
    assert a == pytest.approx(b, rel=1e-5)
    a, b = (CW.bow(1.63e-3, 0.2, 1e-3, 0.0, E=CU_ETP[k]).w.max() for k in ("E_soft", "E_hard"))
    assert a / b == pytest.approx(130 / 110, rel=1e-4)


def test_refusals():
    ok = dict(E=E)
    for a in ((0.0, 0.2, 1.0, 0.0), (1e-3, 0.0, 1.0, 0.0), (0.03, 0.2, 1.0, 0.0), (1e-3, 0.2, 1.0, float("nan"))):
        _raises("clamped_wire.bad_input", CW.bow, *a, **ok)
    _raises("clamped_wire.bad_input", CW.bow, 1e-3, 0.2, 1.0, 0.0, E=E, n=2)
    for a in ((0.0, 0.2), (1e-3, 0.0), (-1e-3, 0.2), (float("nan"), 0.2), (1e-3, float("inf"))):
        _raises("clamped_wire.bad_input", CW.buckling_strain, *a)
    _raises("clamped_wire.bad_input", CW.bow, 1e-3, 0.2, lambda x, w: x * np.nan, 0.0, E=E)
    e = _raises("clamped_wire.large_bow", CW.bow, 0.376e-3, 0.2, 1e-6, 0.03, E=E)
    assert data_of(e)["w"] > 0.02
    # a load that grows with the bow faster than the bending resists: the straight wire balances, but not stably; a load
    # that jumps back and forth at one deflection has no equilibrium
    _raises("clamped_wire.no_solution", CW.bow, 0.376e-3, 0.2, lambda x, w: 400.0 * w, 0.0, E=E)
    _raises("clamped_wire.no_solution", CW.bow, 0.376e-3, 0.2, lambda x, w: np.where(w < 1e-4, 1e-1, -1e-1), 0.0, E=E)
