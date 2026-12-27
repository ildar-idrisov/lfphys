# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The heated resistance wire (EX4 design §2.3, §2.7, step E-W) and its data (lfphys.core.data_alloys): every quoted
value against the sheets; the fitted curves against their digitised points; the convection correlation against a
textbook's worked example; the steady state against an independently written energy balance; the transient against
an independent integration (scipy's Radau) and through the circuit solver; the small-signal time constant against
the decay of a small disturbance; the lumped end losses against the 1-D boundary-value problem of the wire (scipy's
solve_bvp), linear (the closed form exactly) and nonlinear (the approximation's size stated)."""

import math

import numpy as np
import pytest
from scipy.integrate import solve_bvp, solve_ivp
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

from lfphys import registry
from lfphys.codes import code_of
from lfphys.core import data as D
from lfphys.core import data_alloys as A
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import resistance_wire as W

SIGMA = 5.670374419e-8


# ------------------------------------------------------------------------------------------------- the data
def test_isotan_values_as_printed():
    """The ISOTAN sheet: 49 µΩ cm, ±10 %; 8.90 g/cm³; 0.41 J/(g K); 23 W/(m K); DIN 17471's −80 … +40 ppm/K; the wire
    table's nominal values are 49 µΩ cm × 4/(πd²) rounded to three digits, and their limits lie within ±5 %."""
    assert A.ISOTAN["rho20"] == 49e-8 and A.ISOTAN["rho20_tolerance"] == 0.10
    assert (A.ISOTAN["density"], A.ISOTAN["cp20"], A.ISOTAN["k20"]) == (8900.0, 410.0, 23.0)
    assert A.ISOTAN["tcr_din"] == (-80e-6, 40e-6) and A.ISOTAN["tcr_range_C"] == (20.0, 105.0)
    for d, (nom, lo, hi) in A.ISOTAN["wire_table"].items():
        r = 49e-8 / (math.pi * d * d / 4)
        assert float(f"{r:.3g}") == nom, (d, r, nom)
        assert 0.95 * r - 0.005 <= lo < nom < hi <= 1.05 * r + 0.005
    assert W.r20_band("constantan_0_35") == pytest.approx((5.09296, 4.84, 5.35), rel=1e-5)


def test_isotan_curve_fit_against_its_digitised_points():
    """The fit (degree 5, no constant) reproduces Graph 1's points (−40 … +120 °C) and Graph 2's above +120 °C within
    0.0072 % (r.m.s. 0.0024 %); refitted from the stored points it gives the stored coefficients to their six digits;
    its mean coefficient from +20 to +60 °C is the text's «close to 2 ppm/K» (1.97)."""
    g1 = np.array(A.ISOTAN_GRAPH1_DIGITISED, float)
    g2 = np.array(A.ISOTAN_GRAPH2_DIGITISED, float)
    pts = np.vstack([g1, g2[g2[:, 0] > 120]])
    r, _ = A.isotan_resistance_ratio(pts[:, 0])
    res = 100 * (r - 1) - pts[:, 1]
    assert np.max(np.abs(res)) < 0.0075 and np.sqrt(np.mean(res ** 2)) < 0.0025
    u = (pts[:, 0] - 20) / 100
    c, *_ = np.linalg.lstsq(np.vstack([u ** k for k in range(1, 6)]).T, pts[:, 1], rcond=None)
    assert np.allclose(c, A.ISOTAN_CURVE_COEF, rtol=1e-5, atol=0)
    tcr = (A.isotan_resistance_ratio(60.0)[0] - 1) / 40
    assert 1.9e-6 < tcr < 2.05e-6
    assert A.isotan_resistance_ratio(20.0) == (1.0, pytest.approx(A.ISOTAN_CURVE_COEF[0] / 1e4, rel=1e-15))
    # the derivative is the curve's (central difference)
    for t in (0.0, 50.0, 150.0, 290.0, 350.0, 450.0):
        h = 1e-4
        fd = (A.isotan_resistance_ratio(t + h)[0] - A.isotan_resistance_ratio(t - h)[0]) / (2 * h)
        assert A.isotan_resistance_ratio(t)[1] == pytest.approx(fd, rel=1e-6, abs=1e-12)


def test_isotan_the_two_drawings_differ():
    """[neutral] Graph 1 («an enlarged view of the cut-out») and Graph 2 draw curve 1 differently: 0.074 % apart at
    −40 °C, up to 0.019 % (at +70 °C) from +20 to +120 °C (recorded in core.data_alloys)."""
    g1 = dict(A.ISOTAN_GRAPH1_DIGITISED)
    g2 = dict(A.ISOTAN_GRAPH2_DIGITISED)
    assert abs(g1[-40] - g2[-40]) == pytest.approx(0.0739, abs=2e-4)
    d = [abs(g1[t] - g2[t]) for t in range(20, 121, 10)]
    assert 0.018 < max(d) < 0.019


def test_isotan_against_the_reference_values_and_above_300_C():
    """The reference values (Ω/CMF, three digits: 295 at +20 °C, 295, 294, 294 at +100, +200, +300 °C) hold the curve
    within their rounding (each of the two numbers ±0.5); above +300 °C the law passes through the +400 and +500 °C
    values exactly and is continuous at +300 °C."""
    ref = dict(A.ISOTAN["reference_ohm_cmf"])
    for t in (100.0, 200.0, 300.0):
        lo, hi = (ref[t] - 0.5) / (ref[20.0] + 0.5), (ref[t] + 0.5) / (ref[20.0] - 0.5)
        assert lo <= A.isotan_resistance_ratio(t)[0] <= hi
    assert A.isotan_resistance_ratio(400.0)[0] == pytest.approx(294 / 295, rel=1e-14)
    assert A.isotan_resistance_ratio(500.0)[0] == pytest.approx(296 / 295, rel=1e-14)
    assert A.isotan_resistance_ratio(300.0 + 1e-9)[0] == pytest.approx(A.isotan_resistance_ratio(300.0)[0], abs=1e-12)
    with pytest.raises(ValueError) as e:
        A.isotan_resistance_ratio(501.0)
    assert code_of(e.value) == "data.out_of_range"
    assert A.isotan_resistance_ratio(40.0, tcr=-80e-6)[0] == pytest.approx(1 - 80e-6 * 20, rel=1e-15)


def test_cuzn37_values_and_laws():
    """The DKI sheet: 0.0017 K⁻¹ from 0 to 100 °C, 0.066 and 0.083 Ω mm²/m at 20 and 200 °C, 15 MS/m, 8.44 g/cm³,
    0.377 J/(g K) and the mean specific heats 0.404, 0.412, 0.427 (fitted within 0.6 %), 120 and 142 W/(m K). The 0.5
    mm wire: 0.33953 Ω/m at 15 MS/m."""
    assert (A.CUZN37["alpha20"], A.CUZN37["sigma20"], A.CUZN37["density"], A.CUZN37["cp20"]) == (
        0.0017, 15e6, 8440.0, 377.0)
    assert A.cuzn37_resistance_ratio(100.0) == (pytest.approx(1.136, rel=1e-15), 0.0017)
    assert A.cuzn37_resistance_ratio(200.0)[0] == pytest.approx(0.083 / 0.066, rel=1e-15)
    assert A.cuzn37_resistance_ratio(0.0)[0] == pytest.approx(1 - 0.034, rel=1e-15)
    for t, cm in A.CUZN37["cp_mean"]:
        h, _ = A.cuzn37_enthalpy(t)
        assert abs(h / (t - 20.0) - cm) / cm < 0.007
    assert A.CUZN37_CP_B == pytest.approx(0.098985, rel=1e-4)
    assert A.cuzn37_conductivity(110.0) == pytest.approx(131.0, rel=1e-15)
    nom, lo, hi = W.r20_band("brass_0_5")
    assert nom == pytest.approx(0.339531, rel=1e-5) and lo == pytest.approx(nom * 15 / 16, rel=1e-14) and hi == nom
    with pytest.raises(ValueError):
        A.cuzn37_resistance_ratio(250.0)


def test_air_table_reproduced_and_checked():
    """Table A.6's rows come back exactly; the interpolant is scipy's PCHIP (to 1e-12); the printed densities follow
    from the ideal gas with the standard atmosphere's constants within 0.11 % (the largest at 250–260 K: the real gas)
    and the printed Pr from µc_p/k within 0.3 % (k's three digits); core.data's Sutherland viscosity agrees with the
    table at 300 K within 0.5 %."""
    for T_, rho, cp, mu, k, Pr in A.AIR_1ATM:
        a = A.air_at(float(T_))
        assert a["cp"] == pytest.approx(cp, rel=1e-12) and a["mu"] == pytest.approx(mu * 1e-5, rel=1e-12)
        assert a["k"] == pytest.approx(k, rel=1e-12)
        assert a["rho"] == pytest.approx(rho, rel=1.1e-3)
        assert a["Pr"] == pytest.approx(Pr, rel=3e-3)
    x = A._LNT
    for name, y in A._AIR_COLS.items():
        p = PchipInterpolator(x, y)
        for xq in np.linspace(x[0], x[-1], 97):
            assert A._hermite(xq, x, y, A._AIR_SLOPES[name]) == pytest.approx(float(p(xq)), abs=1e-12)
    assert D.fluid_properties("air", 300.0 - 273.15)["mu"] == pytest.approx(A.air_at(300.0)["mu"], rel=5e-3)
    with pytest.raises(ValueError):
        A.air_at(1200.0)


def test_emittance_band_as_printed():
    assert A.EMITTANCE_COPPER_ALLOYS == {"low": 0.03, "dull": 0.22, "high": 0.56, "range_C": (40.0, 260.0)}


def test_datasets_are_catalogue_entries():
    for key in A.DATASETS:
        d = registry.about(f"core.data_alloys:{key}")
        assert d["layer"] == "core" and all(k in d for k in registry.REQUIRED) and d["basis"]


# ------------------------------------------------------------------------------------------------- convection
def test_churchill_chu_against_the_textbook_example():
    """Lienhard and Lienhard, Example 8.4: Ra_D = 576.2 × g-level, Pr = 0.707, eq. (8.29): Nu_D = 0.480, 0.542, 0.639,
    1.061 at g-levels 10⁻⁶, 10⁻⁵, 10⁻⁴, 10⁻². Bergman et al.'s Example 9.2 as the ht library's documentation quotes it:
    Pr 0.69, Gr 2.63·10⁹ → 139.13."""
    for g, nu in ((1e-6, 0.480), (1e-5, 0.542), (1e-4, 0.639), (1e-2, 1.061)):
        assert round(W.nusselt(576.2 * g, 0.707), 3) == nu
    assert W.nusselt(2.63e9 * 0.69, 0.69) == pytest.approx(139.13493970073597, rel=1e-12)
    # the laminar equation (8.28) and eq. (8.29) both tend to 0.36 as Ra → 0
    assert W.nusselt(0.0, 0.7) == pytest.approx(0.36, rel=1e-15)
    assert W.nusselt(0.0, 0.7, "churchill_chu_laminar") == 0.36
    assert W.nusselt(0.0, 0.7, "kuehn_goldstein") == 0.0
    with pytest.raises(ValueError):
        W.nusselt(1e-3, 0.7, "morgan")


def test_the_correlations_spread_at_the_bench_s_rayleigh_numbers():
    """[weakens] At Ra 0.01–10 (the bench's wires at 0.5–3 A: Ra 0.14–2.5) the published correlations disagree: against
    Churchill and Chu's equation for all Ra, their laminar equation is 8–14 % lower, Kuehn and Goldstein's 26–31 %
    higher, Morgan's −8 … +25 % (higher above Ra ≈ 0.03): Churchill and Chu's lies at the low end, as Morgan pointed out
    (quoted by Cieśliński et al.). The correlation's own spread, stated in ABOUT."""
    out = {}
    for Ra in (0.01, 0.1, 1.0, 10.0):
        cc = W.nusselt(Ra, 0.70)
        out[Ra] = {c: W.nusselt(Ra, 0.70, c) / cc - 1 for c in W.CORRELATIONS[1:]}
    allv = [v for d in out.values() for v in d.values()]
    assert -0.14 < min(allv) < -0.13 and 0.31 < max(allv) < 0.32, out
    assert all(-0.14 < d["churchill_chu_laminar"] < -0.07 and 0.26 < d["kuehn_goldstein"] < 0.32 for d in out.values())


# ------------------------------------------------------------------------------------------------- the wire
def _independent_balance(key, I, eps, ends=False):
    """P_in = I² R20 r(T) against the losses written out here: π l k Nu (T − T_a) with eq. (8.29) re-typed, the film's
    air from the table, εσπdl(T⁴ − T_a⁴) (without the end losses)."""
    alloy, d = W.WIRES_3B[key]
    l, Ta = 1.0, 293.15
    rho20 = 49e-8 if alloy == "isotan" else 1 / 15e6
    R20 = rho20 * l / (math.pi * d * d / 4)
    ratio = A.isotan_resistance_ratio if alloy == "isotan" else A.cuzn37_resistance_ratio

    def bal(Tw):
        a = A.air_at(0.5 * (Tw + Ta))
        Ra = 9.80665 / (0.5 * (Tw + Ta)) * (Tw - Ta) * d ** 3 / (a["nu"] * a["alpha"])
        Nu = (0.6 + 0.387 * (Ra / (1 + (0.559 / a["Pr"]) ** (9 / 16)) ** (16 / 9)) ** (1 / 6)) ** 2
        return I * I * R20 * ratio(Tw - 273.15, extrapolate=True)[0] - math.pi * l * a["k"] * Nu * (Tw - Ta) \
            - eps * SIGMA * math.pi * d * l * (Tw ** 4 - Ta ** 4)
    return brentq(bal, Ta + 1e-9, Ta + 700, xtol=1e-12, rtol=1e-14)


@pytest.mark.parametrize("key,I", [("constantan_0_35", 1.0), ("constantan_0_35", 2.0), ("constantan_1_0", 2.0),
                                   ("brass_0_5", 2.0), ("brass_0_5", 3.0)])
@pytest.mark.parametrize("eps", ["low", "high"])
def test_steady_state_is_the_root_of_the_energy_balance(key, I, eps):
    w = W.wire_3b(key, emissivity=eps, ends="none")
    s = w.steady(I=I)
    Ts = _independent_balance(key, I, A.EMITTANCE_COPPER_ALLOYS[eps])
    assert s["T"] == pytest.approx(Ts, rel=1e-9)
    assert s["P_in"] == pytest.approx(s["total"], rel=1e-9)
    # with the terminals: lower, by the end loss (positive, a few per cent of the total)
    s2 = W.wire_3b(key, emissivity=eps).steady(I=I)
    assert s2["T"] < s["T"] and 0.005 < s2["ends"] / s2["total"] < 0.05
    # the same state at the voltage it takes
    assert W.wire_3b(key, emissivity=eps).steady(U=s2["U"])["T"] == pytest.approx(s2["T"], rel=1e-9)


def test_the_design_s_cases():
    """The design's estimates (ex4_dc.txt: rough air properties) against the model (Churchill–Chu (8.29), ε band
    0.03–0.56, ends at the terminals): the thin constantan at 2 A 250–273 °C (design 257–275), the brass at 3 A
    63.6–67.1 °C with R +7.4…+8.0 % (design 66–69 °C, +7.8…8.3 %), the 1.0 mm constantan at 2 A 46.8–49.9 °C (48–51)."""
    def band(key, I):
        return [W.wire_3b(key, emissivity=e).steady(I=I) for e in ("high", "low")]
    a, b = band("constantan_0_35", 2.0)
    assert 249.0 < a["T"] - 273.15 < 251.0 and 272.0 < b["T"] - 273.15 < 274.0
    a, b = band("brass_0_5", 3.0)
    assert 63.0 < a["T"] - 273.15 < 64.0 and 66.6 < b["T"] - 273.15 < 67.6
    w = W.wire_3b("brass_0_5")
    assert 0.073 < a["R"] / w.R20 - 1 < 0.075 and 0.079 < b["R"] / w.R20 - 1 < 0.081
    a, b = band("constantan_1_0", 2.0)
    assert 46.0 < a["T"] - 273.15 < 47.5 and 49.5 < b["T"] - 273.15 < 50.5
    # ISOTAN's band at 2 A on the 0.35 mm wire (the straight lines of DIN 17471, extrapolated beyond +105 °C)
    s = W.wire_3b("constantan_0_35", tcr=-80e-6).steady(I=2.0)
    assert -0.021 < s["R"] / W.wire_3b("constantan_0_35").R20 - 1 < -0.017


def test_jacobians_of_the_stamp():
    for key, x in (("brass_0_5", (1.0, 0.0, 330.0)), ("constantan_0_35", (8.0, 1.0, 520.0)),
                   ("constantan_1_0", (0.2, 0.0, 293.2))):
        w = W.wire_3b(key)
        f, q, jf, jq = w.evaluate(x)
        for k in range(3):
            h = 1e-6 * max(1.0, abs(x[k])) if k < 2 else 1e-3
            e = np.zeros(3)
            e[k] = h
            fp, qp, *_ = w.evaluate(np.array(x) + e)
            fm, qm, *_ = w.evaluate(np.array(x) - e)
            assert np.allclose((fp - fm) / (2 * h), jf[:, k], rtol=1e-6, atol=1e-9 * np.max(np.abs(jf)))
            assert np.allclose((qp - qm) / (2 * h), jq[:, k], rtol=1e-6, atol=1e-9)
        assert f[0] + f[1] == 0.0                          # charge conserved
        assert x[0] * f[0] + x[1] * f[1] == pytest.approx(w.dissipated_power(x), rel=1e-12)


def _explicit_rhs(w, U=None, I=None):
    """dT/dt = (P_in − P_loss)/(m c_p) in the explicit form."""
    def rhs(t, y):
        Tw = y[0]
        R = w.resistance(Tw)
        P_in = U * U / R if U is not None else I * I * R
        return [(P_in - w.loss_power(Tw)) / w.heat_capacity(Tw)]
    return rhs


def test_warm_up_through_the_circuit_solver_against_radau():
    """1.0 V from an ideal source on the brass wire at t = 0: the circuit solver's TR-BDF2 (reltol 1e-10; the
    temperature is an absolute unknown near 300 K) and the explicit ODE in Radau (rtol 1e-12) give T(t) within 1e-5 K
    over 60 s (measured 7.4e-6 K; 1.2e-4 K at reltol 1e-8, 3.3e-5 K at 1e-9: the method's order); at 60 s the wire is
    short of its steady state by exp(−60 s/τ) of the rise (to within the decay's early nonlinearity); Tellegen's
    balance holds to 1e-14."""
    w = W.wire_3b("brass_0_5")
    ts = np.linspace(0.0, 60.0, 61)
    c = K.Circuit()
    c.add(K.VSource("V", "p", "0", K.Step(0.0, 0.0, 1.0)), CD.as_element(w, "W", "p", "0"))
    tr = c.transient(60.0, t_points=ts, reltol=1e-10, vabstol=1e-12, iabstol=1e-12)
    out = tr.run()
    iT = c.node("W.T")
    Tc = np.asarray(out["x"])[:, iT]
    ref = solve_ivp(_explicit_rhs(W.wire_3b("brass_0_5"), U=1.0), (0, 60.0), [293.15], method="Radau", rtol=1e-12,
                    atol=1e-10, dense_output=True)
    assert np.max(np.abs(Tc - ref.sol(np.asarray(out["t"]))[0])) < 1e-5
    w2 = W.wire_3b("brass_0_5")
    s = w2.steady(U=1.0)
    tail = math.exp(-60.0 / w2.time_constant(s["T"], U=1.0)) * (s["T"] - 293.15)   # the last e-folds: linear decay
    assert 0.8 * tail < s["T"] - Tc[-1] < 1.25 * tail
    assert tr.tellegen < 1e-14


def test_time_constant_against_a_small_disturbance():
    """At a constant current a steady wire disturbed by 1 mK decays as exp(−t/τ): δ(τ)/δ(0) = e⁻¹ within 2e-5 (the
    disturbance's own nonlinearity); the same at a constant voltage with its own τ."""
    for key, I in (("constantan_0_35", 2.0), ("brass_0_5", 3.0), ("constantan_1_0", 1.0)):
        w = W.wire_3b(key)
        s = w.steady(I=I)
        for mode in ("I", "U"):
            tau = w.time_constant(s["T"], I=I) if mode == "I" else w.time_constant(s["T"], U=s["U"])
            rhs = _explicit_rhs(w, I=I) if mode == "I" else _explicit_rhs(w, U=s["U"])
            sol = solve_ivp(rhs, (0, tau), [s["T"] + 1e-3], method="Radau", rtol=1e-12, atol=1e-13)
            assert (sol.y[0, -1] - s["T"]) / 1e-3 == pytest.approx(math.exp(-1), rel=2e-5), (key, mode)
    # the brass wire's current-driven τ is longer than its voltage-driven one (R rises with T)
    w = W.wire_3b("brass_0_5")
    s = w.steady(I=3.0)
    assert w.time_constant(s["T"], I=3.0) > w.time_constant(s["T"], U=s["U"])


def _fin_bvp(w, I, linear_H=None):
    """The wire resolved along its half length x ∈ [0, l/2] (x = 0 the middle): k A T'' = πd[h(T)(T − T_a) + εσ(T⁴ −
    T_a⁴)] − I² (R20/l) r(T), T'(0) = 0, T(l/2) = T_a. ``linear_H``: a constant lateral loss per length and kelvin
    and a constant resistance instead (the closed form's case). Returns the mean temperature rise and R."""
    l, Ta = w.l, w.Ta
    kA = w.k_wire(Ta) * w.area_x if linear_H is not None else None

    def f(x, y):
        Tw = y[0]
        out = np.zeros_like(y)
        out[0] = y[1]
        for j in range(Tw.size):
            if linear_H is not None:
                lat, q = linear_H * (Tw[j] - Ta), I * I * w.R20 / l
                k = kA
            else:
                Tj = max(Tw[j], Ta + 1e-9)
                lat = (w.convection(Tj)["P"] + w.radiation(Tj)) / l
                q = I * I * w.resistance(Tw[j]) / l
                k = w.k_wire(Tw[j]) * w.area_x
            out[1, j] = (lat - q) / k
        return out

    def bc(ya, yb):
        return np.array([ya[1], yb[0] - Ta])
    x = np.unique(np.concatenate([[0.0], 0.5 * l - np.geomspace(1e-5, 0.5 * l, 120), [0.5 * l]]))
    s0 = w.steady(I=I) if linear_H is None else None
    T0 = (s0["T"] if s0 else Ta + 1.0) - Ta
    y0 = np.vstack([Ta + T0 * (1 - np.exp(-(0.5 * l - x) / 0.01)), np.zeros_like(x)])
    sol = solve_bvp(f, bc, x, y0, tol=1e-6, max_nodes=20000)
    assert sol.success, sol.message
    xs = np.linspace(0, 0.5 * l, 200001)
    Tx = sol.sol(xs)[0]
    mean = _trapz(Tx, xs) / (0.5 * l)
    R = w.R20 * _trapz(w.ratio(Tx)[0], xs) / (0.5 * l) if linear_H is None else None
    return mean - Ta, R


def _trapz(y, x):
    return float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(x)))


def test_end_conductance_is_the_linear_fin_s_closed_form():
    """With a constant lateral loss H and a constant resistance the lumped end conductance is exact: the BVP's mean
    rise equals I²R20/(H l + G_end) to 1e-6 (brass 0.5 mm, H of the 3 A steady state)."""
    w = W.wire_3b("brass_0_5", tcr=0.0)
    s = w.steady(I=3.0)
    H = (s["conv"] + s["rad"]) / (w.l * (s["T"] - w.Ta))
    dT_bvp, _ = _fin_bvp(w, 3.0, linear_H=H)
    kA = w.k_wire(w.Ta) * w.area_x
    m = math.sqrt(H / kA)
    x = 0.5 * m * w.l
    G = 2 * kA * m * math.tanh(x) / (1 - math.tanh(x) / x)
    assert dT_bvp == pytest.approx(9.0 * w.R20 / (H * w.l + G), rel=1e-6)
    # the short-wire limit of the formula
    assert W.ResistanceWire("cuzn37", 0.5e-3, 1e-4).end_conductance(300.0) == pytest.approx(
        12 * A.cuzn37_conductivity(26.85) * math.pi * 0.25e-6 / 4 / 1e-4, rel=1e-4)


@pytest.mark.parametrize("key,I", [("brass_0_5", 3.0), ("constantan_0_35", 2.0), ("constantan_1_0", 2.0)])
def test_lumped_wire_against_the_resolved_wire(key, I):
    """The nonlinear wire resolved along its length (local convection, radiation, R(T), k(T)) against the lumped
    model with its end conductance: the mean temperature rise within 0.3 % (measured +0.14 … +0.20 %) and R within
    0.02 % (+0.011 % on brass); without end losses the lumped wire would be 0.9–3.7 % hotter."""
    w = W.wire_3b(key)
    dT_bvp, R_bvp = _fin_bvp(w, I)
    s = w.steady(I=I)
    assert s["T"] - w.Ta == pytest.approx(dT_bvp, rel=3e-3)
    assert s["R"] == pytest.approx(R_bvp, rel=2e-4)
    s0 = W.wire_3b(key, ends="none").steady(I=I)
    assert 0.008 < (s0["T"] - w.Ta) / dT_bvp - 1 < 0.04


def test_beyond_the_data_is_flagged_by_an_event():
    """3 A through the 0.35 mm constantan with ε = 0.03: the wire passes +500 °C, the end of ISOTAN's reference
    values; the circuit's run records the event (no restart) and goes on with the law continued."""
    w = W.wire_3b("constantan_0_35", emissivity="low")
    assert w.steady(I=3.0)["beyond_data"]
    c = K.Circuit()
    c.add(K.ISource("I", "0", "p", K.Step(0.0, 0.0, 3.0)), CD.as_element(w, "W", "p", "0"))
    out = c.transient(30.0, reltol=1e-6).run()
    ev = [e for e in out["events"] if e.get("kind") == "beyond_data"]
    assert len(ev) == 1 and 5.0 < ev[0]["t"] < 30.0 and w.beyond_data


def test_refusals():
    for kw in ({"d": 0.0}, {"T_ambient": 250.0}, {"emissivity": 1.5}, {"emissivity": "dull"},
               {"correlation": "morgan"}, {"ends": "clamped"}):
        args = {"alloy": "isotan", "d": 0.5e-3, "l": 1.0}
        args.update(kw)
        with pytest.raises(ValueError) as e:
            W.ResistanceWire(args.pop("alloy"), args.pop("d"), args.pop("l"), **args)
        assert code_of(e.value) == "device.bad_parameter"
    with pytest.raises(ValueError):
        W.wire_3b("nichrome_0_5")
    with pytest.raises(ValueError):
        W.wire_3b("brass_0_5").steady()


# ------------------------------------------------------------------------------------------------- copper (AB3 E-LOR)
def test_copper_values_as_printed():
    """The DKI's Cu-ETP sheet: 8.93 g/cm³; 0.282 … 0.415 J/(g K) at −150 … 300 °C and 435 … 377 W/(m K) at −100 … 300 °C;
    16.8, 17.3, 17.7e-6 K⁻¹ from 20 to 100, 200, 300 °C; 110 and 130 GPa; the emittance is copper's own row (0.02;
    0.12–0.15; 0.76); the IACS resistance."""
    c = A.CU_ETP
    assert c["density"] == 8930.0 and c["expansion"] == 16.8e-6 and (c["E_soft"], c["E_hard"]) == (110e9, 130e9)
    assert c["expansion_mean"] == ((100.0, 16.8e-6), (200.0, 17.3e-6), (300.0, 17.7e-6))
    for t, cp in ((-150, 282), (-50, 361), (20, 386), (100, 393), (200, 403), (300, 415)):
        assert A.cu_etp_enthalpy(t)[1] == pytest.approx(cp, rel=1e-14)
    for t, k in ((-100, 435), (20, 394), (100, 385), (200, 381), (300, 377)):
        assert A.cu_etp_conductivity(t) == k
        assert W.ResistanceWire("copper", 1e-3, 1.0).k_wire(t + 273.15) == pytest.approx(k, rel=1e-12)
    assert A.cu_etp_enthalpy(20.0)[0] == 0.0
    assert A.cu_etp_enthalpy(100.0)[0] == pytest.approx(80 * 389.5, rel=1e-14)
    h = 1e-3                                                         # dh/dt = c_p, across the nodes and beyond the ends
    assert A.cu_etp_enthalpy(-50.0)[0] == pytest.approx(-70 * 373.5, rel=1e-14)
    for t in (-170.0, -100.0, 0.0, 60.0, 150.0, 320.0):
        num = (A.cu_etp_enthalpy(t + h)[0] - A.cu_etp_enthalpy(t - h)[0]) / (2 * h)
        assert num == pytest.approx(A.cu_etp_enthalpy(t)[1], rel=1e-7)
    assert A.EMITTANCE_COPPER == {"low": 0.02, "dull": 0.135, "high": 0.76, "dull_band": (0.12, 0.15)}
    assert W.resistivity20("copper") == D.COPPER_IACS["rho20"]
    assert A.cu_etp_resistance_ratio(100.0)[0] == D.copper_resistance_ratio(100.0) == pytest.approx(1.3144, rel=1e-14)
    # the DKI's own resistivities, printed to two digits, lie within a digit of the standard's: 0.018, 0.023, 0.030
    for t, rho in ((20, 0.018), (100, 0.023), (200, 0.030)):
        assert abs(D.COPPER_IACS["rho20"] * 1e6 * A.cu_etp_resistance_ratio(t)[0] - rho) < 1.0e-3
    # its 0.042 at 300 °C does not: Roeser's sample (scaled to the standard at 20 °C) and Matula's recommended values
    # (J. Phys. Chem. Ref. Data 8, 1147 (1979), Table 2: 3.090 and 3.792e-8 Ω m at 500 and 600 K) agree with the line
    # within 1 %, the sheet is 16 % above it (review R-ELOR N-1)
    line = D.COPPER_IACS["rho20"] * 1e6 * A.cu_etp_resistance_ratio(300.0)[0]
    rt, rr = np.array(D.COPPER_ROESER_R_OVER_R0).T
    roeser = D.COPPER_IACS["rho20"] * 1e6 * np.interp(300.0, rt, rr) / np.interp(20.0, rt, rr)
    matula = 1e-2 * np.interp(573.15, (500.0, 600.0), (3.090, 3.792))
    assert line == pytest.approx(0.0362, abs=5e-5) and 1.15 < 0.042 / line < 1.17
    assert roeser == pytest.approx(line, rel=0.012) and matula == pytest.approx(line, rel=0.012)
    # a coefficient given as a number: that line, on either side of 20 °C
    assert A.cu_etp_resistance_ratio(120.0, tcr=0.004) == (pytest.approx(1.4, rel=1e-14), 0.004)
    assert A.cu_etp_resistance_ratio(-30.0, tcr=0.004)[0] == pytest.approx(0.8, rel=1e-14)
    assert W.ResistanceWire("copper", 1e-3, 1.0, tcr=0.0).resistance(500.0) == W.ResistanceWire("copper", 1e-3, 1.0).R20


def test_a_copper_wire_heated_by_its_current():
    """The wire of S30's bench A, 0.376 mm (28 swg): the steady rise by an energy balance written here; the design's
    values with its emittance 0.22 (112, 74.6, 46.7, 26.2, 12.0, 3.2 K at 6 … 1 A, long wire; 3.8 K for 1.63 mm at
    6 A) within 2 % (its air was a power law); 1 mm and 2 mm at 20 A 121 and 22 K, 1 mm with the default surface 125 K."""
    d = 0.376e-3
    for I, dT in ((6, 112), (5, 74.6), (4, 46.7), (3, 26.2), (2, 12.0), (1, 3.2)):
        s = W.ResistanceWire("copper", d, 1.0, emissivity=0.22, ends="none").steady(I=float(I))
        assert s["T"] - 293.15 == pytest.approx(dT, rel=0.02, abs=0.06)
        lateral = s["h"] * math.pi * d * (s["T"] - 293.15) + 0.22 * SIGMA * math.pi * d * (s["T"] ** 4 - 293.15 ** 4)
        heat = I * I * 1.7241379e-8 * (1 + 0.00393 * (s["T"] - 293.15)) / (math.pi * d * d / 4)
        assert lateral == pytest.approx(heat, rel=1e-7)
    for dd, I, dT in ((1.63e-3, 6, 3.8), (1e-3, 20, 121), (2e-3, 20, 22)):
        s = W.ResistanceWire("copper", dd, 1.0, emissivity=0.22, ends="none").steady(I=float(I))
        assert s["T"] - 293.15 == pytest.approx(dT, rel=0.03)
    assert W.ResistanceWire("copper", 1e-3, 1.0, ends="none").steady(I=20.0)["T"] - 293.15 == pytest.approx(125.1, rel=0.01)
    # copper's own dull surface (the default) radiates less: hotter; black, cooler; cold ends lower a 20 cm wire's mean
    T_ = [W.ResistanceWire("copper", d, 1.0, ends="none", emissivity=e).steady(I=6.0)["T"] for e in (None, "low", "dull", "high")]
    assert T_[0] == T_[2] and T_[1] > T_[2] > T_[3]
    w = W.ResistanceWire("copper", d, 0.2)
    assert w.eps == 0.135 and w.R20 == pytest.approx(D.copper_wire_resistance(0.2, w.area_x), rel=1e-14)
    s = w.steady(I=6.0)
    long = W.ResistanceWire("copper", d, 0.2, ends="none").steady(I=6.0)["T"] - 293.15
    assert 0.5 * long < s["T"] - 293.15 < 0.8 * long
    assert w.mass == pytest.approx(8930 * w.area_x * 0.2, rel=1e-14)
    assert w.heat_capacity(293.15) == pytest.approx(w.mass * 386, rel=1e-12)


def test_a_copper_wire_beyond_the_sheet_s_300_degrees_is_flagged():
    """1 mm, long, dull: the current that holds it at 299 and at 301 °C: only the second is beyond the sheet's data."""
    w = W.ResistanceWire("copper", 1e-3, 1.0, ends="none")
    assert w.T_data_max == 573.15
    for t, beyond in ((299.0, False), (301.0, True)):
        T_K = t + 273.15
        s = w.steady(I=math.sqrt(w.loss_power(T_K) / w.resistance(T_K)))
        assert s["T"] == pytest.approx(T_K, abs=1e-3) and s["beyond_data"] is beyond


def test_a_short_copper_wire_against_the_resolved_wire():
    """Copper conducts to its clamps: 0.376 mm at 6 A over 10 and 20 cm, and 2 mm at 20 A over 30 cm, resolved along
    their length: the lumped mean rise within 2 % (−1.5, −1.0, +0.6 %), R within 0.3 %; the ends take a quarter to
    two thirds of the long wire's rise."""
    for d, I, L in ((0.376e-3, 6.0, 0.10), (0.376e-3, 6.0, 0.20), (2e-3, 20.0, 0.30)):
        w = W.ResistanceWire("copper", d, L)
        dT, R = _fin_bvp(w, I)
        s = w.steady(I=I)
        assert s["T"] - w.Ta == pytest.approx(dT, rel=0.02) and s["R"] == pytest.approx(R, rel=3e-3)
        assert dT < 0.8 * (W.ResistanceWire("copper", d, L, ends="none").steady(I=I)["T"] - w.Ta)


def test_the_alloys_defaults_are_untouched_by_copper():
    """Constantan and brass: the default emittance is still the band's upper end, "dull" is still refused for them."""
    for key, U in (("constantan_0_35", 5.0), ("brass_0_5", 1.0)):
        w = W.wire_3b(key)
        assert w.eps == 0.56 and w.steady(U=U)["T"] == W.wire_3b(key, emissivity="high").steady(U=U)["T"]
    with pytest.raises(ValueError):
        W.wire_3b("brass_0_5", emissivity="dull")
    with pytest.raises(ValueError):
        W.ResistanceWire("copper", 1e-3, 1.0, emissivity="oxidised")
