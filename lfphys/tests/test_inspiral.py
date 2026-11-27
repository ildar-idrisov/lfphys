# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The adiabatic inspiral of a small body into a Schwarzschild black hole (lfphys.theories.approx.inspiral; EX2b design
§5.4), units G = c = M = 1:

* the closed-form rates of (p, e) against the Jacobian of the geodesic's constants differentiated at 40 digits; the
  constants against ``kerr_orbits`` at a = 0; the fluxes against ``peters_mathews`` (first order in q);
* with Newton's constants the rates are Peters's: the paper's decay time 5 p0^4/(256 q) (``coalescence_time``) to 1e-9 and the paper's
  a(e) relation along an eccentric track to 1e-8;
* the circular GR inspiral time against the quadrature of (dE/dp)/F to 1e-8, and the design's §5.2 numbers; the weak
  field (p >= 1e4) against Peters to 1e-3; dP/dt of a circle (``circular_pdot``);
* the radial period against ``orbits.radial_period`` (a second quadrature in u); ``elements`` inverts ``constants``;
* the stream: q = 0 is OrbitStream; the osculating stage with a negligible q against OrbitStream (the geodesic in chi
  against Binet's form); over one radial period the change of (E, L) is the averaged flux times T_r to 1e-6 of the
  change; the design's per-period changes; the turn periods of a circle against ``circular_pdot``; the whole inspiral
  to the horizon (stages in order, laps without gaps, the body's proper time to r = 0); the plunge's time independent
  of where the adiabatic stage ends; the refusals.
"""

import math

import mpmath as mp
import numpy as np
import pytest
from scipy import integrate

from lfphys.codes import code_of
from lfphys.core.gravity import kerr_orbits as KO
from lfphys.core.gravity import orbit_stream as OS
from lfphys.core.gravity import orbits as O
from lfphys.theories.approx import inspiral as I
from lfphys.theories.approx import peters_mathews as PM


def _mp_constants(p, e):
    return mp.sqrt(((p - 2) ** 2 - 4 * e * e) / (p * (p - 3 - e * e))), p / mp.sqrt(p - 3 - e * e)


def _mp_rates(p, e, q):
    """(dp/dt, de/dt) through the Jacobian of (E, L)(p, e) differentiated numerically at 40 digits."""
    with mp.workdps(40):
        p, e, q = mp.mpf(p), mp.mpf(e), mp.mpf(q)
        Ep = mp.diff(lambda x: _mp_constants(x, e)[0], p)
        Lp = mp.diff(lambda x: _mp_constants(x, e)[1], p)
        Ee = mp.diff(lambda x: _mp_constants(p, x)[0], e)
        Le = mp.diff(lambda x: _mp_constants(p, x)[1], e)
        w = (1 - e * e) ** mp.mpf(1.5)
        Ed = -mp.mpf(32) / 5 * q * w * p ** -5 * (1 + mp.mpf(73) / 24 * e * e + mp.mpf(37) / 96 * e ** 4)
        Ld = -mp.mpf(32) / 5 * q * w * p ** mp.mpf(-3.5) * (1 + mp.mpf(7) / 8 * e * e)
        H = Ep * Le - Ee * Lp
        return float((Le * Ed - Ee * Ld) / H), float((Ep * Ld - Lp * Ed) / H)


@pytest.mark.parametrize("p,e", [(10, 0.1), (20, 0.5), (7, 0.3), (6.3, 0.1), (100, 0.9), (1e4, 0.2), (12, 1e-3),
                                 (8.2, 0.099), (6.01, 0.001)])
def test_closed_form_rates_against_the_jacobian_at_40_digits(p, e):
    a = I.adiabatic_rates(p, e, 1e-3)
    b = _mp_rates(p, e, 1e-3)
    assert a[0] == pytest.approx(b[0], rel=1e-13)
    assert a[1] == pytest.approx(b[1], rel=1e-12)


def test_circular_stays_circular_and_the_limit_e_to_0_is_smooth():
    assert I.adiabatic_rates(12.0, 0.0, 1e-2)[1] == 0.0
    # de/dt / e is continuous at e = 0: the factored Q2 has no cancellation
    g0 = I._rates(12.0, 0.0, 1e-2)[1]
    for e in (1e-8, 1e-5, 1e-3):
        assert I.adiabatic_rates(12.0, e, 1e-2)[1] / e == pytest.approx(g0, rel=3 * e * e + 1e-14)
    # dp/dt at e = 0 is Newton's times (p - 3)^(3/2)/(p^(1/2)(p - 6)) (EX2b design §5.2)
    for p in (6.5, 10.0, 50.0):
        assert I.adiabatic_rates(p, 0.0, 1e-3)[0] == pytest.approx(
            -12.8e-3 / p**3 * (p - 3) ** 1.5 / (math.sqrt(p) * (p - 6)), rel=1e-14)


def test_constants_against_kerr_orbits_and_the_circular_closed_form():
    for p, e in ((10.0, 0.0), (10.0, 0.3), (6.5, 0.2), (1e3, 0.7)):
        E, L = I.constants(p, e)
        Ek, Lk, Qk = KO.schmidt_constants(0.0, p, e, 1.0)
        assert E == pytest.approx(Ek, rel=1e-15) and L == pytest.approx(Lk, rel=1e-15) and Qk == 0.0
    for r in (7.0, 20.0):
        e_c, l_c = O.circular(r)
        assert I.constants(r, 0.0) == pytest.approx((e_c, l_c), rel=1e-14)


def test_fluxes_are_peters_mathews_to_first_order_in_q():
    """The module's fluxes per unit mass of the body against peters_mathews' binary fluxes (G = c = M = 1, masses 1
    and q): those carry the binary's total mass 1 + q, which is O(q) beyond this first-order treatment."""
    q = 1e-3
    for p, e in ((10.0, 0.0), (20.0, 0.5), (7.0, 0.9)):
        a = p / (1 - e * e)
        Ed, Ld = I.flux(p, e, q)
        assert Ed * (1 + q) == pytest.approx(float(PM.energy_loss_rate(1.0, q, a, e, G=1.0, c=1.0)) / q, rel=1e-14)
        assert Ld * math.sqrt(1 + q) == pytest.approx(
            float(PM.angular_momentum_loss_rate(1.0, q, a, e, G=1.0, c=1.0)) / q, rel=1e-14)


def test_newton_constants_give_peters_equations():
    q = 1e-3
    for p, e in ((10.0, 0.0), (20.0, 0.5), (7.0, 0.9)):
        a = p / (1 - e * e)
        da = float(PM.da_dt(1.0, q, a, e, c=1.0)) / (1 + q)
        de = float(PM.de_dt(1.0, q, a, e, c=1.0)) / (1 + q)
        pdot, edot = I.adiabatic_rates(p, e, q, constants="newton")
        assert pdot == pytest.approx(da * (1 - e * e) - 2 * a * e * de, rel=1e-13)
        assert edot == pytest.approx(de, rel=1e-13, abs=0.0)


@pytest.mark.parametrize("p0,ref", [(10.0, 1.953125e5), (20.0, 3.125e6), (50.0, 1.220703125e8)])
def test_peters_decay_time_with_newtons_energy(p0, ref):
    """EX2b design §5.4: with Newton's energy the rates integrated from p0 give Peters's 5 p0^4/(256 q)
    (peters_mathews.coalescence_time, the (1 + q) of the binary's total mass taken out) to 1e-9; §5.2's values."""
    q = 1e-3
    T = integrate.quad(lambda p: -1.0 / I.adiabatic_rates(p, 0.0, q, constants="newton")[0], 0.0, p0,
                       epsabs=0.0, epsrel=1e-13)[0]
    assert T == pytest.approx(5 * p0**4 / (256 * q), rel=1e-12)
    assert T == pytest.approx(PM.coalescence_time(1.0, q, p0, 0.0, c=1.0) * (1 + q), rel=1e-9)
    assert T == pytest.approx(ref, rel=1e-9)


def test_peters_a_of_e_along_an_eccentric_newtonian_track():
    q, p0, e0 = 1e-2, 30.0, 0.6
    a0 = p0 / (1 - e0 * e0)

    def rhs(t, y):
        return list(I.adiabatic_rates(y[0], y[1], q, constants="newton"))

    def small(t, y):
        return y[0] - 1.0
    small.terminal = True
    sol = integrate.solve_ivp(rhs, (0.0, 1e12), [p0, e0], method="DOP853", rtol=1e-13, atol=[1e-13, 1e-15],
                              events=small, dense_output=True)
    ts = np.linspace(0.0, sol.t[-1], 50)
    p, e = sol.sol(ts)
    assert e[-1] < 0.5 * e0
    a = p / (1 - e * e)
    assert np.max(np.abs(a / PM.a_of_e(a0, e0, e) - 1)) < 1e-8


def _gr_time_quadrature(p0, q, p1=6.0):
    """The circular GR inspiral time by the quadrature of (dE/dp)/F with dE/dp = (p - 6)/(2 p^(3/2) (p - 3)^(3/2))
    (the derivative of E = (p - 2)/sqrt(p (p - 3)), not the module's Jacobian) and F = (32/5) q p^-5."""
    return integrate.quad(lambda p: (p - 6) / (2 * p**1.5 * (p - 3) ** 1.5) / (6.4 * q * p**-5), p1, p0,
                          epsabs=0.0, epsrel=1e-13, limit=200)[0]


@pytest.mark.parametrize("p0,ratio,turns", [(10.0, 0.527, 560), (20.0, 0.833, 6703), (50.0, 0.951, 81690),
                                            (100.0, 0.978, None), (1000.0, 0.998, None)])
def test_circular_gr_inspiral_time_against_the_quadrature(p0, ratio, turns):
    """EX2b design §5.4 and §5.2: the module's dp/dt integrated (t = int dp/|dp/dt|) against the quadrature of
    (dE/dp)/F to 1e-8, its ratio to Newton's 5 (p0^4 - 6^4)/(256 q) and the turns to the ISCO (q = 1e-3)."""
    q = 1e-3
    T = integrate.quad(lambda p: -1.0 / I.adiabatic_rates(p, 0.0, q)[0], 6.0, p0, epsabs=0.0, epsrel=1e-13,
                       limit=200)[0]
    assert T == pytest.approx(_gr_time_quadrature(p0, q), rel=1e-8)
    assert T / (5 * (p0**4 - 6**4) / (256 * q)) == pytest.approx(ratio, abs=6e-4)
    if turns:
        N = integrate.quad(lambda p: -p**-1.5 / (2 * math.pi) / I.adiabatic_rates(p, 0.0, q)[0], 6.0, p0,
                           epsabs=0.0, epsrel=1e-12, limit=200)[0]
        assert round(N) == turns


@pytest.mark.parametrize("p,e", [(1e4, 0.0), (1e4, 0.3), (3e4, 0.8), (1e5, 0.5)])
def test_weak_field_rates_are_peters(p, e):
    """At p >= 1e4 the GR rates of (p, e) are Peters's mapped to (p, e) (the corrections are O(1/p))."""
    q = 1e-3
    gr = I.adiabatic_rates(p, e, q)
    nw = I.adiabatic_rates(p, e, q, constants="newton")
    assert gr[0] == pytest.approx(nw[0], rel=1e-3)
    if e:
        assert gr[1] == pytest.approx(nw[1], rel=1e-3)


def test_circular_pdot():
    """dP/dt = 3 pi p^(1/2) dp/dt; EX2b design §5.2 (q = 1e-3): -7.5498e-5 at p = 20, the ratio to Peters's
    -(192 pi/5) q p^(-5/2): 1.1195 (20), 1.0673 (30), 1.0356 (50), 1.0163 (100)."""
    q = 1e-3
    for p, ratio in ((20.0, 1.1195), (30.0, 1.0673), (50.0, 1.0356), (100.0, 1.0163)):
        pd = I.circular_pdot(p, q)
        assert pd == pytest.approx(3 * math.pi * math.sqrt(p) * I.adiabatic_rates(p, 0.0, q)[0], rel=1e-14)
        assert pd / (-192 * math.pi / 5 * q * p**-2.5) == pytest.approx(ratio, abs=6e-5)
    assert I.circular_pdot(20.0, q) == pytest.approx(-7.5498e-5, rel=2e-5)


@pytest.mark.parametrize("p,e", [(10.0, 0.0), (10.0, 0.3), (6.5, 0.2), (6.21, 0.1), (40.0, 0.8), (7.0, 0.001)])
def test_radial_period_against_the_core_quadrature(p, e):
    E, L = I.constants(p, e)
    ref = O.radial_period(E, L, n=128)
    got = I.radial_period(p, e)
    assert got["t"] == pytest.approx(ref["t"], rel=1e-11)
    assert got["tau"] == pytest.approx(ref["tau"], rel=1e-11)
    # the azimuth per radial period: 2 pi + the periapsis advance of the core's closed form
    if e > 0:
        assert got["phi"] == pytest.approx(2 * math.pi + O.periapsis_advance(E, L), rel=1e-11)


def test_elements_invert_constants():
    for p, e in ((10.0, 0.3), (6.5, 0.2), (40.0, 0.8), (7.0, 0.05)):
        el = I.elements(*I.constants(p, e))
        assert el[0] == pytest.approx(p, rel=1e-12) and el[1] == pytest.approx(e, rel=1e-10)
    el = I.elements(*I.constants(12.0, 0.0))
    assert el[0] == pytest.approx(12.0, rel=1e-7) and el[1] < 1e-7
    assert I.elements(1.01, 4.0) is None  # unbound
    E, L = I.constants(6.5, 0.2)
    assert I.elements(E + 0.01, L) is None  # above the potential's peak: no periapsis


def test_refusals():
    def code(fn, *a, **k):
        with pytest.raises(ValueError) as ex:
            fn(*a, **k)
        return code_of(ex.value)
    assert code(I.adiabatic_rates, 6.4, 0.2, 1e-3) == "inspiral.separatrix"
    assert code(I.adiabatic_rates, 10.0, 0.1, 0.2) == "inspiral.q_range"
    assert code(I.adiabatic_rates, 10.0, 0.1, -1e-3) == "inspiral.q_range"
    assert code(I.circular_pdot, 6.0, 1e-3) == "inspiral.separatrix"
    assert code(I.InspiralStream, 0.11, 10.0, 0.0, 0.3) == "inspiral.q_range"
    assert code(I.InspiralStream, 1e-3, 10.0, 0.0, 0.6) == "pn.unbound"  # an escape
    assert code(I.InspiralStream, 1e-3, 10.0, 0.5, 0.0) == "pn.unbound"  # a radial escape
    assert code(PM.pn_flux_ratio, 0.2) == "inspiral.separatrix"


def _run(s, t_until=1e30, turns=50.0, cap=100000):
    evs = []
    n = 0
    while not s.done and n < cap:
        o = s.advance(t_until, turns)
        evs += o["events"]
        n += 1
        if o["t"].size and o["t"][-1] >= t_until:
            break
    return evs


def test_a_test_body_is_orbit_stream_exactly():
    a = I.InspiralStream(0.0, 15.0, 0.05, 0.27)
    b = OS.OrbitStream(15.0, 0.05, 0.27)
    for _ in range(3):
        oa, ob = a.advance(5e3), b.advance(5e3)
        for k in ("t", "tau", "r", "phi"):
            assert np.array_equal(oa[k], ob[k])
        assert [e["t"] for e in oa["events"]] == [e["t"] for e in ob["events"]]
    assert a.stage == "geodesic" and a.info["radiation"] == "none"


def test_the_osculating_stage_is_the_geodesic_when_q_is_negligible():
    """Stage 1 with q = 1e-30 (rates ~1e-33) against OrbitStream: the geodesic in the relativistic anomaly against
    Binet's form: periapsis times and angles to 2e-12 relative over four radial periods (measured 3e-13)."""
    r0, v_phi = 15.0, 0.3
    a = I.InspiralStream(1e-30, r0, 0.0, v_phi)
    b = OS.OrbitStream(r0, 0.0, v_phi)
    assert a.stage == "inspiral" and a.chi == 0.0  # launched at the periapsis
    pa = [e for e in _run(a, 2e4) if e["kind"] == "peri"]
    pb = [e for e in _run(b, 2e4) if e["kind"] == "peri"]
    assert len(pa) >= 4
    for x, y in zip(pa[:4], pb[:4]):
        assert x["t"] == pytest.approx(y["t"], rel=2e-12, abs=1e-12)
        assert x["phi"] == pytest.approx(y["phi"], rel=2e-12, abs=1e-12)
        assert x["r"] == pytest.approx(y["r"], rel=1e-11)
    st = a.state_at(0.5 * pa[1]["t"])
    sb = b.state_at(0.5 * pb[1]["t"])
    assert st["r"] == pytest.approx(sb["r"], rel=1e-10) and st["phi"] == pytest.approx(sb["phi"], rel=1e-10)


def test_one_radial_period_drains_the_averaged_flux():
    """EX2b design §5.4: over one radial period the change of (E, L) equals the averaged flux times T_r to 1e-6 of the
    change (q = 1e-6, (p, e) = (20, 0.2) from the periapsis; the differences of E and L at 40 digits)."""
    q, p0, e0 = 1e-6, 20.0, 0.2
    rp = p0 / (1 + e0)
    E0, L0 = I.constants(p0, e0)
    v_phi = L0 / (rp * (E0 / math.sqrt(1 - 2 / rp)))  # the static observer's v_phi at the periapsis: l = gamma v r
    s = I.InspiralStream(q, rp, 0.0, v_phi)
    assert s.e == pytest.approx(e0, rel=1e-9) and s.p == pytest.approx(p0, rel=1e-12)
    p_start, e_start = s.p, s.e
    Tr = I.radial_period(p_start, e_start)["t"]
    peri = []
    while len(peri) < 2:  # the start (a turning point) is the first periapsis event, as in OrbitStream
        peri += [e for e in s.advance(1e30, 1.0)["events"] if e["kind"] == "peri"]
    assert peri[0]["t"] == 0.0
    ev = peri[1]
    assert ev["t"] == pytest.approx(Tr, rel=1e-6)
    with mp.workdps(40):
        Ea, La = _mp_constants(mp.mpf(p_start), mp.mpf(e_start))
        Eb, Lb = _mp_constants(mp.mpf(ev["p"]), mp.mpf(ev["e"]))
        dE, dL = float(Eb - Ea), float(Lb - La)
    Ed, Ld = I.flux(p_start, e_start, q)
    assert dE == pytest.approx(Ed * ev["t"], rel=1e-6)
    assert dL == pytest.approx(Ld * ev["t"], rel=1e-6)


@pytest.mark.parametrize("p0,e0,dp,de", [(20.0, 0.2, -1.230e-2, -1.920e-4), (12.0, 0.1, -3.580e-2, -4.530e-4),
                                         (30.0, 0.3, -6.184e-3, -9.482e-5)])
def test_the_designs_change_per_radial_period(p0, e0, dp, de):
    """EX2b design §5.2 (q = 1e-2, from the periapsis): the changes of p and e over the first radial period."""
    q = 1e-2
    rp = p0 / (1 + e0)
    E0, L0 = I.constants(p0, e0)
    s = I.InspiralStream(q, rp, 0.0, L0 / (rp * (E0 / math.sqrt(1 - 2 / rp))))
    Tr = I.radial_period(s.p, s.e)["t"]
    _run(s, Tr, 10.0)
    st = s.state_at(Tr)
    assert st["p"] - p0 == pytest.approx(dp, rel=2e-3)
    assert st["e"] - e0 == pytest.approx(de, rel=2e-3)


def test_turn_periods_of_a_circle_follow_circular_pdot():
    """The stream's turns (laps) of a circular inspiral: (P_11 - P_1)/(t_11 - t_1) against circular_pdot at the
    middle radius (q = 1e-2, r0 = 50 M: the second-order difference of the mid-point rule is below 1e-5)."""
    q, r0 = 1e-2, 50.0
    s = I.InspiralStream(q, r0, 0.0, math.sqrt(1 / (r0 - 2)))
    assert s.info["kind"] == "circular" and s.e == 0.0
    laps = []
    while len(laps) < 11:
        laps += [e for e in s.advance(1e30, 2.0)["events"] if e["kind"] == "lap"]
    t = np.array([0.0] + [e["t"] for e in laps[:11]])
    assert [e["n"] for e in laps[:11]] == list(range(1, 12))
    P = np.diff(t)
    rate = (P[10] - P[0]) / (0.5 * (t[11] + t[10]) - 0.5 * (t[1] + t[0]))
    p_mid = s.state_at(0.25 * (t[11] + t[10] + t[1] + t[0]))["p"]
    assert rate == pytest.approx(I.circular_pdot(p_mid, q), rel=1e-4)
    for e in laps[:11]:
        assert e["e"] == 0.0 and e["r"] == pytest.approx(e["p"], rel=1e-15)


def test_the_whole_inspiral_to_the_horizon():
    q, r0 = 1e-2, 12.0
    s = I.InspiralStream(q, r0, 0.0, math.sqrt(1 / (r0 - 2)))
    evs = _run(s)
    kinds = [e["kind"] for e in evs if e["kind"] not in ("lap", "peri", "apo")]
    assert kinds == ["transition", "separatrix", "plunge", "horizon"]
    t = {e["kind"]: e["t"] for e in evs}
    assert t["transition"] < t["separatrix"] < t["plunge"] < t["horizon"]
    laps = [e["n"] for e in evs if e["kind"] == "lap"]
    assert laps == list(range(1, len(laps) + 1)) and len(laps) == 125
    lt = [e["t"] for e in evs if e["kind"] == "lap"]
    assert all(b > a for a, b in zip(lt, lt[1:]))
    assert s.done == "horizon" and s.stage == "plunge" and s.info["plunge_kind"] == "plunge"
    I_ = s.interior()
    assert I_["tau_centre"] > I_["tau_horizon"] > I_["tau_stop"] > 0 and I_["dtau_inside"] < math.pi
    # the separatrix crossing near the ISCO, the energy balance of the transition within 3 %
    sep = next(e for e in evs if e["kind"] == "separatrix")
    assert 6.0 < sep["r"] < 6.5
    d = s.diagnostics
    assert d["dE_transition"] == pytest.approx(d["dE_flux_transition"], rel=0.03)


def test_the_plunge_does_not_depend_on_where_the_adiabatic_stage_ends():
    """Circular inspirals: the horizon reached within 0.5 M for kappa = 0.05 and 0.2 (measured 0.17 M in 2.5e4 M
    for q = 1e-2 from 12 M; 0.04 M for q = 1e-3 from 10 M)."""
    for q, r0 in ((1e-2, 12.0), (1e-3, 10.0)):
        th = []
        for kap in (0.05, 0.2):
            s = I.InspiralStream(q, r0, 0.0, math.sqrt(1 / (r0 - 2)), kappa=kap)
            th.append(next(e["t"] for e in _run(s) if e["kind"] == "horizon"))
        assert abs(th[0] - th[1]) < 0.5


def test_an_unstable_circle_falls_off_its_peak_and_a_plunge_is_a_geodesic():
    r0 = 5.0
    v = math.sqrt(1 / (r0 - 2))
    s = I.InspiralStream(1e-2, r0, 0.0, v)
    assert s.stage == "transition"
    evs = _run(s)
    assert [e["kind"] for e in evs if e["kind"] in ("plunge", "horizon")] == ["plunge", "horizon"]
    g = I.InspiralStream(0.0, r0, 0.0, v)
    o = g.advance(2e3)
    assert not g.done and np.allclose(o["r"], r0, rtol=1e-9)  # the test body stays on its (unstable) circle
    p = I.InspiralStream(1e-2, 10.0, -0.3, 0.1)  # a plunge from the start: the geodesic
    b = OS.OrbitStream(10.0, -0.3, 0.1)
    assert p.stage == "plunge" and p.info["radiation"] == "plunge"
    ea = [e for e in _run(p) if e["kind"] == "horizon"][0]
    eb = [e for e in _run(b) if e["kind"] == "horizon"][0]
    assert ea["t"] == eb["t"] and ea["tau"] == eb["tau"]
