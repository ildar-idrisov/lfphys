# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.em.magnetostatics`` (EX4 step E-B): every result against a closed form or a second method, the measured
agreement in each test's docstring (Docker ``lfphys-viz``, CPU, 2026-12-07)."""

import math
from types import SimpleNamespace

import mpmath
import numpy as np
import pytest
from scipy.integrate import quad
from scipy.optimize import brentq

from lfphys.codes import code_of
from lfphys.core.em import magnetostatics as ms

MU0 = ms.MU0


def _ld_curve():
    from lfphys.theories.models.iron_core import ld_material
    m = ld_material()
    return ms.LangevinCurve(m.kappa, m.a, m.Js), m


# ------------------------------------------------------------------------------------------------------------------
# the material

def test_langevin_against_mpmath():
    """L, L', ln(sinh x/x), L/x against mpmath at 40 digits from 1e-8 to 1e4, densely over 0.45–2 (series below 0.5,
    closed forms above). The tolerance is derived from the cancellation, not fixed: 8 ε κ(x), κ the condition number of
    the branch's sum (Σ|terms|/|result| of the closed forms, e.g. (coth x + 1/x)/L(x) = 25 at x = 0.5 and 57 for
    G = x − ln 2 − ln x + ln(1 − e^{−2x}); 1 for the series, whose terms alternate and fall by (x/π)² ≤ 0.026), which
    covers every libm result off by 2 ulp (≤ 2 ε κ, review R-E4b c13: 1.0 ε κ) and the branch's roundings, twice over.
    Measured on the Docker image's CPU (no AVX-512): at most 1.5 ε κ (series) and 1.1 ε κ (closed forms)."""
    eps = np.finfo(float).eps
    xs = np.concatenate([np.geomspace(1e-8, 1e4, 400), np.linspace(0.45, 2.0, 156), [0.4999999, 0.5, 0.5000001]])
    L, dL, G, Lx = ms._langevin(xs)
    with mpmath.workdps(40):
        for i, x in enumerate(xs):
            X = mpmath.mpf(float(x))
            coth, csch2 = mpmath.coth(X), 1 / mpmath.sinh(X) ** 2
            Le = coth - 1 / X
            dLe = 1 / X ** 2 - csch2
            Ge = mpmath.log(mpmath.sinh(X) / X)
            if x < 0.5:                                # the series
                kL = kdL = kG = 1.0
            else:                                      # the closed forms' sums (exact terms, by mpmath)
                kL = float((coth + 1 / X) / Le)
                kdL = float((1 / X ** 2 + csch2) / dLe)
                kG = float((X + mpmath.log(2) + abs(mpmath.log(X)) + abs(mpmath.log(1 - mpmath.exp(-2 * X)))) / Ge)
            for v, e, k in ((L[i], Le, kL), (dL[i], dLe, kdL), (G[i], Ge, kG), (Lx[i], Le / X, kL)):
                assert abs(v - float(e)) <= 8 * eps * k * abs(float(e)) + 1e-300, (x, v, float(e), k)
    assert np.all(ms._langevin(np.zeros(1))[0] == 0.0)


def test_curve_is_the_fitted_cores_initial_branch():
    """LangevinCurve(cells of ``ld_material``) is the energy-based model's initial curve (a second implementation in
    ``theories.models.iron_core``): B within 2.2e-16 T over 0–3000 A/m (tolerance 1e-14); µ_s = B/H; µ_d against
    central differences (1e-6 relative away from the kinks); w' = ∫₀^H B dH against adaptive quadrature (1e-10)."""
    curve, m = _ld_curve()
    H = np.linspace(0.0, 3000.0, 3001)
    B, mus, mud, wp = curve.eval(H)
    ref = m.branch("initial", H, 3000.0)
    assert np.max(np.abs(B - ref)) < 1e-14
    assert np.allclose(mus[1:] * H[1:], B[1:], rtol=1e-13, atol=0)
    kinks = np.asarray(m.kappa)
    Hs = np.array([7.3, 33.1, 151.7, 523.9, 1777.7])
    assert np.min(np.abs(Hs[:, None] - kinks[None, :])) > 1e-3
    d = 1e-4
    fd = (curve.eval(Hs + d)[0] - curve.eval(Hs - d)[0]) / (2 * d)
    assert np.allclose(curve.eval(Hs)[2], fd, rtol=1e-6)
    for h in (0.5, 80.0, 970.0, 2500.0):
        val = quad(lambda x: float(curve.B(np.array(x))), 0.0, h, limit=400, points=[k for k in kinks if k < h],
                   epsabs=0, epsrel=1e-13)[0]
        assert float(curve.eval(np.array(h))[3]) == pytest.approx(val, rel=1e-10)


# ------------------------------------------------------------------------------------------------------------------
# closed forms against second methods

def test_lorenz_against_maxwell_loops():
    """Lorenz's current sheet (Nagaoka's coefficient by SciPy's elliptic integrals) against the double integral of
    Maxwell's formula for coaxial circles over the sheet, 2(N/ℓ)² ∫₀^ℓ (ℓ − u) M(a, a, u) du, written independently in
    mpmath (50 digits, tanh–sinh quadrature for the logarithmic end): within 1e-13 for ℓ/a = 0.2 … 20 (tolerance
    1e-12); ``maxwell_loops`` against the same mpmath formula (1e-14); the long-solenoid limit k_N → 1 − 4d/(3πℓ)."""
    with mpmath.workdps(50):

        def M(a, b, d):
            d = max(d, mpmath.mpf("1e-20"))    # tanh–sinh nodes near 0, where m would round to 1 (∫ < 1e-18)
            m = 4 * a * b / ((a + b) ** 2 + d * d)
            k = mpmath.sqrt(m)
            return 4e-7 * mpmath.pi * mpmath.sqrt(a * b) * ((2 / k - k) * mpmath.ellipk(m) - 2 / k * mpmath.ellipe(m))

        mu_ratio = MU0 / 4e-7 / math.pi                    # CODATA µ₀ against 4π·10⁻⁷ (a relative 5.5e-10)
        for a, length in ((1.0, 0.2), (1.0, 1.0), (1.0, 2.0), (0.5, 3.0), (1.0, 20.0)):
            A, Lm = mpmath.mpf(a), mpmath.mpf(length)
            val = 2 * mpmath.quad(lambda u: (Lm - u) * M(A, A, u), [0, Lm]) / Lm ** 2
            assert float(val) * mu_ratio == pytest.approx(ms.lorenz_solenoid(a, length, 1.0), rel=1e-12)
        for a, b, d in ((1.0, 0.7, 0.3), (0.02, 0.025, 0.001), (1.0, 1.0, 1e-3)):
            assert ms.maxwell_loops(a, b, d) == pytest.approx(float(M(a, b, d)) * mu_ratio, rel=1e-13)
    q = 2e-3
    assert ms.nagaoka(q) == pytest.approx(1 - 4 * q / (3 * math.pi), rel=3e-6)


def _square_loops_line_integral(s1, s2, u, n=200):
    """Neumann's double line integral (µ₀/4π) ∮∮ dl·dl'/r over two coaxial square loops, every side by Gauss–Legendre
    with n points (a second method for the closed form: no use of the parallel-filament formula)."""
    x, w = np.polynomial.legendre.leggauss(n)
    t = 0.5 * (x + 1)

    def loop(s, z):
        P, D, W = [], [], []
        corners = [(-s, -s), (s, -s), (s, s), (-s, s), (-s, -s)]
        for (x0, y0), (x1, y1) in zip(corners[:-1], corners[1:]):
            P.append(np.c_[x0 + t * (x1 - x0), y0 + t * (y1 - y0), np.full(n, z)])
            D.append(np.tile([x1 - x0, y1 - y0, 0.0], (n, 1)))
            W.append(0.5 * w)
        return np.vstack(P), np.vstack(D), np.concatenate(W)
    P1, D1, W1 = loop(s1, 0.0)
    P2, D2, W2 = loop(s2, u)
    r = np.linalg.norm(P1[:, None, :] - P2[None, :, :], axis=-1)
    return MU0 / (4 * math.pi) * float(np.sum(W1[:, None] * W2[None, :] * (D1 @ D2.T) / r))


def test_square_turns_closed_forms():
    """Neumann's formula for square turns: the general pair (s1 ≠ s2) equals the equal-sides form at s1 = s2 (1e-15)
    and the double line integral over the loops by Gauss–Legendre (a second method, 200 points per side: ≤ 5e-15
    measured, tolerance 1e-12); a thick square winding tends to the square current sheet as its thickness → 0 (1.6e-5 at
    t = 1 µm); the offsets' Gauss rule, split at the logarithmic kink d₂ = d₁, converges geometrically: LD's 562 15
    (sharp corners) 31.52898486, 31.52898515, 31.52898517 mH at n = 8, 12, 16 (review R-E4b's independent quadrature:
    31.5289852 mH); ``square_mutual`` of a winding with itself is ``square_coil``, and symmetric in its two windings."""
    import warnings

    from scipy.integrate import IntegrationWarning
    assert float(ms.square_loops_general(0.03, 0.03, 0.01)) == pytest.approx(float(ms.square_loops(0.03, 0.01)),
                                                                             rel=1e-14)
    for s1, s2, u in ((0.03, 0.03, 0.01), (0.022, 0.031, 0.004), (0.025, 0.025, 0.07)):
        assert float(ms.square_loops_general(s1, s2, u)) == pytest.approx(_square_loops_line_integral(s1, s2, u),
                                                                          rel=1e-12)
    with warnings.catch_warnings():                  # t = 1 µm: QUADPACK's roundoff note on a 1e-7 m kink, harmless
        warnings.simplefilter("ignore", IntegrationWarning)
        thin = ms.square_coil(0.03, 1e-6, 0.07, 1000, n=8)
    assert thin == pytest.approx(ms.square_sheet_solenoid(0.03 + 0.5e-6, 0.07, 1000), rel=5e-5)
    L = [ms.square_coil(0.021924717, 0.0091629786, 0.07, 1000, n=n) for n in (8, 12, 16)]
    assert abs(L[1] - L[0]) < 2e-8 * L[2] and abs(L[2] - L[1]) < 3e-9 * L[2]
    assert L[2] == pytest.approx(31.5289852e-3, rel=1e-8)
    p, t = 0.021924717, 0.0091629786
    M12 = ms.square_mutual(p, t, (0.0, 0.07), 1000, p + 0.01, 0.5 * t, (0.09, 0.12), 300, n=8)
    M21 = ms.square_mutual(p + 0.01, 0.5 * t, (0.09, 0.12), 300, p, t, (0.0, 0.07), 1000, n=8)
    assert M12 == pytest.approx(M21, rel=1e-10)
    assert ms.square_mutual(p, t, (0.0, 0.07), 1000, p, t, (0.0, 0.07), 1000, n=8) == L[0]


# ------------------------------------------------------------------------------------------------------------------
# the solver against closed forms

def test_air_solenoid_against_lorenz():
    """A circular current-sheet solenoid (a = 1, ℓ = 2; the circle cuts the cells: a non-conforming grid, entering
    only through the exact currents across the grid's faces) against Lorenz's formula, box ±20 a. Two errors add: the
    near grid's (falling with h) and the graded far grid's (its cells do not depend on h, review R-E4b N1), which no
    refinement of h removes. Measured: −6.99 %, −1.367 % at a/5, a/10 with growth 1.3 (the default); at a/10 with
    growth 1.15 and 1.08, −1.573 % and −1.640 %: the far grid at growth 1.3 adds +0.2…0.3 % (the same at a/20:
    −0.313 % against −0.499 %), so the error stalls near −0.3 % at a/15…a/20 and two grids give no order. Asserted: the
    error at a/10 within 2 %, its fall from a/5 (more than fourfold), and the far grid's floor at a/10 (growth 1.3
    against 1.15: between 0.1 % and 0.4 %)."""
    a, length = 1.0, 2.0
    ref = ms.lorenz_solenoid(a, length, 1.0)
    err = {}
    for h, growth in ((0.2, 1.3), (0.1, 1.3), (0.1, 1.15)):
        g = ms.Grid(ms.axis([-a, 0, a], h, -20, 20, growth), ms.axis([-a, 0, a], h, -20, 20, growth),
                    ms.axis([-length / 2, 0, length / 2], h, -20, 20, growth))
        w = ms.Winding(2, (0, 0), (-length / 2, length / 2), (a, a), 0.0, 1.0, shape="circle")
        s = ms.Magnetostatics(g, sources=[w]).solve([1.0])
        err[h, growth] = s.psi[0] / ref - 1
    assert -0.02 < err[0.1, 1.3] < 0.0 and abs(err[0.1, 1.3]) < 0.25 * abs(err[0.2, 1.3]), err
    assert 1e-3 < err[0.1, 1.3] - err[0.1, 1.15] < 4e-3, err


def _ld_coil(key="562_15", shape="wound", lw=0.07, fill=0.6, leg="left"):
    from lfphys.theories.models.iron_core import LD_COILS
    c15 = LD_COILS["562_15"]
    p = ms.coil_section(c15["turns"], c15["wire"], lw, fill, shape=shape, R=c15["R"])["p"]
    c = LD_COILS[key]
    sec = ms.coil_section(c["turns"], c["wire"], lw, fill, shape=shape, bore=p)
    y0 = 0.04 + (0.08 - lw) / 2
    return {"leg": leg, "p": sec["p"], "t": sec["t"], "span": (y0, y0 + lw), "turns": c["turns"], "shape": shape,
            "name": key}


def test_air_square_winding_against_neumann():
    """LD's 562 15 as a winding of sharp-cornered square turns (bore 2.192 cm, 9.16 mm thick, 7 cm long, 1000 turns),
    alone, a conforming grid: the inductance at 5 and 3.33 mm (32.879, 32.145 mH; 2.5 and 2 mm give 31.892, 31.769 mH:
    three-grid orders 2.04, 1.81, review R-E4b c02), Richardson-extrapolated for second order, against Neumann's
    formula (``square_coil``, 31.52899 mH): +9.2e-4 with the far grid graded by 1.3 per cell (the default), +2.1e-4
    with 1.15, +4.8e-5 with 1.08 — the part Richardson leaves is the graded far grid's floor (review R-E4b N1), which
    falls as (growth − 1)^2.2 and does not depend on h. Asserted: 1.5e-3 at growth 1.3, 4e-4 at 1.15."""
    c = _ld_coil(shape="rect")
    neu = ms.square_coil(c["p"], c["t"], 0.07, 1000, n=8)
    for growth, tol in ((1.3, 1.5e-3), (1.15, 4e-4)):
        L = []
        for h in (0.005, 0.0033333333):
            p = ms.u_core_problem([c], None, h, growth=growth)
            L.append(p.solve([1.0]).psi[0])
        rich = L[1] + (L[1] - L[0]) * 0.0033333333 ** 2 / (0.005 ** 2 - 0.0033333333 ** 2)
        assert rich == pytest.approx(neu, rel=tol)
        assert L[0] > L[1] > rich > neu


def test_mutual_inductance_against_neumann():
    """The mutual inductance — the off-diagonal entry every leakage and coupling result rests on (review R-E4b V1) —
    of two coaxial windings of sharp-cornered square turns in air (562 14's section: 500 turns, bore half-side
    2.192 cm, 9.35 mm thick, 7 cm long; the second 1.5 cm above the first) against Neumann's formula over both windings
    (``square_mutual``: 0.782466 mH): the solver's matrix at 5 mm cells −0.07 % (review R-E4b c10: −0.07, −0.14, −0.12 %
    at 5, 3.33, 2.5 mm), tolerance 0.3 %; the matrix symmetric (the solver's M₁₂ against M₂₁ before symmetrising)."""
    c = _ld_coil("562_14", shape="rect")
    s1 = c["span"]
    s2 = (s1[1] + 0.015, s1[1] + 0.085)
    neu = ms.square_mutual(c["p"], c["t"], s1, 500, c["p"], c["t"], s2, 500, n=8)
    p = ms.u_core_problem([dict(c, span=s1), dict(c, span=s2, name="upper")], None, 0.005)
    L, asym = p.solve([1.0, 0.0]).inductance()
    assert L[0, 1] == pytest.approx(neu, rel=3e-3)
    assert asym < 1e-8


def test_sphere_in_uniform_field():
    """A sphere of µr = 1000 (staircased by the octants) in a uniform field: B at the centre 1.1275, 1.0660, 1.0441
    times the closed form 3µr/(µr + 2) µ₀H₀ at R/8, R/16, R/24 cells: first order (observed orders 0.95, 1.00; the
    staircase's equipotential envelope), Richardson (p = 1) of the two finest grids 1.0002 (tolerance 0.5 %: the design
    §2.7's accuracy, met with the third grid, review R-E4b V2; not second order: a staircased body is first order);
    the field outside on the axis at 2R against the dipole's (closed form): 1.0336, 1.0201 at R/8, R/16, Richardson
    1.0065."""
    mur, R = 1000.0, 1.0
    ref = ms.sphere_in_field(mur, 1.0)
    bc, bo = [], []
    for n in (8, 16, 24):
        ax = ms.axis([-R, 0.0, R], R / n, -10, 10, growth=1.25)
        g = ms.Grid(ax, ax, ax)
        p = ms.Magnetostatics(g, iron=[(ms.Sphere((0, 0, 0), R), ms.Linear(mur))],
                              sources=[ms.UniformField((0, 0, 1.0))])
        s = p.solve([1.0])
        B = s.cell_B()
        i0 = int(np.argmin(np.abs(g.xc - 0.0)))
        k2 = int(np.argmin(np.abs(g.zc - 2.0)))
        bc.append(B[i0, i0, i0, 2] / ref["B_in"])
        z = g.zc[k2]
        bo.append(B[i0, i0, k2, 2] / (MU0 * (1.0 + 2 * ref["m_over_R3"] * R ** 3 / (4 * math.pi * z ** 3))))
    assert 1.0 < bc[2] < bc[1] < bc[0]
    orders = (math.log((bc[0] - 1) / (bc[1] - 1)) / math.log(2), math.log((bc[1] - 1) / (bc[2] - 1)) / math.log(1.5))
    assert all(0.8 < q < 1.2 for q in orders), orders
    assert 3 * bc[2] - 2 * bc[1] == pytest.approx(1.0, abs=5e-3)
    assert 2 * bo[1] - bo[0] == pytest.approx(1.0, abs=1e-2)


def test_toroid_linear():
    """N = 100 turns on a ring a = 1, b = 2, h = 1 of µr = 1000 (staircased): 0.8648, 0.9310, 0.9550 of
    µ₀µr N² h ln(b/a)/2π with 8, 16, 24 cells per unit (first order: observed orders 0.97, 1.05), Richardson (p = 1)
    of the two finest grids 1.0030 (tolerance 0.5 %, the design §2.7's accuracy with the third grid, review R-E4b V2);
    the air toroid (µr = 1, the winding's sheets on staircased faces) 0.937, 0.964 at 8, 16 → 0.990 (two grids,
    tolerance 1.2 %)."""
    a, b, hh = 1.0, 2.0, 1.0
    for mur, tol, cells in ((1000.0, 0.005, (16, 24)), (1.0, 0.012, (8, 16))):
        r = []
        for n in ((8,) if mur > 1 else ()) + cells:
            ax = ms.axis([-b, -a, 0, a, b], 1.0 / n, -8, 8)
            g = ms.Grid(ax, ax, ms.axis([-hh / 2, 0, hh / 2], 1.0 / n, -8, 8))
            iron = [(ms.Ring(0, 0, a, b, -hh / 2, hh / 2), ms.Linear(mur))] if mur > 1 else []
            s = ms.Magnetostatics(g, iron=iron, sources=[ms.ToroidalWinding(0, 0, a, b, -hh / 2, hh / 2, 100.0)]
                                  ).solve([1.0])
            r.append(s.psi[0] / ms.toroid(mur, 100.0, hh, a, b))
        assert all(x < y for x, y in zip(r[:-1], r[1:])) and r[-1] < 1.0
        n0, n1 = cells
        assert (n1 * r[-1] - n0 * r[-2]) / (n1 - n0) == pytest.approx(1.0, abs=tol)


def _gapped_frame(g, h, mur=1e5, N=100):
    """A square frame 10 × 10 cm of 2 × 2 cm limbs, a gap g across its right leg at mid-height, the winding (3 mm thick,
    5 cm long) around the gap; half model on the mid-plane."""
    W, a, D = 0.10, 0.02, 0.02
    zc = D / 2
    y0, y1 = 0.05 - g / 2, 0.05 + g / 2
    p_, t_ = 0.0105, 0.003
    xc = W - a / 2
    xs = [0, a, W - a, W, xc - p_, xc + p_, xc - p_ - t_, xc + p_ + t_]
    ys = [0, a, W - a, W, 0.025, 0.075, y0, y1]
    zs = [zc, D, zc + p_, zc + p_ + t_]
    gz = ms.axis(zs + [zc - 0.02], h, zc - 0.5, 0.6)
    grid = ms.Grid(ms.axis(xs, h, -0.5, 0.6), ms.axis(ys, h, -0.5, 0.6, refine=[((y0, y1), g / 4)]),
                   gz[gz >= zc - 1e-12])
    m = ms.Linear(mur)
    iron = [(ms.Box(0, a, 0, W, 0, D), m), (ms.Box(0, W, 0, a, 0, D), m), (ms.Box(0, W, W - a, W, 0, D), m),
            (ms.Box(W - a, W, 0, y0, 0, D), m), (ms.Box(W - a, W, y1, W, 0, D), m)]
    w = ms.Winding(1, (xc, zc), (0.025, 0.075), (p_, p_), t_, N, shape="rect")
    bnd = {f: "dirichlet" for f in ms._FACES}
    bnd["z-"] = "neumann"
    L = ms.Magnetostatics(grid, iron=iron, sources=[w], boundary=bnd, symmetry=2).solve([1.0]).psi[0]
    return L, ms.gapped_core(N, a * a, 4 * (W - a), g, mur)


def test_gapped_core_against_the_magnetic_circuit():
    """A gapped frame (µr = 1e5, the winding around the gap) against the magnetic circuit N²/(l/µA + g/µ₀A): L/L_c =
    1.700, 1.284, 1.178 at g = 4, 1, 0.5 mm (2.5 mm cells; 1.683, 1.277, 1.174 at 1.25 mm): always above 1 (the
    fringing flux beside the gap adds permeance: the correction's sign) and tending to 1 as g → 0, (L/L_c − 1)/g
    growing only slowly (0.17, 0.28, 0.35 per mm), as the logarithmic fringing permeance of the gap's edges does.
    The size (review R-E4b T4): the textbook fringing factor F = 1 + (g/√A) ln(2G/g) (McLyman, Transformer and
    Inductor Design Handbook, for a gap in a limb of section A inside a winding of length G = 5 cm; named, not read:
    a rough engineering estimate) gives 1.644, 1.230, 1.132; L/(L_c F) = 1.034, 1.044, 1.040 (the rest plausibly the
    winding's own air flux, which F leaves out): asserted within 1–1.1, so a fringing permeance wrong by a factor of
    two fails."""
    r = [(g, _gapped_frame(g, 0.0025)) for g in (4e-3, 1e-3, 0.5e-3)]
    q = [L / Lc for g, (L, Lc) in r]
    assert q[0] > q[1] > q[2] > 1.0
    assert q[2] < 1.25
    slope = [(x - 1) / (g * 1e3) for (g, _), x in zip(r, q)]
    assert slope[0] < slope[1] < slope[2] < 2.5 * slope[0]
    for (g, _), x in zip(r, q):
        F = 1 + g / 0.02 * math.log(2 * 0.05 / g)
        assert 1.0 < x / F < 1.1, (g, x, F)


def _column(g, N=200, ell=0.1, a=0.02, I=1.0, h=0.004):
    """A 1-D magnetic circuit made exact: an iron column filling a box of section a × a (superconducting side walls)
    between two permeable walls, the winding's sheet around the whole section, an air gap g across it."""
    curve, _ = _ld_curve()
    zg = 0.03
    gx = np.linspace(0, a, 6)
    gz = np.unique(np.concatenate([np.linspace(0, zg, 8), np.linspace(zg, zg + g, 3), np.linspace(zg + g, ell, 15)]))
    grid = ms.Grid(gx, gx, gz)
    iron = [(ms.Box(-1, 1, -1, 1, 0, zg), curve), (ms.Box(-1, 1, -1, 1, zg + g, ell), curve)]
    w = ms.Winding(2, (a / 2, a / 2), (0.0, ell), (a, a), 0.0, N)
    bnd = {"x-": "neumann", "x+": "neumann", "y-": "neumann", "y+": "neumann", "z-": "dirichlet", "z+": "dirichlet"}
    return ms.Magnetostatics(grid, iron=iron, sources=[w], boundary=bnd), curve


@pytest.mark.parametrize("I", [0.05, 2.0, 40.0])
def test_nonlinear_column_is_its_magnetic_circuit(I):
    """The gapped column (LD's fitted curve, 200 turns, ℓ = 10 cm, g = 0.5 mm) from below the knee to deep saturation
    (NI = 10, 400, 8000 A: B = 0.022, 0.85, 1.91 T): Newton's method converges in 3–8 steps from φ = 0; Ψ, the
    secant and incremental inductances, W and W' against the exact 1-D solution H_i(ℓ − g) + H_g g = NI,
    B(H_i) = µ₀H_g (brentq), within 1e-9 relative."""
    N, ell, a, g = 200, 0.1, 0.02, 0.5e-3
    prob, curve = _column(g, N, ell, a)
    s = prob.solve([I], tol=1e-10)
    f = lambda Hi: Hi * (ell - g) + float(curve.B(np.array(Hi))) / MU0 * g - N * I
    Hi = brentq(f, 0.0, N * I / (ell - g), xtol=1e-14, rtol=1e-15)
    B, mus, mud, wp = (float(v) for v in curve.eval(np.array(Hi)))
    A = a * a
    psi = N * A * B
    Linc = N * A * mud * N / ((ell - g) + g * mud / MU0)
    W = A * ((ell - g) * (B * Hi - wp) + g * B * B / (2 * MU0))
    assert len(s.history) <= 12
    assert s.psi[0] == pytest.approx(psi, rel=1e-9)
    assert s.inductance("secant")[0][0, 0] == pytest.approx(psi / I, rel=1e-9)
    assert s.inductance("incremental")[0][0, 0] == pytest.approx(Linc, rel=1e-8)
    assert s.W == pytest.approx(W, rel=1e-9)
    assert s.W + s.Wco == pytest.approx(psi * I, rel=1e-12)


def test_nonlinear_toroid_against_the_ring_integral():
    """LD's curve on the ring a = 5, b = 10, h = 5 cm (staircased), 500 turns at 1 A (H from 796 A/m at the outer radius
    to 1592 A/m at the inner: 1.0–1.25 T, saturating): Ψ against N h ∫_a^b B(NI/2πr) dr (the ring's exact 1-D
    solution: H = NI/2πr for any isotropic µ(|H|)); 4 and 8 cells across the ring's width give 0.785 and 0.889 of it
    (first order: the staircased ring), Richardson 0.992; Newton's method 5 steps."""
    curve, _ = _ld_curve()
    a, b, hh, N, I = 0.05, 0.10, 0.05, 500, 1.0
    ref = N * hh * quad(lambda r: float(curve.B(np.array(N * I / (2 * math.pi * r)))), a, b, epsrel=1e-12,
                        limit=200)[0]
    r = []
    for n in (4, 8):
        hcell = (b - a) / n
        ax = ms.axis([-b, -a, 0, a, b], hcell, -0.6, 0.6)
        g = ms.Grid(ax, ax, ms.axis([-hh / 2, 0, hh / 2], hcell, -0.6, 0.6))
        p = ms.Magnetostatics(g, iron=[(ms.Ring(0, 0, a, b, -hh / 2, hh / 2), curve)],
                              sources=[ms.ToroidalWinding(0, 0, a, b, -hh / 2, hh / 2, N)])
        s = p.solve([I])
        assert len(s.history) <= 12
        r.append(s.psi[0] / ref)
    assert r[0] < r[1] < 1.0
    assert 2 * r[1] - r[0] == pytest.approx(1.0, abs=0.015)


# ------------------------------------------------------------------------------------------------------------------
# identities of the solution

@pytest.fixture(scope="module")
def ld_pair():
    """562 14 and 562 15 on the U-core with its yoke, LD's curve, a coarse grid (1 cm): an operating point near the
    permeability's maximum (NI = 50 A on 562 14, −30 A on 562 15)."""
    curve, _ = _ld_curve()
    p = ms.u_core_problem([_ld_coil("562_14"), _ld_coil("562_15", leg="right")], curve, 0.01, ext=0.3)
    return p, p.solve([0.1, -0.03], tol=1e-10)


def test_energy_coenergy_and_secant(ld_pair):
    """The field's energy from the field: W = Σ_octants (V/8)(B·H − w'(|H|)), summed here over the octants' B and H
    (``octant_B``, the edges' h/l, the materials' w'), equals ``Solution.W`` (7e-16 measured, tolerance 1e-12);
    W + W' = Σ Ψ_k I_k, which holds only for a solved field (the difference is −φᵀGᵀb̃, the residual of div B = 0):
    4e-16 measured (1e-15 on the gapped column, 0.02–1.9 T), tolerance 1e-11, and broken by 1.2e-3 when the potential
    is scaled by 1.001 (so the check can fail; review R-E4b T2: the identity used to be the definition of W). The
    secant matrix reproduces the flux linkages (Ψ = L_sec I: 1.4e-14), both matrices symmetric (3e-14, 3e-13)."""
    p, s = ld_pair
    H = p._octant_H(s.h, np.arange(p.mat.size))
    Bo = s.octant_B()
    wp = 0.5 * p.mu_lin * np.sum(H * H, axis=-1)
    for m in np.unique(p.mat[p.nl]):                          # the core's boxes (each its own entry, LD's curve)
        o = p.nl[p.mat[p.nl] == m]
        wp[o] = p.materials[m].eval(np.sqrt(np.sum(H[o] ** 2, axis=-1)))[3]
    W_oct = p.symmetry * float(np.sum(p._V8 * (np.sum(Bo * H, axis=-1) - wp)))
    Wco_oct = p.symmetry * float(np.sum(p._V8 * wp))
    assert W_oct == pytest.approx(s.W, rel=1e-12) and Wco_oct == pytest.approx(s.Wco, rel=1e-12)
    assert s.W + s.Wco == pytest.approx(float(s.psi @ s.currents), rel=1e-11)
    off = ms.Solution(p, 1.001 * s.phi, p.source(s.currents)[0], s.currents, [])
    assert abs((off.W + off.Wco) / float(off.psi @ off.currents) - 1) > 1e-4
    Ls, asym_s = s.inductance("secant")
    Li, asym_i = s.inductance("incremental")
    assert np.allclose(Ls @ s.currents, s.psi, rtol=1e-9, atol=0)
    assert asym_s < 1e-9 and asym_i < 1e-9


def test_leakage_and_coupling_are_inverse(ld_pair):
    """``coupling`` rebuilds the matrix's k from ``leakage``'s T-equivalent (1e-14 measured, tolerance 1e-12) for the
    turns ratio 500 : 1000 of the pair; with a magnetising inductance 1/1.24 of the 3-D one (the 1-D model's, review
    R-E4b L4) the coupling is lower, as a circuit with the 1-D branch has it."""
    p, s = ld_pair
    Li, _ = s.inductance("incremental")
    lk = ms.leakage(Li, (500, 1000))
    assert ms.coupling(lk["Ls1"], lk["Ls2"], lk["Lm1"], (500, 1000)) == pytest.approx(lk["k"], rel=1e-12)
    assert ms.coupling(lk["Ls1"], lk["Ls2"], lk["Lm1"] / 1.24, (500, 1000)) < lk["k"]


def test_slice_for_a_picture(ld_pair):
    """B on the core's mid-plane: the flux circulates (B_y up one leg, down the other, along x in the bars) and the
    flux through the left leg's section at its mid-height, Σ B_y ΔxΔz over the leg's cells (both halves), equals
    the flux the dual faces carry there (b̃ of the y-edges crossing the section): 7e-5 apart (the cell value is the
    octants' mean; tolerance 1e-3)."""
    p, s = ld_pair
    xs, ys, B = s.slice_B(2, 0.0201)
    assert B.shape == (xs.size, ys.size, 3)
    j = int(np.argmin(np.abs(ys - 0.08)))
    left = B[(xs > 0) & (xs < 0.04), j, 1]
    right = B[(xs > 0.11) & (xs < 0.15), j, 1]
    assert np.all(left * np.mean(left) > 0) and np.all(right * np.mean(right) > 0)
    assert np.mean(left) * np.mean(right) < 0
    g = p.grid
    Bc = s.cell_B()
    jc = int(np.argmin(np.abs(g.yc - 0.08)))
    ix = np.flatnonzero((g.xc > 0) & (g.xc < 0.04))
    kz = np.flatnonzero(g.zc < 0.04)
    flux_cells = 2 * float(np.sum(Bc[ix[:, None], jc, kz[None, :], 1] * g.dx[ix][:, None] * g.dz[kz][None, :]))
    jn = int(np.argmin(np.abs(g.y - g.yc[jc])))
    jn = jn if g.y[jn] < g.yc[jc] else jn - 1
    I, K = np.meshgrid(np.arange(g.shape[0]), np.arange(g.shape[2]), indexing="ij")
    sel = (g.x[I] >= 0) & (g.x[I] <= 0.04) & (g.z[K] <= 0.04)
    e = g.edge_y(I[sel], jn, K[sel])
    flux_edges = 2 * float(np.sum(s.bt[e]))
    assert flux_cells == pytest.approx(flux_edges, rel=1e-3)


def test_incremental_inductance_against_differences(ld_pair):
    """∂Ψ_k/∂I_l by central differences of two more solves (δI = 1e-5 of I) against the incremental matrix: 3e-11."""
    p, s = ld_pair
    Li, _ = s.inductance("incremental")
    I = s.currents
    for l in range(2):
        d = np.zeros(2)
        d[l] = 1e-5 * abs(I[l])
        sp_ = p.solve(I + d, tol=1e-12, phi0=s.phi)
        sm_ = p.solve(I - d, tol=1e-12, phi0=s.phi)
        fd = (sp_.psi - sm_.psi) / (2 * d[l])
        assert np.allclose(fd, Li[:, l], rtol=1e-8, atol=0), (fd, Li[:, l])


def test_energy_against_the_ramp(ld_pair):
    """The field's energy W against the work done by the sources along a ramp I(s) = s I₀: ∫₀¹ I₀ᵀ L_inc(s I₀) I₀ s ds
    by Gauss–Legendre on 12 and 24 points (the curve's kinks limit it): 2.5e-3 and 4.3e-4 measured; linear materials:
    W = ½ IᵀLI to 1e-11 (the inductance's solves stop at a relative residual of 1e-11)."""
    p, s = ld_pair
    x, w = np.polynomial.legendre.leggauss(24)
    sv = 0.5 * (x + 1)
    tot = 0.0
    phi = None
    for si, wi in zip(sv, 0.5 * w):
        r = p.solve(si * s.currents, phi0=phi, tol=1e-10)
        phi = r.phi
        Li, _ = r.inductance("incremental")
        tot += wi * si * float(s.currents @ Li @ s.currents)
    assert tot == pytest.approx(s.W, rel=2e-3)
    q = ms.u_core_problem([_ld_coil("562_14"), _ld_coil("562_15", leg="right")], ms.Linear(2000.0), 0.01, ext=0.3)
    r = q.solve([0.3, 0.2])
    L, _ = r.inductance()
    assert r.W == pytest.approx(0.5 * float(r.currents @ L @ r.currents), rel=1e-10)


def test_box_bracket_and_size():
    """The permeable box (φ = 0) and the superconducting box (b·n = 0) bracket an air coil's inductance: 562 15 at
    5 mm cells, the box 60 cm beyond the parts: 34.938 and 34.932 mH (1.7e-4 apart); 120 cm: 34.940 and 34.939 mH
    (2.5e-5 apart: the bracket closes as the box's size cubed, 7× here); (L_D + 2L_N)/3 moves by 1.6e-4, the far
    grid's own discretisation (its cells grow by 1.3 per cell). The 2 : 1 weight is a dipole's in a sphere, not
    verified for a box (review R-E4b N4: the ratio of the two boxes' errors comes out 1.28, 0.74, −0.29 for boxes 0.3,
    0.6, 1.2 m beyond the parts, the far grid's own error dominating beyond 0.6 m); the bracket's half-width bounds the
    box's error only; the far grid's floor (about +9e-4 for this coil at growth 1.3,
    ``test_ld_air_inductances_as_computed``) is apart."""
    c = _ld_coil()
    Ld = ms.u_core_problem([c], None, 0.005, boundary="dirichlet").solve([1.0]).psi[0]
    Ln = ms.u_core_problem([c], None, 0.005, boundary="neumann").solve([1.0]).psi[0]
    assert Ld > Ln and (Ld - Ln) / Ld < 1e-3
    est, half = ms.bracket(Ld, Ln)
    Ld2 = ms.u_core_problem([c], None, 0.005, boundary="dirichlet", ext=1.2).solve([1.0]).psi[0]
    Ln2 = ms.u_core_problem([c], None, 0.005, boundary="neumann", ext=1.2).solve([1.0]).psi[0]
    assert Ld2 > Ln2 and (Ld2 - Ln2) < 0.3 * (Ld - Ln)
    assert ms.bracket(Ld2, Ln2)[0] == pytest.approx(est, rel=3e-4)


# ------------------------------------------------------------------------------------------------------------------
# refusals

def test_refusals():
    with pytest.raises(ValueError) as e:
        ms.Linear(0.5)
    assert code_of(e.value) == "magnetostatics.bad_input"
    with pytest.raises(ValueError) as e:
        ms.Grid([0, 1, 1], [0, 1, 2], [0, 1, 2])
    assert code_of(e.value) == "magnetostatics.bad_input"
    with pytest.raises(ValueError) as e:
        ms.Winding(1, (0, 0), (1.0, 0.0), (0.1, 0.1), 0.0, 10)
    assert code_of(e.value) == "magnetostatics.bad_input"
    with pytest.raises(ValueError) as e:
        ms.coil_section(100, 1e-3, 0.05, 0.6, R=1e-6)
    assert code_of(e.value) == "magnetostatics.bad_input"
    with pytest.raises(MemoryError) as e:
        ax = np.linspace(0, 1, 200)
        ms.Grid(ax, ax, ax)
    assert code_of(e.value) == "magnetostatics.grid_too_large"
    prob, _ = _column(0.5e-3)
    with pytest.raises(RuntimeError) as e:
        prob.solve([40.0], max_newton=1)
    assert code_of(e.value) == "magnetostatics.no_convergence"
    # non-finite inputs (review R-E4b N2: they reached SuperLU as «Factor is exactly singular», uncoded)
    for bad in ([float("nan")], [float("inf")], [-float("inf")]):
        with pytest.raises(ValueError) as e:
            prob.solve(bad)
        assert code_of(e.value) == "magnetostatics.bad_input"
    for phi0 in (np.full(prob.grid.n_nodes, np.nan), np.zeros(3)):
        with pytest.raises(ValueError) as e:
            prob.solve([1.0], phi0=phi0)
        assert code_of(e.value) == "magnetostatics.bad_input"


def test_memory_estimate_and_refusal(monkeypatch):
    """The memory model against the measured peaks (review R-E4b N6; Docker, 8 GB container, one process per case,
    a solve and both inductance matrices of LD's U-core with 562 14 and 562 15; the peaks also in the comment at
    ``MEM_BASE``): the estimate is an upper envelope, 1.02–1.11 times each peak (asserted within 1–1.15). The largest
    grid ``MAX_NODES`` sets up within ``MAX_BYTES``; LD's core at 1.15 mm cells (6.01 GB measured, a 6.25 GB estimate)
    is beyond the limit; a problem over the limit is refused before its operators are assembled, with
    ``magnetostatics.grid_too_large`` (here with the limit lowered to 0.1 GB)."""
    measured = [  # (nodes, octants of nonlinear iron, peak bytes): LD's curve, air, linear µr 2500
        (87230, 25600, 256.5e6), (174798, 85248, 465.7e6), (325314, 202752, 878.3e6), (325314, 0, 585.5e6),
        (325314, 0, 595.8e6), (516460, 393600, 1504.9e6), (791856, 0, 1315.3e6), (791856, 0, 1340.0e6),
        (791856, 795600, 2542.8e6), (1359714, 0, 2209.0e6), (1359714, 1507840, 4463.4e6),
        (1696080, 2147040, 6009.5e6)]
    for n, nl, peak in measured:
        assert 1.0 < ms.memory_estimate(n, nl) / peak < 1.15, (n, nl, peak)
    assert ms.memory_estimate(ms.MAX_NODES) < ms.MAX_BYTES < ms.memory_estimate(1696080, 2147040)
    curve, _ = _ld_curve()
    p = ms.u_core_problem([_ld_coil("562_14")], curve, 0.02, ext=0.1)
    assert p.memory_bytes == ms.memory_estimate(p.grid.n_nodes, p.nl.size) and p.nl.size > 0
    monkeypatch.setattr(ms, "MAX_BYTES", 1e8)
    with pytest.raises(MemoryError) as e:
        ms.u_core_problem([_ld_coil("562_14")], curve, 0.02, ext=0.1)
    assert code_of(e.value) == "magnetostatics.grid_too_large"


class _FallingCurve:
    """A user's «material» whose B falls above 500 A/m (µ_d < 0): not a single-valued static curve of a magnet."""

    def eval(self, H):
        H = np.asarray(H, float)
        B = np.where(H < 500, 1e-3 * H, 0.5 - 1e-4 * (H - 500))
        mus = np.where(H > 0, B / np.where(H > 0, H, 1.0), 1e-3)
        mud = np.where(H < 500, 1e-3, -1e-4)
        wp = np.where(H < 500, 0.5e-3 * H * H, 125 + 0.5 * (H - 500) - 0.5e-4 * (H - 500) ** 2)
        return B, mus, mud, wp


def test_refusals_of_a_falling_curve():
    """A material with dB/dH < 0 where the field goes is refused with ``magnetostatics.bad_input`` (review R-E4b N3:
    it used to be solved silently, though the coenergy is then not convex and Newton's convergence not assured); the
    same material in its increasing part (below 500 A/m) is solved."""
    p = ms.u_core_problem([_ld_coil("562_14")], _FallingCurve(), 0.02, ext=0.1)
    with pytest.raises(ValueError) as e:
        p.solve([3.0])                             # NI = 1500 A: H above 500 A/m in the core
    assert code_of(e.value) == "magnetostatics.bad_input"
    s = p.solve([1e-3])                            # NI = 0.5 A: H ≪ 500 A/m everywhere
    assert np.isfinite(s.psi[0]) and s.psi[0] > 0


# ------------------------------------------------------------------------------------------------------------------
# LD's kit: the printed air inductances (compared, never tuned)

def test_ld_air_inductances_as_computed():
    """LD's 562 15 as wound on a sharp-cornered former (bore from its printed 9.5 Ω, 7 cm long, fill 0.6: assumptions,
    E-B notes): 5 and 3.33 mm cells, Richardson 33.60 mH against the printed «0.036 H» (−6.7 %: within the band of the
    assumptions, 32–37 mH for a winding 6–7.5 cm long; a hypothesis until the winding is measured). The graded far
    grid's floor (review R-E4b N1): 33.577, 33.572 mH with growth 1.15, 1.08, so the open-space value is about 33.57 mH
    (9e-4 below the default grid's). This pins the computed value (0.3 %), not the printed one."""
    c = _ld_coil()
    L = [ms.u_core_problem([c], None, h).solve([1.0]).psi[0] for h in (0.005, 0.0033333333)]
    rich = L[1] + (L[1] - L[0]) * 0.0033333333 ** 2 / (0.005 ** 2 - 0.0033333333 ** 2)
    assert rich == pytest.approx(0.03360, rel=3e-3)
    assert -0.08 < rich / 0.036 - 1 < -0.05


# ------------------------------------------------------------------------------------------------------------------
# AB3 step E-MAG-B: Maxwell's stress, B at points, permanent magnets, the poles' edges

_ALL = ("x-", "x+", "y-", "y+", "z-", "z+")


def _cuboid_B(P, half, Br):
    """The field (T) of a cuboid magnetised along z (µ_rec = 1), half-sides ``half``: two charged rectangles in closed form
    (logarithms and arctangents), inside and outside; written here, not taken from the engine."""
    P = np.asarray(P, float)
    H = np.zeros(P.shape)
    a, b, c = half
    for zf, sg in ((c, 1.0), (-c, -1.0)):
        Z = P[..., 2] - zf
        for x1, sx in ((-a, -1), (a, 1)):
            for y1, sy in ((-b, -1), (b, 1)):
                X, Y, s = x1 - P[..., 0], y1 - P[..., 1], sx * sy * sg
                R = np.sqrt(X * X + Y * Y + Z * Z)
                H[..., 0] += s * np.log(Y + R)
                H[..., 1] += s * np.log(X + R)
                H[..., 2] += s * np.arctan(X * Y / (Z * R))
    B = Br / (4 * math.pi) * H
    B[np.all(np.abs(P) < np.array(half), axis=-1), 2] += Br
    return B


_HALF, _BR = (0.015, 0.0075, 0.01), 1.3


def _magnet(Br=_BR, z=0.0, mu=1.0):
    a, b, c = _HALF
    return ms.PermanentMagnet(ms.Box(-a, a, -b, b, z - c, z + c), 2, Br, mu)


def _sym(a, h, hi=0.12, growth=1.1):
    return ms.axis([-a, a], h, -hi, hi, growth)


def test_a_magnets_field_at_points_against_the_closed_form():
    """N42, 30 × 15 × 20 mm: B at eight points inside and out (2.5 mm or more from an edge), the mean of the two box conditions
    in the ratio that cancels a dipole's images, against the charged rectangles: worst 3.1 % of B at 2.5 mm cells and 0.7 % at
    1.25 mm; the r.m.s. 1.5 % and 0.42 % (second order)."""
    P = np.array([[0, 0, .0125], [0, 0, .0175], [.004, .003, .013], [.019, .002, .004], [.005, -.012, -.003], [0, 0, .0003],
                  [.01, .004, .007], [-.012, .004, -.0145]])
    ex = _cuboid_B(P, _HALF, _BR)
    err = []
    for h in (.0025, .00125):
        g = ms.Grid(_sym(_HALF[0], h), _sym(_HALF[1], h), _sym(_HALF[2], h))
        B = 0.0
        for bc, w in (("dirichlet", 1 / 3), ("neumann", 2 / 3)):
            s = ms.Magnetostatics(g, magnets=[_magnet()], boundary={f: bc for f in _ALL}).solve([])
            B = B + w * s.B_at(P)
        assert s.prob.magnet_scale == [1.0]
        i, j, k = (int(np.searchsorted(v, x, side="right")) - 1 for v, x in ((g.x, 1e-4), (g.y, 1e-4), (g.z, 1e-4)))
        C = np.array([g.xc[i], g.yc[j], g.zc[k]])              # the cells' own B, in the magnet: the remanence is in it
        assert s.cell_B()[i, j, k, 2] == pytest.approx(_cuboid_B(C, _HALF, _BR)[2], rel=0.02)
        assert s.cell_B()[i, j, k, 2] == pytest.approx(s.B_at(C)[2], rel=1e-3)
        err.append(np.linalg.norm(B - ex, axis=1) / np.linalg.norm(ex, axis=1))
    assert err[0].max() < 0.04 and err[1].max() < 0.01
    assert np.sqrt(np.mean(err[0] ** 2)) > 2.5 * np.sqrt(np.mean(err[1] ** 2))


def test_the_force_of_two_magnets_against_the_closed_form():
    """Two of these magnets pole to pole, 10 mm apart, unlike poles facing: ∫σB dA over the charges of one in the closed field of
    the other gives 48.996 N. The stress in the gap less the two lone magnets' (a magnet's own grid pulls itself: −0.2 to −3 N here at
    2.5 mm) is 47.37 and 48.57 N at 2.5 and 1.25 mm, Richardson 48.98; the same in every layer of the gap to 1e-6; with
    like poles facing its negative."""
    x, w = np.polynomial.legendre.leggauss(40)
    a, b, c = _HALF
    X, Y = np.meshgrid(a * x, b * x, indexing="ij")
    gap = 0.01
    ref = 0.0
    for z, s in ((c + gap, -1.0), (3 * c + gap, 1.0)):
        ref -= s * _BR / MU0 * a * b * float(np.sum(np.outer(w, w) * _cuboid_B(np.stack([X, Y, np.full_like(X, z)], -1), _HALF, _BR)[..., 2]))
    assert ref == pytest.approx(48.996, abs=2e-3)
    F = []
    for h in (.0025, .00125):
        g = ms.Grid(_sym(a, h), _sym(b, h), ms.axis([-c, c, c + gap, 3 * c + gap], h, -.12, .15, 1.1))
        one, two = _magnet(), _magnet(z=2 * c + gap)
        both, l1, l2, rev = (ms.Magnetostatics(g, magnets=m).solve([]) for m in ([one, two], [one], [two], [one, _magnet(-_BR, 2 * c + gap)]))
        q = [s.pull(2, at) for at in (.0113, .0151, .0187) for s in (both, l1, l2, rev)]
        f = [q[i] - q[i + 1] - q[i + 2] for i in (0, 4, 8)]
        assert max(f) - min(f) < 1e-5 * f[0]
        assert q[7] - q[5] - q[6] == pytest.approx(-f[1], rel=1e-6)
        F.append(f[1])
    assert F[0] == pytest.approx(ref, rel=0.05) and F[1] == pytest.approx(ref, rel=0.012)
    assert F[1] + (F[1] - F[0]) / 3 == pytest.approx(ref, rel=2e-3)


def test_the_pull_is_the_virtual_work_of_one_layer():
    """``pull`` against −∂W′/∂g when only the layer of cells it is taken over is stretched, at fixed currents: two magnets with
    µ_rec 3.7 and a current sheet round one of them, and an electromagnet of nonlinear iron (B up to 1.4 T): exact for the
    discrete field (measured 4e-7 and 2e-8, the differences' own error)."""
    curve, _ = _ld_curve()
    h = .005
    gx, gy = _sym(.015, h, .1, 1.3), _sym(.0075, h, .1, 1.3)
    gz = ms.axis([-.01, .01, .02, .04], h, -.1, .13, 1.3)

    def magnets(d, z):
        a, b, c = _HALF
        up = ms.PermanentMagnet(ms.Box(-a, a, -b, b, .02 + d, .04 + d), 2, _BR, 3.7)
        return ms.Magnetostatics(ms.Grid(gx, gy, z), magnets=[_magnet(mu=3.7), up],
                                 sources=[ms.Winding(2, (0, 0), (-.01, .01), (.015, .0075), 0.0, 100)]).solve([5.0], tol=1e-12)

    def iron(d, z):
        a = .015
        parts = [ms.Box(-a, a, -a, a, -.01, .01), ms.Box(-a, a, -a, a, .02 + d, .04 + d)]
        return ms.Magnetostatics(ms.Grid(gx, gx, z), iron=[(p, curve) for p in parts],
                                 sources=[ms.Winding(2, (0, 0), (-.01, .01), (.02, .02), .005, 100)]).solve([150.0], tol=1e-12)

    for f, sign, tol in ((magnets, 1, 1e-5), (iron, 1, 1e-5)):
        for at in (.0125, .0175):
            i, d = int(np.searchsorted(gz, at)) - 1, 2e-6
            W = []
            for s in (1, -1):
                z = gz.copy()
                z[i + 1:] += s * d
                W.append(f(s * d, z).Wco)
            F = f(0.0, gz).pull(2, at)
            assert F * sign > 0.5
            assert F == pytest.approx(-(W[0] - W[1]) / (2 * d), rel=tol)


@pytest.mark.parametrize("I", [2.0, 40.0])
def test_pull_and_field_of_the_nonlinear_column(I):
    """The gapped column (one-dimensional): the pull on the gap's face B²A/(2µ₀) and B at points in the iron, in the gap, at a
    micrometre either side of the iron's face and at the box's walls, to 1e-8 (the solver's tolerance): H jumps across the face, B
    does not. One face, not two; ``symmetry`` overrides the problem's factor."""
    N, ell, a, g = 200, 0.1, 0.02, 0.5e-3
    prob, curve = _column(g, N, ell, a)
    s = prob.solve([I], tol=1e-11)
    f = lambda Hi: Hi * (ell - g) + float(curve.B(np.array(Hi))) / MU0 * g - N * I
    B = float(curve.B(np.array(brentq(f, 0.0, N * I / (ell - g), xtol=1e-14, rtol=1e-15))))
    lo, hi = 0.03, 0.03 + g                                # the gap
    F = B * B * a * a / (2 * MU0)
    assert s.pull(2, 0.5 * (lo + hi)) == pytest.approx(F, rel=1e-8) and s.pull(2, lo + 1e-6, symmetry=3.0) == pytest.approx(3 * F, rel=1e-8)
    assert s.pull(2, prob.grid.z[7]) == pytest.approx(F, rel=1e-8) and prob.grid.z[7] == pytest.approx(lo)   # on a grid plane: the layer beyond it
    z = [lo - 1e-6, lo + 1e-6, 0.5 * (lo + hi), hi - 1e-6, hi + 1e-6, 1e-9, ell - 1e-9, 0.0, ell]
    v = s.B_at([[x, 0.63 * a, q] for x in (0.4 * a, a) for q in z])
    assert np.allclose(v[:, 2], B, rtol=1e-8, atol=0) and np.allclose(v[:, :2], 0.0, atol=1e-9 * B)
    for at in (lo - 1e-3, prob.grid.z[9], ell + 1.0):      # in the iron, on the far iron's face, outside
        with pytest.raises(ValueError) as e:
            s.pull(2, at)
        assert code_of(e.value) == "magnetostatics.bad_input"


def test_b_at_keeps_the_tangential_field_of_both_sides():
    """A slab of µr = 50 along an applied field (H the same everywhere): B at a micrometre on either side of its face is µ₀H
    and 50 µ₀H (1e-9); a normal field across the slab: B the same on both sides."""
    ax = np.linspace(-.02, .02, 9)
    g = ms.Grid(ax, ax, ax)
    iron = [(ms.Box(-1, 0.0, -1, 1, -1, 1), ms.Linear(50.0))]
    bc = {f: ("neumann" if f[0] != "z" else "dirichlet") for f in _ALL}
    s = ms.Magnetostatics(g, iron=iron, sources=[ms.UniformField((0.0, 0.0, 1000.0))], boundary=bc).solve([1.0])
    B = s.B_at([[-1e-6, .003, .004], [1e-6, .003, .004], [-.019, .0, .0], [.0, .0, .0]])
    assert np.allclose(B[:, 2], MU0 * 1000 * np.array([50.0, 1.0, 50.0, 1.0]), rtol=1e-9)
    bc = {f: ("neumann" if f[0] != "x" else "dirichlet") for f in _ALL}
    s = ms.Magnetostatics(g, iron=iron, sources=[ms.UniformField((1000.0, 0.0, 0.0))], boundary=bc).solve([1.0])
    B = s.B_at([[-1e-6, .003, .004], [1e-6, .003, .004], [-.013, 0, 0], [.013, 0, 0]])[:, 0]
    H = 1000 * 0.04 / (0.02 + 0.02 / 50)                  # the drop H₀·0.04 over the air and the iron in series
    assert np.allclose(B, MU0 * H, rtol=1e-9)


def test_mirror_planes_and_points_outside():
    """A quarter and an eighth of a magnet's problem answer beyond their symmetry planes what the whole one does (1e-7 of B's size:
    the solvers' tolerance), the two kinds of plane with their two parities; a point outside the grid is refused with
    ``magnetostatics.outside_grid``, also beyond a plane that is not named."""
    h, (a, b, c) = .0025, _HALF
    x, y, z = _sym(a, h, .06, 1.3), _sym(b, h, .06, 1.3), _sym(c, h, .06, 1.3)
    x, y, z = (np.sort(np.concatenate([[0.0], v[np.abs(v) > 1e-12]])) for v in (x, y, z))
    m = _magnet(mu=1.5)
    whole = ms.Magnetostatics(ms.Grid(x, y, z), magnets=[m]).solve([], tol=1e-11)
    part = ms.Magnetostatics(ms.Grid(x[x >= 0], y[y >= 0], z[z >= 0]), magnets=[m], symmetry=8,
                             boundary={"x-": "neumann", "y-": "neumann"}).solve([], tol=1e-11)
    P = np.random.default_rng(1).uniform(-.03, .03, (200, 3))
    B, C = whole.B_at(P), part.B_at(P, mirror=("x-", "y-", "z-"))
    assert np.max(np.abs(B - C)) < 1e-7 * np.max(np.abs(B))
    assert m.volume(part.grid) == pytest.approx(a * b * c, rel=1e-12)
    assert part.Wco == pytest.approx(whole.Wco, rel=1e-9)
    for q, mirror in (([0, 0, .061], ("z-",)), ([-.01, .01, .01], ("z-",)), ([.01, .01, -.061], ("z-",))):
        with pytest.raises(ValueError) as e:
            part.B_at(q, mirror=mirror)
        assert code_of(e.value) == "magnetostatics.outside_grid"
    d = np.array([.01, -.02, .005])                        # planes that are not at 0 and lie at the upper ends of the grid
    m = ms.PermanentMagnet(ms.Box(d[0] - a, d[0] + a, d[1] - b, d[1] + b, d[2] - c, d[2] + c), 2, _BR, 1.5)
    part = ms.Magnetostatics(ms.Grid(*(q[q <= 0] + e for q, e in zip((x, y, z), d))), magnets=[m], symmetry=8,
                             boundary={"x+": "neumann", "y+": "neumann"}).solve([], tol=1e-11)
    assert np.max(np.abs(B - part.B_at(P + d, mirror=("x+", "y+", "z+")))) < 1e-7 * np.max(np.abs(B))
    with pytest.raises(ValueError) as e:
        part.B_at(d + [.001, 0, 0], mirror=("y+", "z+"))
    assert code_of(e.value) == "magnetostatics.outside_grid"


def test_a_round_magnet_keeps_its_moment():
    """Ø 20 × 10 mm as a quarter: the staircase's remanence times its volume is B_r πr²ℓ/4 to round-off, whatever the grid; B on the
    axis in its middle, 2, 4 and 7 mm before its face, the box's two conditions averaged, against (B_r/2)(…) of a cylinder: within
    0.6 % at 1.5 mm and 0.9 % at 1 mm (0.23 % at 0.5 mm: the staircase's shape is what is left, not steadily falling)."""
    R, L, Br = .01, .005, 1.3
    z = np.array([0.0, .007, .009, .012])
    ex = Br / 2 * ((z + L) / np.hypot(z + L, R) - (z - L) / np.hypot(z - L, R))
    for h in (.0015, .001):
        q = [np.sort(np.concatenate([[0.0], v[v > 1e-12]])) for v in (_sym(R, h), _sym(L, h))]
        g = ms.Grid(q[0], q[0], q[1])
        B = 0.0
        for bc, w in (("dirichlet", 1 / 3), ("neumann", 2 / 3)):
            m = ms.PermanentMagnet(ms.Cylinder(2, (0, 0), R, (-L, L)), 2, Br)
            b = {f: bc for f in ("x+", "y+", "z+")} | {"x-": "neumann", "y-": "neumann", "z-": "dirichlet"}
            p = ms.Magnetostatics(g, magnets=[m], symmetry=4, boundary=b)
            V = float(np.sum(p._V8[p.mat == 1]))
            assert p._Br_used[0] * V == pytest.approx(Br * math.pi * R * R * L / 4, rel=1e-12)
            assert 0.9 < p.magnet_scale[0] < 1.1 and p.magnet_scale[0] != 1.0
            B = B + w * p.solve([]).B_at(np.stack([0 * z, 0 * z, z], -1))[:, 2]
        assert np.allclose(B, ex, rtol=0.013, atol=0)


def test_magnets_that_are_refused():
    """A magnet outside the grid, a round one cut off its axis, a side against nonlinear iron, a magnetisation across a cylinder's
    axis, µ_rec < 1, two magnets of which one takes a part of the other's place (completely or by half: the moments would be those of
    the whole bodies), a cylinder without a radius: ``magnetostatics.bad_input``; a pole on the iron is no obstacle, nor are two magnets
    that touch. The plane of a force may not cut a layer that is iron or a magnet only in part."""
    curve, _ = _ld_curve()
    ax = np.linspace(-.02, .02, 17)
    g = ms.Grid(ax, ax, ax)
    box = ms.Box(-.005, .005, -.005, .005, -.005, .005)
    cyl = ms.Cylinder(2, (0, .018), .005, (-.005, .005))
    for bad in (lambda: ms.Magnetostatics(g, magnets=[ms.PermanentMagnet(ms.Box(.03, .04, 0, .01, 0, .01), 2, 1.0)]),
                lambda: ms.Magnetostatics(g, magnets=[ms.PermanentMagnet(cyl, 2, 1.0)]),
                lambda: ms.Magnetostatics(g, iron=[(ms.Box(.005, .01, -.005, .005, -.005, .005), curve)], magnets=[ms.PermanentMagnet(box, 2, 1.0)]),
                lambda: ms.PermanentMagnet(cyl, 0, 1.0), lambda: ms.PermanentMagnet(box, 2, 1.0, 0.9),
                lambda: ms.Magnetostatics(g, magnets=[ms.PermanentMagnet(box, 2, 1.0), ms.PermanentMagnet(ms.Box(-.005, .005, -.005, .005, 0, .01), 2, 1.0)]),
                lambda: ms.Magnetostatics(g, magnets=[ms.PermanentMagnet(box, 2, 1.0), ms.PermanentMagnet(box, 0, 1.0)]),
                lambda: ms.Cylinder(2, (0, 0), -.005, (-.005, .005)), lambda: ms.Cylinder(2, (0, 0), .005, (.005, -.005)),
                lambda: ms.Cylinder(3, (0, 0), .005, (-.005, .005)), lambda: ms.Cylinder(2, (0, float("nan")), .005, (-.005, .005))):
        with pytest.raises(ValueError) as e:
            bad()
        assert code_of(e.value) == "magnetostatics.bad_input"
    s = ms.Magnetostatics(g, iron=[(ms.Box(-.01, .01, -.01, .01, .005, .01), curve)], magnets=[ms.PermanentMagnet(box, 2, 1.0)]).solve([])
    assert s.B_at([0, 0, .006])[2] > s.B_at([0, 0, -.006])[2] > 0
    for at in (0.0, .0076):                                # through the magnet, through the iron: air beside them
        with pytest.raises(ValueError) as e:
            s.pull(2, at)
        assert code_of(e.value) == "magnetostatics.bad_input"
    ms.Magnetostatics(g, magnets=[ms.PermanentMagnet(box, 2, 1.0), ms.PermanentMagnet(ms.Box(-.005, .005, -.005, .005, .005, .01), 2, 1.0)])


def test_the_default_u_core_grid_is_unchanged_and_the_edges_refine_it():
    """``h_edge`` None: the grid of ``u_core_problem`` as its axes were before the argument existed, bit for bit (written out here;
    the solutions of four problems against the base revision: equal, the step's record). With ``h_edge`` 2 mm the pull through a
    2 mm gap at 1 A in LD's 562 14 falls from 33.0 to 30.8 N (h 5 mm); the closed form of two flush faces, (µ₀U²A/2g²)(1 + Pg/πA) with U
    from B in the middle of each pole, gives 29.5–29.6 N: 12 % and 4 % above it."""
    w = _ld_coil("562_14")
    curve, _ = _ld_curve()
    H, l, gap, ext, h, zc = .13, .04, .002, .6, .005, .02
    p, t = w["p"], w["t"]
    y = ms.u_core_problem([w], curve, h, gap=gap, h_edge=.001).grid.y        # across the gap half the edges' spacing
    assert np.diff(y[(y > H - 1e-9) & (y < H + gap + 1e-9)]).max() == pytest.approx(.0005, rel=1e-6)
    F = []
    for edge in (None, .002):
        pr = ms.u_core_problem([w], curve, h, gap=gap, h_edge=edge)
        g = pr.grid
        if edge is None:
            xs = [0, l, .15 - l, .15, l / 2 - p, l / 2 + p, l / 2 - p - t, l / 2 + p + t]
            assert np.array_equal(g.x, ms.axis(xs, h, min(xs) - ext, max(xs) + ext, 1.3))
            ys = [0, l, H, H + gap, H + gap + l, *w["span"]]
            assert np.array_equal(g.y, ms.axis(ys, h, min(ys) - ext, max(ys) + ext, 1.3, refine=[((H, H + gap), gap / 2)]))
        else:
            for x in (0, l, .15 - l, .15):
                i = int(np.argmin(np.abs(g.x - x)))
                assert max(g.x[i + 1] - g.x[i], g.x[i] - g.x[i - 1]) <= 1.15 * edge
        s = pr.solve([1.0])
        U = s.B_at([[l / 2, H + gap / 2, zc], [.15 - l / 2, H + gap / 2, zc]])[:, 1]
        A, P = l * l, 4 * l
        F.append((s.pull(1, H + gap / 2), float(np.sum(U ** 2)) * A / (2 * MU0) * (1 + P * gap / (math.pi * A))))
    assert F[0][0] == pytest.approx(32.97, rel=5e-3) and F[1][0] == pytest.approx(30.84, rel=5e-3)
    assert F[0][0] / F[0][1] == pytest.approx(1.117, abs=0.01) and F[1][0] / F[1][1] == pytest.approx(1.042, abs=0.01)


@pytest.mark.parametrize("mu", [1.05, 1.1, 3.7])
def test_the_recoil_permeability_in_a_closed_column(mu):
    """A magnet of 20 mm in a closed column with 40 mm of air (one-dimensional): B = B_r/(1 + µ_rec L_air/L_m) exactly, everywhere."""
    ax, z = np.linspace(-.01, .01, 3), np.linspace(-.03, .03, 31)
    s = ms.Magnetostatics(ms.Grid(ax, ax, z), magnets=[ms.PermanentMagnet(ms.Box(-1, 1, -1, 1, -.01, .01), 2, 1.2, mu)],
                          boundary={f: "neumann" if f[0] != "z" else "dirichlet" for f in _ALL}).solve([])
    B = s.B_at([[.001, .002, t] for t in (-.02, -.0101, -.0099, 0.0, .0099, .0101, .02)])
    assert np.allclose(B[:, 2], 1.2 / (1 + mu * .04 / .02), rtol=1e-11, atol=0) and np.allclose(B[:, :2], 0.0, atol=1e-12)
    assert np.allclose(s.cell_B()[..., 2], B[0, 2], rtol=1e-11, atol=0)


def _made(grid, phi, iron=()):
    """A «solution» with a potential of one's own: B_at's rules without a solve."""
    prob = ms.Magnetostatics(grid, iron=iron)
    n = np.meshgrid(*(np.arange(k) for k in grid.shape), indexing="ij")
    f = np.empty(grid.n_nodes)
    f[grid.node(*n)] = phi(*np.meshgrid(grid.x, grid.y, grid.z, indexing="ij"))
    return ms.Solution(prob, f, np.zeros(grid.n_edges), np.zeros(0), [])


def test_b_at_interpolates_a_linear_field_exactly_and_takes_the_flux_beside_a_divided_cell():
    """On an uneven grid. (1) In air a field linear in x, y, z comes back to round-off (φ quadratic: the edges' means are the field at
    their middles). (2) A face z = const in the middle of a cell, µ 5 and 1: B_z runs linearly between the middles of the cells, µH in the
    whole ones, ½(5 + 1)µ₀H, the edge's flux, in the divided one, on both sides of the face; across a slit of air half a cell wide nothing is continued. (3) The iron's
    corner in the middle of a cell, points in the iron below it: the cell ahead with the µ of its half on the point's side, its divided edge by the mean µ, its
    edge in the air by µ_air. (4) A face x = const in the middle of a cell and H_z = a + bx along it: in the air the edges' H bilinearly; in the iron the edge in
    the air counts by µ_air/µ_iron."""
    rng = np.random.default_rng(4)
    ax = [np.cumsum(rng.uniform(.5, 1.5, 12)) * 1e-3 for _ in range(3)]
    g = ms.Grid(*ax)
    s = _made(g, lambda x, y, z: -(100 * x + 50 * y - 30 * z + 2e3 * x * x - 3e3 * y * y + 1e3 * z * z + 4e3 * x * y - 2e3 * y * z))
    P = np.stack([rng.uniform(v[1], v[-2], 200) for v in ax], -1)
    x, y, z = P.T
    H = np.stack([100 + 4e3 * x + 4e3 * y, 50 - 6e3 * y + 4e3 * x - 2e3 * z, -30 + 2e3 * z - 2e3 * y], -1)
    assert np.allclose(s.B_at(P), MU0 * H, rtol=0, atol=1e-11 * MU0 * 100)

    j, H, m = 6, lambda t: 100 + 2e4 * t, g.zc
    s = _made(g, lambda x, y, z: -(100 * z + 1e4 * z * z), iron=[(ms.Box(-1, 1, -1, 1, -1, m[j]), ms.Linear(5.0))])
    knots = MU0 * np.array([5 * H(m[j - 2]), 5 * H(m[j - 1]), 3 * H(m[j]), H(m[j + 1]), H(m[j + 2])])
    t = np.sort(rng.uniform(m[j - 2], m[j + 2], 60))
    P = np.stack([rng.uniform(v[1], v[-2], 60) for v in ax[:2]] + [t], -1)
    assert np.allclose(s.B_at(P)[:, 2], np.interp(t, m[j - 2:j + 3], knots), rtol=1e-12, atol=0)
    assert np.allclose(s.cell_B()[3, 4, j, 2], knots[2], rtol=1e-12)

    slit = SimpleNamespace(contains=lambda x, y, z: (z < g.z[j]) | (z > m[j]) & (z < g.z[j + 1]))      # one body, a slit in it
    s = _made(g, lambda x, y, z: -(100 * z + 1e4 * z * z), iron=[(slit, ms.Linear(5.0))])
    P = np.stack([np.full(5, ax[0][4]), np.full(5, ax[1][4]), np.linspace(m[j] + 1e-9, g.z[j + 1] - 1e-9, 5)], -1)
    assert np.allclose(s.B_at(P)[:, 2], knots[2], rtol=1e-12, atol=0)

    i, X = 6, g.x
    s = _made(g, lambda x, y, z: -(100 * z + 1e4 * z * z), iron=[(ms.Box(-1, g.xc[i], -1, 1, -1, m[j]), ms.Linear(5.0))])
    f, q = np.meshgrid([.1, .3, .49], [.01, .4, .9])           # below the cell of the iron's corner, in the iron
    f, q = f.ravel(), q.ravel()
    P = np.stack([X[i] + f * (X[i + 1] - X[i]), np.full(9, ax[1][4]), m[j - 1] + .5 * q * (g.z[j] - g.z[j - 1])], -1)
    own, ahead = 5 * H(m[j - 1]), H(m[j]) * ((1 - f) * .6 * 3 + f * .2 * 5) / ((1 - f) * .6 + f * .2)
    assert np.allclose(s.B_at(P)[:, 2], MU0 * (own + (ahead - own) * (P[:, 2] - m[j - 1]) / (m[j] - m[j - 1])), rtol=1e-12, atol=0)

    m = g.xc
    s = _made(g, lambda x, y, z: -(100 * z + 2e4 * x * z), iron=[(ms.Box(-1, m[i], -1, 1, -1, 1), ms.Linear(50.0))])
    f = np.array([.1, .4, .49, .51, .8])
    P = np.stack([X[i] + f * (X[i + 1] - X[i]), np.full(5, ax[1][4]), np.full(5, g.zc[5])], -1)
    a, b = H(X[i]), H(X[i + 1])
    iron = 50 * ((1 - f) * a + f / 50 * b) / ((1 - f) + f / 50)
    assert np.allclose(s.B_at(P)[:, 2], MU0 * np.where(f < .5, iron, (1 - f) * a + f * b), rtol=1e-12, atol=0)


def test_b_at_where_a_face_divides_a_cell():
    """Review AB3-E-MAG-B, E1 (before, µH of the point's octant: up to 200 times B). (1) A column whose iron ends in the middle of a cell,
    µ_r 1000: B is one number along it, the closed form of the discrete column (that cell in it with the mean of the two µ); 5.5 % above
    the exact one (the face acts from the cell's far end). (2) The same with LD's nonlinear curve. (3) A slab whose side face divides
    cells, the field along it: µ₀H and 50 µ₀H on the two sides. (4) An iron ball in 1 T, 3 T inside: no reading beyond 7 T; the worst error
    3.6 T (it was 620). (5) A disc magnet whose pole face divides a cell: B on the axis within 1 % on both sides."""
    ax, z = np.linspace(-.01, .01, 5), np.linspace(-.02, .02, 21)
    bc = {f: "neumann" if f[0] != "z" else "dirichlet" for f in _ALL}
    s = ms.Magnetostatics(ms.Grid(ax, ax, z), iron=[(ms.Box(-1, 1, -1, 1, -1, .001), ms.Linear(1000.0))],
                          sources=[ms.UniformField((0, 0, 1000.0))], boundary=bc).solve([1.0])
    q = [-.0191, -.0031, -.0009, 1e-5, 4e-4, .00099, .00101, .0016, .00199, .00201, .0031, .015]
    B = s.B_at([[.001, .002, t] for t in q])[:, 2]
    assert np.allclose(B, MU0 * 1000 * .04 / (.018 + .02 / 1000 + .002 * 2 / 1001), rtol=1e-9, atol=0)
    assert B[0] / (MU0 * 1000 * .04 / (.019 + .021 / 1000)) == pytest.approx(1.0553, abs=1e-4)

    curve, _ = _ld_curve()
    a, z, NI = .02, np.linspace(0, .1, 51), 400.0
    x = np.linspace(0, a, 4)
    s = ms.Magnetostatics(ms.Grid(x, x, z), iron=[(ms.Box(-1, 1, -1, 1, 0, .041), curve), (ms.Box(-1, 1, -1, 1, .044, .1), curve)],
                          sources=[ms.Winding(2, (a / 2, a / 2), (0.0, .1), (a, a), 0.0, 1.0)], boundary=bc).solve([NI], tol=1e-11)
    Bc = lambda H: float(curve.B(np.array(H)))
    inv = lambda f, b: brentq(lambda H: f(H) - b, 0.0, 1e7, xtol=1e-12, rtol=1e-15)
    b = brentq(lambda b: .096 * inv(Bc, b) + .002 * inv(lambda H: .5 * (MU0 * H + Bc(H)), b) + .002 * b / MU0 - NI, 1e-4, 1.5, xtol=1e-15)
    v = s.B_at([[.3 * a, .6 * a, t] for t in (.01, .0395, .0403, .0409, .0411, .0419, .0421, .0439, .0441, .09)])
    assert 0.1 < b < 1.5 and np.allclose(v[:, 2], b, rtol=1e-7, atol=0) and np.allclose(v[:, :2], 0.0, atol=1e-8 * b)

    ax = np.linspace(-.02, .02, 9)
    s = ms.Magnetostatics(ms.Grid(ax, ax, ax), iron=[(ms.Box(-1, .0025, -1, 1, -1, 1), ms.Linear(50.0))],
                          sources=[ms.UniformField((0, 0, 1000.0))], boundary=bc).solve([1.0])
    B = s.B_at([[t, .003, .004] for t in (-.001, .0005, .0024, .0026, .0045, .006)])[:, 2]
    assert np.allclose(B, MU0 * 1000 * np.array([50, 50, 50, 1, 1, 1]), rtol=1e-9, atol=0)

    R = .01
    x = ms.axis([-R, R], .002, -.08, .08, 1.2)
    s = ms.Magnetostatics(ms.Grid(x, x, x), iron=[(ms.Sphere((0, 0, 0), R), ms.Linear(1000.0))],
                          sources=[ms.UniformField((0, 0, 1 / MU0))]).solve([1.0])
    P = np.random.default_rng(1).normal(size=(3000, 3))
    P *= R * np.random.default_rng(2).uniform(0, 1, (3000, 1)) ** (1 / 3) / np.linalg.norm(P, axis=1, keepdims=True)
    B = s.B_at(P)
    e = np.linalg.norm(B - [0, 0, 3 / (1 + 2 / 1000)], axis=1)
    assert e.max() < 4.5 and np.linalg.norm(B, axis=1).max() < 7.5 and np.quantile(e, .95) < 1.8
    assert e[np.linalg.norm(P, axis=1) < R - .006].max() < 0.7    # the staircase's own field: 16 % too high in the middle

    L, Br = .0055, 1.3
    x, z = _sym(R, .001, .08, 1.2), ms.axis([-.005, .005], .001, -.08, .08, 1.2)
    x = np.concatenate([[0.0], x[x > 1e-12]])
    s = ms.Magnetostatics(ms.Grid(x, x, z), magnets=[ms.PermanentMagnet(ms.Cylinder(2, (0, 0), R, (-L, L)), 2, Br)],
                          boundary={"x-": "neumann", "y-": "neumann"}, symmetry=4).solve([])
    q = np.array([0.0, .0035, L - 7e-4, L - 2e-4, L - 1e-5, L + 1e-5, L + 2e-4, L + 7e-4, .008])
    ex = Br / 2 * ((q + L) / np.hypot(q + L, R) - (q - L) / np.hypot(q - L, R))
    assert np.allclose(s.B_at(np.stack([0 * q, 0 * q, q], -1))[:, 2], ex, rtol=0.015, atol=0)


def test_a_cylinder_off_the_axis():
    """The two coordinates of ``centre`` are the transverse ones in x, y, z order, for every axis: the points inside, the volume, the
    magnet's place in the solver."""
    for axis, c, p in ((0, (.004, -.006), (.001, .004, -.006)), (1, (.004, -.006), (.004, .001, -.006)), (2, (.004, -.006), (.004, -.006, .001))):
        body = ms.Cylinder(axis, c, .003, (-.005, .005))
        q = np.array(p)
        assert body.contains(*q) and not body.contains(*np.roll(q, 1)) and not body.contains(*np.where(np.arange(3) == axis, .006, q))
        lo, hi = ([p[k] + s * (.005 if k == axis else .003) - (p[k] if k == axis else 0) for k in range(3)] for s in (-1, 1))
        g = ms.Grid(*(ms.axis([a, b], .001, -.03, .03, 1.5) for a, b in zip(lo, hi)))
        s = ms.Magnetostatics(g, magnets=[ms.PermanentMagnet(body, axis, 1.0)]).solve([])
        assert 0.9 < s.prob.magnet_scale[0] < 1.1
        assert s.B_at(np.where(np.arange(3) == axis, 0.0, q))[axis] > 0.5
