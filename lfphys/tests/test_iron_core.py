# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The hysteretic iron core (``lfphys.theories.models.iron_core``; EX4 design §2.1, §2.7, step E-K): each law against a
closed form or a second method, the fit to LD's loop with its residuals, the core in the circuit solver through its
commit hook (``Transient.commits_states``; a test subclass that makes the same change by hand is kept as the second
method), the periodic state by periods and the refusal of shooting, LD's coils as windings for the 3-D field."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import iron_core as ic

MU0 = ic.MU0


# ---------------------------------------------------------------------------------------------------- Langevin
def test_langevin_against_mpmath_and_continuous_at_the_switch():
    mp = pytest.importorskip("mpmath")
    mp.mp.dps = 40
    xs = np.concatenate([np.geomspace(1e-12, 60.0, 300), [0.4999999999, 0.5, 0.5000000001, 700.0, 1e6]])
    xs = np.concatenate([xs, -xs])
    L, dL, G = ic.langevin(xs)
    for x, a, b, c in zip(xs, L, dL, G):
        X = mp.mpf(float(x))
        assert abs(a - float(mp.coth(X) - 1 / X)) <= 4e-15 * abs(a)
        assert abs(b - float(1 / X ** 2 - 1 / mp.sinh(X) ** 2)) <= 4e-15 * abs(b)
        assert abs(c - float(mp.log(mp.sinh(X) / X))) <= 4e-15 * abs(c)
    L0, d0, g0 = ic.langevin(0.0)
    assert (float(L0), float(d0), float(g0)) == (0.0, 1.0 / 3.0, 0.0)
    for x in (1e-9, 0.3, 0.5, 2.0, -7.0):      # the scalar path within a few ulps of the array path
        a, b = ic._langevin1(x), [float(v) for v in ic.langevin(x)]
        assert all(abs(p - q) <= 4e-16 * max(abs(q), 1e-300) for p, q in zip(a, b))


# --------------------------------------------------------------------------------------------- the model's laws
def _random_model(seed=3, K=12):
    rng = np.random.default_rng(seed)
    kap = np.concatenate([[0.0], rng.uniform(1.0, 400.0, K - 1)])
    return ic.PinningHysteresis(kap, rng.uniform(5.0, 800.0, K), rng.uniform(0.01, 0.3, K))


def test_anhysteretic_limit_kappa_to_zero_is_langevin():
    """Without pinning (every κ = 0) the model is reversible and B(H) is the anhysteretic sum of Langevin functions,
    whatever the path (closed form, 1e-10)."""
    m0 = _random_model()
    m = ic.PinningHysteresis(np.zeros(m0.K), m0.a, m0.Js)
    path = np.array([0.0, 300.0, -120.0, 50.0, 800.0, -800.0, 13.0])
    B, h = m.sweep(path)
    exact = MU0 * path + np.array([np.sum(m.Js * (1 / np.tanh(H / m.a) - m.a / H)) if H != 0 else 0.0 for H in path])
    assert np.max(np.abs(B - exact)) <= 1e-10
    assert np.allclose(B, m.anhysteretic(path), rtol=0, atol=1e-15)
    assert m.major_loop_loss(800.0) == 0.0


def test_reversibility_as_pinning_vanishes():
    """Scaling every κ by s: the loop's area is linear in s as s → 0 (the closed form's derivative), the branches
    approach the anhysteretic curve within s·max κ·max slope."""
    m0 = ic.ld_material()
    Hm = ic.LD_LOOP_HM
    areas = []
    for s in (1e-2, 1e-4, 1e-6):
        m = ic.PinningHysteresis(m0.kappa * s, m0.a, m0.Js)
        areas.append(m.major_loop_loss(Hm) / s)
        H = np.linspace(-Hm, Hm, 2001)
        gap = np.max(np.abs(m.branch("descending", H, Hm) - m.anhysteretic(H)))
        slope = MU0 + np.sum(m.Js / (3 * m.a))
        assert gap <= s * np.max(m0.kappa) * slope * (1 + 1e-9)
    lim = float(np.sum(4 * m0.kappa * m0.Js * ic.langevin(Hm / m0.a)[0]))
    assert abs(areas[-1] - lim) <= 1e-5 * lim and abs(areas[1] - lim) <= 1e-3 * lim


def test_inverse_round_trip_scalar_and_array_paths_and_slope():
    m = ic.ld_material()
    rng = np.random.default_rng(7)
    h = rng.uniform(-700, 700, (400, m.K))
    H = rng.uniform(-1500, 1500, 400)
    B, dB, hn = m.B_of_H(H, h)
    Hi, dH, hn2 = m.H_of_B(B, h)
    assert np.max(np.abs(Hi - H) / (np.abs(H) + 1.0)) <= 1e-11
    assert np.max(np.abs(hn2 - hn)) <= 1e-9 * (np.max(np.abs(hn)) + 1.0)
    for k in range(0, 400, 37):                    # the circuit's scalar path
        a = m.H_of_B(float(B[k]), h[k], H0=0.0)
        assert abs(a[0] - Hi[k]) <= 1e-12 * (abs(Hi[k]) + 1.0) and abs(a[1] - dH[k]) <= 1e-12 * dH[k]
    # dH/dB against a one-sided difference in the direction of the move (a kink at the state's own point)
    h0 = m.branch_state("descending", ic.LD_LOOP_HM)
    for Bq in (0.9, 0.5, 0.0, -0.4):
        Hq, s, _ = m.H_of_B(Bq, h0, H0=0.0)
        e = 1e-7
        Hd, _, _ = m.H_of_B(Bq - e, h0, H0=0.0)
        assert abs((Hq - Hd) / e - s) <= 1e-4 * s


def test_no_convergence_is_a_coded_refusal():
    m = ic.ld_material()
    with pytest.raises(RuntimeError) as e:
        m.H_of_B(0.8, m.demagnetised(), H0=0.0, maxit=1)
    assert code_of(e.value) == "hysteresis.no_convergence"
    with pytest.raises(ValueError) as e:
        ic.PinningHysteresis([0.0, -1.0], [10.0, 10.0], [0.1, 0.1])
    assert code_of(e.value) == "device.bad_parameter"


def test_energy_balance_and_positive_dissipation_on_random_paths():
    """Along any path (each step monotone) H dB = dw + Σκ|dJ|: ∫H (dB/dH) dH over every step by 12-point
    Gauss–Legendre on pieces of at most 5 A/m between the step's kinks (the fields where a cell starts to move; the
    smallest a is 10 A/m) against Δw + the dissipation, to 1e-9; the dissipation of every step ≥ 0."""
    xg, wg = np.polynomial.legendre.leggauss(12)
    for m in (ic.ld_material(), _random_model(11)):
        rng = np.random.default_rng(5)
        h = m.demagnetised()
        H = 0.0
        for _ in range(60):
            H1 = float(np.clip(H + rng.normal(0.0, 250.0), -1200, 1200))
            hn = m.update(H1, h)
            lo, hi = min(H, H1), max(H, H1)
            cuts = np.concatenate([h - m.kappa, h + m.kappa])
            pts = np.unique(np.concatenate([[lo, hi], cuts[(cuts > lo) & (cuts < hi)]]))
            nodes, weights = [], []
            for a, b in zip(pts[:-1], pts[1:]):
                sub = np.linspace(a, b, int(math.ceil((b - a) / 5.0)) + 1)
                for p, q in zip(sub[:-1], sub[1:]):
                    nodes.append(0.5 * (p + q) + 0.5 * (q - p) * xg)
                    weights.append(0.5 * (q - p) * wg)
            if nodes:
                Hq, wq = np.concatenate(nodes), np.concatenate(weights)
                dB = m.B_of_H(Hq, np.broadcast_to(h, Hq.shape + (m.K,)))[1]
                work = float(np.sum(wq * Hq * dB)) * (1.0 if H1 >= H else -1.0)
            else:
                work = 0.0
            dw = float(m.energy_density(H1, hn) - m.energy_density(H, h))
            D = float(m.dissipation(h, hn))
            assert D >= 0.0
            assert abs(work - (dw + D)) <= 1e-9 * (abs(work) + abs(D) + 1.0)
            h, H = hn, H1


def test_minor_loops_close_and_their_area_is_the_closed_form():
    """From any history, cycling between H_lo and H_hi: after the first cycle the state repeats exactly (the play
    operators wipe out the history), every later cycle dissipates cycle_loss(H_lo, H_hi) and its area ∮H dB (the
    trapezoidal rule on a fine sweep) is that energy (≥ 0)."""
    m = ic.ld_material()
    rng = np.random.default_rng(2)
    for _ in range(3):
        h = rng.uniform(-500, 500, m.K)
        H_lo, H_hi = sorted(rng.uniform(-900, 900, 2))
        up = np.linspace(H_lo, H_hi, 20001)
        _, h = m.sweep([H_lo, H_hi, H_lo], h)          # the first cycle forgets the history
        h_start = h.copy()
        Bu, h_top = m.sweep(up, h)
        Bd, h_end = m.sweep(up[::-1], h_top)
        assert np.array_equal(h_end, h_start)
        area = float(np.trapezoid(up, Bu) + np.trapezoid(up[::-1], Bd))
        D = float(m.dissipation(h_start, h_top) + m.dissipation(h_top, h_end))
        assert D == pytest.approx(m.cycle_loss(H_lo, H_hi), rel=1e-12, abs=1e-12)
        assert area >= 0 and area == pytest.approx(D, rel=1e-6, abs=1e-9)


def test_major_loop_area_two_ways_and_remanence():
    m = ic.ld_material()
    ch = ic.loop_characteristics(m, ic.LD_LOOP_HM)
    assert ch["area"] == pytest.approx(m.major_loop_loss(ic.LD_LOOP_HM), rel=1e-7)
    # the symmetric loop: odd branches, the remanence on the way down where H passes 0
    H = np.linspace(-ic.LD_LOOP_HM, ic.LD_LOOP_HM, 101)
    assert np.allclose(m.branch("descending", H, ic.LD_LOOP_HM), -m.branch("ascending", -H, ic.LD_LOOP_HM),
                       rtol=0, atol=1e-15)
    B, _ = m.sweep([0.0, -ic.LD_LOOP_HM, ic.LD_LOOP_HM, 0.0])        # down the descending branch to H = 0
    assert B[-1] == pytest.approx(ch["Br_desc"], abs=1e-12) and ch["Br_asc"] == pytest.approx(-ch["Br_desc"], abs=1e-15)


# ------------------------------------------------------------------------------------------------------ the fit
def test_fit_reproduces_the_stored_cells_and_its_residuals():
    r = ic.fit_cells()
    m, m0 = r["model"], ic.ld_material()
    Hs = np.linspace(-ic.LD_LOOP_HM, ic.LD_LOOP_HM, 501)
    for br in ("descending", "ascending", "initial"):
        assert np.max(np.abs(m.branch(br, Hs, ic.LD_LOOP_HM) - m0.branch(br, Hs, ic.LD_LOOP_HM))) <= 1e-9
    assert r["points"] == ic.LD_FIT["points"] and r["residual_n"] == pytest.approx(ic.LD_FIT["residual_n"], abs=1e-3)
    for br, (rms, mx) in ic.LD_FIT["residual_B"].items():
        assert r["residual_B"][br][0] == pytest.approx(rms, abs=1e-4)
        assert r["residual_B"][br][1] == pytest.approx(mx, abs=1e-4)
    assert m0.J_sat < 1.9                    # below the steels' polarisation at 10 kA/m (1.77–1.85 T): no runaway cell


def test_fitted_loop_against_the_drawn_one():
    """Coercivity and remanence within the digitisation's resolution (3.4 A/m, 0.0042 T) of the drawn loop (both
    branches); the area within the ±13.6 J/m³ a 3.4 A/m shift of each branch gives; the drawn initial curve's µr at
    120 A/m (2539) against the sheet's printed «approx. 2200» (stated: 15 % apart) and the model's."""
    m = ic.ld_material()
    ch = ic.loop_characteristics(m, ic.LD_LOOP_HM)
    d = {k: np.asarray(v) for k, v in ic.LD_LOOP.items()}
    hc = [float(np.interp(0.0, d[b][:, 0], d[b][:, 1])) for b in ("descending", "ascending")]
    br = [float(np.interp(0.0, d[b][:, 1][np.argsort(d[b][:, 1])], d[b][:, 0][np.argsort(d[b][:, 1])]))
          for b in ("descending", "ascending")]
    assert hc[0] == pytest.approx(-80.4, abs=0.1) and hc[1] == pytest.approx(80.5, abs=0.1)   # (rounded points)
    assert br[0] == pytest.approx(0.3545, abs=2e-4) and br[1] == pytest.approx(-0.3544, abs=2e-4)
    assert abs(ch["Hc_asc"] - hc[1]) <= 3.4 and abs(ch["Hc_desc"] - hc[0]) <= 3.4
    assert abs(ch["Br_desc"] - br[0]) <= 0.0042 and abs(ch["Br_asc"] - br[1]) <= 0.0042
    Bg = np.linspace(-0.99, 0.99, 4001)
    drawn = float(np.trapezoid(np.interp(Bg, d["ascending"][:, 0], d["ascending"][:, 1])
                               - np.interp(Bg, d["descending"][:, 0], d["descending"][:, 1]), Bg))
    assert drawn == pytest.approx(395.4, abs=0.5) and abs(ch["area"] - drawn) <= 2 * 3.4 * 2.0
    mu_drawn = float(np.interp(120.0, d["initial"][:, 1], d["initial"][:, 0])) / (MU0 * 120.0)
    assert mu_drawn == pytest.approx(2539, abs=2) and mu_drawn / 2200 - 1 > 0.15
    assert ch["mu_120"] == pytest.approx(ic.LD_FIT["mu_120"], abs=1.0)


def test_small_amplitude_loss_follows_rayleighs_law():
    """Review R-E4a K1: at small amplitudes the fitted core obeys Rayleigh's law with one coefficient. ν is taken from
    the model's initial curve ((B − µ_i H)/H² at 1 A/m, µ_i the reversible cells' slope); the loss per symmetric cycle
    about the demagnetised state is computed twice — the closed form ``cycle_loss`` and the area ∮H dB of a swept
    cycle (trapezoidal rule) — and must be (4/3)νĤ³ within the stated band (0.5–40 A/m, 9 %: measured −8.4/+6.8 %,
    the sub-grid's cells and the cells' Langevin curvature), its exponent over octaves 3 ± 0.25 from 1 to 32 A/m; the
    core is lossless only below its smallest pinning field (0.123 A/m). ν against the drawn initial curve: B = µ_i H +
    νH² fitted to its points at 10–50 A/m here (not from the module's numbers), the model's ν within 1σ and µ_i within
    2σ of the drawing's resolution. Before K1 the cycle loss was 0 below Ĥ = 5 A/m and grew ∝ Ĥ^1.1 from 10 to 30 A/m:
    this test failed."""
    m = ic.ld_material()
    rc = ic.rayleigh_constants(m)
    for H in (0.5, 2.0, 5.0):                       # the initial curve is quadratic there: ν the same number
        assert ic.rayleigh_constants(m, H)["nu"] == pytest.approx(rc["nu"], rel=0.02)
    lo, hi, tol = ic.LD_FIT["rayleigh"]["band"]
    Hh = np.geomspace(lo, hi, 41)
    W = np.array([m.cycle_loss(-h, h) for h in Hh])
    assert np.all(np.abs(W / (4.0 / 3.0 * rc["nu"] * Hh ** 3) - 1.0) <= tol)
    for h in (1.0, 10.0, 30.0):                     # the second method: a swept cycle's area
        up = np.linspace(-h, h, 40001)
        _, s = m.sweep([0.0, -h, h, -h])
        Bu, s1 = m.sweep(up, s)
        Bd, _ = m.sweep(up[::-1], s1)
        area = float(np.trapezoid(up, Bu) + np.trapezoid(up[::-1], Bd))
        assert area == pytest.approx(m.cycle_loss(-h, h), rel=1e-5)
    oct_ = np.array([1.0, 2.0, 4.0, 8.0, 16.0, 32.0])             # the exponent over octaves (each cell is a kink)
    Wo = np.array([m.cycle_loss(-h, h) for h in oct_])
    assert np.all(np.abs(np.diff(np.log(Wo)) / math.log(2.0) - 3.0) <= 0.25)
    k_min = float(np.min(m.kappa[m.kappa > 0]))
    assert k_min == pytest.approx(ic.LD_FIT["rayleigh"]["lossless_below"], abs=1e-3)
    assert m.cycle_loss(-0.99 * k_min, 0.99 * k_min) == 0.0 and m.cycle_loss(-1.01 * k_min, 1.01 * k_min) > 0.0
    d = np.asarray(ic.LD_LOOP["initial"])
    sel = (d[:, 1] > 9.0) & (d[:, 1] <= 50.0)
    X = np.stack([d[sel, 1], d[sel, 1] ** 2], axis=1)
    c = np.linalg.lstsq(X, d[sel, 0], rcond=None)[0]
    sig = math.hypot(ic.LD_LOOP_RESOLUTION["B"], 2e-3 * ic.LD_LOOP_RESOLUTION["H"])   # µ ≈ 2e-3 T/(A/m) there
    sd = np.sqrt(np.diag(np.linalg.inv(X.T @ X))) * sig
    assert int(sel.sum()) == 10 and c[1] == pytest.approx(1.507e-5, rel=0.01)
    assert sd[1] == pytest.approx(8.0e-6, rel=0.02)
    assert abs(rc["nu"] - c[1]) <= sd[1] and abs(rc["mu_i"] - c[0]) <= 2 * sd[0]
    assert rc["nu"] == pytest.approx(ic.LD_FIT["rayleigh"]["nu"], rel=1e-3)


def test_ld_coils_against_the_shop_pages_as_printed():
    """Review R-E4a T1: LD's coils as their shop pages print them under «Technical data» (www.leybold-shop.com/en/56213,
    /56214, /56215, /56218, read 2026-12-07), the lines typed here from the pages, not from the module: «Number of
    turns», «Max. continuous current», «DC resistance: … Ω approx.», «Inductance without iron core» (562 18 in mH, the
    others in H), «Wire diameter». The documents themselves are compared by
    ``sources/explore_EX4_2026-12-07/ex4_transcriptions_check.py``."""
    printed = {"562_13": ("250", "5 A", "0.6 Ω", "0.0022 H", "1.5 mm"),
               "562_14": ("500", "2.5 A", "2.5 Ω", "0.009 H", "1.0 mm"),
               "562_15": ("1000", "1.25 A", "9.5 Ω", "0.036 H", "0.7 mm"),
               "562_18": ("50", "15 A", "0.08 Ω", "0.1 mH", "2.0 mm")}
    scale = {"A": 1.0, "Ω": 1.0, "H": 1.0, "mH": 1e-3, "mm": 1e-3}
    for coil, lines in printed.items():
        c = ic.LD_COILS[coil]
        turns, *rest = lines
        assert c["turns"] == int(turns)
        for key, text in zip(("I_max", "R", "L_air", "wire"), rest):
            v, unit = text.split()
            assert c[key] == pytest.approx(float(v) * scale[unit], rel=1e-15), (coil, key)


def test_geometry_and_the_kit():
    assert ic.LD_U_CORE.le == pytest.approx(0.48, rel=1e-15) and ic.LD_U_CORE.Ve == pytest.approx(768e-6, rel=1e-12)
    assert ic.u_core_geometry(0.17).le == pytest.approx(0.56, rel=1e-15)
    assert {k: v["turns"] for k, v in ic.LD_COILS.items()} == {"562_18": 50, "562_13": 250, "562_14": 500,
                                                               "562_15": 1000}
    dev = ic.ld_coil_on_core("562_15")
    assert dev.N == (1000.0,) and dev.R == (9.5,)
    with pytest.raises(ValueError) as e:
        ic.ld_coil_on_core("562_16")
    assert code_of(e.value) == "device.bad_parameter"


# ----------------------------------------------------------------------------------------------- eddy currents
def test_eddy_winding_is_the_classical_lamination_formula():
    """A sinusoidal flux in the shorted winding: the mean of R_e i_e², i_e = −Φ̇/R_e, over a period equals
    π²σd²f²B̂²V/6 (the quadrature of a trigonometric polynomial on 64 points is exact)."""
    core = ic.IronCore()
    f, Bh = 50.0, 0.8
    t = np.arange(64) / 64 / f
    phidot = core.shape.Ae * Bh * 2 * math.pi * f * np.cos(2 * math.pi * f * t)
    p = np.mean(core.R_eddy * (phidot / core.R_eddy) ** 2)
    assert p == pytest.approx(core.eddy_loss_sine(f, Bh), rel=1e-12)
    assert core.eddy_loss_sine(f, Bh) == pytest.approx(math.pi ** 2 * (0.5e-3) ** 2 * f ** 2 * Bh ** 2 * 768e-6
                                                       / (6 * 30e-8), rel=1e-12)


def test_skin_factor_against_the_lamination_diffusion_equation():
    """The exact factor (3/X)(sinh X − sin X)/(cosh X − cos X) against a finite-difference solution of
    H'' = jωµσH across the lamination (H given at the faces, the loss ∫|H'|²/σ at fixed mean flux), second order,
    Richardson-extrapolated; its thin-lamination series 1 − X⁴/630 at the switch."""
    def fd(X, n):
        z = np.linspace(-0.5, 0.5, n + 1)        # d = 1, δ = 1/X
        dz = z[1] - z[0]
        k2 = 2j * X * X                          # jωµσ d² with δ² = 2/(ωµσ)
        A = np.zeros((n - 1, n - 1), complex)
        np.fill_diagonal(A, -2 / dz ** 2 - k2)
        A[np.arange(n - 2), np.arange(1, n - 1)] = 1 / dz ** 2
        A[np.arange(1, n - 1), np.arange(n - 2)] = 1 / dz ** 2
        rhs = np.zeros(n - 1, complex)
        rhs[0] = rhs[-1] = -1 / dz ** 2
        H = np.concatenate([[1.0], np.linalg.solve(A, rhs), [1.0]])
        Bm = np.trapezoid(H, z)                   # µ⟨H⟩ (µ = 1): the mean flux density
        J = np.diff(H) / dz
        P = np.sum(np.abs(J) ** 2) * dz           # ∝ ∫|J|²/σ
        Pcl = (X * X) ** 2 * abs(Bm) ** 2 / 3.0   # σd²ω²B̂²/12 in the same units: (ωµσ)² = (2X²)², /12 → X⁴/3
        return P / Pcl
    for X in (0.3, 1.0, 2.0, 4.0):
        r1, r2 = fd(X, 400), fd(X, 800)
        rich = r2 + (r2 - r1) / 3
        exact = (3 / X) * (math.sinh(X) - math.sin(X)) / (math.cosh(X) - math.cos(X))
        assert rich == pytest.approx(exact, rel=2e-6)
        mu_r = 1000.0
        rho = 30e-8
        f = (2 * rho / (MU0 * mu_r) / (0.5e-3 / X) ** 2) / (2 * math.pi)
        assert ic.eddy_skin_factor(f, mu_r, 0.5e-3, rho) == pytest.approx(exact, rel=1e-12)
    X = 0.1
    exact = (3 / X) * (math.sinh(X) - math.sin(X)) / (math.cosh(X) - math.cos(X))
    assert 1 - X ** 4 / 630 == pytest.approx(exact, rel=1e-9)


# ---------------------------------------------------------------------------------------------- in the circuit
class _HookedTransient(K.Transient):
    """``Transient`` with exactly the change proposed for ``theories.approx.circuits`` (step E-K's notes): the states
    of hysteretic elements follow the start, and every accepted step commits them, the hysteresis energy entering the
    element's ledger as dissipated."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        xe = self._xe()
        for e in self.c.nonlinear:
            commit = getattr(e, "commit", None)
            if commit is not None:
                commit(xe[e.idx], self.t0)
                self.ledger[e.name]["stored_start"] = e.stored(xe[e.idx])

    def _accept(self, h, res, land_left, out, t1=None):
        super()._accept(h, res, land_left, out, t1)
        xe = self._xe()
        for e in self.c.nonlinear:
            commit = getattr(e, "commit", None)
            if commit is not None:
                self.ledger[e.name]["dissipated"] += commit(xe[e.idx], self.t)


#: the solver itself once the hook is applied, the subclass until then
HookedTransient = K.Transient if getattr(K.Transient, "commits_states", False) else _HookedTransient


def _fd_jacobian(fun, x, h):
    J = []
    for k in range(x.size):
        e = np.zeros_like(x)
        e[k] = h * max(1.0, abs(x[k]))
        J.append((fun(x + e) - fun(x - e)) / (2 * e[k]))
    return np.array(J).T


def test_iron_transformer_stamp_against_finite_differences():
    dev = ic.IronTransformer((250, 500), (0.6, 2.5), (1e-4, 0.0), ic.IronCore())
    dev.core.commit(0.5 * dev.core.shape.Ae)
    x = np.array([3.0, 0.0, 1.0, 0.2, 0.05, -0.01, 0.62 * dev.core.shape.Ae, -0.3])   # B above the state: moving
    f, q, jf, jq = dev.evaluate(x)
    Jf = _fd_jacobian(lambda y: dev.evaluate(y)[0], x, 1e-9)
    Jq = _fd_jacobian(lambda y: dev.evaluate(y)[1], x, 1e-9)
    assert np.max(np.abs(Jf - jf)) <= 1e-6 * np.max(np.abs(jf)) and np.max(np.abs(Jq - jq)) <= 1e-6 * np.max(np.abs(jq))
    assert dev.internal == ("i1", "i2", "phi", "ie")
    # «saturation» beyond the drawn loop
    g = dev.event_values(np.concatenate([x[:6], [1.1 * dev.core.shape.Ae], x[7:]]))
    assert g["saturation"] > 0


def _coil_run(d, cycles=3, f=50.0, B_hat=0.8, reltol=1e-8, R=0.0):
    """The 500-turn coil on the core, R = 0 (or R), driven by an ideal cosine source: with R = 0 the flux is exactly
    Φ(t) = B̂A sin ωt."""
    core = ic.IronCore(lamination=d)
    dev = ic.IronTransformer((500,), (R,), (0.0,), core)
    N, A = 500.0, core.shape.Ae
    w = 2 * math.pi * f
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", K.Sine(f, peak=N * A * w * B_hat, phase_deg=90.0)),
          ic.as_iron_element(dev, "L1", "a", "0"))
    log = []
    el = c["L1"]
    orig = el.commit

    def logged(x, t=0.0):
        e = orig(x, t)
        log.append((t, core.H_c, core.hysteresis_loss))
        return e
    el.commit = logged
    tr = HookedTransient(c, cycles / f, start="zero", reltol=reltol)
    out = tr.run()
    return c, core, tr, out, np.array(log)


def test_core_in_the_circuit_against_an_independent_evaluation():
    """R = 0, ideal source: the flux is known in closed form, so the winding's current N·i = H(B(t))·l_e + Φ̇/R_e
    follows from the material driven along B(t) step by step (the array path, outside the solver): the circuit's
    current within 1e-5 of its peak (2.7e-6 measured at reltol 1e-8); the ledger balances to 1e-6; the hysteresis energy over a cycle from one
    maximum of H to the next equals the committed fields replayed through the forward model (1e-12) and the closed
    form cycle_loss at the cycle's extremes (1e-6: the two maxima differ by the integration error); ∮N i dΦ over that
    cycle (trapezoidal rule on the steps) is the hysteresis plus the classical eddy energy within 2e-4."""
    f, Bh = 50.0, 0.8
    c, core, tr, out, log = _coil_run(0.5e-3, f=f, B_hat=Bh)
    t = out["t"]
    i = out["i"]["L1"]
    x = out["x"]
    phi = x[:, c.names.index("L1.phi")]
    w = 2 * math.pi * f
    A, le = core.shape.Ae, core.shape.le
    assert np.max(np.abs(phi - Bh * A * np.sin(w * t))) <= 1e-6 * Bh * A
    m = core.material
    h = m.demagnetised()
    H = 0.0
    ref = np.empty(t.size)
    for k, tk in enumerate(t):
        H, _, h = m.H_of_B(np.array([Bh * math.sin(w * tk)]), h[None, :], H0=np.array([H]))
        H, h = float(H[0]), h[0]
        ref[k] = (H * le + Bh * A * w * math.cos(w * tk) / core.R_eddy) / 500.0
    assert np.max(np.abs(i - ref)) <= 1e-5 * np.max(np.abs(ref))          # measured 2.7e-6 at reltol 1e-8
    en = tr.energy()
    assert en["relative"] <= 1e-6
    # one cycle between two maxima of H (the last two)
    tl, Hc, loss = log[:, 0], log[:, 1], log[:, 2]
    peaks = [k for k in range(1, len(Hc) - 1) if Hc[k] >= Hc[k - 1] and Hc[k] > Hc[k + 1]]
    k0, k1 = peaks[-2], peaks[-1]
    E_cycle = loss[k1] - loss[k0]
    H_lo, H_hi = float(np.min(Hc[k0:k1 + 1])), float(Hc[k1])
    # the two sampled maxima: H near a peak is a parabola in t, so a step that lands Δt from the peak reads H″Δt²/2
    # low; the sampled maxima agree within that (each peak's drop to its higher neighbour bounds it). [error in
    # earlier] A tolerance of 1e-6·H_max (1e-7 measured) held by chance of the step placement: with K1's cells the same
    # run differs by 9.6e-4 A/m (1.9e-6), within the bound (0.082 A/m); the closed form below still agrees to 2.7e-7.
    sag = max(Hc[k] - max(Hc[k - 1], Hc[k + 1]) for k in (k0, k1))
    assert abs(Hc[k1] - Hc[k0]) <= sag
    # the commits' own bookkeeping: the committed fields replayed through the forward model (exact steps)
    hr = m.demagnetised()
    D = 0.0
    for k in range(1, k1 + 1):
        hn = m.update(Hc[k], hr)
        if k > k0:
            D += float(m.dissipation(hr, hn))
        hr = hn
    assert E_cycle == pytest.approx(core.shape.Ve * D, rel=1e-12)
    # the closed form of a repeated cycle between the extremes (2.7e-7 measured)
    assert E_cycle == pytest.approx(core.shape.Ve * m.cycle_loss(H_lo, H_hi), rel=1e-6)
    ta, tb = tl[k0], tl[k1]
    s = (t >= ta) & (t <= tb)
    work = float(np.trapezoid(500.0 * i[s], phi[s]))
    eddy = core.eddy_loss_sine(f, Bh) * (tb - ta)
    assert work == pytest.approx(E_cycle + eddy, rel=2e-4)


def test_ledger_with_resistance_and_snapshot_restore():
    """The 500-turn coil with its 2.5 Ω: the ledger balances to the run's tolerance; restoring a snapshot and running
    the same interval again gives the same states and the same hysteresis energy (the periodic state's restarts)."""
    c, core, tr, out, log = _coil_run(0.5e-3, cycles=1, reltol=1e-7, R=2.5)
    en = tr.energy()
    assert en["relative"] <= 1e-5 and en["elements"]["L1"]["dissipated"] > core.hysteresis_loss > 0
    s = core.snapshot()
    a = HookedTransient(c, 0.04, t0=0.02, start=tr.x, reltol=1e-7)
    a.run()
    x1, e1 = a.x.copy(), core.hysteresis_loss
    core.restore(s)
    b = HookedTransient(c, 0.04, t0=0.02, start=tr.x, reltol=1e-7)
    b.run()
    assert np.array_equal(b.x, x1) and core.hysteresis_loss == e1


@pytest.mark.skipif(not getattr(K.Transient, "commits_states", False),
                    reason="the commit hook is not yet in theories.approx.circuits (E-K's proposal)")
def test_the_solvers_own_hook_matches_the_test_subclass():
    """Once the hook is applied, the solver's own transient gives what the subclass gives (a second commit at the
    same flux changes nothing)."""
    core = ic.IronCore()
    dev = ic.IronTransformer((500,), (2.5,), (0.0,), core)
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", K.Sine(50.0, peak=200.0, phase_deg=90.0)), ic.as_iron_element(dev, "L1", "a", "0"))
    r1 = K.Transient(c, 0.02, start="zero", reltol=1e-7)
    r1.run()
    e1 = core.hysteresis_loss
    core.demagnetise()
    r2 = _HookedTransient(c, 0.02, start="zero", reltol=1e-7)     # a second commit at the same flux: no change
    r2.run()
    assert core.hysteresis_loss == e1 and np.array_equal(r1.x, r2.x)
    assert r1.energy()["relative"] <= 1e-5


@pytest.mark.skipif(not getattr(K.Transient, "commits_states", False),
                    reason="the commit hook is not yet in theories.approx.circuits (E-K's proposal)")
def test_periodic_state_of_an_iron_cored_coil():
    """The 500-turn coil with its 2.5 Ω fed through 100 Ω at 50 Hz (L/R about 30 ms): periods run until they repeat,
    each period continuing the held hysteresis state (13 periods); one more period from the result returns to it (1e-5
    of each unknown's scale), the flux swings symmetrically to 1e-2 (the start's remanent offset), and over that period the core's hysteresis energy is the
    closed-form cycle loss at the period's extreme fields (1e-4). [neutral] Shooting (the default) did not converge
    on the 2.5 Ω coil alone (L/R about 1 s; residual 6.4e-5 after 200 periods): a hysteretic core's periodic state
    depends on its history (cells whose 2κ exceeds the swing keep it), which a Newton iteration on x alone cannot see."""
    core = ic.IronCore()
    dev = ic.IronTransformer((500,), (2.5,), (0.0,), core)
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", K.Sine(50.0, peak=150.0, phase_deg=90.0), r_out=100.0),
          ic.as_iron_element(dev, "L1", "a", "0"))
    Hs = []
    el = c["L1"]
    orig = el.commit

    def logged(x, t=0.0):
        e = orig(x, t)
        Hs.append(core.H_c)
        return e
    el.commit = logged
    r = c.periodic(0.02, method="run", tol=1e-6, start="zero", reltol=1e-7, max_periods=100)
    assert r["residual"] <= 1e-6 and r["periods"] < 40
    Hs.clear()
    e0 = core.hysteresis_loss
    x0 = r["run"].x
    last = K.Transient(c, r["t0"] + 0.04, t0=r["t0"] + 0.02, start=x0, reltol=1e-7)
    out = last.run()
    scale = np.max(np.abs(out["x"]), axis=0) + 1e-12
    assert np.max(np.abs(last.x - x0) / scale) <= 1e-5
    phi = out["x"][:, c.names.index("L1.phi")]
    # the flux swings almost symmetrically: the start leaves a small offset in the cells the swing never wipes
    # (measured 2.5e-3 of the amplitude; a history, not an error)
    assert abs(phi.max() + phi.min()) <= 1e-2 * phi.max()
    H = np.array(Hs)
    E = core.hysteresis_loss - e0
    assert E == pytest.approx(core.shape.Ve * core.material.cycle_loss(float(H.min()), float(H.max())), rel=1e-4)


def test_shooting_is_refused_for_a_hysteretic_core():
    """(EX4 E-H) The default periodic method, shooting, refuses a circuit with a hysteretic core before any period is
    run (``circuit.periodic_held_state``, naming the element): its history is not among the shooting's unknowns
    (measured: Newton on x left the flux's drift per period at 3.9e-3 of its scale; ``circuits.Circuit.periodic``)."""
    dev = ic.IronTransformer((500,), (2.5,), (0.0,), ic.IronCore())
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", K.Sine(50.0, peak=150.0, phase_deg=90.0), r_out=100.0),
          ic.as_iron_element(dev, "L1", "a", "0"))
    with pytest.raises(ValueError) as ei:
        c.periodic(0.02, start="zero")
    assert code_of(ei.value) == "circuit.periodic_held_state" and "L1" in str(ei.value) and 'method="run"' in str(ei.value)
    assert dev.core.hysteresis_loss == 0.0 and c.last is None          # nothing was run


def _winding_by_hand(key, leg="left", lw=0.07, fill=0.6, shape="wound"):
    """The winding as E-B's tests build it (``tests/test_magnetostatics.py::_ld_coil``): the former from 562 15's
    printed 9.5 Ω, each coil's thickness from its turns and wire, the casing on the bottom bar."""
    from lfphys.core.em import magnetostatics as ms
    c15 = ic.LD_COILS["562_15"]
    p = ms.coil_section(c15["turns"], c15["wire"], lw, fill, shape=shape, R=c15["R"])["p"]
    c = ic.LD_COILS[key]
    sec = ms.coil_section(c["turns"], c["wire"], lw, fill, shape=shape, bore=p)
    y0 = 0.04 + (0.08 - lw) / 2
    return {"leg": leg, "p": sec["p"], "t": sec["t"], "span": (y0, y0 + lw), "turns": c["turns"], "shape": shape,
            "name": key, "R_geometry": sec["R"]}


def test_ld_windings_are_e_b_s_and_the_field_problem_is_the_u_core():
    """(EX4 E-B hook) ``ld_winding`` gives exactly the winding E-B's tests build by hand, for every coil, both legs and
    the overrides; 562 15's own geometry returns its printed 9.5 Ω (the former is found from it) and the 2.291 cm
    half-side stated in ``LD_WINDING``'s note; ``ld_field_problem`` is ``u_core_problem`` with LD's dimensions (the same
    grid and the same solution, bit for bit, on a coarse grid); an unknown coil is refused."""
    from lfphys.core.em import magnetostatics as ms
    for key in ic.LD_COILS:
        for leg in ("left", "right"):
            assert ic.ld_winding(key, leg) == _winding_by_hand(key, leg)
    assert ic.ld_winding("562_14", length=0.06, fill=0.5, shape="rect") == _winding_by_hand("562_14", lw=0.06,
                                                                                          fill=0.5, shape="rect")
    w15 = ic.ld_winding("562_15")
    assert w15["R_geometry"] == pytest.approx(9.5, rel=1e-12) and round(w15["p"] * 100, 3) == 2.291
    for bad in (("562_16", "left"), ("562_15", "middle")):
        with pytest.raises(ValueError) as ei:
            ic.ld_winding(*bad)
        assert code_of(ei.value) == "device.bad_parameter"
    ws = [ic.ld_winding("562_14"), ic.ld_winding("562_15", "right")]
    m = ic.ld_material()
    curve = ms.LangevinCurve(m.kappa, m.a, m.Js, title=m.title)
    a = ic.ld_field_problem(ws, h=0.01, ext=0.3)
    b = ms.u_core_problem(ws, curve, 0.01, width=0.15, height=0.13, limb=0.04, depth=0.04, ext=0.3)
    for ax in ("x", "y", "z"):
        assert np.array_equal(getattr(a.grid, ax), getattr(b.grid, ax))
    sa, sb = a.solve([0.1, -0.03], tol=1e-10), b.solve([0.1, -0.03], tol=1e-10)
    assert np.array_equal(sa.psi, sb.psi) and sa.W == sb.W
