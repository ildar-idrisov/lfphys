# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The circuit devices (EX3 electricity design §2.2, §2.7, §2.9), each on its own: against its data sheet's printed
values and curves, against closed forms, and against an independent integration of its own law (scipy's Radau, BDF,
LSODA and Lambert W as the second methods). The values from the design's evidence (ex3e_devices.txt) are checked where
the model is the same; where this step's model differs (the filament's thermal expansion), the difference is asserted
and stated."""

import math

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp
from scipy.special import lambertw

from lfphys.codes import code_of
from lfphys.core import data as D
from lfphys.i18n import is_t
from lfphys.theories.models import circuit_devices as CD

VT300 = 1.380649e-23 * 300.15 / 1.602176634e-19


def _fd_jacobian(fun, x, h=1e-6):
    x = np.asarray(x, float)
    J = np.zeros((len(fun(x)), x.size))
    for k in range(x.size):
        e = np.zeros_like(x)
        e[k] = h * max(1.0, abs(x[k]))
        J[:, k] = (fun(x + e) - fun(x - e)) / (2 * e[k])
    return J


def _check_jacobians(dev, x, rtol=1e-5, h=1e-6):
    f, q, jf, jq = dev.evaluate(x)
    Jf = _fd_jacobian(lambda y: dev.evaluate(y)[0], x, h)
    Jq = _fd_jacobian(lambda y: dev.evaluate(y)[1], x, h)
    scale_f = max(1e-30, np.max(np.abs(jf)))
    scale_q = max(1e-30, np.max(np.abs(jq)))
    assert np.max(np.abs(Jf - jf)) <= rtol * scale_f, (Jf, jf)
    assert np.max(np.abs(Jq - jq)) <= rtol * scale_q, (Jq, jq)


# ------------------------------------------------------------------------------------------------- the diode
def test_1n4007_parameters_read_back_from_the_model_file():
    m = CD.D1N4007
    assert (m.IS, m.N, m.RS) == (1.43733e-8, 1.80829, 0.0414712)
    assert (m.EG, m.XTI, m.TNOM) == (1.11, 3.0, 300.15)
    assert (m.CJO, m.VJ, m.M, m.FC) == (2.8119e-11, 0.700053, 0.346714, 0.5)
    assert (m.TT, m.BV, m.IBV) == (4.10886e-6, 1100.0, 10.0)


def test_lambert_w_against_scipy():
    for x in (1e-300, 1e-12, 0.3, 1.0, 2.5, 10.0, 1e5, 1e200):
        assert CD.lambert_w0(x) == pytest.approx(float(lambertw(x).real), rel=1e-14)
    for y in (-30.0, 0.0, 50.0, 699.0, 701.0, 5000.0):
        w = CD.lambert_w0_exp(y)
        assert w + math.log(w) == pytest.approx(y, rel=1e-14, abs=1e-12)


def test_diode_static_law_closed_form_and_design_numbers():
    """V_F at 10 mA, 100 mA, 1 A (design §2.7: 0.630, 0.741, 0.886 V); I(V) by Lambert W against the implicit law
    solved by bisection (1e-12); V_F(1 A) below the sheet's maximum 1.1 V."""
    d = CD.Diode(CD.D1N4007, 300.15)
    for i, ref in ((0.01, 0.6296), (0.1, 0.7410), (1.0, 0.8861)):
        v = d.forward_voltage(i)
        assert v == pytest.approx(ref, abs=1e-4)
        assert d.current(v) == pytest.approx(i, rel=1e-12)
    assert d.forward_voltage(1.0) < CD.DEVICES["1n4007"]["sheet"]["VF_max_1A"]
    m = CD.D1N4007
    for v in (0.3, 0.7, 0.95, 1.5, 5.0):
        lo, hi = -m.IS, 1e4
        for _ in range(300):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if m.IS * math.expm1((v - mid * m.RS) / (m.N * VT300)) > mid else (lo, mid)
        assert d.current(v) == pytest.approx(0.5 * (lo + hi), rel=1e-12)


def test_diode_capacitance_and_reverse_current_against_the_sheet():
    """C_j(4 V) = CJO/(1 + 4/VJ)^M = 14.53 pF (the sheet: typically 15 pF at 4.0 V, 1 MHz; within 4 %); the reverse
    current at 1000 V below the sheet's maxima 5 µA (25 °C) and 50 µA (125 °C)."""
    d = CD.Diode(CD.D1N4007, 298.15)
    m = CD.D1N4007
    cj = d.junction_capacitance(-4.0)
    assert cj == pytest.approx(m.CJO / (1 + 4 / m.VJ) ** m.M, rel=1e-9)
    assert cj == pytest.approx(15e-12, rel=0.04)
    sheet = CD.DEVICES["1n4007"]["sheet"]
    assert -float(d.junction_current(-1000.0)[0]) < sheet["IR_max_25C"]
    d125 = CD.Diode(CD.D1N4007, 398.15)
    assert -float(d125.junction_current(-1000.0)[0]) < sheet["IR_max_125C"]
    # the temperature law of IS (SPICE): IS(T) = IS (T/Tn)^(XTI/N) exp((T/Tn − 1) EG/(N Vt(T)))
    r = 398.15 / 300.15
    assert d125.IS == pytest.approx(m.IS * r ** (m.XTI / m.N) * math.exp((r - 1) * m.EG / (m.N * 1.380649e-23 * 398.15
                                                                                             / 1.602176634e-19)),
                                    rel=1e-12)


def test_depletion_charge_is_the_integral_of_its_capacitance():
    d = CD.Diode()
    for v in (-50.0, -4.0, 0.0, 0.2, 0.35, 0.5, 0.8):
        q = float(d.depletion_charge(v)[0])
        ref = quad(lambda u: float(d.depletion_charge(u)[1]), 0.0, v, epsabs=0, epsrel=1e-12)[0]
        assert q == pytest.approx(ref, rel=1e-10, abs=1e-22)


@pytest.mark.parametrize("x", [(0.9, 0.0, 0.85), (-5.0, 0.0, -5.0), (0.3, 0.1, 0.25), (1.2, 0.0, 0.95)])
def test_diode_stamp_jacobians_and_conservation(x):
    d = CD.Diode()
    _check_jacobians(d, x, rtol=1e-5, h=1e-7)
    f, q, _, _ = d.evaluate(x)
    assert abs(f.sum()) <= 1e-12 * max(1.0, np.max(np.abs(f))) and abs(q.sum()) <= 1e-25


def test_pnjlim_is_spices():
    d = CD.Diode()
    nvt = d.nvt
    assert d.pnjlim(0.5, 0.45) == 0.5                                  # below V_crit: unchanged
    assert d.pnjlim(2.0, 0.7) == pytest.approx(0.7 + nvt * math.log(1 + 1.3 / nvt), rel=1e-15)
    assert d.pnjlim(2.0, -1.0) == pytest.approx(nvt * math.log(2.0 / nvt), rel=1e-15)
    assert d.vcrit == pytest.approx(nvt * math.log(nvt / (math.sqrt(2) * d.IS)), rel=1e-15)


def test_half_wave_rectifier_against_the_designs_independent_integration():
    """The design's rectifier (9 V RMS 50 Hz, a 1 Ω source, the 1N4007's static law, 470 µF, 1 kΩ): mean 11.6483 V
    and ripple 453.28 mV in its independent integration (Lambert W in LSODA); here the stamp's static current (its
    internal node solved) against the engine's Lambert W, and the ODE with the engine's law to 1e-4 of the design's."""
    d = CD.Diode(CD.D1N4007, 300.15)
    C, RL, Rs = 470e-6, 1000.0, 1.0

    def stamp_current(v):
        """The static current of the stamp at a total voltage v: the internal node's equation solved by bisection."""
        lo, hi = -50.0, v
        for _ in range(300):
            vj = 0.5 * (lo + hi)
            r = d.evaluate([v, 0.0, vj])[0][2]
            lo, hi = (vj, hi) if r < 0 else (lo, vj)
        return (v - 0.5 * (lo + hi)) / d.model.RS
    for v in (0.5, 0.8, 1.0, 2.0):
        assert stamp_current(v) == pytest.approx(d.current(v), rel=1e-9)
    # the source's 1 Ω in series: the same law with RS + 1 Ω
    dd = CD.Diode(CD.DiodeModel(**{**CD.D1N4007.__dict__, "RS": CD.D1N4007.RS + Rs}), 300.15)

    def rhs(t, y):
        vs = 9.0 * math.sqrt(2) * math.sin(2 * math.pi * 50.0 * t)
        return [(dd.current(vs - y[0]) - y[0] / RL) / C]
    sol = solve_ivp(rhs, (0, 2.0), [0.0], method="LSODA", rtol=1e-8, atol=1e-10, max_step=2e-5, dense_output=True)
    t = np.linspace(1.8, 2.0, 40001)
    v = sol.sol(t)[0]
    assert v.mean() == pytest.approx(11.6483, rel=1e-4)
    assert v.max() - v.min() == pytest.approx(0.45328, rel=1e-3)


def test_reverse_recovery_charge_control():
    """The charge-control recovery: Q_rr reproduces the value TT was fitted to; t_rr, I_rrm = (di/dt)·t_rr against the
    closed form Q_rr = (di/dt) t_rr²/2; and the 1N4007's TT gives the stored charge TT·I_F."""
    d = CD.Diode()
    r = d.recovery(1.0, 50e6)
    assert r["Qrr"] == pytest.approx(50e6 * r["trr"] ** 2 / 2, rel=1e-12)
    assert r["Irrm"] == pytest.approx(50e6 * r["trr"], rel=1e-12)
    # the stored charge at the zero crossing: q(t0) from the closed form equals the recovered charge
    tt, t0 = d.model.TT, r["t0"]
    q0 = tt * tt * 50e6 * (1 - math.exp(-t0 / tt))
    # after t0 the charge obeys dq/dt = −a(t − t0) − q/TT: integrate independently
    sol = solve_ivp(lambda t, y: [-50e6 * (t - t0) - y[0] / tt], (t0, r["t1"]), [q0], rtol=1e-12, atol=1e-18)
    assert sol.y[0, -1] == pytest.approx(0.0, abs=1e-12 * q0)


# ------------------------------------------------------------------------------------------------- the filament
def test_filament_geometry_satisfies_both_conditions():
    for V, P, Top in ((3.5, 0.91, 2500.0), (3.5, 0.91, 2700.0), (12.0, 5.0, 2700.0)):
        f = CD.Filament.from_rating(V, P, Top)
        assert f.resistance(Top) == pytest.approx(V * V / P, rel=1e-12)
        assert f.radiated_power(Top) == pytest.approx(P, rel=1e-12)
        assert f.steady_temperature(V) == pytest.approx(Top, rel=1e-10)
        # the cold resistance inverts to the same operating temperature
        assert CD.Filament.operating_temperature(V, P, f.resistance(293.15)) == pytest.approx(Top, rel=1e-10)


def test_school_lamp_numbers_and_the_expansion_correction():
    """МН 3,5-0,26 at the assumed 2500 K. The design's evidence used ρ(T) with the room-temperature dimensions
    (d 30.39 µm, l 12.97 mm, R_cold 0.9490 Ω, ratio 14.19, inrush 3.688 A); with the resistance referred to the
    room-temperature dimensions (ρ/(l/l₀), the quantity Cezairliyan and Desai tabulate) the numbers become d 30.27 µm,
    l 13.02 mm, R_cold 0.9609 Ω, ratio 14.01, inrush 3.643 A [error in earlier: 1.3 % in the ratio]."""
    f = CD.lamp("mn_3_5_0_26")
    s = f.describe()
    assert s["d"] == pytest.approx(30.27e-6, rel=1e-3) and s["l"] == pytest.approx(13.02e-3, rel=1e-3)
    assert s["R_cold"] == pytest.approx(0.9609, rel=1e-3) and s["ratio"] == pytest.approx(14.01, rel=1e-3)
    assert s["inrush"] == pytest.approx(3.643, rel=1e-3)
    # the design's numbers come back without the expansion: R = ρ_true·k with the same rating
    rho_true_ratio = D.tungsten_resistivity(2500.0) / D.tungsten_resistivity(293.15)
    assert rho_true_ratio == pytest.approx(14.19, rel=2e-3)
    # the static I(U): 1.0 V → T and R (design §3.2 way 1: 1572 K, 7.637 Ω without the expansion)
    T1 = f.steady_temperature(1.0)
    assert 1500.0 < T1 < 1650.0
    assert f.steady_temperature(12.0) == D.TUNGSTEN["T_melt"]


def _independent_lamp(f, U, t_end, events=None):
    """m c_p(T) dT/dt = U²/R(T) − P_rad(T) in the explicit form (c_p, R, P from the data functions directly)."""
    def rhs(t, y):
        T = min(max(y[0], 293.15), 3695.0)
        return [(U * U / (D.tungsten_resistivity_room_dims(T) * f.k_geo)
                 - D.tungsten_emittance_total(T) * 5.670374419e-8 * f.area * (T ** 4 - f.Ta ** 4))
                / (f.mass * D.tungsten_cp(T))]
    return solve_ivp(rhs, (0, t_end), [293.15], method="Radau", rtol=1e-11, atol=1e-8, dense_output=True,
                     events=events)


def test_filament_warm_up_stamp_against_an_independent_integration():
    """The device's own equations (the enthalpy as the state's charge: d/dt H(T) + P_rad − v i = 0) integrated by
    BDF against the explicit form m c_p dT/dt in Radau: T(t) within 1e-6; the current within 10 % of rated after
    ~41 ms (the design: 41.4 ms without the expansion)."""
    f = CD.lamp("mn_3_5_0_26")
    U = 3.5

    def rhs(t, y):
        fv, qv, jf, jq = f.evaluate([U, 0.0, y[0]])
        return [-fv[2] / jq[2, 2]]
    a = solve_ivp(rhs, (0, 0.2), [293.15], method="BDF", rtol=1e-11, atol=1e-8, dense_output=True)
    b = _independent_lamp(f, U, 0.2)
    ts = np.linspace(0, 0.2, 2001)
    assert np.max(np.abs(a.sol(ts)[0] / b.sol(ts)[0] - 1)) < 1e-6
    i = U / f.resistance(np.minimum(b.sol(ts)[0], 3695.0))
    t10 = ts[np.argmax(i <= 1.1 * 0.26)]
    assert 0.030 < t10 < 0.050
    assert i[0] == pytest.approx(U / f.resistance(293.15), rel=1e-12)


def test_filament_burns_out_at_12_volts():
    """12 V on the 3.5 V lamp: the melting point after ~14 ms (design: 13.91 ms with c_p held at its 3400 K value;
    here Tolias's recommended c_p above 3080 K); the event is located against the independent integration."""
    f = CD.lamp("mn_3_5_0_26")

    def melt(t, y):
        return y[0] - 3695.0
    melt.terminal = True
    b = _independent_lamp(f, 12.0, 0.1, events=melt)
    t_melt = b.t_events[0][0]
    assert 0.012 < t_melt < 0.016

    def rhs(t, y):
        fv, qv, jf, jq = f.evaluate([12.0, 0.0, y[0]])
        return [-fv[2] / jq[2, 2]]

    def melt2(t, y):
        return f.event_values([12.0, 0.0, y[0]])["burnt"]
    melt2.terminal = True
    a = solve_ivp(rhs, (0, 0.1), [293.15], method="BDF", rtol=1e-11, atol=1e-8, events=melt2)
    assert a.t_events[0][0] == pytest.approx(t_melt, rel=1e-6)
    f.on_event("burnt")
    fv = f.evaluate([12.0, 0.0, 3000.0])[0]
    assert abs(fv[0]) < 1e-10 and f.event_values([0, 0, 0]) == {}


def test_filament_stamp_jacobians():
    f = CD.lamp("lamp_12v_5w")
    for x in ((12.0, 0.0, 2600.0), (3.0, 1.0, 900.0), (0.5, 0.0, 300.0)):
        _check_jacobians(f, x, rtol=1e-5, h=1e-6)


def test_filament_life_bound_by_evaporation():
    """The life estimate against a hand integration of the uniform thinning at a held temperature (the mass ρπd²l/4
    losing Γ̄·πdl per second, stepped with the diameter itself: the closed form d₀ − 2Γ̄t/ρ to 10⁻⁴); the same life in
    the hot dimensions (d_T = λd₀, ρ_T = ρ₀/λ³, the rate per actual area: review R-E4c T2, so that dropping the
    expansion's λ² is caught); proportional to the fraction f; over a period's samples the mean rate, which exceeds the
    rate at the mean temperature (the ripple shortens the life), and the trapezoid rule over (t, T) the same for equally
    spaced samples; near the rating the empirical lamp-life law life ∝ V⁻ⁿ (n = 12–16 in the literature): the
    evaporation alone gives n ≈ 15 for LD's 2.5 V 0.25 W bulb sized at 2500 K, asserted within 12–18 (it moves to 16.5 at
    2300 K and 14 at 2700 K, review R-E4c P4); at the rating 439 h (a regression pin: it follows the assumed 2500 K, not
    a measured life); inputs refused."""
    f = CD.Filament.from_rating(2.5, 0.25, 2500.0)
    T0 = 3200.0
    G = f.evaporation_rate(T0)
    rho = D.TUNGSTEN["density"]
    d, t, dt = f.d, 0.0, f.life_bound([T0]) / 20000.0
    while d > 0.9 * f.d:
        m = rho * math.pi * d * d * f.l / 4 - G * math.pi * d * f.l * dt
        d, t = math.sqrt(4 * m / (rho * math.pi * f.l)), t + dt
    assert t == pytest.approx(f.life_bound([T0], 0.10), rel=1e-4)
    lam = D.tungsten_length_ratio(T0)
    hot = 0.10 * (lam * f.d) * (rho / lam ** 3) / (2.0 * D.tungsten_evaporation_rate(T0))
    assert f.life_bound([T0]) == pytest.approx(hot, rel=1e-12)
    assert f.life_bound([T0], 0.20) == pytest.approx(2 * f.life_bound([T0], 0.10), rel=1e-12)
    assert f.life_bound([T0], 0.05) == pytest.approx(0.5 * f.life_bound([T0], 0.10), rel=1e-12)
    ph = np.linspace(0, 2 * np.pi, 401)
    ripple = T0 + 200.0 * np.sin(ph)
    assert f.life_bound(ripple[:-1]) < f.life_bound([float(np.mean(ripple[:-1]))])
    assert f.life_bound(ripple, t=ph / (2 * np.pi * 50)) == pytest.approx(f.life_bound(ripple[:-1]), rel=1e-6)
    L0 = f.life_at_rating()
    assert L0 / 3600 == pytest.approx(439.0, rel=2e-3)
    for k in (1.02, 1.05, 1.10):
        n = -math.log(f.life_bound([f.steady_temperature(2.5 * k)]) / L0) / math.log(k)
        assert 12.0 <= n <= 18.0, (k, n)
    assert f.life_ratio([f.steady_temperature(2.5)]) == pytest.approx(1.0, rel=1e-12)
    assert f.life_bound([300.0]) > 1e100
    for bad in (dict(T_samples=[T0], f=0.6), dict(T_samples=["3000"]), dict(T_samples=[[T0, T0]]),
                dict(T_samples=[]), dict(T_samples=[T0, T0], t=[0.0])):
        with pytest.raises(ValueError):
            f.life_bound(**bad)
    f.on_event("burnt")
    with pytest.raises(ValueError):
        f.life_bound([T0])


def test_filament_light_against_planck_integration():
    """The visible power: Planck × ε(650 nm) × A₀ on the 5 nm grid (Simpson) against a 0.5 nm integration (1e-5);
    the luminous efficacy of a black body at 2856 K (CIE illuminant A's temperature) about 15 lm/W in the visible
    share (a sanity bound: 13–17 lm/W of total radiation)."""
    f = CD.lamp("mn_3_5_0_26")
    for T in (1800.0, 2500.0, 3000.0):
        vis = f.light(T)["visible_W"]
        ref = CD.planck_exitance_band(T, 380e-9, 780e-9, 801) * D.tungsten_emittance_650(T) * f.area
        assert vis == pytest.approx(ref, rel=1e-5)
    T = 2856.0
    lm = f.light(T)["lumens"] / D.tungsten_emittance_650(T)
    total = 5.670374419e-8 * T ** 4 * f.area
    assert 13.0 < lm / total < 17.0
    # V(λ): the 1931 observer's ȳ as NBS Monograph 104 prints it (a public-domain source, not the CC BY-SA CIE file):
    # 81 values whose sum is the printed column total, ȳ(555 nm) printed 1.0002
    v = CD.V_LAMBDA_380_780_5NM
    assert len(v) == 81 and v[35] == 1.0002 and v[0] == 0.0 and v[-1] == 0.0
    assert round(sum(v), 4) == 21.3714


# ------------------------------------------------------------------------------------------------- the MOSFETs
@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_mosfet_output_charge_holds_the_printed_integrals(key):
    """Q_oss(400 V) = Co(tr)·400 V and E_oss(400 V) as printed (1e-12, by construction); the adjustment factors stay
    within 7 % of 1 and C_oss(400 V) within 5 % of the printed value (a check, not fitted)."""
    m = CD.DEVICES[key]["make"]()
    p = m.data.printed
    assert m.qoss(400.0) == pytest.approx(p["Co_tr"] * 400.0, rel=1e-12)
    assert m.eoss(400.0) == pytest.approx(p["Eoss_400"], rel=1e-12)
    assert abs(m.s_low - 1) < 0.07 and abs(m.s_high - 1) < 0.07
    assert m.coss.C(400.0) == pytest.approx(p["Coss_400"], rel=0.05)
    # Co(er) from E_oss: ½ Co(er) V² against the printed E_oss (the sheet's own rounding: 33 pF ↔ 2.64 µJ)
    assert 0.5 * p["Co_er"] * 400.0 ** 2 == pytest.approx(p["Eoss_400"], rel=0.02)


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_the_sheets_own_curves_agree(key):
    """The digitised C_oss integrated (exactly, piecewise exponential) against the sheet's E_oss diagram (within 4 %
    at 100–400 V) and against the printed Co(tr) and E_oss (within 6 %): the two diagrams and the table are one
    measurement read three ways."""
    cv = CD.MOSFETS[key].curves
    coss = CD.PiecewiseExpCapacitance([v for v, _ in cv["coss"]], [c * 1e-12 for _, c in cv["coss"]])
    ev, ee = (np.array(v) for v in zip(*cv["eoss"]))
    for V in (100.0, 200.0, 300.0, 400.0):
        assert coss.energy(V) * 1e6 == pytest.approx(np.interp(V, ev, ee), rel=0.04)
    p = CD.MOSFETS[key].printed
    assert coss.charge(400.0) == pytest.approx(p["Co_tr"] * 400.0, rel=0.06)
    assert coss.energy(400.0) == pytest.approx(p["Eoss_400"], rel=0.06)


def test_piecewise_exponential_charge_and_energy_against_quadrature():
    cv = CD.MOSFETS["ipp60r180p7"].curves
    c = CD.PiecewiseExpCapacitance([v for v, _ in cv["coss"]], [x * 1e-12 for _, x in cv["coss"]])
    knots = list(c.v)
    for V in (0.05, 3.0, 22.0, 23.979, 60.0, 400.0, 520.0):
        pts = [k for k in knots if 0 < k < V]
        q = quad(c.C, 0, V, points=pts or None, limit=500, epsabs=0, epsrel=1e-13)[0]
        e = quad(lambda u: u * c.C(u), 0, V, points=pts or None, limit=500, epsabs=0, epsrel=1e-13)[0]
        assert c.charge(V) == pytest.approx(q, rel=1e-10)
        assert c.energy(V) == pytest.approx(e, rel=1e-10)
    # [error in earlier] (EX3 u45 E5): NaN (a diverged Newton iterate) indexed past the table (IndexError); now NaN,
    # which the solver takes as non-convergence
    assert math.isnan(c.charge(math.nan)) and math.isnan(c.energy(math.nan))


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_body_diode_against_the_forward_curve(key):
    """The SPICE fit against Diagram 11 at 25 °C (within 1 mV: P7's curve is met to its drawing), the printed V_SD
    (typical, within 8 %), and SPICE's default temperature law with the fitted RS coefficient TRS1 against the 125 °C
    curve (within 2 mV)."""
    m = CD.DEVICES[key]["make"]()
    cv, p = m.data.curves, m.data.printed
    d25 = CD.Diode(m.body.model, 298.15)
    for v, i in cv["diode_25C"]:
        assert d25.forward_voltage(i) == pytest.approx(v, abs=1e-3)
    assert d25.forward_voltage(p["Vsd_IF"]) == pytest.approx(p["Vsd"], rel=0.08)
    d125 = CD.Diode(m.body.model, 398.15)
    for v, i in cv["diode_125C"]:
        assert d125.forward_voltage(i) == pytest.approx(v, abs=2e-3)


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_body_diode_recovery_against_the_sheet(key):
    """TT is fitted to the printed Q_rr at (I_F, di/dt); the predicted t_rr and I_rrm come within 15 % of the
    printed typical values (P7: 161 ns and 16.1 A against 175 ns and 15 A; CFD7: 76 ns and 7.6 A against 77 ns and
    6.8 A)."""
    m = CD.DEVICES[key]["make"]()
    p = m.data.printed
    d = CD.Diode(m.body.model, 298.15)
    r = d.recovery(p["Qrr_IF"], p["Qrr_didt"])
    assert r["Qrr"] == pytest.approx(p["Qrr"], rel=1e-9)
    assert r["trr"] == pytest.approx(p["trr"], rel=0.15)
    assert r["Irrm"] == pytest.approx(p["Irrm"], rel=0.15)


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_channel_reproduces_the_transfer_curve_and_the_on_resistance(key):
    """At V_DS = 20 V the channel gives the transfer characteristic it was built from (1e-6 where I > 0.5 A); at a
    small V_DS and V_GS = 10 V its resistance is the printed typical R_DS(on) (within 1 %)."""
    m = CD.DEVICES[key]["make"]()
    for vgs, i in m.data.curves["transfer_25C"]:
        if i > 0.5 and 0.0 < vgs <= 12.0:
            ref = float(np.interp(vgs, *zip(*m.data.curves["transfer_25C"])))
            assert m.channel(vgs, 20.0)[0] == pytest.approx(ref, rel=1e-6, abs=1e-6)
    i = m.channel(10.0, 0.1)[0]
    assert 0.1 / i == pytest.approx(m.data.printed["Rds_on_25"], rel=0.01)
    hot = CD.DEVICES[key]["make"](150.0)
    assert 0.1 / hot.channel(10.0, 0.1)[0] == pytest.approx(m.data.printed["Rds_on_150"], rel=0.01)


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_gate_charge_against_the_sheet(key):
    """The quasi-static gate charge of the sheet's test (V_DD 400 V, its I_D) from C_gs, the C_rss charge and the
    channel with its on-conductance fitted to the output characteristics. Against the sheet: the plateau within 3 %,
    Q_gs within 10 % of the printed value and within 2 % of the sheet's own curve (Diagram 10: 5.49 and 4.59 nC), Q_gd
    within 10 % of the printed value (P7 7.4 nC against 8, CFD7 4.9 against 5) [error in earlier: 5.5 and 3.0 nC with
    the square-law conductance, whose soft knee ended the plateau at V_DS ≈ 3–4 V], Q_g within 12 % (23.7 against 25,
    16.2 against 18)."""
    m = CD.DEVICES[key]["make"]()
    p = m.data.printed
    g = m.gate_charge(p["Qg_VDD"], p["Qg_ID"])
    assert g["V_plateau"] == pytest.approx(p["Vplateau"], rel=0.03)
    assert g["Q_gs"] == pytest.approx(p["Qgs"], rel=0.10)
    q, v = (np.array(a) for a in zip(*m.data.curves["gatecharge_400V"]))
    k0 = int(np.argmax(v >= p["Vplateau"] - 0.05))
    assert g["Q_gs"] * 1e9 == pytest.approx(np.interp(p["Vplateau"] - 0.05, v[:k0 + 1], q[:k0 + 1]), rel=0.02)
    assert g["Q_gd"] == pytest.approx(p["Qgd"], rel=0.10)
    assert g["Q_g"] == pytest.approx(p["Qg"], rel=0.12)
    assert np.all(np.diff(g["q"]) >= -1e-21)


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_channel_against_the_output_characteristics(key):
    """Diagram 5 (25 °C): the model's I_D(V_DS) at each fitted V_GS (≤ 6 V) within 3 % of the curve's saturation
    current r.m.s., every drawn curve up to 6 V carrying ≥ 1 A within 8 % of its saturation current at every drawn
    point (the threshold curves below 1 A within 50 mA); the
    fitted conductances are 4.9–5.5 S (P7) and 3.9–4.0 S (CFD7), near 1/R_DS(on), where the square law gave 1.8–4.2 and
    1.1–1.8 S."""
    m = CD.DEVICES[key]["make"]()
    out = m.data.curves["output_25C"]
    fitted = dict(m.G_fits)
    for vg, pts in out.items():
        if vg > 6.0:
            continue
        pts = np.asarray(pts)
        isat = float(np.interp(19.9, pts[:, 0], pts[:, 1]))
        model = np.array([m.channel(vg, vd)[0] for vd in pts[:, 0]])
        dev = np.abs(model - pts[:, 1]) / isat
        if vg in fitted:
            assert math.sqrt(np.mean(dev ** 2)) < 0.03
        if isat >= 1.0:                       # the sub-ampere curves at threshold (4.5, 5 V of the CFD7) are the
            assert np.max(dev) < 0.08         # transfer curve's tail: compared in absolute terms below
        else:
            assert np.max(np.abs(model - pts[:, 1])) < 0.05
    assert all(0.65 < g * m.data.printed["Rds_on_25"] < 1.0 for g in fitted.values())   # 0.7–0.95 of 1/R_DS(on)


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_mosfet_stamp_jacobians_and_conservation(key):
    m = CD.DEVICES[key]["make"]()
    for x in ((400.0, 0.0, 0.0, 0.0, 0.0), (0.5, 10.0, 0.0, 10.0, 0.0), (-0.3, 0.0, 0.0, 0.0, -0.2),
              (30.0, 5.5, 0.0, 5.5, 0.0), (22.0, 0.0, 0.0, 0.0, 0.0)):
        _check_jacobians(m, x, rtol=2e-5, h=1e-6)
        f, q, _, _ = m.evaluate(x)
        assert abs(f.sum()) <= 1e-12 * max(1.0, np.max(np.abs(f))) and abs(q.sum()) <= 1e-12 * max(1e-12, np.max(np.abs(q)))


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_half_bridge_transition_at_constant_current(key):
    """Two equal MOSFETs of a leg, a constant current I swinging the midpoint from 0 to 400 V: dv/dt = I/(C_oss(v) +
    C_oss(400 − v)) integrated (Radau) gives t = 2 Co(tr)·400 V/I (the definition of Co(tr)) to 1e-4."""
    m = CD.DEVICES[key]["make"]()
    I = 2.0
    ev = lambda t, y: y[0] - 400.0  # noqa: E731
    ev.terminal = True
    sol = solve_ivp(lambda t, y: [I / (m.coss.C(max(y[0], 0)) + m.coss.C(max(400.0 - y[0], 0)))], (0, 1e-5), [0.0],
                    method="Radau", rtol=1e-10, atol=1e-9, events=ev, max_step=2e-9)
    t = sol.t_events[0][0]
    assert t == pytest.approx(2 * m.data.printed["Co_tr"] * 400.0 / I, rel=1e-4)


@pytest.mark.parametrize("key", ["ipp60r180p7", "ipa60r280cfd7"])
def test_zvs_energy_balance(key):
    """A leg's ZVS transition driven by an inductor L held at the rail being left (its voltage v_L = −v_mid while the
    midpoint rises): ½ L I₀² − ½ L I_end² = Q_oss(V)·V (the design §2.9: the energy the inductor gives is charge ×
    the rail, not 2 E_oss); integrated (Radau) to 1e-6 relative to Q_oss·V."""
    m = CD.DEVICES[key]["make"]()
    L, V = 25.3e-6, 400.0
    I0 = 3.0

    def rhs(t, y):
        v, i = y
        return [i / (m.coss.C(min(max(v, 0), 600)) + m.coss.C(min(max(V - v, 0), 600))), -v / L]
    ev = lambda t, y: y[0] - V  # noqa: E731
    ev.terminal = True
    sol = solve_ivp(rhs, (0, 1e-5), [0.0, I0], method="Radau", rtol=1e-11, atol=[1e-9, 1e-12], events=ev,
                    max_step=1e-9)
    i_end = sol.y_events[0][0][1]
    lhs = 0.5 * L * (I0 ** 2 - i_end ** 2)
    assert lhs == pytest.approx(m.qoss(V) * V, rel=1e-6)
    # the wrong estimate (2 E_oss, a linear C_oss) is about ten times smaller
    assert 9.0 < m.qoss(V) * V / (2 * m.eoss(V)) < 10.5


# ------------------------------------------------------------------------------------------------- cores and transformers
def test_steinmetz_fit_and_igse_closed_forms():
    """k, α, β fitted to N87's four printed points (residuals within 5 %); the iGSE for a sinusoid equals the
    Steinmetz law (the definition of k_i), and for a triangular flux of duty D its closed form k_i ΔB^β f^α
    (D^{1−α} + (1 − D)^{1−α})."""
    k, a, b, res = CD.N87_STEINMETZ
    assert np.max(np.abs(res)) < 0.05 and 1.2 < a < 1.5 and 1.8 < b < 2.2
    f, Bp = 100e3, 0.1
    t = np.linspace(0, 1 / f, 200001)
    pv = CD.igse_loss_density(t, Bp * np.sin(2 * np.pi * f * t), k, a, b)
    assert pv == pytest.approx(k * f ** a * Bp ** b, rel=1e-6)
    ki = CD.igse_ki(k, a, b)
    for D_ in (0.5, 0.2, 0.8):
        tt = np.array([0, D_ / f, 1 / f])
        BB = np.array([-Bp, Bp, -Bp])
        ref = ki * (2 * Bp) ** b * f ** a * (D_ ** (1 - a) + (1 - D_) ** (1 - a))
        assert CD.igse_loss_density(tt, BB, k, a, b) == pytest.approx(ref, rel=1e-12)
    # the k_i integral against quadrature
    integ = quad(lambda th: abs(math.cos(th)) ** a, 0, 2 * math.pi, limit=200, epsrel=1e-13)[0]
    assert ki == pytest.approx(k / ((2 * math.pi) ** (a - 1) * integ * 2 ** (b - a)), rel=1e-10)


def test_steinmetz_single_law_and_the_local_parameters():
    """The single law through the four printed points misses the sheet's P_V(f) curves by up to a factor 3.7
    (stated); the local parameters reproduce the curves at their own points (1e-9), the four printed points within
    6 %, and a sinusoid's iGSE with them equals the local P_V (the definition of k_i)."""
    k, a, b, _ = CD.N87_STEINMETZ
    worst = max(abs(k * (fk * 1e3) ** a * (B * 1e-3) ** b / (p * 1e3) - 1)
                for B in (50, 100, 200) for fk, p in D.N87_PV_F[(B, 100)] if 25.0 <= fk <= 500.0)
    assert 2.0 < worst < 3.0
    for B in (50, 100, 200):
        for fk, p in D.N87_PV_F[(B, 100)][1:-1]:
            assert CD.n87_steinmetz_local(fk * 1e3, B * 1e-3)["P_V"] == pytest.approx(p * 1e3, rel=1e-9)
    for f, Bh, _, p in D.N87["PV_points"]:
        assert CD.n87_steinmetz_local(f, Bh)["P_V"] == pytest.approx(p, rel=0.06)
    loc = CD.n87_steinmetz_local(100e3, 0.15)
    assert not loc["extrapolated"] and 2.0 < loc["beta"] < 3.2 and 1.0 < loc["alpha"] < 1.8
    t = np.linspace(0, 1e-5, 100001)
    pv = CD.igse_loss_density(t, 0.15 * np.sin(2 * np.pi * 1e5 * t), loc["k"], loc["alpha"], loc["beta"])
    assert pv == pytest.approx(loc["P_V"], rel=1e-6)


def test_temperature_factor():
    assert CD.n87_temperature_factor(100.0, 0.2) == pytest.approx(1.0, rel=1e-12)
    Tg = np.array(D.N87_PV_T_GRID_C)
    assert CD.n87_temperature_factor(25.0, 0.2) == pytest.approx(
        D.N87_PV_T_100KHZ[200][0] / np.interp(100.0, Tg, D.N87_PV_T_100KHZ[200]), rel=1e-12)
    with pytest.raises(ValueError) as e:
        CD.n87_temperature_factor(130.0, 0.1)
    assert code_of(e.value) == "data.out_of_range"


def test_ferrite_core_inductance_factors():
    """The ungapped set has its printed A_L (2700 nH) by construction; the gapped sets of the table (0.2–2 mm) from
    TDK's relation A_L = K1 s^K2 within 3 % of the tabulated values; the curve's initial permeability is the large-
    signal mean slope (≈ 5400), the residual gap of the set 0.04 mm."""
    c = CD.FerriteCore()
    assert c.AL() == pytest.approx(2700e-9, rel=1e-12)
    assert 4000 < c.mu_c < 7000 and 0.02e-3 < c.g_res < 0.06e-3
    for g, al in CD.ETD39_20_13.gapped:
        assert CD.FerriteCore(gap=g).AL() == pytest.approx(al, rel=0.03)
    with pytest.raises(ValueError) as e:
        CD.FerriteCore(gap=0.05e-3)
    assert code_of(e.value) == "device.bad_parameter"


def test_core_magnetisation_is_odd_monotone_and_saturates():
    for T in (25.0, 60.0, 100.0):
        c = CD.FerriteCore(T_C=T)
        B = np.linspace(-0.6, 0.6, 1201)
        H, dH = c.H_of_B(B)
        assert np.all(np.diff(H) > 0) and np.all(dH > 0)
        assert np.allclose(H, -H[::-1], rtol=0, atol=1e-9 * np.max(np.abs(H)))
        # beyond the drawn curve the polarisation is held: dH/dB = 1/µ0
        assert c.H_of_B(0.55)[1] == pytest.approx(1 / CD.MU0, rel=1e-12)
        F, dF = c.mmf(1e-5)
        h = 1e-12
        assert dF == pytest.approx((c.mmf(1e-5 + h)[0] - c.mmf(1e-5 - h)[0]) / (2 * h), rel=1e-5)


def _small_signal_impedance(tr, w, shorted_secondaries):
    """Z seen at winding 1 at angular frequency w (the device's linear stamp at x = 0: (G + jωC) solved)."""
    W = len(tr.N)
    x = np.zeros(tr.size)
    f, q, jf, jq = tr.evaluate(x)
    Y = jf + 1j * w * jq
    n = tr.size
    # unknowns: terminal voltages (2W), currents, phi; impose v_a1 = 1, v_b1 = 0, secondaries' terminals 0 (shorted) or
    # their currents 0 (open)
    rows, rhs = [], []
    for r in range(2 * W, n):               # the device's own equations
        rows.append(Y[r]); rhs.append(0.0)
    e = np.zeros(n); e[0] = 1; rows.append(e); rhs.append(1.0)
    e = np.zeros(n); e[1] = 1; rows.append(e); rhs.append(0.0)
    for k in range(1, W):
        e = np.zeros(n); e[2 * k + 1] = 1; rows.append(e); rhs.append(0.0)
        e = np.zeros(n)
        if shorted_secondaries:
            e[2 * k] = 1
        else:
            e[2 * W + k] = 1
        rows.append(e); rhs.append(0.0)
    sol = np.linalg.solve(np.array(rows), np.array(rhs, complex))
    return 1.0 / sol[2 * W]


def test_an201709_module_open_and_short_circuit_inductances():
    """The module's own test (100 kHz, terminals 2–10): open secondaries give L_m = 2.1 mH, shorted secondaries the
    leakage 4.3 µH (with the windings' resistances: Im Z/ω to 1e-9)."""
    tr = CD.an201709_transformer()
    w = 2 * math.pi * 100e3
    Zo = _small_signal_impedance(tr, w, False)
    Zs = _small_signal_impedance(tr, w, True)
    assert Zo.imag / w == pytest.approx(2.1e-3, rel=1e-9)
    assert Zs.imag / w == pytest.approx(4.3e-6, rel=1e-3)        # the shorted halves' 0.3 mΩ reflected (n² = 484)
    assert Zo.real == pytest.approx(0.280, rel=1e-9)


def test_transformer_turns_ratio_and_stamp():
    tr = CD.an201709_transformer()
    x = np.array([0.3, -0.1, 0.02, 0.0, -0.01, 0.0, 0.5, -3.0, 2.0, 1e-6])
    _check_jacobians(tr, x, rtol=1e-9, h=1e-6)
    t2 = CD.etd39_transformer()
    x2 = np.array([10.0, 0.0, 0.5, 0.0, 0.2, -1.0, 3e-5])
    _check_jacobians(t2, x2, rtol=1e-5, h=1e-9)
    # open-circuit voltage ratio: with i2 = 0 the induced voltages are N_k dΦ/dt
    f, q, jf, jq = t2.evaluate(np.zeros(t2.size))
    assert jq[4, 6] / jq[5, 6] == pytest.approx(44 / 2, rel=1e-15)


def test_etd39_transformer_flux_and_saturation():
    """400 V square wave at 100 kHz on 44 turns: the flux swings by the volt-seconds, B̂ = V/(4 f N A_e) = 0.182 T
    (the windings' resistance small); at 50 Hz the core leaves its curve (the event ``saturation``) within the first
    half period."""
    tr = CD.etd39_transformer()
    sh = CD.ETD39_20_13
    f = 100e3

    def vsrc(t):
        return 400.0 if (t * f) % 1.0 < 0.5 else -400.0

    def rhs(t, y):                        # secondary open: v1 = R1 i1 + N1 dΦ/dt, F(Φ) = N1 i1
        phi = y[0]
        F, _ = tr.mmf(phi)
        i1 = F / tr.N[0]
        return [(vsrc(t) - tr.R[0] * i1) / tr.N[0]]
    Bpk = 400.0 / (4 * f * 44 * sh.Ae)
    y0 = [-Bpk * sh.Ae]
    sol = solve_ivp(rhs, (0, 1 / f), y0, method="Radau", rtol=1e-10, atol=1e-14, max_step=1e-8)
    B = sol.y[0] / sh.Ae
    assert B.max() == pytest.approx(Bpk, rel=2e-3)
    assert Bpk == pytest.approx(0.1818, rel=1e-3)
    # the loss of that waveform by the iGSE (25 °C), of the order of the sheet's set loss at 200 mT, 100 kHz, 100 °C
    # (< 6.00 W; typical 375 kW/m³ × 11 500 mm³ = 4.3 W): a triangular flux of 182 mT at 25 °C
    t_loss = tr.core_loss(sol.t, sol.y[0])
    assert 2.0 < t_loss < 12.0
    # 50 Hz: the volt-seconds of a half period would need B = 400/(4·50·44·Ae) ≈ 364 T
    ev = tr.event_values([0, 0, 0, 0, 0, 0, 0.6 * sh.Ae])
    assert ev["saturation"] > 0


def test_devices_catalogue_texts_and_refusals():
    for key, e in CD.DEVICES.items():
        assert is_t(e["title"]) and is_t(e["values"]) and e["basis"]
    with pytest.raises(ValueError) as e:
        CD.lamp("no_such_lamp")
    assert code_of(e.value) == "device.bad_parameter"
    with pytest.raises(ValueError) as e:
        CD.Filament.from_rating(3.5, 0.91, 4000.0)
    assert code_of(e.value) == "device.bad_parameter"
    c = CD.electrolytic("UPW1V471MPD", 100.0)
    assert c["C"] == 470e-6 and c["esr"] == pytest.approx(0.12 / (2 * math.pi * 120 * 470e-6), rel=1e-12)
    assert CD.electrolytic("UPW1V471MPD", 1e5)["esr"] == pytest.approx(0.052, rel=1e-12)
    assert c["r_leak"] == pytest.approx(35.0 / 493.5e-6, rel=1e-12)
    f1 = CD.film("MKS2C031001A00", 1e3)
    assert f1["esr_ac"] == pytest.approx(8e-3 / (2 * math.pi * 1e3 * 0.1e-6), rel=1e-12)
    assert CD.film("MKS2C031001A00", 1e5)["tan_delta"] == pytest.approx(30e-3, rel=1e-12)
    assert CD.film("MKS2C041001F00", 1e4)["tan_delta"] == pytest.approx(15e-3, rel=1e-12)
    assert CD.film("MKS2C031001A00", 3162.2776601683795)["tan_delta"] == pytest.approx(math.sqrt(8e-3 * 15e-3),
                                                                                         rel=1e-12)
    # [error in earlier] (EX3 s32): the loss was returned as a series resistance «esr» for any use, f asked even for C
    # and the insulation resistance, tan δ held below 1 kHz and beyond the last printed frequency
    f0 = CD.film("MKS2C041001F00")
    assert f0["r_leak"] == pytest.approx(1.25e9, rel=1e-12) and f0["C"] == 1e-6 and "esr" not in f0
    assert "esr_ac" not in f0 and f0["tan_delta_table"] == {1e3: 8e-3, 1e4: 15e-3}
    for part, f in (("MKS2C041001F00", 1e5), ("MKS2C031001A00", 100.0)):
        with pytest.raises(ValueError) as e:
            CD.film(part, f)
        assert code_of(e.value) == "device.bad_parameter"
    # the leakage column is the sheet's 0.03·C·V µA
    for part, (C, V, *_rest) in CD.UPW_PARTS.items():
        assert CD.UPW_PARTS[part][4] == pytest.approx(0.03 * C * 1e6 * V * 1e-6, rel=1e-9)


@pytest.mark.parametrize("part, R_load", [("UPW1J470MPD", 1000.0), ("UPW1V471MPD", 100.0)])
def test_dc_of_a_bridge_on_a_floating_supply(part, R_load):
    """[error in earlier] (EX3 s32) The laboratory supply (E3610A, 9 V) floating but for the probes and meters, a
    1N4007 bridge, an electrolytic capacitor (ESR, leakage), a load, two P2220 probes to the ground and two 87V
    voltmeters: ``Circuit.dc()`` returned node voltages of ~1e11 V without refusing (Newton's step test passed where
    the nodes were unbalanced at the order of their currents). Now Kirchhoff's law is checked at the solution and the
    homotopy finds the operating point: against the same nodal equations solved independently (each diode's static
    law by Lambert's W, scipy's fsolve), to 1e-7 V."""
    from scipy.optimize import fsolve
    from lfphys.theories.approx import circuits as K
    from lfphys.theories.models import instruments_electric as M
    d = CD.Diode(CD.D1N4007, 300.15)
    sup = M.LabSupply("agilent_e3610a", "15V")
    cap = CD.electrolytic(part, 100.0)
    scope, mm = M.Oscilloscope("tek_tds2002b", "tek_p2220"), M.Multimeter("fluke_87v")
    parts = sup.elements("PS", "a", "b", v_set=9.0, i_limit=2.0)
    parts += [CD.as_element(CD.Diode(CD.D1N4007, 300.15), n, an, ca)
              for n, an, ca in (("D1", "a", "p"), ("D2", "b", "p"), ("D3", "0", "a"), ("D4", "0", "b"))]
    parts += [K.Capacitor("C1", "p", "0", cap["C"], esr=cap["esr"], r_leak=cap["r_leak"]),
              K.Resistor("RL", "p", "0", R_load)]
    parts += scope.probe("P1", "a", "0", attenuation=10) + scope.probe("P2", "p", "0", attenuation=10)
    parts += mm.voltmeter("VM1", "a", "b") + mm.voltmeter("VM2", "p", "0")
    ckt = K.Circuit()
    ckt.add(*parts)
    op = ckt.dc()
    r_out = sup.r_out(9.0)
    rp = M.INSTRUMENTS["tek_p2220"]["data"][10]["R"]
    rv = M.INSTRUMENTS["fluke_87v"]["data"]["R_in"]

    def kcl(u):
        va, vb, vp = u
        i_ps = (9.0 - (va - vb)) / r_out                     # through the supply from b to a
        i_m = (va - vb) / rv
        return [-i_ps + d.current(va - vp) - d.current(-va) + va / rp + i_m,
                i_ps + d.current(vb - vp) - d.current(-vb) - i_m,
                -d.current(va - vp) - d.current(vb - vp) + vp / R_load + vp / cap["r_leak"] + vp / rp + vp / rv]
    ref = fsolve(kcl, [8.4, -0.6, 7.8], xtol=1e-14)
    for n, v in zip(("a", "b", "p"), ref):
        assert op["v"][n] == pytest.approx(v, abs=1e-7)


@pytest.mark.parametrize("norm", ["all", "states"])
def test_reverse_recovery_ends_with_a_snap_without_junction_capacitance(norm):
    """[error in earlier] (EX3 u45 E6b) A charge-control diode (TT 1 µs, no depletion charge: a MOSFET's body diode,
    whose depletion charge is in C_oss) switched from 5 V forward to 5 V reverse through 100 Ω: at the end of its
    storage time the stored charge runs out (dq/dv → 0) while the last step's q̇ still carries the recovery current;
    the time step fell to 6e-21 s (``circuit.step_too_small``). Now the transient re-initialises there once (the
    recovery's snap) and goes on: the snap at the time an independent integration of the charge-control law
    (q̇ = i − q/TT, i = (V − v_j)/(R + RS), v_j = nV_t ln(1 + q/(TT·IS)), scipy's Radau) reaches q = 0, within 1e-5
    of the storage time, the current then −IS."""
    from scipy.optimize import brentq
    from lfphys.theories.approx import circuits as K
    TT, R, V, t0 = 1e-6, 100.0, 5.0, 2e-6
    d = CD.Diode(CD.DiodeModel(IS=1e-12, N=1.0, RS=0.5, CJO=0.0, TT=TT), 300.15)
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Step(t0, V, -V)), K.Resistor("R", "s", "a", R), CD.as_element(d, "D", "a", "0"))
    tr = c.transient(4e-6, start="dc", reltol=1e-6, t_points=np.linspace(0, 4e-6, 401), error_norm=norm)
    out = tr.run()
    nvt, IS, rs = d.nvt, d.IS, d.rs

    def rhs(t, y):
        vj = nvt * math.log1p(max(y[0], -TT * IS * (1 - 1e-12)) / (TT * IS))
        return [((V if t < t0 else -V) - vj) / (R + rs) - y[0] / TT]
    vj0 = brentq(lambda v: IS * math.expm1(v / nvt) - (V - v) / (R + rs), 0.0, 1.0)
    ev = lambda t, y: y[0]          # noqa: E731
    ev.terminal = True
    sol = solve_ivp(rhs, (t0, 4e-6), [TT * IS * math.expm1(vj0 / nvt)], method="Radau", rtol=1e-11, atol=1e-22,
                    events=ev)
    t_end = float(sol.t_events[0][0])
    assert tr.stats["stall_restarts"] == 1
    assert tr.stall_times[0] - t0 == pytest.approx(t_end - t0, rel=1e-5)
    assert t_end - t0 == pytest.approx(TT * math.log(1 + 43.0 / 55.0), rel=0.02)   # TT ln(1 + I_F/I_R), roughly
    after = out["t"] > tr.stall_times[0]
    assert np.all(np.abs(out["i"]["D"][after] + IS) < 1e-15)


@pytest.mark.parametrize("switch_high", [False, True])
def test_restart_with_a_body_diode_reverse_biased_by_15_volts(switch_high):
    """[error in earlier] (EX3 u45 E3) A half bridge of IPA60R280CFD7 on 400 V, the high side on (12 V through
    AN201709's gate network), the low side held at −12 V: the high side's body diode, reverse-biased by 15 V, has
    dq/dv = TT·IS/nVt·e^(v/nVt) ≈ 1.8e-240 F; the re-initialisation held it as a state, its row scaling multiplied the
    projected equations by ~1e240 and returned gate voltages of ~1e212 V (the first step then failed at any h). Now a
    charge relaxing faster than the shortest step is quasi-static: the transient runs and stays at the operating
    point (``Circuit.dc``) to 1e-4 V (reltol 1e-3)."""
    from lfphys.theories.approx import circuits as K

    def gate(q, s_, v, sw):
        els = [K.VSource(f"G{q}", f"dr{q}", s_, K.Step(1e-6, v, v)), K.Resistor(f"R7{q}", f"dr{q}", f"x{q}", 2.7),
               K.Resistor(f"Ron{q}", f"x{q}", f"g{q}", 22.0), K.Resistor(f"Rgs{q}", f"g{q}", s_, 1e4)]
        if sw:
            els.append(K.Switch(f"Roff{q}", f"x{q}", f"g{q}", r_on=2.2, r_off=math.inf, schedule=[(2e-6, True)]))
        return els
    mk = CD.DEVICES["ipa60r280cfd7"]["make"]
    c = K.Circuit()
    c.add(K.VSource("VB", "bus", "0", 400.0), CD.as_element(mk(25.0), "QH", "bus", "gH", "m"),
          CD.as_element(mk(25.0), "QL", "m", "gL", "0"), K.Resistor("RX", "m", "0", 10.0),
          *gate("H", "m", 12.0, switch_high), *gate("L", "0", -12.0, False))
    tr = c.transient(3e-6, t0=0.5e-6, start="dc", reltol=1e-3, error_norm="states")
    tr.run()
    op = c.dc(3e-6)
    for n in ("m", "gH", "gL", "bus"):
        assert abs(tr.x[c.node(n)] - op["v"][n]) < 1e-4, (n, tr.x[c.node(n)] - op["v"][n])
    assert 380.0 < op["v"]["m"] < 390.0


def test_inductors_in_series_without_a_node_capacitance_are_refused_by_name():
    """[error in earlier] (EX3 u45 E2) Two inductors in series with no capacitance at their node, driven by a square
    wave: the re-initialisation at an edge has no equation for the node's voltage (index 2); it was refused as «Newton
    did not converge»; now ``circuit.singular_restart`` names the node."""
    from lfphys.codes import code_of as _code
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.PWM(1e5, 0.5, high=10.0, low=-10.0)), K.Inductor("L1", "a", "p", 21e-6),
          K.Inductor("L2", "p", "o", 4.3e-6), K.Resistor("R", "o", "0", 1.0))
    with pytest.raises(RuntimeError) as e:
        c.transient(2e-6, start="dc", reltol=1e-3).run()
    assert _code(e.value) == "circuit.singular_restart" and e.value.data["unknowns"][0] == "p"


def test_adapter_runs_in_the_circuit_solver():
    """The adapter (``as_element``) in lfphys.theories.approx.circuits: a 1N4007 with 1 kΩ on 5 V (DC: the current
    against the Lambert-W closed form through 1 kΩ + RS), and the school lamp switched on 3.5 V (transient: the inrush
    and the current after 0.2 s against the steady state)."""
    C = pytest.importorskip("lfphys.theories.approx.circuits")
    ckt = C.Circuit()
    ckt.add(C.Ground("0"), C.VSource("V1", "a", "0", 5.0), C.Resistor("R1", "a", "k", 1000.0),
            CD.as_element(CD.Diode(CD.D1N4007, 300.15), "D1", "k", "0"))
    op = ckt.dc()
    dd = CD.Diode(CD.DiodeModel(**{**CD.D1N4007.__dict__, "RS": CD.D1N4007.RS + 1000.0}), 300.15)
    assert op["v"]["k"] == pytest.approx(5.0 - 1000.0 * dd.current(5.0), rel=1e-7)
    # the school lamp switched on (a step at 0.1 ms): the inrush near V/R_cold, the rated 0.26 A after 0.2 s, and on
    # 12 V the event ``burnt`` at the time of the independent integration (13.9 ms after the step)
    for U, t_end in ((3.5, 0.2), (12.0, 0.03)):
        ckt = C.Circuit()
        f = CD.lamp("mn_3_5_0_26")
        ckt.add(C.Ground("0"), C.VSource("V1", "a", "0", C.Step(1e-4, 0.0, U)), CD.as_element(f, "L1", "a", "0"))
        ch = ckt.transient(t_end, start="dc").run()
        i = np.asarray(ch["i"]["L1"])
        assert np.max(ch["tellegen"]) < 1e-9
        if U == 3.5:
            assert 0.97 * U / f.resistance(293.15) < i.max() <= U / f.resistance(293.15) * (1 + 1e-9)
            assert i[-1] == pytest.approx(0.26, rel=1e-4)
        else:
            ev = [e for e in ch["events"] if e["kind"] == "burnt"]
            ref = _independent_lamp(CD.lamp("mn_3_5_0_26"), 12.0, 0.1, events=_melt_event).t_events[0][0]
            assert len(ev) == 1 and ev[0]["t"] - 1e-4 == pytest.approx(ref, rel=1e-3)
            assert abs(i[-1]) < 1e-9


def _melt_event(t, y):
    return y[0] - 3695.0


_melt_event.terminal = True


def _rectifier_reference(t_eval, C=470e-6, RL=1000.0, r_out=1.0):
    """The half-wave rectifier with the full 1N4007 (static law, RS, depletion and diffusion charges) as an ODE in the
    junction voltage and the capacitor voltage, integrated by Radau (the second method): the series current
    i = (v_s − v_j − v_C)/(r_out + RS) feeds the junction, i = I(v_j) + C_j(v_j)·dv_j/dt with C_j = dQ/dv_j
    (depletion + TT·dI/dv_j)."""
    d = CD.Diode(CD.D1N4007, 300.15)
    rt = r_out + d.rs

    def rhs(t, y):
        vj, vc = y
        i_j, _ = (float(a) for a in d.junction_current(vj))
        _, cq = (float(a) for a in d._charge(vj))
        vs = 9.0 * math.sqrt(2.0) * math.sin(2.0 * math.pi * 50.0 * t)
        i = (vs - vj - vc) / rt
        return [(i - i_j) / cq, (i - vc / RL) / C]
    sol = solve_ivp(rhs, (0.0, t_eval[-1]), [0.0, 0.0], method="Radau", rtol=1e-8, atol=[1e-10, 1e-10],
                    dense_output=True)
    return sol.sol(t_eval)[1]


_REF_CACHE = {}


@pytest.mark.parametrize("start", ["zero", "dc"])
def test_rectifier_transient_through_the_adapter(start):
    """The 1N4007 through ``as_element`` in the solver's transient (9 V RMS 50 Hz behind 1 Ω, 470 µF ∥ 1 kΩ, two
    periods from rest): it must step through every turn-off (the reverse-biased junction behind RS) and the output
    must follow the independent Radau integration of the same diode to 1e-4 of its peak. [error in earlier: the
    adapter flagged every Newton iteration as limited, because Diode.limit rebuilt the internal node as v_k + (v_j −
    v_k), which differs from v_j by rounding; E-C's Newton never accepts a limited iterate, so in reverse bias it
    halved the step without end (the first assertions fail at once on the old code; the transient stalled).]
    ``iabstol`` 1e-9 A: the default 1e-12 A also resolves the start of the diffusion capacitance (1.3 pF behind 1 Ω,
    a 1.3 ps layer), with steps of 2e-13 s."""
    from lfphys.theories.approx import circuits as K
    # the limiting is consistent: an iterate the limiter leaves alone is returned exactly and not flagged (a
    # reverse-biased junction behind RS, the state where the old adapter stalled)
    d = CD.Diode(CD.D1N4007, 300.15)
    x = np.array([0.0203, 10.346422332836298, 0.02027610295768678])   # v_k + (v_j − v_k) ≠ v_j in floating point
    assert x[1] + (x[2] - x[1]) != x[2]
    assert np.array_equal(d.limit(x, x + 1e-3), x)
    el = CD.as_element(CD.Diode(CD.D1N4007, 300.15), "Dx", "a", "k")
    el.evaluate(x + 1e-3, 0.0, K.Ctx(first=True))
    ctx = K.Ctx()
    el.evaluate(x, 0.0, ctx)
    assert not ctx.limited
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0), r_out=1.0),
          CD.as_element(CD.Diode(CD.D1N4007, 300.15), "D1", "in", "out"),
          K.Capacitor("C1", "out", "0", 470e-6), K.Resistor("RL", "out", "0", 1000.0))
    ts = np.linspace(0.02, 0.04, 401)
    tr = c.transient(0.04, start=start, t_points=ts, reltol=1e-7, iabstol=1e-9, hmin=1e-14)
    out = tr.run()
    v = np.asarray(out["v"]["out"])
    if "rect" not in _REF_CACHE:
        _REF_CACHE["rect"] = _rectifier_reference(ts)
    ref = _REF_CACHE["rect"]
    assert np.max(np.abs(v - ref)) < 1e-4 * np.max(np.abs(ref))
    assert tr.tellegen < 1e-9


def test_a_circuit_with_devices_pickles_and_runs_the_same():
    """A device element is a module-level class (``DeviceElement``), so a circuit holding devices pickles (the worlds'
    checkpoints; a class made inside ``as_element`` could not be written): the unpickled circuit's transient equals
    the original's to the last bit (the same arithmetic in the same order)."""
    import pickle
    from lfphys.theories.approx import circuits as K
    c1 = K.Circuit()
    c1.add(K.VSource("V", "s", "0", K.Step(1e-6, 5.0, -5.0)), K.Resistor("R", "s", "a", 100.0),
           CD.as_element(CD.Diode(CD.D1N4007, 300.15), "D", "a", "0"), K.Resistor("RL", "a", "0", 1e3))
    assert isinstance(c1["D"], CD.DeviceElement)
    c2 = pickle.loads(pickle.dumps(c1))
    ts = np.linspace(0, 3e-6, 61)
    o1 = c1.transient(3e-6, start="dc", reltol=1e-6, t_points=ts).run()
    o2 = c2.transient(3e-6, start="dc", reltol=1e-6, t_points=ts).run()
    np.testing.assert_array_equal(np.asarray(o1["t"]), np.asarray(o2["t"]))
    np.testing.assert_array_equal(np.asarray(o1["x"]), np.asarray(o2["x"]))


# --- review EX3-circuits (2026-12-06): E1, E2, E5, E7, E8, E9 ---------------------------------------------------------
_GX, _GW = np.polynomial.legendre.leggauss(32)


def _v_dq(dev, x0, x1, nseg=200):
    """∫ Σ_node rows v dq along the straight path x0 → x1 (Gauss–Legendre on nseg pieces): a second route to a device's
    stored energy, from its charges alone."""
    x0, x1 = np.asarray(x0, float), np.asarray(x1, float)
    rows = np.array([True] * len(dev.terminals) + [k == "v" for _, k, _ in dev.internal_kinds])
    tot = 0.0
    for a in np.linspace(0.0, 1.0, nseg + 1)[:-1]:
        b = a + 1.0 / nseg
        for xi, wi in zip(_GX, _GW):
            x = x0 + (a + (b - a) * (xi + 1) / 2) * (x1 - x0)
            dq = dev.evaluate(x)[3] @ (x1 - x0)
            tot += (b - a) / 2 * wi * float(np.sum(x[rows] * dq[rows]))
    return tot


@pytest.mark.parametrize("x1", [[0.8, 0.0, 0.79], [-400.0, 0.0, -400.0], [-3.0, 0.5, -2.0], [0.4, 0.0, 0.45]])
def test_diode_charge_energy_is_the_integral_of_v_dq(x1):
    """[error in earlier] (review EX3-circuits E2) the diode did not describe its energy (the ledger put it all in
    «unaccounted»). Its stored energy ∫ v dq of the depletion and diffusion charges (closed forms) against the
    quadrature of v·dq from the model's own charges, forward, in reverse and across FC·VJ, to 1e-9."""
    d = CD.Diode(CD.D1N4007, 300.15)
    x0 = [0.0, 0.0, 0.0]
    E = d.stored_energy(x1) - d.stored_energy(x0)
    assert E == pytest.approx(_v_dq(d, x0, x1), rel=1e-9, abs=1e-24)
    assert d.describes_energy() and CD.as_element(d, "D", "a", "k").energy_accounted


@pytest.mark.parametrize("x1", [[400.0, 0.0, 0.0, 0.0, 0.0], [5.0, 12.0, 0.0, 11.0, -0.2], [30.0, 3.0, 1.0, 4.0, 0.5]])
def test_mosfet_capacitance_energy_is_the_integral_of_v_dq(x1):
    """The MOSFET's stored energy (C_ds and C_gd from their curves' closed forms, C_gs, the body diode's diffusion
    charge) against the quadrature of v·dq from its charges, to 1e-5 (the C_oss knee's 1 µV step limits the
    quadrature, not the closed forms); its dissipation is Σ v·f of its conductive rows."""
    m = CD.Mosfet(CD.MOSFETS["ipa60r280cfd7"])
    x0 = np.zeros(5)
    E = m.stored_energy(x1) - m.stored_energy(x0)
    assert E == pytest.approx(_v_dq(m, x0, x1, 400), rel=1e-5)
    x = np.array([20.0, 9.0, 0.5, 8.0, 0.2])
    f = m.evaluate(x)[0]
    assert m.dissipated_power(x) == pytest.approx(float(x @ f), rel=1e-12)


@pytest.mark.parametrize("B", [0.08, 0.48, 0.64])
def test_ferrite_core_energy_is_the_integral_of_its_mmf(B):
    """The ETD 39's magnetic energy ∫ F dΦ (the monotone cubic integrated in closed form; beyond the drawn curve the
    saturated tail) against the trapezoid of F(Φ) on 20 001 points, to 1e-7, below, near and beyond the curve's end."""
    tf = CD.etd39_transformer()
    phi = B * tf.core.shape.Ae
    ph = np.linspace(0.0, phi, 20001)
    F = np.array([tf.mmf(p)[0] for p in ph])
    trap = getattr(np, "trapezoid", None) or np.trapz
    assert tf.core.energy(phi) == pytest.approx(trap(F, ph), rel=1e-7)
    assert tf.core.energy(-phi) == tf.core.energy(phi)
    assert CD.as_element(tf, "T", "a", "b", "c", "d").energy_accounted


def _rect_1n4007(norm, ts, r_out=1.0):
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0), r_out=r_out),
          CD.as_element(CD.Diode(CD.D1N4007, 300.15), "D1", "in", "out"),
          K.Capacitor("C1", "out", "0", 470e-6), K.Resistor("RL", "out", "0", 1000.0))
    tr = c.transient(ts[-1], start="zero", t_points=ts, reltol=1e-6, error_norm=norm)
    return tr, tr.run()


@pytest.mark.parametrize("norm", ["states", "all"])
def test_rectifier_reported_rarely_keeps_every_charging_pulse(norm):
    """[error in earlier] (review EX3-circuits E1) reported only every 20 ms, the 1N4007 rectifier's ``states`` run took
    12 ms steps across whole charging pulses (the source's node and current are algebraic, the diode blocks at both
    ends of such a step): v_out fell 11.65 → 10.25 V in 80 ms while Tellegen and the ledger passed. With the sources'
    test the output at 20, 40, 60, 80 ms follows the Radau integration of the same diode within 1e-5 of its peak, and the
    ledger now holds the diode (nothing unaccounted)."""
    ts = np.array([0.02, 0.04, 0.06, 0.08])
    tr, out = _rect_1n4007(norm, ts)
    ref = _rectifier_reference(ts)
    assert np.max(np.abs(np.asarray(out["v"]["out"]) - ref)) < 1e-5 * np.max(ref)
    en = tr.energy()
    assert en["unaccounted"] == 0.0 and en["elements"]["D1"]["accounted"]
    assert en["relative"] < 1e-4
    d1 = en["elements"]["D1"]
    assert abs(d1["defect"]) < 1e-4 * d1["dissipated"]          # the diode's own balance: the quadrature's
    if norm == "states":
        assert tr.stats["rejected_source"] > 0


def test_tellegen_beyond_rounding_at_a_stall():
    """[error in earlier] (review EX3-circuits E5) the run's Tellegen residual read 0.50–0.91 at a body-diode recovery's
    stall: the steps of ~1e-20 s around the re-initialisation carry the rounding of the charges in q̇ = Δq/(d h), about
    ε|q|/h (here a 100 µF bus capacitor on 5 V). The raw measure still shows it; ``tellegen_excess`` takes out each
    step's rounding allowance and is at the solver's tolerance, and every reported point balances."""
    from lfphys.theories.approx import circuits as K
    TT, R, V, t0 = 1e-6, 100.0, 5.0, 2e-6
    d = CD.Diode(CD.DiodeModel(IS=1e-12, N=1.0, RS=0.5, CJO=0.0, TT=TT), 300.15)
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Step(t0, V, -V), r_out=0.01), K.Capacitor("CB", "s", "0", 1e-4),
          K.Resistor("R", "s", "a", R), CD.as_element(d, "D", "a", "0"))
    tr = c.transient(4e-6, start="dc", reltol=1e-6, t_points=np.linspace(0, 4e-6, 401), error_norm="all")
    out = tr.run()
    assert tr.stats["stall_restarts"] == 1 and tr.stats["rounding_steps"] > 0
    assert tr.tellegen > 1e-3                                  # the rounding, reported
    assert tr.tellegen_excess < 1e-9
    assert np.max(out["tellegen_excess"]) < 1e-9
    assert tr.energy()["relative"] < 1e-4


def test_device_links_name_floating_windings_and_gates():
    """[error in earlier] (review EX3-circuits E7) a device element declared a DC path from its first terminal to every
    other one: a transformer device's isolated secondary and a MOSFET's undriven gate were refused as ``circuit.no_dc``
    after Newton, gmin and source stepping had failed. Now ``circuit.floating_node`` names them, as for ``Coupled``."""
    from lfphys.codes import code_of
    from lfphys.theories.approx import circuits as K
    for run in ("dc", "transient"):
        c = K.Circuit()
        c.add(K.VSource("V1", "p", "0", K.Sine(1e3, peak=1.0)),
              CD.as_element(CD.Transformer((10.0, 1.0), (0.1, 0.01), (1e-6, 0.0), L_m=1e-3), "T1", "p", "0", "s1", "s2"),
              K.Resistor("RL", "s1", "s2", 10.0))
        with pytest.raises(ValueError) as e:
            c.dc() if run == "dc" else c.transient(1e-3).run()
        assert code_of(e.value) == "circuit.floating_node" and e.value.args and "s1" in str(e.value)
    c = K.Circuit()
    c.add(K.VSource("V1", "d", "0", K.DC(10.0)), K.Resistor("R1", "d", "dd", 10.0),
          CD.as_element(CD.Mosfet(CD.MOSFETS["ipa60r280cfd7"]), "Q1", "dd", "g", "0"))
    with pytest.raises(ValueError) as e:
        c.dc()
    assert code_of(e.value) == "circuit.floating_node" and "g" in str(e.value)
    # a grounded secondary still runs
    c = K.Circuit()
    c.add(K.VSource("V1", "p", "0", K.Sine(1e3, peak=1.0)),
          CD.as_element(CD.Transformer((10.0, 1.0), (0.1, 0.01), (1e-6, 0.0), L_m=1e-3), "T1", "p", "0", "s1", "0"),
          K.Resistor("RL", "s1", "0", 10.0))
    assert c.transient(1e-4).run()["t"].size > 1


def test_diode_scalar_path_within_a_few_ulps_of_the_array_path():
    """[error in earlier] (review EX3-circuits E8) STATUS cited a test of the scalar path «bit-identical (a 20 000-point
    sweep to 0 ulp)» that did not exist, and bit-equality is not host-independent (numpy's SIMD exp and pow need not
    round as libm). The scalar path (I, dI/dv, Q, dQ/dv) against the array path on 20 000 voltages from −1200 V to
    +4 V, each within 8 units in the last place of the sum of its terms' magnitudes."""
    d = CD.Diode(CD.D1N4007, 300.15)
    v = np.linspace(-1200.0, 4.0, 20000)
    i_a, g_a = d.junction_current(v)
    q_a, c_a = d._charge(v)
    eps = np.finfo(float).eps
    m = d.model
    for k in range(v.size):
        i, g, q, c = d._scalar(float(v[k]))
        ef, e = (float(a) for a in CD._exp_lin(v[k] / d.nvt))
        ebl, eb = (float(a) for a in CD._exp_lin(-(m.BV + v[k]) / d.nvt))
        si = d.IS * (ef + 1.0) + m.IBV * ebl
        sg = (d.IS * e + m.IBV * eb) / d.nvt
        qj, cj = (float(a) for a in d.depletion_charge(v[k]))
        assert abs(i - i_a[k]) <= 8 * eps * si
        assert abs(g - g_a[k]) <= 8 * eps * sg
        assert abs(q - q_a[k]) <= 8 * eps * (abs(qj) + m.TT * si)
        assert abs(c - c_a[k]) <= 8 * eps * (abs(cj) + m.TT * sg)


def test_saturation_flag_follows_the_flux_and_does_not_restart():
    """[error in earlier] (review EX3-circuits E9) the transformer's ``saturated`` flag toggled at each «saturation»
    event, which fires only on entering, so it read False during the second saturation; and every entry restarted the
    run. An ETD 39 (44 turns) on 120 V peak at 5 kHz behind 20 Ω saturates in both half periods: the events alternate
    «saturation», «desaturation», the flag follows |B| against the curve's end, and no event re-initialises the run
    (one restart: the start)."""
    from lfphys.theories.approx import circuits as K
    tf = CD.etd39_transformer()
    c = K.Circuit()
    c.add(K.VSource("V1", "p", "0", K.Sine(5e3, peak=120.0), r_out=20.0),
          CD.as_element(tf, "T1", "p", "0", "s", "0"), K.Resistor("RL", "s", "0", 1e6))
    tr = c.transient(4e-4, start="zero", reltol=1e-5, t_points=np.linspace(0, 4e-4, 81))
    out = tr.run()
    kinds = [e["kind"] for e in out["events"] if e["element"] == "T1"]
    assert kinds.count("saturation") >= 2
    assert all(a != b for a, b in zip(kinds, kinds[1:]))          # alternating
    assert kinds[0] == "saturation"
    B = tr.x[c.node("T1.phi")] / tf.core.shape.Ae
    assert tf.saturated == (abs(B) > tf.core.B_end)
    assert tr.stats["restarts"] == 1


class _ModeLaw(CD.Device):
    """A test device: a 1 S conductance and an internal unknown s whose own law depends on the analysis (s = 1 at the
    DC point, 2 in the transient, and its row's conductance 4 in the AC analysis; the solver's convention, as the
    fuse's: a mode changes only an element's own rows); it declares ``uses_mode`` and records the modes it saw."""
    terminals = ("a", "b")
    internal = ("s",)
    internal_kinds = (("s", "x", None),)
    uses_mode = True
    S = {"dc": 1.0, "tran": 2.0, "ac": 0.0}

    def __init__(self):
        self.seen = set()

    def evaluate(self, x, t: float = 0.0, mode: str = "tran"):
        self.seen.add(mode)
        v = x[0] - x[1]
        g_s = 4.0 if mode == "ac" else 1.0
        f = np.array([v, -v, g_s * x[2] - self.S[mode]])
        jf = np.array([[1.0, -1.0, 0.0], [-1.0, 1.0, 0.0], [0.0, 0.0, g_s]])
        return f, np.zeros(3), jf, np.zeros((3, 3))


def test_device_element_passes_the_mode_only_to_devices_that_declare_it():
    """(EX4 E-Cell hook) ``DeviceElement`` calls ``evaluate(x, t, mode=ctx.mode)`` for a device with ``uses_mode``: the
    DC point, the transient and the AC analysis each see their own law (s = 1, then 2 after the transient's
    re-initialisation; the AC row's conductance 4 in the linearisation); a device without it is called as before."""
    from lfphys.theories.approx import circuits as K
    dev = _ModeLaw()
    c = K.Circuit()
    c.add(K.Ground("0"), K.VSource("V1", "a", "0", 1.0, ac=1.0), CD.as_element(dev, "G1", "a", "0"))
    op = c.dc()
    k = c.names.index("G1.s")
    assert op["x"][k] == 1.0 and op["i"]["G1"] == pytest.approx(1.0, rel=1e-12) and "dc" in dev.seen
    out = c.transient(1e-3, start="dc").run()
    assert np.all(out["x"][:, k] == 2.0)
    ac = c.ac([1.0], at=op)
    assert ac["i"]["G1"][0] == pytest.approx(1.0, rel=1e-12) and dev.seen == {"dc", "tran", "ac"}
    _, _, _, jf = c["G1"].evaluate(np.append(op["x"], 0.0)[c["G1"].idx], 0.0, K.Ctx(nolimit=True, mode="ac"))
    assert jf[2, 2] == 4.0
    d = CD.as_element(CD.Diode(CD.D1N4007), "D1", "a", "0")
    assert not getattr(d.device, "uses_mode", False)


def test_catalogue_names_the_school_benches_parts():
    """(EX4 E-D4 hook) ``DEVICES`` holds every part of ``circuit_parts.PARTS`` (the same entries, no key of the earlier
    catalogue overwritten), and the modules import in either order (no cycle: ``circuit_parts`` does not import this
    module)."""
    import subprocess
    import sys
    from lfphys.theories.models import circuit_parts as CP
    for k, v in CP.PARTS.items():
        assert CD.DEVICES[k] is v
    base = ({"1n4007", "ipp60r180p7", "ipa60r280cfd7", "an201709_transformer", "an201709_resonant_inductor",
             "an201709_output_choke", "etd39_n87"} | {"nichicon_" + k.lower() for k in CD.UPW_PARTS}
            | {"wima_" + k.lower() for k in CD.WIMA_MKS2_PARTS} | set(CD.LAMPS))
    assert not base & set(CP.PARTS) and set(CD.DEVICES) == base | set(CP.PARTS)
    for first in ("circuit_parts", "circuit_devices", "cell", "resistance_wire", "iron_core"):
        code = (f"import lfphys.theories.models.{first}; from lfphys.theories.models import circuit_devices as CD, "
                f"circuit_parts as CP; assert set(CP.PARTS) <= set(CD.DEVICES)")
        subprocess.run([sys.executable, "-c", code], check=True)
