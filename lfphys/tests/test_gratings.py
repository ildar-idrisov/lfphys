# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.optics.gratings`` (the rigorous coupled-wave analysis) and ``theories.approx.thin_gratings`` (AB4-b, step
E-GR): checked against closed forms, published benchmarks and a second method.

* **Closed forms and the plumbing**: a structure without blocks gives ``interfaces.stack``'s r, t, R, T (any angle,
  s and p, an absorbing exit) to round-off; the orders' directions are the grating equation.
* **Energy and reciprocity to round-off**: the truncated system conserves energy (lossless profiles: |sum - 1| below
  1e-11) and is reciprocal when the reciprocal run takes the mirrored window of orders (reflection and transmission,
  an asymmetric (blazed) profile, s and p: equal to 1e-11).
* **The scalar limit** d >> lambda: a sinusoidal glass relief of phase amplitude 2.405 (J_0 = 0) and aluminium strips
  of open fraction 1/2 approach J_m^2 and q^2 sinc^2(mq) (eta_1 = 0.1013) as d / lambda grows.
* **Published benchmarks** (Popov (ed.), Gratings: Theory and Numeric Applications, Institut Fresnel, open access;
  read in its arXiv chapters 1406.0313 (2nd ed. 2014, ch. 4) and 1302.1032 (1st ed. 2012, ch. 5)): Maystre & Popov's
  integral method, ch. 4,
  Table 4.6 (dielectric elliptic rods, n = 1.4, w = 600 nm, h = 400 nm, d = 800 nm, 20°, 600 nm; «τ0» TE 0.2070, TM
  0.8187 at P, M = 200, 90, stated precision «0.0004») and Table 4.4 (an aluminium sinusoid, d = 400 nm, h = 100 nm,
  10°, 300 nm, n = 4.2 + 21.5i; «ρ−1» TE 0.5204, «∑ ρm» 0.9655; TM 0.4320, 0.9518, approached slowly in the number of
  orders); Demésy et al., ch. 5, Table 5.1 p. 5.13, citing Granet (JOSA A 16, 2510 (1999)): a gold-like lamellar
  grating (d = h = λ = 1 µm, fill 1/2, 30°, ε = −44.9757 + 2.9524i) 0.8484781 (the column headed TM) is R0 in p light,
  0.7342789 (the column headed TE) is R−1 in s light (the Littrow mounting; review R-GR S2). Moharam et al. 1995's own
  benchmarks (JOSA A 12, 1068 and 1077) could not be obtained (`sources/gratings_2026-12-22.md` §3).
* **Convergence with the orders**, and the factorisation: the inverse rule converges on the metal in p light, Laurent's
  rule (the original formulation) is still off by more than 1e-2 at 81 orders.
* **Singular points and the window** (review R-GR): a Rayleigh anomaly returns the limit (continuous with its
  neighbours), an order grazing inside a layer is continuous, a window that leaves out propagating orders is refused
  and the default window holds them all.
* **The second method**: the FDTD (``core.em.fdtd``, a Bloch-periodic Yee grid with a TF/SF plane wave, the orders
  separated by a Fourier transform of the field on a line, their fluxes by the grid's exact Poynting flux) on a
  lamellar glass grating, s and p, normal and 10° incidence: the difference falls at second order in the cell (the
  scheme's error), measured 3.1e-3 … 1.1e-2 at 40 cells per period, 1.2e-3 … 3.3e-3 at 80, 3.0e-4 … 8.8e-4 at 160 and
  3.7e-5 … 2.6e-4 at 320 (`sources/gratings_2026-12-22/fdtd_rcwa.txt`; at 320 cells the differences are of the size
  of the FDTD's own energy defect, up to 5e-4: near the comparison's floor).
"""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.optics import gratings as G
from lfphys.core.optics import interfaces as I
from lfphys.core.optics import materials as Mt
from lfphys.theories.approx import thin_gratings as S

DEG = math.pi / 180


# --- closed forms and the plumbing ------------------------------------------------------------------------------------
@pytest.mark.parametrize("pol", ["s", "p"])
@pytest.mark.parametrize("theta", [0.0, 0.4, 1.2])
def test_a_structure_without_blocks_is_the_transfer_matrix_stack(pol, theta):
    ns = [1.0, 1.7, 2.1 + 0.01j, 1.38, 1.5 + 0.002j]
    ds = [0.3, 0.2, 0.11]
    r = G.solve([G.Layer(d, n) for d, n in zip(ds, ns[1:-1])], 1.0, 0.633, ns[0], ns[-1], theta, pol, 3)
    s = I.stack(ns, ds, 0.633, theta, pol)
    i0 = 3
    assert abs(r["r"][i0] - s["r"]) < 1e-13 and abs(r["t"][i0] - s["t"]) < 1e-13
    assert abs(r["R"][i0] - s["R"]) < 1e-14 and abs(r["T"][i0] - s["T"]) < 1e-14
    assert np.all(np.delete(np.abs(r["r"]), i0) < 1e-15) and np.all(np.delete(np.abs(r["t"]), i0) < 1e-15)


def test_the_orders_leave_by_the_grating_equation():
    # 600 lines/mm at 632.8 nm, normal incidence: the first order at 22.314° (the design's (G)), the second at 49.408°
    r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 1000 / 600, 0.6328, 1.0, 1.5, 0.0, "s", 10)
    assert r["angle_r"][11] / DEG == pytest.approx(22.314, abs=5e-4)
    assert r["angle_r"][12] / DEG == pytest.approx(49.408, abs=5e-4)
    assert np.isnan(r["angle_r"][13]) and r["R"][13] == 0 and r["prop_t"][13]  # evanescent in air, not in glass
    th = 0.3
    r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 2.0, 0.6, 1.0, 1.5, th, "p", 8)
    m = r["orders"]
    sr = G.grating_equation(2.0, 0.6, 1.0, th, m)
    st = G.grating_equation(2.0, 0.6, 1.0, th, m, n=1.5)
    ok = np.abs(sr) < 1
    assert np.allclose(np.sin(r["angle_r"][ok]), sr[ok], atol=1e-15, rtol=0)
    ok = np.abs(st) < 1
    assert np.allclose(np.sin(r["angle_t"][ok]), st[ok], atol=1e-15, rtol=0)


def test_the_slicings_are_exact():
    # the general relief's crossings (Brent) equal the closed forms of the sinusoid and the triangle
    a = G.sinusoidal(0.7, 1.5, 1.0, 9)
    b = G.relief(0.7, lambda u: 0.35 * (1 + np.cos(2 * np.pi * u)), 1.5, 1.0, 9)
    for x, y in zip(a, b):
        assert x.thickness == pytest.approx(y.thickness, abs=1e-15)
        (s0, e0, _), (s1, e1, _) = x.blocks[0], y.blocks[0]
        assert abs((s0 - s1 + 0.5) % 1 - 0.5) < 1e-12 and abs((e0 - e1 + 0.5) % 1 - 0.5) < 1e-12
    t = G.triangular(0.5, 0.3, 1.5, 1.0, 5)
    c = G.relief(0.5, lambda u: np.where(u < 0.3, u / 0.3, (1 - u) / 0.7) * 0.5, 1.5, 1.0, 5)
    for x, y in zip(t, c):
        assert np.allclose(np.array(x.blocks[0][:2]), np.array(y.blocks[0][:2]), atol=1e-12)
    # a block's Fourier coefficients against the quadrature of n^2
    L = G.Layer(0.1, 1.2, ((0.1, 0.45, 2.0 + 0.1j), (0.8, 1.05, 1.6)))
    u = (np.arange(200000) + 0.5) / 200000
    f = np.full(u.shape, 1.2 ** 2, complex)
    f[(u > 0.1) & (u < 0.45)] = (2.0 + 0.1j) ** 2
    f[(u > 0.8) | (u < 0.05)] = 1.6 ** 2
    h = np.arange(-5, 6)
    quad = np.exp(-2j * np.pi * np.outer(h, u)) @ f / u.size
    assert np.allclose(L.coefficients(h), quad, atol=2e-5)


# --- energy and reciprocity -------------------------------------------------------------------------------------------
PROFILES = {
    "lamellar": lambda: G.lamellar(0.8, 0.37, 1.5, 1.0, shift=0.1),
    "sinusoidal": lambda: G.sinusoidal(0.6, 1.6, 1.0, 12),
    "blazed": lambda: G.triangular(0.5, 1.0, 1.5, 1.0, 10),
    "triangle on a film": lambda: G.triangular(0.4, 0.3, 2.0, 1.33, 8) + [G.Layer(0.15, 1.7)],
}


@pytest.mark.parametrize("name", list(PROFILES))
@pytest.mark.parametrize("pol", ["s", "p"])
def test_lossless_profiles_conserve_energy_to_round_off(name, pol):
    for theta, lam in ((0.0, 0.55), (0.35, 0.4), (-0.9, 0.73)):
        r = G.solve(PROFILES[name](), 1.0, lam, 1.0, 1.52, theta, pol, 25)
        assert abs(r["A"]) < 1e-11, (name, pol, theta, r["A"])
        assert r["sum_R"] > 1e-4 and r["sum_T"] > 0.3


def test_an_absorbing_grating_absorbs():
    nal = Mt.index("al_rakic", 632.8)
    for pol in "sp":
        r = G.solve(G.lamellar(0.1, 0.5, nal, 1.0), 2.0, 0.6328, 1.0, 1.515, 0.0, pol, 40)
        assert 0.03 < r["A"] < 0.1 and np.all(r["R"] >= 0) and np.all(r["T"] >= 0)


@pytest.mark.parametrize("pol", ["s", "p"])
def test_a_lossless_grating_on_a_metal_loses_light_only_into_the_metal(pol):
    """Review R-GR S6: lossless glass ridges on aluminium; every transmitted order is evanescent in the metal, so T is
    the metal's absorption (0.13-0.15 measured) and 1 - sum R - sum T vanishes only if T counts the evanescent orders'
    flux at the last interface."""
    nal = Mt.index("al_rakic", 632.8)
    r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 0.7, 0.6328, 1.0, nal, 0.2, pol, 30)
    assert not r["prop_t"].any()
    assert abs(r["A"]) < 1e-11 and r["sum_T"] > 0.05, (r["A"], r["sum_T"])


@pytest.mark.parametrize("pol", ["s", "p"])
def test_reciprocity_to_round_off(pol):
    """Reflection: order m at the incidence theta equals order m of the incidence along -k_xm (the reversed order),
    the window mirrored. Transmission: incidence from the substrate along the reversed order, the layers flipped."""
    lay = G.triangular(0.5, 1.0, 1.5, 1.0, 10)  # blazed: no mirror symmetry
    d, lam, nin, nout, M = 1.0, 0.45, 1.0, 1.5, 18
    th = 0.3
    a = G.solve(lay, d, lam, nin, nout, th, pol, M)
    for m in (-2, -1, 1, 2):
        kxm = nin * math.sin(th) + m * lam / d
        if abs(kxm) < nin:
            b = G.solve(lay, d, lam, nin, nout, math.asin(-kxm / nin), pol, (m - M, m + M))
            assert abs(G.order(a, m, "R") - G.order(b, m, "R")) < 1e-11, (m, G.order(a, m, "R"), G.order(b, m, "R"))
        if abs(kxm) < nout:
            b = G.solve(G.flipped(lay), d, lam, nout, nin, math.asin(-kxm / nout), pol, (m - M, m + M))
            assert abs(G.order(a, m, "T") - G.order(b, m, "T")) < 1e-11, (m, G.order(a, m, "T"), G.order(b, m, "T"))
            assert G.order(a, m, "T") > 1e-4


# --- the scalar limit -------------------------------------------------------------------------------------------------
def test_the_scalar_closed_forms():
    # the design's (G): eta_1 = 0.1013 at q = 1/2; eta_0 = 0 at phi = 2.405
    assert S.binary_amplitude(1, 0.5) == pytest.approx(0.1013, abs=5e-5)
    assert S.binary_amplitude(2, 0.5) < 1e-30
    assert S.sinusoidal_phase(0, 2.405) < 1e-6
    assert S.sinusoidal_phase(1, 1.435) == pytest.approx(0.3003, abs=5e-5)
    m = np.arange(-6, 7)
    for q, phi in ((0.3, 1.1), (0.5, math.pi)):
        num = S.efficiencies(lambda u: np.where(u < q, np.exp(1j * phi), 1.0), m, samples=1 << 16)
        assert np.allclose(num, S.binary_phase(m, q, phi), atol=1e-4)
    num = S.efficiencies(lambda u: np.exp(1j * 1.7 * np.cos(2 * np.pi * u)), m, samples=256)
    assert np.allclose(num, S.sinusoidal_phase(m, 1.7), atol=1e-14)
    num = S.efficiencies(lambda u: np.exp(1j * 4.0 * u), m, samples=1 << 16)
    assert np.allclose(num, S.sawtooth_phase(m, 4.0), atol=1e-4)
    assert S.relief_phase(0.5, 1.5, 1.0, 0.5) == pytest.approx(math.pi)


def test_the_rigorous_efficiencies_approach_the_scalar_ones():
    """Measured: the sinusoidal relief's largest |eta_m / sum T - J_m^2| 3.1e-2, 5.4e-3, 1.2e-3 at d / lambda 5, 10, 20
    (s); the aluminium strips' eta_1 0.1020, 0.10138, 0.10129 against 0.10132 (s)."""
    lam, h = 1.0, 2.405 / (math.pi * 0.5)  # phase amplitude pi (n - 1) h / lambda = 2.405 in glass n = 1.5
    devs = []
    for D in (5.05, 10.05, 20.05):
        r = G.solve(G.sinusoidal(h, 1.5, 1.0, 40), D, lam, 1.0, 1.5, 0.0, "s", int(2 * D) + 10)
        dev = np.max(np.abs(r["T"] / r["sum_T"] - S.sinusoidal_phase(r["orders"], 2.405)))
        devs.append(dev)
        if D > 10:
            assert G.order(r, 0) / r["sum_T"] < (1e-4 if D < 15 else 1e-5)  # J_0(2.405) = 0
    assert devs[0] > 4 * devs[1] > 16 * devs[2] and devs[2] < 2e-3, devs
    nal = Mt.index("al_rakic", 632.8)
    e1 = []
    for D in (5.05, 10.05, 20.05):
        r = G.solve(G.lamellar(0.1, 0.5, nal, 1.0, shift=0.5), D, 0.6328, 1.0, 1.0, 0.0, "s", int(2 * D) + 10)
        e1.append(G.order(r, 1))
    err = np.abs(np.array(e1) - 0.25 * (2 / math.pi) ** 2)
    assert err[0] > err[1] > err[2] and err[2] < 1e-4, e1


def test_the_blaze_sends_light_to_the_side_of_the_scalar_sawtooth():
    """Review R-GR N7 (the FDTD's grating is mirror-symmetric): a glass sawtooth rising from u = 0 to its apex at u = 1
    (a 2 pi step, h = lambda / (n - 1), at d = 20.13 lambda) has the scalar phase rising with x, sinc^2(m - 1): the
    light goes to order +1 (measured 0.919 of it, order -1 0.0009). In reflection on aluminium (d = 4.026 lambda, depth
    0.6 lambda) the phase -2 k0 h(u) falls with x: order -1 (measured 0.857, order +1 0.005)."""
    r = G.solve(G.triangular(1.0 / 0.5, 1.0, 1.5, 1.0, 60), 20.13, 1.0, 1.0, 1.5, 0.0, "s")
    assert r["orders"][np.argmax(r["T"])] == 1 and G.order(r, 1) > 0.85 and G.order(r, -1) < 0.01
    nal = 4.2 + 21.5j
    r = G.solve(G.triangular(0.3, 1.0, nal, 1.0, 40), 2.013, 0.5, 1.0, nal, 0.0, "s", 30)
    assert r["orders"][np.argmax(r["R"])] == -1 and G.order(r, -1, "R") > 0.8 and G.order(r, 1, "R") < 0.02


# --- published benchmarks and convergence -----------------------------------------------------------------------------
def _rods(slices):
    out = []
    for k in range(slices):
        y = -0.2 + 0.4 * (k + 0.5) / slices
        a = 0.3 * math.sqrt(1 - (2 * y / 0.4) ** 2) / 0.8
        out.append(G.Layer(0.4 / slices, 1.0, ((0.5 - a, 0.5 + a, 1.4),)))
    return out


def test_benchmark_dielectric_elliptic_rods():
    """Maystre & Popov, Table 4.6: tau_0 TE 0.2070, TM 0.8187 (precision 0.0004 as they state). Measured here
    (`benchmarks.txt` (3)): s 0.20692 at 640 slices and 61 orders, 0.20693 at 121; p 0.81834 at 640 slices and 121
    orders; with 160 slices 0.20679 / 0.81839."""
    s = G.solve(_rods(160), 0.8, 0.6, 1.0, 1.0, 20 * DEG, "s", 30)
    p = G.solve(_rods(160), 0.8, 0.6, 1.0, 1.0, 20 * DEG, "p", 60)
    assert abs(G.order(s, 0) - 0.2070) < 6e-4 and abs(G.order(p, 0) - 0.8187) < 6e-4
    assert abs(s["A"]) < 1e-11 and abs(p["A"]) < 1e-11


def test_benchmark_aluminium_sinusoid_s():
    """Maystre & Popov, Table 4.4 (TE): rho_-1 0.5204, sum 0.9655. Measured (s): 0.52030 / 0.96533 at 160 slices and
    121 orders, 0.52032 / 0.96543 at 320. In p light: test_benchmark_aluminium_sinusoid_p_converges_slowly_in_n."""
    nal = 4.2 + 21.5j
    r = G.solve(G.sinusoidal(0.1, nal, 1.0, 160), 0.4, 0.3, 1.0, nal, 10 * DEG, "s", 60)
    assert abs(G.order(r, -1, "R") - 0.5204) < 3e-4 and abs(r["sum_R"] - 0.9655) < 5e-4


def test_benchmark_aluminium_sinusoid_p_converges_slowly_in_n():
    """Maystre & Popov, Table 4.4 (TM): rho_-1 0.4320, sum 0.9518. The staircase of a metal in p light converges, but
    slowly in the number of orders (review R-GR S1; the earlier «does not converge» held N at 81-121) [error in earlier].
    Measured with 20 slices: 0.41970 / 0.88437 at 121 orders, 0.42903 / 0.94025 at 401, 0.43069 / 0.94551 at 1001;
    with 40 slices 0.43162 / 0.94774 at 1001 (`sources/gratings_2026-12-22.md` §4.1)."""
    nal = 4.2 + 21.5j
    lay = G.sinusoidal(0.1, nal, 1.0, 20)
    a, b = (G.solve(lay, 0.4, 0.3, 1.0, nal, 10 * DEG, "p", M) for M in (60, 200))
    ra, rb = G.order(a, -1, "R"), G.order(b, -1, "R")
    assert 0.005 < rb - ra and abs(rb - 0.4320) < 4e-3, (ra, rb)
    assert 0.04 < b["sum_R"] - a["sum_R"] and abs(b["sum_R"] - 0.9518) < 1.5e-2, (a["sum_R"], b["sum_R"])


def test_benchmark_metal_lamellar_p_and_the_factorisation():
    """Granet's gold-like lamellar grating (Demésy et al., Table 5.1): R0 = 0.8484781 in p light. The inverse rule
    converges (0.844254, 0.846775, 0.847844, 0.848127, 0.848317 at 41, 81, 161, 241, 501 orders: the error falls as
    1/N, extrapolated 0.84849); Laurent's rule jumps (0.4465, 0.4160, 0.7762, 0.8289 at 21-161 orders)."""
    n = np.sqrt(-44.9757 + 2.9524j)
    lay = G.lamellar(1.0, 0.5, n, 1.0)
    vals = {M: G.order(G.solve(lay, 1.0, 1.0, 1.0, n, 30 * DEG, "p", M), 0, "R") for M in (40, 80, 160)}
    err = {M: abs(v - 0.8484781) for M, v in vals.items()}
    assert err[40] > err[80] > err[160] and err[160] < 4e-4, vals
    # the 1/N extrapolation of 80 and 160 orders
    assert abs(2 * vals[160] - vals[80] - 0.8484781) < 1.5e-4
    lau = G.order(G.solve(lay, 1.0, 1.0, 1.0, n, 30 * DEG, "p", 40, tm_rule="laurent"), 0, "R")
    assert abs(lau - 0.8484781) > 2e-2


def test_benchmark_metal_lamellar_s_littrow():
    """Review R-GR S2: Table 5.1's column headed TE, 0.7342789, is the -1st reflected order in s light (E along the
    grooves): at 30 degrees and d = lambda the mounting is Littrow's (order -1 goes back along the incident beam), and
    the chapter's «R0» heading does not fit it. Measured 0.7343008, 0.7342836, 0.7342803, 0.7342794 at 241, 401, 601,
    801 orders (R0 0.13171); the published value is reproduced to 5e-7 at 801 orders."""
    n = np.sqrt(-44.9757 + 2.9524j)
    r = G.solve(G.lamellar(1.0, 0.5, n, 1.0), 1.0, 1.0, 1.0, n, 30 * DEG, "s", 120)
    assert r["kx"][119] == pytest.approx(-r["kx"][120], abs=1e-15)  # Littrow: k_x of order -1 = -k_x of order 0
    assert abs(G.order(r, -1, "R") - 0.7342789) < 5e-5, G.order(r, -1, "R")


def test_convergence_with_the_orders_and_the_estimate():
    lay = G.lamellar(0.6, 0.5, 1.5, 1.0)
    prev, diffs = None, []
    for M in (5, 10, 20, 40):
        r = G.solve(lay, 1.0, 0.6, 1.0, 1.5, 0.2, "p", M)
        if prev is not None:
            diffs.append(max(abs(G.order(r, m, k) - G.order(prev, m, k)) for m in range(-3, 4) for k in "RT"))
        prev = r
    assert diffs[0] > diffs[1] > diffs[2] and diffs[2] < 1e-3, diffs
    r = G.solve(lay, 1.0, 0.6, 1.0, 1.5, 0.2, "p", 20, estimate=True)
    assert 0 < r["truncation"] < 5e-3 and r["truncation_window"] == (-15, 15)
    # fewer than five orders: no estimate (review R-GR N1)
    r = G.solve(lay, 0.3, 0.6, 1.0, 1.5, 0.2, "p", 1, estimate=True)
    assert math.isnan(r["truncation"]) and r["truncation_window"] is None


# --- singular points and the window of orders (review R-GR S3, S4, S5) ------------------------------------------------
@pytest.mark.parametrize("pol", ["s", "p"])
@pytest.mark.parametrize("where", ["incidence", "exit"])
def test_a_rayleigh_anomaly_returns_the_continuous_limit(pol, where):
    """At a Rayleigh anomaly (order -2 grazing in air: lambda = d (1 + sin theta) / 2) the efficiencies are continuous
    with a square-root cusp; the result is the limit, continuous with its neighbours (formerly refused as «not
    defined»). Measured (`response_checks/out/singular_points.txt` of review R-GR): the two sides' spread 6e-8 …
    2.4e-7, the energy defect up to 8.5e-8; the neighbours 1e-10 away differ from the limit by up to 1.7e-6, 1e-8 away
    by 1.7e-5 (the cusp: the grazing order carries 6.2e-7 at -1e-10 in s light from air)."""
    th = 0.2
    lam = (1 + math.sin(th)) / 2
    lay = G.lamellar(0.3, 0.5, 1.5, 1.0)
    nin, nout = (1.0, 1.5) if where == "incidence" else (1.5, 1.0)
    if where == "exit":
        lay, th = G.flipped(lay), math.asin(math.sin(th) / 1.5)
    run = lambda dl: G.solve(lay, 1.0, lam * (1 + dl), nin, nout, th, pol, 15)  # noqa: E731
    x = run(0.0)
    side = "R" if where == "incidence" else "T"
    assert x["rayleigh"] == [(side, -2)] and G.order(x, -2, side) == 0.0
    assert x["anomaly_spread"] < 1e-5 and abs(x["A"]) < 1e-6
    eff = lambda r: np.concatenate([r["R"], r["T"]])  # noqa: E731
    for dl, tol in ((1e-10, 5e-6), (1e-8, 5e-5)):
        dev = max(np.max(np.abs(eff(run(s * dl)) - eff(x))) for s in (-1, 1))
        assert dev < tol, (dl, dev)
    # the old refusal's case: at normal incidence and d = 2 lambda orders +-2 graze in air and +-3 in the glass
    y = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 1.0, 0.5, 1.0, 1.5, 0.0, pol, 5)
    assert sorted(y["rayleigh"]) == [("R", -2), ("R", 2), ("T", -3), ("T", 3)] and abs(y["A"]) < 1e-6


@pytest.mark.parametrize("pol", ["s", "p"])
def test_an_order_grazing_inside_a_layer_is_continuous(pol):
    """Order +1 grazes exactly inside a homogeneous film n = 1.3 (lambda = n d): beta = 0 there (formerly numpy's
    «Singular matrix»). The result lies on the line through its neighbours 1e-9 away (measured 5e-12 … 7e-12, the
    neighbours 4e-10 … 7e-10 apart)."""
    lay = G.lamellar(0.3, 0.5, 1.5, 1.0) + [G.Layer(0.4, 1.3)]
    run = lambda dl: G.solve(lay, 1.0, 1.3 * (1 + dl), 1.0, 2.0, 0.0, pol, 15)  # noqa: E731
    eff = lambda r: np.concatenate([r["R"], r["T"]])  # noqa: E731
    x, a, b = run(0.0), run(-1e-9), run(1e-9)
    assert np.max(np.abs(eff(x) - 0.5 * (eff(a) + eff(b)))) < 1e-10 and abs(x["A"]) < 1e-11
    assert np.max(np.abs(eff(a) - eff(b))) < 1e-8 and x["rayleigh"] == []


def test_the_window_holds_every_propagating_order():
    """A 10 um glass sinusoid at 632.8 nm: orders up to |m| = 23 propagate in the glass. A window that leaves some out
    is refused (the energy would still balance and ``order`` would give 0 for them); the default window holds them and
    20 more on each side (and those of a layer's higher index); LD 469 98 (80 lines/cm, 125 um) gets +-299 propagating
    orders in N-BK7, +-319 in all."""
    lay = G.sinusoidal(0.6, 1.5, 1.0, 8)
    with pytest.raises(ValueError) as e:
        G.solve(lay, 10.0, 0.6328, 1.0, 1.5, 0.0, "s", 3)
    assert "leaves out" in str(e.value)
    with pytest.raises(ValueError):
        G.solve(lay, 10.0, 0.6328, 1.0, 1.5, 0.0, "s", (-30, 20))
    r = G.solve(lay, 10.0, 0.6328, 1.0, 1.5, 0.0, "s")
    assert r["window"] == (-43, 43) and r["prop_t"][[0, -1]].tolist() == [False, False]
    assert r["prop_t"].sum() == 47 and G.order(r, 23) > 0
    ng = Mt.index("schott_n_bk7", 632.8)
    r = G.solve([G.Layer(0.1, 1.0)], 125.0, 0.6328, 1.0, ng, 0.0, "s")
    assert r["window"] == (-319, 319) and r["prop_t"].sum() == 599
    # a film of a higher index than both outer media widens the default window: orders up to 31 propagate in it
    assert G.solve([G.Layer(0.1, 2.0)], 10.0, 0.6328, 1.0, 1.5, 0.0, "s")["window"] == (-51, 51)


# --- the default window's own estimate and its tolerance (step E-FIX) --------------------------------------------------
def _al_lines(lam_nm):
    """S38's aluminium lines: 100 nm thick over half the period on N-BK7, from the air."""
    return G.lamellar(0.1, 0.5, Mt.index("al_rakic", lam_nm), 1.0, shift=0.25), Mt.index("schott_n_bk7", lam_nm)


GOLD = np.sqrt(-44.9757 + 2.9524j)
METALS = {  # name: (layers, period, wavelength, n_in, n_out, theta, pol); the old default's error there
    "Al lines 300/mm, 650 nm, p": lambda: (_al_lines(650.0)[0], 10 / 3, 0.65, 1.0, _al_lines(650.0)[1], 0.0, "p"),  # 9.9e-3
    "Al lines 600/mm, 450 nm, p": lambda: (_al_lines(450.0)[0], 10 / 6, 0.45, 1.0, _al_lines(450.0)[1], 0.0, "p"),  # 4.1e-3
    "Granet's grating, p": lambda: (G.lamellar(1.0, 0.5, GOLD, 1.0), 1.0, 1.0, 1.0, GOLD, 30 * DEG, "p"),  # 4.6e-3
    "Granet's grating, Littrow, s": lambda: (G.lamellar(1.0, 0.5, GOLD, 1.0), 1.0, 1.0, 1.0, GOLD, 30 * DEG, "s"),  # 4.7e-3
    # review AB3-E-FIX F-1: 1.2e-2, 5.9e-3 and 4.5e-3 there; with one narrower window (+9) beside the first try the first
    # two passed as converged, the third after one step with an error of 5.6e-3
    "Ag on Ag, fill 0.4837, p": lambda: (G.lamellar(1.1059, 0.4837, 0.14 + 11.4j, 1.0), 1.7012, 1.55, 1.0, 0.14 + 11.4j, 0.2628, "p"),
    "Cu on Cu, fill 7/11, p": lambda: (G.lamellar(0.1478, 7 / 11, 0.25 + 3.4j, 1.0), 0.4649, 0.65, 1.0, 0.25 + 3.4j, 0.0, "p"),
    "Au on glass, fill 0.7296, p": lambda: (G.lamellar(0.0639, 0.7296, 0.18 + 3.4j, 1.0), 2.07, 0.63, 1.0, 1.5, 0.0, "p"),
}


def _farthest(r, ref):
    lo, hi = r["window"]
    return max(abs(G.order(r, m, side) - G.order(ref, m, side)) for m in range(lo, hi + 1) for side in "RT")


@pytest.mark.parametrize("name", list(METALS))
def test_the_default_window_meets_its_tolerance_on_metals(name):
    """Against an explicit window of 501 orders (it moves by at most 3e-4 to one of 801): 20 orders beyond the propagating
    ones, the default until this step, leave 4e-3 to 1.2e-2; the default now at most its tolerance, and its estimate is not
    below the error (measured: errors 1e-5 to 4e-4, at most 0.38 of the estimates)."""
    args = METALS[name]()
    r, ref = G.solve(*args), G.solve(*args, orders=250)
    lo, hi = r["window"]
    prop = np.flatnonzero(ref["prop_r"] | ref["prop_t"])
    p_lo, p_hi = min(0, int(ref["orders"][prop[0]])), max(0, int(ref["orders"][prop[-1]]))
    old = G.solve(*args, orders=(p_lo - G.MARGIN, p_hi + G.MARGIN))
    assert _farthest(old, ref) > 1.5 * G.TOLERANCE
    assert r["converged"] is True and r["tolerance"] == G.TOLERANCE and 0 < r["truncation"] <= G.TOLERANCE
    assert _farthest(r, ref) < min(G.TOLERANCE / 2, r["truncation"]) and hi - lo + 1 <= G.MAX_ORDERS
    assert r["truncation_window"][0] > lo and r["truncation_window"][1] < hi


def test_the_estimate_is_not_a_bound():
    """Two metal gratings in p light whose error is above the estimate, against 501 orders. The fourth that review AB3-E-FIX
    F-1 names (copper on glass) came back converged with an error of 3.0e-3 at an estimate of 5.9e-4; now 1.6e-3 at
    1.5e-3, within the tolerance. The one of 460 random gratings (sources/gratings_2026-12-22.md §4.8) that is still
    reported as converged with an error above the tolerance: 3.3e-3 at 1.9e-3. Where a better rule finds them, the texts
    that name them (the module's docstring and validity, §4.8) are to be corrected with this test."""
    cu = G.lamellar(0.5316, 0.1474, 0.25 + 3.4j, 1.0), 1.9908, 0.65, 1.0, 1.5, 0.0, "p"
    r = G.solve(*cu)
    assert r["converged"] and r["truncation"] < _farthest(r, G.solve(*cu, orders=250)) < G.TOLERANCE
    au = G.lamellar(0.0934, 6 / 7, 0.5 + 2.2j, 1.0), 1.9767, 0.53, 1.0, 0.5 + 2.2j, 0.0, "p"
    r = G.solve(*au)
    assert r["converged"] and G.TOLERANCE < _farthest(r, G.solve(*au, orders=250)) < 2 * r["truncation"]


def test_the_default_window_on_the_published_metal_grating():
    """Granet's R0 in p light, 0.8484781: 0.8437 by the first window (42 orders), 0.8481 by the default now."""
    args = METALS["Granet's grating, p"]()
    assert abs(G.order(G.solve(*args), 0, "R") - 0.8484781) < 1e-3
    fine = G.solve(*args, tol=1e-3)  # 400 orders: 2.3e-4 off at an estimate of 5.9e-4
    assert fine["converged"] and fine["tolerance"] == 1e-3 and abs(G.order(fine, 0, "R") - 0.8484781) < 3.5e-4
    assert fine["orders"].size > G.solve(*args)["orders"].size


def test_where_the_first_window_is_enough_it_is_the_result_bit_for_bit(monkeypatch):
    """Dielectric gratings in both polarisations, and S38's aluminium lines in s light: one narrower window more is
    solved, the result is the first window's own; a structure without blocks is solved once and has no error."""
    seen, limit = [], G._limit
    monkeypatch.setattr(G, "_limit", lambda *a: seen.append(a[7:9]) or limit(*a))
    ng = Mt.index("schott_n_bk7", 632.8)
    lay, nb = _al_lines(632.8)
    for args, window in (((G.sinusoidal(0.6, 1.5, 1.0, 8), 10.0, 0.6328, 1.0, 1.5, 0.0, "s"), (-43, 43)),
                         ((G.sinusoidal(0.6, ng, 1.0, 8), 10 / 3, 0.6328, 1.0, ng, 0.0, "p"), (-27, 27)),
                         ((G.lamellar(0.6, 0.5, 1.5, 1.0), 1.0, 0.6, 1.0, 1.5, 0.2, "p"), None),
                         ((lay, 10 / 3, 0.6328, 1.0, nb, 0.0, "s"), (-27, 27))):
        seen.clear()
        r = G.solve(*args)
        assert len(seen) == 2 and r["window"] == seen[0] and window in (None, r["window"])
        assert r["truncation_window"] == seen[1] == (seen[0][0] + 11, seen[0][1] - 11)
        assert r["converged"] and r["truncation"] <= G.TOLERANCE
        e = G.solve(*args, orders=r["window"])
        assert all(np.array_equal(r[k], e[k]) for k in ("orders", "kx", "R", "T", "r", "t")) and r["A"] == e["A"]
    seen.clear()
    r = G.solve([G.Layer(0.1, 2.0), G.Layer(0.2, 1.5, ((0.1, 0.4, 1.5),))], 10.0, 0.6328, 1.0, 1.5, 0.3, "p")
    assert len(seen) == 1 and r["truncation"] == 0.0 and r["truncation_window"] is None and r["converged"] is True


def test_an_explicit_window_is_taken_as_given():
    """No key more than before, and its estimate as before: the change against a window cut by an eighth on each side."""
    args = METALS["Granet's grating, p"]()
    r = G.solve(*args, orders=24, estimate=True)
    assert r["window"] == (-24, 24) and r["truncation_window"] == (-18, 18)
    assert not {"converged", "tolerance"} & set(r) and "truncation" not in G.solve(*args, orders=24)
    b = G.solve(*args, orders=18)
    assert r["truncation"] == max(np.max(np.abs(r[k][6:-6] - b[k])) for k in "RT")


def test_a_default_window_at_its_cap_says_that_it_did_not_converge(monkeypatch):
    args = METALS["Granet's grating, p"]()
    monkeypatch.setattr(G, "MAX_ORDERS", 120)
    r = G.solve(*args, tol=1e-5)
    lo, hi = r["window"]
    assert 100 < hi - lo + 1 <= 120 and r["converged"] is False and r["truncation"] > 1e-5 and r["tolerance"] == 1e-5
    assert np.array_equal(r["R"], G.solve(*args, orders=(lo, hi))["R"])  # the best one computed
    monkeypatch.setattr(G, "MAX_ORDERS", 30)  # a first window that holds more is not widened, and says so
    r = G.solve(*args)
    assert r["orders"].size == 42 and r["converged"] is False and r["truncation"] > G.TOLERANCE
    for bad in (0, -1e-3, math.nan, math.inf, "1e-3"):
        with pytest.raises(ValueError, match="tol"):
            G.solve(*args, tol=bad)
    with pytest.raises(ValueError, match="tol"):  # an explicit window has no tolerance
        G.solve(*args, orders=30, tol=1e-3)


def test_an_unconverged_result_holds_the_most_orders_allowed():
    """The last step goes to the cap itself (review AB3-E-FIX F-3: a grating that wanted more stopped at 336 of 401)."""
    args = METALS["Granet's grating, p"]()
    r = G.solve(*args, tol=1e-5)
    assert r["converged"] is False and r["orders"].size in (G.MAX_ORDERS - 1, G.MAX_ORDERS)


def test_metals_in_p_light_are_compared_with_more_windows(monkeypatch):
    """Where an index absorbs (the ridges', or the metal's under a dielectric relief) and the light is p, the first try is
    compared with +7, +9 and +14, elsewhere with +9."""
    seen, limit = [], G._limit
    monkeypatch.setattr(G, "_limit", lambda *a: seen.append(a[7:9]) or limit(*a))
    al, glass = 1.4 + 7.6j, 1.5
    for ridge, below, pol, checks in ((al, glass, "p", (7, 9, 14)), (glass, al, "p", (7, 9, 14)), (glass, glass, "p", (9,)),
                                      (3.5 + 1e-3j, glass, "p", (9,)), (al, al, "s", (9,))):
        seen.clear()
        r = G.solve(G.lamellar(0.2, 0.4, ridge, 1.0), 1.0, 0.63, 1.0, below, 0.1, pol, tol=1e9)
        lo, hi = seen[0]
        assert seen == [(lo, hi)] + [(lo + G.MARGIN - c, hi - G.MARGIN + c) for c in checks], (ridge, below, pol)
        assert r["window"] == (lo, hi) and r["truncation_window"] == seen[-1]


PLAIN, METAL = G.LOOK_BACK["plain"], G.LOOK_BACK["metal"]


def _model_run(value, seen):
    """A model of ``_limit``: one efficiency, ``value(N, outermost order)``."""
    def run(lo, hi):
        seen.append((lo, hi))
        R = np.zeros(hi - lo + 1)
        R[-lo] = value(hi - lo + 1, hi)
        return {"orders": np.arange(lo, hi + 1), "R": R, "T": np.zeros(hi - lo + 1), "window": (lo, hi)}
    return run


def test_the_estimate_is_the_error_of_a_law_and_no_accident_hides_it():
    """On models whose error is known. A law C/N (p) or C/N^2 (s): the estimate is the error left (for a metal 1.5 times
    it). A quantity that swings with the parity of the outermost order: the windows' parities differ, so the swing is seen.
    Two neighbouring windows that agree by accident: the windows before them still tell."""
    for rate in (1, 2):
        seen = []
        r = G._widened(_model_run(lambda N, M: 0.5 + 40.0 ** rate * 1e-2 / N ** rate, seen), -3, 3, rate, 1.2e-3, PLAIN, False)
        N = r["orders"].size
        assert r["converged"] and r["truncation"] == pytest.approx(40.0 ** rate * 1e-2 / N ** rate, rel=1e-6)
        assert N == (401 if rate == 1 else 169), seen
        sizes = [hi - lo + 1 for lo, hi in seen]
        steps = [b / a for a, b in zip([47] + sizes[2:], sizes[2:])]
        assert sizes[:2] == [47, 25] and all(1.4 < q < 1.6 for q in steps[:-1]) and 1.4 < steps[-1] < 1.8
        tops = [seen[1][1], seen[0][1]] + [hi for lo, hi in seen[2:] if hi - lo + 1 < G.MAX_ORDERS]
        assert all((a + b) % 2 == 1 for a, b in zip(tops, tops[1:])), tops
    swing = G._widened(_model_run(lambda N, M: 0.5 + (0.01 if M % 2 else -0.01), []), -3, 3, 1, 1e-3, PLAIN, False)
    assert not swing["converged"] and swing["truncation"] > 0.01
    # the third window gives the first's value by accident, and the fifth the fourth's: the ones before them differ
    seen = []
    values = iter([0.52, 0.50, 0.52, 0.5005, 0.5005, 0.5005])
    r = G._widened(_model_run(lambda N, M: next(values), seen), -3, 3, 1, 2e-3, PLAIN, False)
    assert len(seen) == 6 and r["converged"] and r["truncation"] == 0.0
    # the same in a metal's way: the estimate is 1.5 times the law's error, the window four before still tells
    r = G._widened(_model_run(lambda N, M: 0.5 + 0.4 / N, []), -3, 3, 1, 1e9, METAL, False)
    assert r["truncation"] == pytest.approx(1.5 * 0.4 / 47, rel=1e-6)
    seen, values = [], iter([0.52, 0.5, 0.5, 0.5] + [0.52] * 9)
    r = G._widened(_model_run(lambda N, M: next(values), seen), -3, 3, 1, 1e-3, METAL, False)
    assert len(seen) == 8 and r["converged"]  # +14, the last of the 0.5, is out of sight only at the fifth window


def test_a_swing_that_hides_from_one_window_is_seen_by_three():
    """A metal's efficiencies swing about their limit as sin(pi f m + phase) / N with the window's outermost order m, f
    the fill (a model; review AB3-E-FIX F-1). Beside one narrower window the first try hides such a swing for a quarter
    of the fills and phases (the error left is above the estimate), at most fills for some phase many times over;
    beside the three of a metal's first try, with their factor, for none of these fills but the smallest, whose swing is
    slower than the windows' differences. An estimate, not a bound: a finer scan of the model finds 1.9 times the
    estimate near the fill 0.94 and 5.5 times at 0.02."""
    def ratio(f, phase, look):
        def value(N, M):
            return 0.5 + 0.4 * math.sin(math.pi * f * M + phase) / N
        r = G._widened(_model_run(value, []), -3, 3, 1, 1e9, look, False)
        return abs(r["R"][-r["window"][0]] - 0.5) / max(r["truncation"], 1e-30)
    fills, phases = np.arange(1, 40) / 40, np.linspace(0, math.pi, 60, endpoint=False)
    plain, metal = (np.array([[ratio(f, p, look) for p in phases] for f in fills]) for look in (PLAIN, METAL))
    assert np.mean(plain > 1) > 0.2 and np.median(plain.max(1)) > 10
    assert metal[1:].max() < 1 < metal[0].max()


# --- refusals --------------------------------------------------------------------------------------------------------
def test_refusals(monkeypatch):
    with pytest.raises(ValueError) as e:
        G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 1.0, 0.6, 1.5 + 0.01j, 1.0, 0.0, "s", 5)
    assert code_of(e.value) == "optics.absorbing_incidence"
    with pytest.raises(ValueError):
        G.Layer(0.1, 1.0, ((0.1, 0.5, 1.5), (0.4, 0.6, 1.6)))
    with pytest.raises(ValueError):
        G.Layer(0.1, 1.0, ((0.1, 0.5, 1.5), (0.6, 1.2, 1.6)))
    with pytest.raises(ValueError):
        G.solve([], 1.0, 0.6, 1.0, 1.5, 0.0, "s", (1, 4))
    with pytest.raises(ValueError):
        G.solve([], 1.0, 0.6, 1.0, 1.5, math.pi / 2, "s", 3)
    # a negative real part (Im n^2 < 0 would be a gain; the propagation tests use Re n): review R-GR N2
    for bad in (-1.5, -0.1 + 3j, float("nan"), 1e200):
        with pytest.raises(ValueError):
            G.solve([], 1.0, 0.6, 1.0, bad, 0.0, "s", 3)
        with pytest.raises(ValueError):
            G.Layer(0.1, 1.0, ((0.1, 0.5, bad),))
    # a singular linear system is refused with a code that does not assert its cause (review R-GR N5)
    def singular(*a, **k):
        raise np.linalg.LinAlgError("Singular matrix")
    monkeypatch.setattr(G.np.linalg, "solve", singular)
    with pytest.raises(ValueError) as e:
        G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 1.0, 0.6, 1.0, 1.5, 0.0, "s", 5)
    assert code_of(e.value) == "gratings.singular_system"


# --- the second method: the FDTD --------------------------------------------------------------------------------------
def _fdtd(res, pol, fs, ky=0.0, n=1.5, depth=0.4, fill=0.5, fwidth=0.4):
    """Efficiencies of the propagating orders by the Bloch-periodic FDTD: the field's DFT on a line in the scattered
    region (reflection) and in the substrate (transmission), Fourier-transformed along the period into the orders;
    each order's flux by the grid's exact Poynting flux of a Yee plane wave, |a|^2 sin(k_x dx) (/eps for TE_z),
    over the incident wave's (its E amplitude G from incident_intensity, whose Bloch slab wave carries K_n / Omega)."""
    from lfphys.core.em import fdtd as F
    dx = 1.0 / res
    xg, xs = 1.5, 1.5 + depth
    w = F.FDTD((xs + 1.5, 1.0), dx, pol=pol, boundary={"x": "pml", "y": "periodic"}, pml=20,
               bloch=(0.0, ky) if ky else None)
    w.add_source(F.PlaneWave(F.ModulatedGaussian(float(np.mean(fs)), fwidth=fwidth),
                             ((0.5, -math.inf), (math.inf, math.inf))))
    glass = F.Medium(eps=n * n)
    w.add_body(F.Box((xg, 0.5 - fill / 2), (xs + 0.01, 0.5 + fill / 2)), glass)
    w.add_body(F.HalfSpace((xs, 0.0), (-1.0, 0.0)), glass)
    comp = "ez" if pol == "tm" else "hz"
    mons = {"R": (w.add_dft(((0.25, 0.0), (0.25, 1.0)), fs, [comp]), 1.0),
            "T": (w.add_dft(((xs + 1.0, 0.0), (xs + 1.0, 1.0)), fs, [comp]), n * n)}
    w.advance(int(40.0 / w.dt))
    Om = 2 / w.dt * np.sin(np.pi * np.asarray(fs) * w.dt)
    Kn0 = np.sqrt(Om ** 2 - (2 / dx * math.sin(ky * dx / 2)) ** 2)
    G2 = 2 * w.incident_intensity(fs) * Om / Kn0
    kx0 = 2 / dx * np.arcsin(Kn0 * dx / 2)
    out = []
    for k in range(len(fs)):
        one = {}
        for side, (mid, eps) in mons.items():
            d = w.dft(mid)
            f_ = np.ravel(d[comp][k])
            y = np.ravel(d["coords"][comp][1])
            ms = np.arange(-(f_.size // 2) + 1, f_.size // 2)
            kym = ky + 2 * np.pi * ms
            a = np.exp(-1j * np.outer(kym, y)) @ f_ / f_.size
            s = np.sqrt(Om[k] ** 2 * eps - (2 / dx * np.sin(kym * dx / 2)) ** 2 + 0j) * dx / 2
            kx = 2 / dx * np.arcsin(s)
            prop = (np.abs(kx.imag) < 1e-9) & (s.real < 1)
            eta = np.abs(a) ** 2 / G2[k] * np.sin(kx.real * dx) / np.sin(kx0[k] * dx) / (eps if pol == "te" else 1.0)
            one[side] = {int(m): float(e) for m, e, p in zip(ms, eta, prop) if p}
        out.append(one)
    return out


def _worst(pol, fs, ky, res):
    got = _fdtd(res, pol, fs, ky, fwidth=0.4 if not ky else 0.3)
    worst = 0.0
    for k, f in enumerate(fs):
        r = G.solve(G.lamellar(0.4, 0.5, 1.5, 1.0, shift=0.25), 1.0, 1 / f, 1.0, 1.5, math.asin(ky / (2 * math.pi * f)),
                    "s" if pol == "tm" else "p", 40)
        for side, prop in (("R", r["prop_r"]), ("T", r["prop_t"])):
            for m, v in zip(r["orders"][prop], r[side][prop]):
                worst = max(worst, abs(got[k][side][int(m)] - v))
        assert abs(sum(got[k]["R"].values()) + sum(got[k]["T"].values()) - 1) < 1e-3
    return worst


@pytest.mark.parametrize("pol,ky", [("tm", 0.0), ("te", 0.0), ("tm", 2 * math.pi / 0.38 * math.sin(10 * DEG))])
def test_the_fdtd_agrees_at_second_order_in_the_cell(pol, ky):
    """The FDTD's E-polarised world (TM_z, E_z along the grooves) is s, its TE_z (H_z) p. Measured (max |difference|
    over every propagating order at f = 1.9 and 1/0.38 per period): 40 cells 4.2e-3 … 1.1e-2, 80 cells 1.7e-3 …
    3.3e-3 (ratio 2.5-4.0); 160 cells 3.6e-4 … 8.8e-4; 320 cells 1.4e-4 … 2.6e-4 (`sources/gratings_2026-12-22/`)."""
    fs = [1.9, 1 / 0.38]
    w40, w80 = _worst(pol, fs, ky, 40), _worst(pol, fs, ky, 80)
    assert w40 < 1.5e-2 and w80 < 4e-3 and w40 / w80 > 2.4, (w40, w80)
