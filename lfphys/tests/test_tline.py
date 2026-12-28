# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``lfphys.theories.approx.tline`` against closed forms, second methods and the published analyses (EX3 design
§2.4, §2.9, §5.1, §5.2).

- The modified Bessel functions (scaled) and the conductors' internal impedances (Schelkunoff 1934, eqs. (65), (75))
  against mpmath's own Bessel functions at 30 digits, and against their DC and high-frequency limits.
- The geometry: Z₀ of two wires and of a coaxial line in closed form; the design's 828.4, 911.5, 635.4 Ω.
- Talbot's inversion against transforms with closed forms; the light-second circuit's lamp current against mpmath's
  Talbot and de Hoog inversions (with mpmath's Bessel functions: an independent evaluation of I(s)), against the
  semi-infinite RC line's closed form i = (V/2)√(C′/(πR′t)) where it holds and against the DC limit; the design's
  table (§5.2) to its printed digits.
- Lenz (arXiv:2501.03896): the network of the paper's §II in the circuit solver with two lossless lines (Branin)
  against the paper's own recursion (its Appendix C, eqs. (11)–(15), coded line by line here) to 1e-12 V, for the
  paper's 150 Ω and 30 Ω; Abbott's two claims of the «bigcircuit» slides; the lossless light-second staircase; a reported time just
  before a line's corner (a Step with a rise) against the round trip's recursion; the history's interpolation.
- The lattice diagram of a line between a source and a load (closed forms of the reflections); the DC operating point.
- The lossy line in the circuit solver (vector-fitted, Gustavsen & Semlyen 1999) against the exact Talbot inversion of
  the same loop from 10 ns to 10 s; its energy ledger against the integral of i²R; a step through two 200 km copper
  lines (their reflections visible) against mpmath's de Hoog inversion.
- Vector fitting recovers a known rational function; the refusal codes."""

import math

import mpmath as mp
import numpy as np
import pytest
from scipy import constants as KC
from scipy.special import erfc

from lfphys.codes import code_of
from lfphys.core.data import COPPER_IACS
from lfphys.theories.approx import circuits as K
from lfphys.theories.approx import tline as TL

RHO = COPPER_IACS["rho20"]          # 1.7241e-8 Ω m, NBS Handbook 100
HALF_LIGHT_SECOND = KC.c * 0.5      # each side's line in the light-second circuit (m)
R_COLD = 12.0 ** 2 / 5.0 / 15.58    # the design's 12 V 5 W lamp, cold (its R_hot/R_cold = 15.58, ex3e_devices.txt)


def _copper_light_second():
    return TL.Line.two_wire(1.0, 1e-3, HALF_LIGHT_SECOND, resistivity=RHO)


# ------------------------------------------------------------------------------------------------ Bessel functions
def test_scaled_bessel_functions_against_mpmath():
    mp.mp.dps = 30
    worst = 0.0
    for r in (1e-5, 1e-2, 0.3, 1.0, 1.99, 2.01, 5.0, 10.0, 19.9, 20.1, 30.0, 100.0, 1e3, 1e5):
        for ph in np.linspace(0.0, math.radians(75.0), 7):
            z = r * complex(math.cos(ph), math.sin(ph))
            got = TL.bessel_ik_scaled(np.array([z]))
            zz = mp.mpc(z.real, z.imag)
            ref = (mp.besseli(0, zz) * mp.exp(-zz), mp.besseli(1, zz) * mp.exp(-zz),
                   mp.besselk(0, zz) * mp.exp(zz), mp.besselk(1, zz) * mp.exp(zz))
            for g, rf in zip(got, ref):
                rf = complex(rf)
                worst = max(worst, abs(g[0] - rf) / abs(rf))
    assert worst < 1e-13


# ------------------------------------------------------------------------------------------------ conductors
def _mp_wire(f, a, rho):
    s = 2j * mp.pi * f
    k = mp.sqrt(s * KC.mu_0 / rho)
    return k * rho / (2 * mp.pi * a) * mp.besseli(0, k * a) / mp.besseli(1, k * a)


def _mp_tube(f, b, c, rho):
    s = 2j * mp.pi * f
    k = mp.sqrt(s * KC.mu_0 / rho)
    D = mp.besseli(1, k * c) * mp.besselk(1, k * b) - mp.besseli(1, k * b) * mp.besselk(1, k * c)
    return k * rho / (2 * mp.pi * b * D) * (mp.besseli(0, k * b) * mp.besselk(1, k * c)
                                             + mp.besselk(0, k * b) * mp.besseli(1, k * c))


def test_wire_internal_impedance():
    mp.mp.dps = 30
    a = 1e-3
    freqs = np.array([1e-3, 1.0, 1e3, 1e4, 1e5, 1e8, 1e10])
    z = TL.wire_internal_impedance(2j * np.pi * freqs, a, RHO)
    for f, zi in zip(freqs, z):
        ref = complex(_mp_wire(mp.mpf(f), a, RHO))
        assert abs(zi - ref) / abs(ref) < 1e-12
    # DC: ρ/(πa²) = 5.4881 mΩ/m (the design's R′ of one wire)
    assert TL.wire_internal_impedance(np.array([0j]), a, RHO)[0] == pytest.approx(RHO / (math.pi * a * a), rel=1e-15)
    assert RHO / (math.pi * a * a) * 1e3 == pytest.approx(5.4881, abs=5e-5)
    # low frequency: the internal inductance µ₀/8π per metre
    w = 2 * math.pi * 1e-3
    assert z[0].imag / w == pytest.approx(KC.mu_0 / (8 * math.pi), rel=1e-6)
    # high frequency: the surface impedance η/(2πa), η = √(jωµρ) (Schelkunoff eq. (66), |ka| ≫ 1)
    w = 2 * math.pi * 1e10
    eta = np.sqrt(1j * w * KC.mu_0 * RHO)
    assert abs(z[-1] / (eta / (2 * math.pi * a)) - 1) < 1e-3


def test_tube_internal_impedance():
    mp.mp.dps = 30
    b, c = 1.5e-3, 2.0e-3
    freqs = np.array([1e-2, 10.0, 1e3, 1e5, 1e7, 1e9])
    z = TL.tube_internal_impedance(2j * np.pi * freqs, b, c, RHO)
    for f, zi in zip(freqs, z):
        ref = complex(_mp_tube(mp.mpf(f), b, c, RHO))
        assert abs(zi - ref) / abs(ref) < 1e-11
    assert TL.tube_internal_impedance(np.array([0j]), b, c, RHO)[0].real == pytest.approx(
        RHO / (math.pi * (c * c - b * b)), rel=1e-15)
    assert z[0].real == pytest.approx(RHO / (math.pi * (c * c - b * b)), rel=1e-6)
    w = 2 * math.pi * 1e9
    eta = np.sqrt(1j * w * KC.mu_0 * RHO)
    assert abs(z[-1] / (eta / (2 * math.pi * b)) - 1) < 1e-3


# ------------------------------------------------------------------------------------------------ geometry
def test_geometry_closed_forms_and_the_design_values():
    eta0 = math.sqrt(KC.mu_0 / KC.epsilon_0)
    assert TL.z0_two_wire(1.0, 1e-3) == pytest.approx(eta0 / math.pi * math.acosh(500.0), rel=1e-14)
    assert TL.z0_two_wire(1.0, 1e-3) == pytest.approx(828.36, abs=0.005)        # design §5.2
    assert TL.z0_two_wire(1.0, 0.5e-3) == pytest.approx(911.5, abs=0.05)
    assert TL.z0_two_wire(1.0, 5e-3) == pytest.approx(635.4, abs=0.05)
    L, C = TL.two_wire_lc(1.0, 1e-3, eps_r=2.25)
    assert L * C == pytest.approx(KC.mu_0 * KC.epsilon_0 * 2.25, rel=1e-14)
    assert TL.z0_coax(0.45e-3, 1.47e-3, 2.25) == pytest.approx(eta0 / (2 * math.pi * 1.5) * math.log(1.47 / 0.45),
                                                               rel=1e-14)
    ln = TL.Line.lossless(50.0, 44e-9, 10.0)          # Lenz's cable: 50 Ω, 44 ns for 10 m (2.27e8 m/s)
    assert ln.z0 == pytest.approx(50.0, rel=1e-15) and ln.delay == pytest.approx(44e-9, rel=1e-15)
    assert 10.0 / 44e-9 == pytest.approx(2.27e8, rel=2e-3)
    lc = _copper_light_second()
    assert lc.delay == pytest.approx(0.5, rel=1e-12)
    assert lc.L * 1e6 == pytest.approx(2.7631, abs=5e-5) and lc.C * 1e12 == pytest.approx(4.0268, abs=5e-5)


def test_the_two_permeabilities_of_a_line():
    """(review EX3-lines E2) ``mu_r`` is the metal's (the conductors' internal impedance), ``mu_r_medium`` the medium's
    (L′ and Z₀): before, ``Line.two_wire`` dropped a medium's permeability and ``Line.coax`` used ``mu_r`` nowhere.
    L′ scales with the medium's µ_r (Z₀ with its root); the metal's enters Z_int = η I₀/(2πa I₁), η = √(sµρ)."""
    rho, s = 1.7241e-8, np.array([2j * math.pi * 1e6])
    base = TL.Line.two_wire(1.0, 1e-3, 1.0, resistivity=rho)
    med = TL.Line.two_wire(1.0, 1e-3, 1.0, resistivity=rho, mu_r_medium=4.0)
    assert med.L == pytest.approx(4.0 * base.L, rel=1e-14) and med.z0 == pytest.approx(2.0 * base.z0, rel=1e-14)
    met = TL.Line.two_wire(1.0, 1e-3, 1.0, resistivity=rho, mu_r=4.0)
    assert met.L == base.L
    zi = met.series_impedance(s) - s * met.L
    assert zi == pytest.approx(2.0 * TL.wire_internal_impedance(s, 1e-3, rho, 4.0), rel=1e-13)
    cx = TL.Line.coax(0.45e-3, 1.47e-3, 1.0, c=1.7e-3, resistivity_inner=rho, resistivity_outer=rho, mu_r=4.0,
                      mu_r_medium=2.0)
    assert cx.L == pytest.approx(2.0 * KC.mu_0 / (2 * math.pi) * math.log(1.47 / 0.45), rel=1e-14)
    zc = cx.series_impedance(s) - s * cx.L
    ref = (TL.wire_internal_impedance(s, 0.45e-3, rho, 4.0) + TL.tube_internal_impedance(s, 1.47e-3, 1.7e-3, rho, 4.0))
    assert zc == pytest.approx(ref, rel=1e-13)
    assert abs(zc[0] / (TL.wire_internal_impedance(s, 0.45e-3, rho) + TL.tube_internal_impedance(s, 1.47e-3, 1.7e-3,
                                                                                                    rho))[0]) > 1.5


# ------------------------------------------------------------------------------------------------ Talbot
def test_talbot_against_closed_forms():
    for t in (0.01, 0.1, 1.0, 10.0):
        assert TL.talbot(lambda s: 1.0 / (s + 1.0), t)[0] == pytest.approx(math.exp(-t), rel=1e-8)
        assert TL.talbot(lambda s: 1.0 / np.sqrt(s), t)[0] == pytest.approx(1.0 / math.sqrt(math.pi * t), rel=1e-8)
        assert TL.talbot(lambda s: np.exp(-np.sqrt(s)) / s, t)[0] == pytest.approx(erfc(1 / (2 * math.sqrt(t))),
                                                                                   rel=1e-8)


# ------------------------------------------------------------------------------------------------ the light-second circuit
#: design §5.2 / ex3e_long_circuit_tl.txt: the lamp current (mA) of the copper light-second circuit, the cold filament
DESIGN_TABLE = {1e-8: 7.228238, 1e-7: 7.213030, 1e-6: 7.163037, 1e-5: 6.980686, 1e-4: 5.921855, 1e-2: 0.652742,
                0.1: 0.205171, 0.3: 0.118404, 0.9: 0.068350, 1.5: 0.052942, 10.0: 0.020504, 100.0: 0.006484,
                1000.0: 0.003647, 1e4: 0.003647}


def test_light_second_circuit_the_design_table():
    ln = _copper_light_second()
    ts = np.array(sorted(DESIGN_TABLE))
    i = TL.step_response(ts, [ln, ln], R_COLD, V=12.0)["current"] * 1e3
    for t, x in zip(ts, i):
        assert abs(x - DESIGN_TABLE[t]) <= 5.000001e-7, t
    # 1 ms: the design's evidence printed Talbot 2.252261 and de Hoog 2.252271 mA; mpmath's Talbot at 50 digits and
    # its de Hoog both give 2.2522708 mA [error in earlier: the 30-digit Talbot value]
    i1 = TL.step_response([1e-3], [ln, ln], R_COLD, V=12.0)["current"][0] * 1e3
    assert i1 == pytest.approx(2.2522708, abs=1e-7)
    # the loop, the steady current, the diffusion time R′C′l², the low-loss attenuation R′l/(2Z₀)
    assert 2 * ln.resistance_dc == pytest.approx(3.291e6, rel=2e-4)
    assert TL.dc_loop_current([ln, ln], R_COLD, V=12.0) * 1e6 == pytest.approx(3.647, abs=5e-4)
    assert ln.r_dc * ln.C * ln.length ** 2 == pytest.approx(993.1, abs=0.05)
    assert ln.resistance_dc / (2 * ln.z0) == pytest.approx(993.1, abs=0.05)
    # the lossless line's first current 12/(R + 2Z₀): the hot (28.8 Ω) and cold filament
    assert 12.0 / (28.8 + 2 * ln.z0) * 1e3 == pytest.approx(7.119, abs=5e-4)
    assert 12.0 / (R_COLD + 2 * ln.z0) * 1e3 == pytest.approx(7.235, abs=5e-4)


def _mp_loop_current(t, R, V=12.0, a=1e-3, D=1.0, ell=HALF_LIGHT_SECOND, method="talbot"):
    sig = 1 / mp.mpf(RHO)
    L = KC.mu_0 / mp.pi * mp.acosh(D / (2 * a))
    C = mp.pi * KC.epsilon_0 / mp.acosh(D / (2 * a))

    def F(s):
        k = mp.sqrt(s * KC.mu_0 * sig)
        zi = k / (2 * mp.pi * a * sig) * mp.besseli(0, k * a) / mp.besseli(1, k * a)
        zs, ys = 2 * zi + s * L, s * C
        return V / (s * (R + 2 * mp.sqrt(zs / ys) * mp.tanh(mp.sqrt(zs * ys) * ell)))
    return float(mp.invertlaplace(F, t, method=method))


@pytest.mark.parametrize("t", [1e-8, 1e-5, 1e-3, 0.1, 10.0, 1e3])
def test_light_second_circuit_against_mpmath(t):
    mp.mp.dps = 50
    ln = _copper_light_second()
    mine = TL.step_response([t], [ln, ln], R_COLD, V=12.0)["current"][0]
    for method in ("talbot", "dehoog"):
        assert mine == pytest.approx(_mp_loop_current(mp.mpf(t), R_COLD, method=method), rel=1e-8)


def test_light_second_circuit_rc_line_and_dc_limits():
    ln = _copper_light_second()
    # the semi-infinite RC line (R′ of both wires), valid for L′/R′ = 0.25 ms ≪ t ≪ R′C′l² = 993 s
    for t in (3.0, 10.0, 30.0):
        i = TL.step_response([t], [ln, ln], R_COLD, V=12.0)["current"][0]
        rc = 12.0 / 2 * math.sqrt(ln.C / (math.pi * ln.r_dc * t))
        assert i == pytest.approx(rc, rel=1e-4)
    # at 0.1 s the closed form is 6.6e-4 below (the design's «0.07 %»)
    i = TL.step_response([0.1], [ln, ln], R_COLD, V=12.0)["current"][0]
    assert 1 - 12.0 / 2 * math.sqrt(ln.C / (math.pi * ln.r_dc * 0.1)) / i == pytest.approx(6.6e-4, abs=0.1e-4)
    i = TL.step_response([1e4], [ln, ln], R_COLD, V=12.0)["current"][0]
    assert i == pytest.approx(TL.dc_loop_current([ln, ln], R_COLD, V=12.0), rel=1e-6)


def _energy_talbot(ln, R, t_end, n=1601):
    """∫₀^t_end i² R dt: Simpson's rule in ln t from 1e-12 s (the current is flat below 10 ns) plus i(0⁺)²R·1e-12."""
    ts = np.logspace(-12, math.log10(t_end), n)
    i = TL.step_response(ts, [ln, ln], R, V=12.0)["current"]
    g = i * i * R * ts
    h = np.log(ts[1] / ts[0])
    return h / 3 * (g[0] + g[-1] + 4 * g[1:-1:2].sum() + 2 * g[2:-1:2].sum()) + i[0] ** 2 * R * 1e-12


def test_light_second_lamp_energy():
    ln = _copper_light_second()
    E = _energy_talbot(ln, R_COLD, 1e4, n=801)
    assert _energy_talbot(ln, R_COLD, 1e4, n=401) == pytest.approx(E, rel=1e-5)
    assert E == pytest.approx(3.6831e-7, rel=1e-4)
    # the design's 3.6940e-7 J (§5.2, «3.7·10⁻⁷ J») is the trapezoidal rule in t on 131 log-spaced points from 1 ns,
    # 0.3 % high for a current falling as t^(−1/2) [error in earlier]; reproduced here by that rule
    ts = np.logspace(-9, 4, 131)
    i = TL.step_response(ts, [ln, ln], R_COLD, V=12.0)["current"]
    E_design = np.trapezoid(i * i * R_COLD, ts) + i[0] ** 2 * R_COLD * ts[0]
    assert E_design == pytest.approx(3.6940e-7, rel=1e-4)


# ------------------------------------------------------------------------------------------------ lossless lines
def lenz_appendix_c(Z, R, Usupply, N):
    """The paper's MATLAB script (Appendix C), line by line: the voltage across the load in the intervals
    [nT, (n+1)T), T = 88 ns."""
    Ul = [Z / (2 * Z + R) * Usupply]
    Ur = [(Z + R) / (2 * Z + R) * Usupply - Usupply]
    r = R / (R + 2 * Z)
    t = 2 * Z / (2 * Z + R)
    for i in range(N - 1):
        Ul.append(Ul[i] - Ul[i] - r * Ul[i] - t * Ur[i])
        Ur.append(Ur[i] - Ur[i] - r * Ur[i] - t * Ul[i])
    return [2.5 + b - a for a, b in zip(Ul, Ur)]       # signal = 2.5 + Ur − Ul


def _loop_voltages(z0, delay, R, V, n_round_trips, r_source=0.0):
    ln = TL.Line.lossless(z0, delay)
    c = TL.loop_circuit(K.Step(0.0, 0.0, V), R, ln, ln, r_source=r_source)
    T = 2 * delay
    tp = np.array([n * T + delay / 2 for n in range(n_round_trips)])
    tr = TL.transient(c, n_round_trips * T, t_points=tp)
    out = tr.run()
    keep = np.isin(out["t"], tp)
    v = (out["v"]["Rt"] - out["v"]["L"])[keep]
    assert tr.tellegen < 1e-9
    return v, tr


@pytest.mark.parametrize("R", [150.0, 30.0])
def test_lenz_network_against_the_papers_recursion(R):
    v, tr = _loop_voltages(50.0, 44e-9, R, 2.5, 10)
    ref = lenz_appendix_c(50.0, R, 2.5, 10)
    assert np.max(np.abs(v - np.array(ref))) < 1e-12
    if R == 150.0:      # the paper's measurement: «from 0 to 1.5 V», then «to approximately 2.5 V»
        assert v[0] == pytest.approx(1.5, abs=1e-12)
        assert v[1] == pytest.approx(2.7, abs=1e-12) and abs(v[5] - 2.5) < 1e-3


def test_abbott_claims():
    v, _ = _loop_voltages(100.0, 1e-6, 200.0, 1.0, 4)         # R = 2Z₀: half at once, all after one round trip
    assert v[0] == pytest.approx(0.5, abs=1e-12) and np.all(np.abs(v[1:] - 1.0) < 1e-12)
    v, _ = _loop_voltages(100.0, 1e-6, 20.0, 1.0, 20)         # Z₀ ten times R/2
    assert np.allclose(v[:3], [0.0909, 0.2562, 0.3914], atol=5e-5)
    assert int(np.argmax(v >= 0.95)) == 15


def test_light_second_lossless_staircase():
    ln = TL.Line.two_wire(1.0, 1e-3, HALF_LIGHT_SECOND)
    v, tr = _loop_voltages(ln.z0, ln.delay, 28.8, 12.0, 70)
    assert v[0] / 28.8 * 1e3 == pytest.approx(7.119, abs=5e-4)
    assert int(np.argmax(v >= 0.9 * 12.0)) == 66                 # design §5.2 (3): 66 round trips


def _ramp_loop_current(t, V, R, Z, tau):
    """The loop current (L → Rt through the load) of ``loop_circuit`` with two shorted lossless lines (Z, τ), by the
    round trip's recursion: the waves w = v₁ ± 2Z I return inverted after 2τ, I (R + 2Z) = h_L − h_R − V(t)."""
    def step(t):
        if t < 0:
            return 0.0, 0.0, 0.0
        _, wl, wr = step(t - 2 * tau)
        hl, hr = -wl, -wr
        i = (hl - hr - V(t)) / (R + 2 * Z)
        return i, hl - 2 * Z * i, hr + 2 * Z * i
    return step(t)[0]


@pytest.mark.parametrize("eps", [0.0, 1e-16, 3e-16, 9e-16])
def test_a_reported_time_just_before_a_line_corner(eps):
    """[error in earlier] (EX3 r14): a reported time within a line's time tolerance (1e-9 τ) before one of its
    corners was landed on without a restart and the corner was lost; the history's quadratic interpolation then ran
    through the source's ramp (41 % of the step's current wrong here; the light-second loop's lamp «burnt» at ~300 K).
    A Step with a 1 ps rise into the loop, a reported time eps before the corner at 2τ: the load current against the
    round trip's recursion at every reported time."""
    Z, tau, R, V = 800.0, 1e-6, 30.0, 12.0
    src = K.Step(0.0, 0.0, V, rise=1e-12)
    ln = TL.Line.lossless(Z, tau)
    c = TL.loop_circuit(src, R, ln, ln)
    tp = np.sort(np.r_[np.geomspace(1e-8, 9e-6, 40), 2 * tau - eps])
    tr = TL.transient(c, 9e-6, t_points=tp)
    out = tr.run()
    keep = np.isin(out["t"], tp)
    assert keep.sum() == tp.size
    i = ((out["v"]["L"] - out["v"]["Rt"]) / R)[keep]
    ref = np.array([_ramp_loop_current(t, src.value, R, Z, tau) for t in out["t"][keep]])
    assert np.max(np.abs(i - ref)) < 1e-9 * V / (R + 2 * Z)


def test_a_long_line_keeps_corners_shorter_than_a_billionth_of_its_delay():
    """[error in earlier] (review EX3-lines E1): a line's time tolerance was 1e-9 τ (0.5 ns on the light-second line),
    so the corners of r14's source (a raised cosine rising in 1.67 ns, as a table of 32 linear pieces of 52 ps) were
    merged and the history snapped to the first or last sample within 0.5 ns: inside the 1.67 ns after every round
    trip the current was a staircase running ahead of the ramp, wrong by up to 1.96 × V/(2Z₀ + R) (93.47 mA against
    79.31 mA at 6 s + 0.1 ns). The tolerance is now a few units in the last place of the time. Against the exact round
    trip's recursion J(t)(Z₀ + R/2) = (V(t) + V(t − T))/2 + (Z₀ − R/2) J(t − T), T = 2τ, of the same network: the
    piecewise-linear source makes the waves piecewise linear, which the history's interpolation carries exactly, up to
    the rounding of the corners' times: a unit in the last place of 3 s (4.4e-16 s) on the ramp's 1.1e10 V/s is 4e-7
    of the step (measured: at most 9e-8, against 1.96 before the fix)."""
    V0, rise, R = 12.0, 0.5 / KC.c, 28.8
    ts_tab = np.linspace(0.0, rise, 33)
    vs_tab = 0.5 * V0 * (1.0 - np.cos(np.pi * ts_tab / rise))
    src = K.Table(ts_tab, vs_tab)
    ln = TL.Line.two_wire(1.0, 1e-3, HALF_LIGHT_SECOND)
    Z0, T = ln.z0, 2 * ln.delay

    def Vt(t):
        return 0.0 if t <= 0 else (V0 if t >= rise else float(np.interp(t, ts_tab, vs_tab)))

    def exact(t):
        return 0.0 if t < 0 else ((Vt(t) + Vt(t - T)) / 2 + (Z0 - R / 2) * exact(t - T)) / (Z0 + R / 2)

    dts = np.array([-0.2, 0.05, 0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 2.0]) * 1e-9
    tp = np.sort(np.concatenate([[0.5e-9, 1e-9, 2e-9]] + [n * T + dts for n in (1, 2, 3)]))
    c = TL.loop_circuit(src, R, ln, ln)
    out = TL.transient(c, 3 * T + 5e-9, t_points=tp, reltol=1e-8).run()
    keep = np.isin(out["t"], tp)
    assert keep.sum() == tp.size
    J = np.abs((out["v"]["L"] - out["v"]["Rt"]) / R)[keep]
    ref = np.array([exact(x) for x in out["t"][keep]])
    assert np.max(np.abs(J - ref)) < 1e-6 * V0 / (2 * Z0 + R)


def test_history_interpolation_is_well_conditioned():
    """A third sample far closer to the interval than its length (a step landing just after a long one) would carry
    the samples' errors amplified by Δ/(4δ) into the quadratic term (here 2.5e8 × 1e-12): it is not used."""
    h = TL._History()
    for t, v in ((0.0, 0.0), (1.0, 1.0), (1.0 + 1e-9, 1.0 + 1e-9 + 1e-12), (2.0, 2.0)):
        h.add(t, [v])
    assert abs(h.at(0.5, False, 1e-15)[0] - 0.5) < 1e-14
    h = TL._History()                               # well-spaced samples: the quadratic as before (exact here)
    for t in (0.0, 1.0, 2.0, 3.0):
        h.add(t, [t * t])
    assert abs(h.at(1.5, False, 1e-15)[0] - 2.25) < 1e-14


def test_light_second_loop_with_the_filament_against_the_method_of_characteristics():
    """The lossless light-second loop with the E-D filament (12 V 5 W) behind an ideal 12 V step, to 50 s (the lamp
    heats from 293 K to about 2490 K at 42 s), against an independent solution: on each round trip 2τ the incident
    wave is known from the last, g(t) = −g(t − 2τ) − 4Z₀J(t − 2τ), the lamp current J = (V − g)/(R(T) + 2Z₀), and
    the filament's heat balance m c_p(T) dT/dt = J²R(T) − P_rad(T) integrated by scipy's Radau per round trip (g on a
    401-point cubic spline; 1601 points change T by 1e-8 K). [error in earlier] (EX3 I) Before the corner fix the
    solver lost the corners and was 19.5 K and 3.5 % off. At reltol 1e-8 within 0.1 K (measured 0.03 K) and 1e-4 of
    the current; the corners (the reported times 1 s and 10 s) are left out, where the two sides report opposite
    limits. At reltol 1e-6 the solver is 0.7 K off near 42 s: its own tolerance."""
    from scipy.integrate import solve_ivp
    from scipy.interpolate import CubicSpline
    from lfphys.core import data as D
    from lfphys.theories.models import circuit_devices as CD
    ln = TL.Line.two_wire(1.0, 1e-3, HALF_LIGHT_SECOND)
    Z, P, V, t_end = ln.z0, 2 * ln.delay, 12.0, 50.0
    tp = 10 ** (np.arange(-24, 14) / 8.0)
    tp = tp[tp <= t_end]
    lamp = CD.lamp("lamp_12v_5w")
    c = TL.loop_circuit(K.Step(0.0, 0.0, V), None, ln, ln, load_element=CD.as_element(lamp, "load", "L", "Rt"))
    out = TL.transient(c, t_end, t_points=tp, reltol=1e-8).run()
    T_e = np.asarray(out["x"])[:, list(out["names"]).index("load.T")]
    J_e = -np.asarray(out["i"]["load"]).reshape(len(out["t"]), -1)[:, 0]
    fil = CD.lamp("lamp_12v_5w")
    s = np.linspace(0.0, P, 401)
    G, T0, ref = np.zeros(s.size), fil.Ta, {}
    for k in range(int(math.ceil(t_end / P))):
        gs = CubicSpline(s, G)

        def rhs(x, y):
            R = fil.resistance(y[0])
            J = (V - gs(x)) / (R + 2 * Z)
            return [(J * J * R - fil.radiated_power(y[0])) / (fil.mass * D.tungsten_cp(y[0]))]
        sol = solve_ivp(rhs, (0.0, P), [T0], method="Radau", rtol=1e-11, atol=1e-9, dense_output=True)
        for t in tp[(tp > k * P) & (tp < (k + 1) * P)]:
            Tt = float(sol.sol(t - k * P)[0])
            ref[float(t)] = (Tt, (V - float(gs(t - k * P))) / (fil.resistance(Tt) + 2 * Z))
        Ts = sol.sol(s)[0]
        G = -G - 4 * Z * (V - G) / (np.array([fil.resistance(x) for x in Ts]) + 2 * Z)
        T0 = Ts[-1]
    J_max = max(j for _, j in ref.values())
    n = 0
    for t, T_, J_ in zip(out["t"], T_e, J_e):
        if float(t) in ref:
            n += 1
            assert abs(T_ - ref[float(t)][0]) < 0.1, (t, T_, ref[float(t)][0])
            assert abs(J_ - ref[float(t)][1]) < 1e-4 * J_max, (t, J_, ref[float(t)][1])
    assert n >= 30 and T_e[-1] > 2400.0


def test_lattice_diagram_of_a_terminated_line():
    """A step V through Rs into a line (Z, τ) loaded by R_L: v₁ = V Z/(Rs + Z) until 2τ, then + that × Γ_L(1 + Γ_S);
    v₂ = V Z/(Rs + Z)(1 + Γ_L) from τ to 3τ."""
    Z, tau, V, Rs, RL = 75.0, 2e-6, 3.0, 25.0, 300.0
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Step(0.0, 0.0, V), r_out=Rs), TL.LosslessLine("T", "s", "0", "b", "0", z0=Z,
                                                                                       delay=tau),
          K.Resistor("RL", "b", "0", RL))
    tp = np.array([0.5, 1.5, 2.5, 3.5]) * tau
    out = TL.transient(c, 4 * tau, t_points=tp).run()
    keep = np.isin(out["t"], tp)
    v1, v2 = out["v"]["s"][keep], out["v"]["b"][keep]
    g_l, g_s = (RL - Z) / (RL + Z), (Rs - Z) / (Rs + Z)
    u = V * Z / (Rs + Z)
    assert np.allclose(v1, [u, u, u * (1 + g_l * (1 + g_s)), u * (1 + g_l * (1 + g_s))], rtol=0, atol=1e-12)
    assert np.allclose(v2, [0.0, u * (1 + g_l), u * (1 + g_l), u * (1 + g_l) * (1 + g_l * g_s)], rtol=0, atol=1e-12)


def test_dc_operating_points():
    ln = _copper_light_second()
    c = TL.loop_circuit(12.0, R_COLD, ln, ln, lossy_kw={"band": (1e-3, 1e8)})
    d = c.dc()
    assert -d["i"]["load"] == pytest.approx(TL.dc_loop_current([ln, ln], R_COLD, V=12.0), rel=1e-10)
    c = TL.loop_circuit(12.0, 28.8, TL.Line.lossless(50, 1e-6), TL.Line.lossless(50, 1e-6))
    assert -c.dc()["i"]["load"] == pytest.approx(12.0 / 28.8, rel=1e-12)


# ------------------------------------------------------------------------------------------------ lossy lines
def test_vector_fitting_recovers_a_rational_function():
    poles = np.array([-5.0, -1.0 + 10j, -1.0 - 10j, -300.0 + 2000j, -300.0 - 2000j])
    res = np.array([2.0, 1.0 + 2j, 1.0 - 2j, 50.0 - 30j, 50.0 + 30j])
    s = 1j * np.logspace(-1, 5, 300)
    f = 0.5 + np.sum(res / (s[:, None] - poles), axis=1)
    fit = TL.vector_fit(s, f, TL._log_poles(0.1, 1e5, 5), n_iter=20)
    assert np.allclose(np.sort_complex(fit.poles), np.sort_complex(poles), rtol=1e-8)
    assert fit.d == pytest.approx(0.5, rel=1e-8) and fit.max_rel < 1e-9


@pytest.fixture(scope="module")
def lossy_loop_run():
    ln = _copper_light_second()
    c = TL.loop_circuit(K.Step(0.0, 0.0, 12.0), R_COLD, ln, ln, lossy_kw={"band": (1e-5, 1e10)})
    ts = np.array([1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.1, 0.3, 0.9, 1.5, 10.0])
    tr = TL.transient(c, 10.0, t_points=ts, start="zero")
    out = tr.run()
    return c, tr, out, ts, ln


def test_lossy_line_in_the_circuit_against_talbot(lossy_loop_run):
    c, tr, out, ts, ln = lossy_loop_run
    fit = c["line_L"].fit
    assert fit["yc_max_rel"] < 1e-5 and fit["h_max_abs"] < 1e-5
    i = -np.array([out["i"]["load"][np.flatnonzero(out["t"] == t)[-1]] for t in ts])
    ref = TL.step_response(ts, [ln, ln], R_COLD, V=12.0)["current"]
    assert np.max(np.abs(i - ref) / ref) < 1e-4
    assert tr.tellegen < 1e-9


def test_lossy_line_energy_ledger(lossy_loop_run):
    c, tr, out, ts, ln = lossy_loop_run
    led = tr.energy()
    assert led["relative"] < 1e-9
    E = led["elements"]["load"]["dissipated"]
    assert E == pytest.approx(_energy_talbot(ln, R_COLD, 10.0, n=401), rel=1e-4)


def test_a_200_km_copper_line_with_reflections_against_de_hoog():
    """A 1 V step into a 100 Ω load between two 200 km copper two-wire lines shorted at their far ends (τ = 0.67 ms;
    the wave returns after 2τ damped by the skin effect and R′, not removed): the lossy line in the circuit solver
    against mpmath's de Hoog inversion of the exact I(s) (Talbot's contour misses this line's poles: refused)."""
    mp.mp.dps = 30
    ln = TL.Line.two_wire(1.0, 1e-3, 2e5, resistivity=RHO)
    R, tau = 100.0, ln.delay
    tp = np.array([0.5, 1.5, 1.9, 2.1, 2.5]) * tau
    c = TL.loop_circuit(K.Step(0.0, 0.0, 1.0), R, ln, ln, lossy_kw={"band": (1e2, 1e10)})
    tr = TL.transient(c, 2.6 * tau, t_points=tp, start="zero")
    out = tr.run()
    i = -out["i"]["load"][np.isin(out["t"], tp)]
    ref = np.array([_mp_loop_current(mp.mpf(t), R, V=1.0, ell=2e5, method="dehoog") for t in tp])
    assert np.max(np.abs(i - ref) / ref) < 2e-5
    assert ref[3] / ref[2] > 1.4          # the reflection's arrival at 2τ is resolved, not smeared
    assert tr.tellegen < 1e-9
    with pytest.raises(ValueError) as e:
        TL.step_response(tp, [ln, ln], R)
    assert code_of(e.value) == "tline.reflections"


# ------------------------------------------------------------------------------------------------ refusals
def test_refusal_codes():
    with pytest.raises(ValueError) as e:
        TL.z0_two_wire(1.0, 0.6)
    assert code_of(e.value) == "tline.bad_line"
    with pytest.raises(ValueError) as e:
        TL.Line.lossless(-50.0, 1e-9)
    assert code_of(e.value) == "tline.bad_line"
    c = TL.loop_circuit(K.Step(0.0, 0.0, 1.0), 10.0, TL.Line.lossless(50, 1e-6), TL.Line.lossless(50, 1e-6))
    with pytest.raises(NotImplementedError) as e:
        c.ac([1e3])
    assert code_of(e.value) == "tline.no_ac"
    with pytest.raises(RuntimeError) as e:
        c.transient(1e-5).run()
    assert code_of(e.value) == "tline.no_history"
    with pytest.raises(RuntimeError) as e:
        TL.LossyLine("x", "a", "0", "b", "0", _copper_light_second(), band=(1e-3, 1e8), n_yc=2, max_fit_error=1e-9)
    assert code_of(e.value) == "tline.fit_failed"


@pytest.mark.parametrize("norm", ["all", "states"])
def test_a_diodes_recovery_behind_a_line_ends_with_its_snap(norm):
    """[error in earlier] (review circuit-newton, N-3) a stalled step re-initialises with a time limit
    (``Transient._stalled``) that ``LineTransient._restart`` did not take: a TypeError. The charge-control diode of
    ``test_circuit_devices.py`` (TT 1 µs, no junction capacitance) switched from +5 V to −5 V through 100 Ω, once
    directly and once behind a lossless 50 Ω, 5 ns line: the end of its recovery is a re-initialisation in both, behind
    the line later by less than the line's 5 ns."""
    from lfphys.theories.models import circuit_devices as CD

    def snap(line):
        d = CD.Diode(CD.DiodeModel(IS=1e-12, N=1.0, RS=0.5, CJO=0.0, TT=1e-6), 300.15)
        c = K.Circuit()
        c.add(K.VSource("V", "s", "0", K.Step(2e-6, 5.0, -5.0)), K.Resistor("R", "s", "a", 100.0),
              CD.as_element(d, "D", "o" if line else "a", "0"))
        if line:
            c.add(TL.LosslessLine("L", "a", "0", "o", "0", z0=50.0, delay=5e-9))
        run = TL.transient if line else K.Circuit.transient
        tr = run(c, 4e-6, start="dc", reltol=1e-6, t_points=np.linspace(0, 4e-6, 41), error_norm=norm)
        tr.run()
        assert tr.stats["stall_restarts"] == 1 and tr.tellegen_excess < 1e-7, (tr.stats, tr.tellegen_excess)
        return tr.stall_times[0]
    assert 0.0 < snap(True) - snap(False) < 5e-9
