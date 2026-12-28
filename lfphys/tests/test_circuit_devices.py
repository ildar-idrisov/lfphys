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

from lfphys.codes import code_of, coded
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


@pytest.mark.parametrize("rs, r, reverse, forward, tt, i_s, n, t0, reltol", [
    (5.0, 0.1, 5.0, 5.0, 1e-6, 1e-12, 1.0, 2e-6, 1e-4), (20.0, 0.1, 5.0, 5.0, 1e-6, 1e-12, 1.0, 2e-6, 1e-4),
    (3.0, 0.2, 120.0, 4.0, 2e-6, 3e-15, 1.8, 2e-6, 1e-4), (0.004, 17.0, 20.0, 50.0, 3.5e-7, 4e-14, 1.1, 1e-3, 1e-6)])
def test_a_recovery_ends_wherever_the_last_step_falls(rs, r, reverse, forward, tt, i_s, n, t0, reltol):
    """[error in earlier] (found 2026-12-28 on u45's converter at full load without its resonant inductor) A diode with
    TT and RS and no CJO, switched from ``forward`` to −``reverse`` volts through ``r``. Where the recovery's current
    drops many N·V_t over RS (the first two) the charge is gone long before its relaxation time RS·dq/dv falls below
    the shortest step, and the re-initialisation that ends a recovery changed nothing: ``circuit.stall``. In the last
    two a step across the end was accepted unseen by the error test, with +10.5 A and +0.50 A in the blocking diode at
    its end. Now the recovery ends at the time of an independent integration (q̇ = −(V + v_j)/(R + RS) − q/TT, scipy's
    Radau) within 300 reltol, and the current is −IS at every point after it, and negative before."""
    from scipy.optimize import brentq
    from lfphys.theories.approx import circuits as K
    d = CD.Diode(CD.DiodeModel(IS=i_s, N=n, RS=rs, CJO=0.0, TT=tt), 300.15)
    v0 = brentq(lambda v: i_s * math.expm1(v / d.nvt) - (forward - v) / (r + rs), 0.0, 2.0)
    q0 = tt * i_s * math.expm1(v0 / d.nvt)
    ev = lambda t, y: y[0]          # noqa: E731
    ev.terminal = True
    end = float(solve_ivp(lambda t, y: [-(reverse + d.nvt * math.log1p(max(y[0], 0.0) / (tt * i_s))) / (r + rs)
                                        - y[0] / tt], (0.0, 5 * tt), [q0], method="Radau", rtol=1e-10,
                          atol=1e-13 * q0, events=ev).t_events[0][0])
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Step(t0, forward, -reverse)), K.Resistor("R", "s", "a", r),
          CD.as_element(d, "D", "a", "0"))
    tr = c.transient(t0 + 2 * end, t0=t0 - 0.1 * tt, start="dc", reltol=reltol, error_norm="states")
    out = tr.run()
    snap, i = tr.stall_times[-1], out["i"]["D"]
    assert snap - t0 == pytest.approx(end, rel=300 * reltol), (snap - t0, end)
    after, during = out["t"] > snap, (out["t"] > t0) & (out["t"] < snap)
    assert np.count_nonzero(after) > 3 and np.all(np.abs(i[after] + i_s) < 1e-12 * reverse / (r + rs)), i[after]
    assert np.count_nonzero(during) > 3 and np.all(i[during] < 0.0), i[during]


@pytest.mark.parametrize("t_end", [1e-5, 1e-3])
@pytest.mark.parametrize("norm", [None, "states"])
def test_a_recovery_early_in_a_long_run(t_end, norm):
    """(review circuit-newton, the fifth round) The first of the recoveries above with its edge at 1 µs of a run of 10
    µs and of 1 ms, whose shortest step grows with the run: a version of the fix raised a floor for the charges it
    dropped, and where t_end ≥ 100 t it did not reach the rest of the recovery's charge (93 of 120 refused,
    ``circuit.stall``, as the published engine does)."""
    from lfphys.theories.approx import circuits as K
    d = CD.Diode(CD.DiodeModel(IS=1e-12, N=1.0, RS=5.0, CJO=0.0, TT=1e-6), 300.15)
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Step(1e-6, 5.0, -5.0)), K.Resistor("R", "s", "a", 0.1),
          CD.as_element(d, "D", "a", "0"))
    tr = c.transient(t_end, start="dc", reltol=1e-4, **({} if norm is None else {"error_norm": norm}))
    out = tr.run()
    assert len(tr.stall_times) == 1 and tr.stall_times[0] - 1e-6 == pytest.approx(5.6244e-7, rel=1e-3), tr.stall_times
    assert out["i"]["D"][-1] == pytest.approx(-1e-12, rel=0.01) and tr.energy()["relative"] < 1e-4


@pytest.mark.parametrize("reverse, rs, cap, wire, t0", [
    (5.0, 5.0, 1e-10, 0.005, 1.0), (120.0, 5.0, 1e-10, 0.05, 1.0), (500.0, 20.0, 1e-9, 0.05, 1.0),
    (500.0, 20.0, 1e-11, 0.005, 1e-3)])
@pytest.mark.parametrize("second, norm", [(False, "states"), (True, "states"), (True, "all")])
def test_a_recoverys_end_leaves_the_other_charges_alone(reverse, rs, cap, wire, t0, second, norm):
    """[error in earlier] (review circuit-newton, the fifth round) Beside a recovery a capacitor on 100 V behind a short
    wire (5 or 50 mΩ, a time constant below the shortest step at t = 1 s) that 10 MΩ discharge: its voltage at the end
    is 100 V·e^(−t/RC), whatever the recovery does. A version of the fix dropped every charge below a raised floor at
    the stall: 0 V. With a second recovery (10 V, 1 kΩ) both end at their own times: 5.62·10⁻⁷ s and earlier, 6.365·10⁻⁷
    s. The published engine refused the first case, and with the error test of the states ran over the first end of the
    others unseen (the ledger off by 0.35)."""
    from lfphys.theories.approx import circuits as K

    def circuit(r):
        d = [CD.Diode(CD.DiodeModel(IS=1e-12, N=1.0, RS=q, CJO=0.0, TT=1e-6), 300.15) for q in (rs, 1e-3)]
        c = K.Circuit()
        c.add(K.VSource("V", "s", "0", K.Step(t0, 5.0, -reverse)), K.Resistor("R", "s", "a", 0.1),
              CD.as_element(d[0], "D", "a", "0"), K.VSource("P", "p", "0", K.Step(t0 - 5e-8, 100.0, 0.0)),
              K.Resistor("RP", "p", "b", 1e7), K.Resistor("RE", "b", "m", r), K.Capacitor("CM", "m", "0", cap))
        if second:
            c.add(K.VSource("V2", "s2", "0", K.Step(t0, 10.0, -10.0)), K.Resistor("R2", "s2", "a2", 1e3),
                  CD.as_element(d[1], "D2", "a2", "0"))
        return c
    c = circuit(wire)
    start = circuit(1e3).dc(0.0, left=True)["x"]        # (no current in the wire: any resistance has the same point)
    tr = c.transient(t0 + 2e-6, t0=t0 - 1e-7, start=start, reltol=1e-4, error_norm=norm)
    out = tr.run()
    assert out["v"]["m"][-1] == pytest.approx(100.0 * math.exp(-2.05e-6 / ((1e7 + wire) * cap)), rel=1e-7)
    ends = [t - t0 for t in tr.stall_times]
    assert len(ends) == 1 + second and ends[0] < 5.7e-7, ends
    if second:
        assert ends[1] == pytest.approx(6.365e-7, rel=1e-3), ends
    assert tr.energy()["relative"] < 1e-4 and tr.tellegen_excess < 1e-7, (tr.energy()["relative"], tr.tellegen_excess)
    assert out["i"]["D"][-1] == pytest.approx(-1e-12, rel=0.01)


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


def _worst_stage(tr):
    """The largest current any accepted stage of the run to come leaves unbalanced at a node (a list of one number)."""
    from lfphys.theories.approx import circuits as K
    c, newton, worst = tr.c, tr._newton, [0.0]
    nodes = np.asarray(c.node_row, bool)

    def watched(x, t, left, a, rhs, base):
        x1, n = newton(x, t, left, a, rhs, base)
        q, f, _ = c._eval_parts(x1, t, K.Ctx(left=left, nolimit=True), base)
        worst[0] = max(worst[0], float(np.max(np.abs(q[:c.N] + a * f[:c.N] - rhs)[nodes])) / a)
        return x1, n
    tr._newton = watched
    return worst


def _body_diode_bridge(cap, dead, current, bus):
    """A half bridge's lower channel (off from −``dead`` to 0), the midpoint's capacitance ``cap``, the upper body diode
    and the load's current: (the circuit, the diode, the channel's voltage at that current)."""
    from lfphys.theories.approx import circuits as K
    G, ISAT, TAU_ON, TAU_OFF = 1 / 0.28, 42.0, 27e-9, 6e-9

    class Channel(K.Element):
        """I_sat(t) tanh(G v/I_sat(t)): on before −dead, falling with τ_off from there, rising with τ_on from 0."""
        linear = False

        def evaluate(self, x, t, ctx):
            on = 1.0 if t < -dead else math.exp(-(t + dead) / TAU_OFF) if t < 0.0 else -math.expm1(-t / TAU_ON)
            isat, v = max(ISAT * on, 1e-12), float(x[0] - x[1])
            th = math.tanh(G * v / isat)
            i, g = isat * th, G * (1.0 - th * th) + 1e-9
            return np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[g, -g], [-g, g]])
    c = K.Circuit()
    diode = CD.Diode(CD.DiodeModel(IS=1.076e-12, N=1.1556, RS=0.046), 298.15)
    c.add(K.VSource("VB", "bus", "0", bus, r_out=0.01), K.Capacitor("CB", "bus", "0", 0.57e-6),
          K.Capacitor("CM", "m", "0", cap), CD.as_element(diode, "D", "m", "bus"), Channel("Q", "m", "0"),
          K.ISource("IL", "0", "m", current))
    return c, diode, ISAT * math.atanh(current / ISAT) / G


@pytest.mark.parametrize("cap, dead, current, solver, reltol", [
    (3e-11, 3e-7, 0.42, "dense", 1e-3), (1e-10, 3e-7, 0.7, "dense", 1e-3), (3e-11, 3e-7, 0.7, "dense", 1e-3),
    (1e-10, 1e-7, 1.5, "dense", 1e-3), (3e-10, 1e-7, 4.0, "dense", 1e-3),
    (7.5e-11, 3.2e-7, 0.25, "factored", 1e-3), (2.3e-10, 2.3e-7, 0.85, "factored", 1e-3),
    (6.6e-11, 2.8e-7, 0.12, "factored", 1e-3), (4.1e-10, 1.4e-7, 4.1, "factored", 1e-6)])
def test_a_body_diodes_stage_is_solved_at_a_loose_step_tolerance(cap, dead, current, solver, reltol):
    """[error in earlier] (STATUS V61 (cl)) Newton stopped a stage of a step once its correction was below reltol·|x|:
    0.4 V on a 400 V node at reltol 10⁻³, thirteen times the N·V_t = 0.030 V on which the body diode's current changes
    e-fold. Coming down a diode's exponential Newton moves N·V_t per iteration, so a stage with 5·10⁴ A of residual
    passed as converged. Here a half bridge's lower channel turns off, the load's current lifts the midpoint until the
    upper body diode carries it, and after the dead time the channel turns on again: at 0.42 A and 30 pF one accepted
    step missed Tellegen's balance by the whole of its power (u45's inverter lost up to 12 µs × 400 V at such a step,
    and showed 13 times its harmonic distortion). The factored solver (review circuit-newton, N-1) let such stages pass
    by itself, at reltol 10⁻⁶ too: it measured the rounding by the matrix of its last factorisation, and its correction
    for the junction had lost its accuracy (the diode's energy came out 180 times too large at 0.23 nF and 0.85 A). Now
    every accepted stage balances its nodes to 10⁻² of the load's current and every step's power to 10⁻⁶ of the run's
    largest, the midpoint is one diode's drop above the bus at the dead time's end and at the channel's drop at that
    current 5 µs later."""
    c, diode, v_on = _body_diode_bridge(cap, dead, current, 400.0)
    tr = c.transient(2e-5, t0=-2e-5, start="dc", reltol=reltol, error_norm="states", solver=solver,
                     t_points=np.array([-dead, 0.0, 5e-6, 2e-5]))
    worst = _worst_stage(tr)
    vm = tr.run()["v"]["m"]
    assert worst[0] < 1e-2 * current, worst
    assert tr.tellegen < 1e-6, tr.tellegen
    assert vm[1] - 400.0 == pytest.approx(diode.forward_voltage(current), abs=0.01 * current + 0.02), vm[1]
    assert vm[2] == pytest.approx(v_on, rel=1e-4), vm[2]


@pytest.mark.parametrize("bus, cap, current, transit", [
    (3e4, 1.46e-10, 0.1543, 3.194), (3e4, 2.321e-10, 4.367, 3.171), (3e4, 2.29e-10, 0.5452, 3.969),
    (3e5, 1.688e-11, 0.606, 3.608)])
def test_a_body_diodes_stage_is_solved_at_a_high_voltage(bus, cap, current, transit):
    """(review circuit-newton, N-2) The half bridge above on 30 and 300 kV: Newton's 10⁻⁶·|v| was N·V_t again, and of 40
    random ones 12 had a stage off by more than 1 % of the load's current; with 1 mV at most on a node none.
    ``transit``: the dead time over the time in which the load's current lifts the midpoint to the bus."""
    from lfphys.theories.approx import circuits as K
    dead = transit * cap * bus / current
    c, diode, _ = _body_diode_bridge(cap, dead, current, bus)
    tr = c.transient(1e-5 + dead, t0=-2e-5 - dead, start="dc", reltol=1e-3, error_norm="states",
                     t_points=np.array([-dead, 0.0]))
    worst = _worst_stage(tr)
    vm = tr.run()["v"]["m"]
    assert worst[0] < 1e-2 * current, worst
    assert tr.tellegen_excess < 1e-6, tr.tellegen_excess
    assert vm[1] - bus == pytest.approx(diode.forward_voltage(current), abs=0.01 * current + 0.02), vm[1]


def test_a_state_thrown_far_off_is_not_a_solution():
    """[error in earlier] (found 2026-12-28) A step of −5 V through 1050 Ω and 4 mF onto a node without a capacitance,
    joined by a diode without CJO and RS to 100 kΩ: the charge of 4 mF is rounded to more than the junction holds, and a
    Newton step of such a system threw the nodes to 10⁹–10¹⁵ V. There a tolerance of 10⁻⁶·|v| is kilovolts and every
    residual is within the rounding of its terms: the stage was accepted, and the run went on to its end in nonsense
    with its power balance off by the whole power (of 36 such runs the published engine finished 6 in this way and none
    right). Now such a stage has not converged: the accepted states stay within the sources' volts (the run may get slow
    or be refused as a stall: STATUS V61 (cn))."""
    from lfphys.theories.approx import circuits as K

    class Enough(Exception):
        pass
    for driven_first in (False, True):
        ends = [K.VSource("B", "b", "0", 1.0, r_out=50.0), K.Resistor("RB", "b", "y", 1e3)]
        drive = [K.VSource("G", "g", "0", K.Step(1e-6, 0.0, -5.0), r_out=50.0), K.Resistor("RG", "g", "x", 1e3)]
        c = K.Circuit()
        c.add(*(drive + ends if driven_first else ends + drive), K.Capacitor("CC", "x", "y", 4e-3),
              CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-9, N=1.0, TT=1e-6), 298.15), "D", "z", "y"),
              K.Resistor("RZ", "z", "0", 1e5))
        tr = c.transient(3e-6, t0=0.5e-6, start="dc", reltol=1e-4, error_norm="states")
        seen, accept = [], tr._accept

        def watched(*a, tr=tr, seen=seen, accept=accept):
            accept(*a)
            seen.append(np.max(np.abs(tr.x)))
            if len(seen) == 100:
                raise Enough
        tr._accept = watched
        try:
            tr.run()
        except Enough:
            pass
        assert len(seen) > 5 and max(seen) < 1e3 and tr.tellegen_excess < 1e-6, (len(seen), max(seen))


def _half_bridge(high, r_out=0.0, bus=400.0, extra=()):
    """Two CFD7s on a bus (``r_out`` 0: ideal, across their output capacitances only), 10 Ω from the midpoint to ground,
    the low side off at −12 V, the high side's driver the waveform ``high`` behind 24.7 Ω."""
    from lfphys.theories.approx import circuits as K
    mk = CD.DEVICES["ipa60r280cfd7"]["make"]
    c = K.Circuit()
    c.add(K.VSource("VB", "bus", "0", bus, r_out=r_out), CD.as_element(mk(25.0), "QH", "bus", "gH", "m"),
          CD.as_element(mk(25.0), "QL", "m", "gL", "0"), K.Resistor("RX", "m", "0", 10.0),
          K.VSource("GH", "dH", "m", high), K.Resistor("RH", "dH", "gH", 24.7),
          K.VSource("GL", "dL", "0", K.DC(-12.0)), K.Resistor("RL", "dL", "gL", 24.7), *extra)
    return c


def _restarts(c, **kw):
    """The run's re-initialisations: (the time, the state before, the state after) of each, and the transient."""
    tr = c.transient(3e-6, t0=0.5e-6, start="dc", reltol=1e-3, error_norm="states", **kw)
    seen, reinit = [], tr._reinit

    def watched(*a):
        before = tr.x.copy()
        reinit(*a)
        seen.append((tr.t, before, tr.x.copy()))
    tr._reinit = watched
    tr.run()
    return seen, tr


def test_an_ideal_source_across_capacitances_has_its_current_right_after_a_restart():
    """[error in earlier] (found 2026-12-28, processing STATUS V61 (cl)) At a re-initialisation no algebraic equation
    gives the current of an ideal source at a node with charge (a half bridge of CFD7s on 400 V: C_oss from bus to
    midpoint to ground): the singular matrix, solved as it was, gave 5·10¹³ A or the refusal
    ``circuit.singular_restart``, by its rounding. Now the current follows from the bus's own row: the operating
    point's 38.48 A right after the restarts at 1 µs and 2 µs, at which nothing jumps."""
    from lfphys.theories.approx import circuits as K
    c = _half_bridge(K.Step(1e-6, 12.0, 12.0), extra=[
        K.Switch("SH", "dH", "gH", r_on=2.2, r_off=math.inf, schedule=[(2e-6, True)])])
    seen, _ = _restarts(c)
    i = c.node("VB.i")
    assert len(seen) == 2 and seen[0][1][i] == pytest.approx(38.48, abs=0.01)
    assert [x[i] for _, _, x in seen] == pytest.approx([b[i] for _, b, _ in seen], rel=1e-9)


@pytest.mark.parametrize("before, after, pair", [(12.0, -5.0, False), (-5.0, 12.0, False), (12.0, -5.0, True)])
def test_an_ideal_sources_current_at_a_gates_edge(before, after, pair):
    """[error in earlier] (review circuit-newton, R-1, R-2, S-4) The high side's driver steps 12 → −5 V (it conducts 38
    A) or −5 → 12 V (both switches off): the restart gave −5·10²⁸ A in the bus, −0.69 A in the second case. Now the
    state right after is that of the same circuit with 1 µΩ in the bus a picosecond later (the bus's charge passes 1 µΩ
    in 10⁻¹⁶ s): the gate jumps by −5.24 V of the −17 V (the internal gate resistance against 24.7 Ω), and the bus's
    current is the load's and the capacitances' (−1.8 mA in the second case, where the load takes 0.7 µA). Also with a
    floating pair beside the bridge (1 µF between 1 kΩ to the bus and 1 kΩ to ground), a group of its own in ∂q/∂x."""
    from lfphys.theories.approx import circuits as K

    def bridge(r_out):
        return _half_bridge(K.Step(1e-6, before, after), r_out=r_out, extra=[
            K.Resistor("R1", "bus", "x", 1e3), K.Capacitor("C1", "x", "y", 1e-6), K.Resistor("R2", "y", "0", 1e3)]
            if pair else [])
    c = bridge(0.0)
    seen, tr = _restarts(c)
    (t, x0, x1), i, g = seen[0], c.node("VB.i"), c.node("gH")
    assert t == pytest.approx(1e-6, rel=1e-9) and tr.tellegen_excess < 1e-5, (t, tr.tellegen_excess)
    near = bridge(1e-6).transient(1e-6 + 1e-12, t0=0.5e-6, start="dc", reltol=1e-5, error_norm="states")
    near.run()
    assert x1[i] == pytest.approx(near.x[i], rel=1e-4), (x0[i], x1[i], near.x[i])
    assert x1[g] == pytest.approx(near.x[g], abs=1e-3), (x0[g], x1[g], near.x[g])
    if before > after:
        assert x1[g] - x0[g] == pytest.approx(-5.238, abs=1e-3), (x0[g], x1[g])
        assert x1[i] == pytest.approx(x0[i], rel=1e-3) and x0[i] == pytest.approx(38.48, abs=0.3), (x0[i], x1[i])


@pytest.mark.parametrize("device, bus, r_out, load, coil, before, after", [
    ("ipa60r280cfd7", 204.0, 0.01, 288.0, False, 12.0, 0.0), ("ipp60r180p7", 26.2, 0.019, 63.5, True, 12.0, 0.0),
    ("ipp60r180p7", 120.0, 0.02, 60.0, True, 12.0, 0.0), ("ipa60r280cfd7", 48.0, 1e-3, 20.0, False, -5.0, 12.0),
    ("ipp60r180p7", 120.0, 0.3, 150.0, True, 0.0, 12.0)])
def test_a_single_switchs_edge_keeps_kirchhoffs_law_of_the_bus_and_the_midpoint(device, bus, r_out, load, coil, before,
                                                                                after):
    """[error in earlier] (review circuit-newton, V-1, S-2) One MOSFET from a bus with an output resistance to a
    resistor (and a 1 mH coil), no capacitance from its source node to ground: at a gate's edge its charges keep v_bus −
    v_m, and the currents into the bus and the midpoint together (no charge there leads to ground) add to nothing, so
    v_m = (V − r i_L − d)/(1 + r/R) with d the drain-source voltage before. At a turn-off the body diode's 10⁻²⁶ F stood
    for a held charge in place of that law: −141 A instead of 0.708 A in the first case, −35.9 A instead of 1.70 A in
    the second (62 of 89 random turn-offs restarted wrong)."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("VB", "bus", "0", bus, r_out=r_out), K.Resistor("R", "m", "0", load),
          CD.as_element(CD.DEVICES[device]["make"](25.0), "Q", "bus", "g", "m"),
          K.VSource("G", "d", "m", K.Step(1e-6, before, after)), K.Resistor("RG", "d", "g", 15.0),
          *([K.Inductor("L", "m", "o", 1e-3), K.Resistor("RL", "o", "0", 20.0)] if coil else []))
    seen, tr = _restarts(c)
    _, x0, x1 = seen[0]
    m, b, i = c.node("m"), c.node("bus"), c.node("VB.i")
    i_l, d = (x0[c.node("L.i")] if coil else 0.0), x0[b] - x0[m]
    vm = (bus - r_out * i_l - d) / (1.0 + r_out / load)
    assert x1[m] == pytest.approx(vm, abs=1e-6) and x1[b] == pytest.approx(vm + d, abs=1e-6), (x0[m], x1[m], vm)
    assert x1[i] == pytest.approx(vm / load + i_l, abs=1e-6 / r_out), (x0[i], x1[i])
    assert tr.tellegen_excess < 1e-5, tr.tellegen_excess


@pytest.mark.parametrize("bias, step, coupling, bleed", [(1.0, 1.0, 1e-5, 1e5), (0.6, 5.0, 1e-5, 1e5),
                                                         (0.5, 5.0, 4e-3, 3.4e6)])
@pytest.mark.parametrize("driven_first", [False, True])
def test_a_coupled_node_with_a_blocking_clamp_diode_follows_its_sources_step(bias, step, coupling, bleed, driven_first):
    """[error in earlier] (review circuit-newton, V-1 and the third round's second reader) A source's step through 1050
    Ω, a coupling capacitor and 1050 Ω to a bias; a diode without a junction capacitance (CJO = 0, the model's default)
    from the biased node to a bleeder blocks and holds 10⁻²⁶–10⁻²² F. Both capacitors are shorts at the step and the
    diode's bleeder takes nothing, so both sides of the coupling capacitor jump by half of the step. The published
    engine refused the first case; in the others it gave 0.3 mV and 0.41 V with the driven node added after the biased
    one, 2.5 V with it added before."""
    from lfphys.theories.approx import circuits as K
    ends = [K.VSource("B", "b", "0", bias, r_out=50.0), K.Resistor("RB", "b", "y", 1e3)]
    drive = [K.VSource("G", "g", "0", K.Step(1e-6, 0.0, step), r_out=50.0), K.Resistor("RG", "g", "x", 1e3)]
    c = K.Circuit()
    c.add(*(drive + ends if driven_first else ends + drive), K.Capacitor("CC", "x", "y", coupling),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-9, N=1.0, RS=0.0, TT=1e-6), 298.15), "D", "z", "y"),
          K.Resistor("RZ", "z", "0", bleed))
    tr = c.transient(3e-6, t0=0.5e-6, start="dc", reltol=1e-4, error_norm="states")
    before, tr.t = tr.x.copy(), 1e-6
    tr._reinit()
    jump = tr.x - before
    # the bleeder takes at most the coupling capacitor's share of its own resistance
    assert jump[c.node("x")] == pytest.approx(step / 2.0, rel=2100.0 / bleed + 1e-6), jump
    assert jump[c.node("y")] == pytest.approx(jump[c.node("x")], rel=1e-6), jump


@pytest.mark.parametrize("reverse", [0.3, 0.7, 2.0, 5.0])
def test_a_vanishing_junction_capacitance_beside_an_ideal_source_changes_nothing(reverse):
    """[error in earlier] (review circuit-newton, S-1) An ideal 10 V bus with a junction's 100 pF to ground; 1 µF from a
    driven node (−1 V through 1 kΩ) to a node held ``reverse`` below the bus through 1 kΩ and joined to it by a blocking
    diode without CJO (10⁻¹⁹–10⁻¹⁰⁰ F). The capacitor is a short at the step: both its nodes jump by −0.5 V, and the
    bus gives the bias's return, −0.5 mA through the bias source, no more. The published engine left both nodes where
    they were, with 7.5·10³³ A in the bus."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "bus", "0", 10.0),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, CJO=1e-10, VJ=0.7, M=0.4), 298.15), "DB", "0", "bus"),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-9, N=1.0, RS=0.0, TT=1e-6), 298.15), "D", "y", "bus"),
          K.Capacitor("C2", "x", "y", 1e-6), K.VSource("B", "bb", "bus", -reverse), K.Resistor("RB", "bb", "y", 1e3),
          K.VSource("G", "g", "0", K.Step(1e-6, 0.0, -1.0)), K.Resistor("RG", "g", "x", 1e3))
    tr = c.transient(1.3e-6, t0=0.9e-6, start="dc", reltol=1e-4, error_norm="states")
    before, tr.t = tr.x.copy(), 1e-6
    tr._reinit()
    jump = tr.x - before
    assert jump[c.node("x")] == pytest.approx(-0.5, abs=1e-5), jump
    assert jump[c.node("y")] == pytest.approx(-0.5, abs=1e-5) and abs(jump[c.node("bus")]) < 1e-12, jump
    assert jump[c.node("V.i")] == pytest.approx(0.5e-3, rel=1e-4), jump


@pytest.mark.parametrize("stray", [0.0, 1e-19, 1e-17, 1e-16, 1e-12])
def test_a_stray_capacitance_beside_an_ideal_bus_is_no_jump(stray):
    """(review circuit-newton, S-5) One P7 from an ideal 400 V bus to 40 Ω turns on, with a stray capacitance from its
    source node to ground, from none to 1 pF: the node keeps its 27 µV and the bus gives the capacitances' current, less
    than 0.2 mA. The published engine, and the first versions of its fix, refused some of these by the rounding."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("VB", "bus", "0", 400.0), K.Resistor("RL", "m", "0", 40.0), K.Resistor("RG", "d", "gt", 10.0),
          CD.as_element(CD.DEVICES["ipp60r180p7"]["make"](25.0), "Q", "bus", "gt", "m"),
          K.VSource("GD", "d", "m", K.Step(1e-6, -5.0, 12.0)), *([K.Capacitor("CS", "m", "0", stray)] if stray else []))
    tr = c.transient(2e-6, t0=0.9e-6, start="dc", reltol=1e-3, error_norm="states")
    before, tr.t = tr.x.copy(), 1e-6
    tr._reinit()
    m, i = c.node("m"), c.node("VB.i")
    assert tr.x[m] == pytest.approx(before[m], abs=1e-7) and before[m] == pytest.approx(2.67e-5, rel=0.01), tr.x[m]
    assert abs(tr.x[i]) < 2e-4, tr.x[i]


def test_an_ideal_sine_starts_across_a_junctions_capacitance():
    """[error in earlier] (review circuit-newton) A sine from 0.6 µs on, from a source without resistance across a
    junction of 100 pF and 1 kΩ: its start is a breakpoint at which nothing jumps, refused by the published engine as
    ``circuit.singular_restart``. Right after it the source gives the junction's C dv/dt: C_j0 ω V̂ = 0.628 mA."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.Sine(1e5, peak=10.0, start=0.6e-6)), K.Resistor("R", "a", "0", 1e3),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, CJO=1e-10, VJ=0.7, M=0.4), 298.15), "D", "0", "a"))
    tr = c.transient(1.1e-6, t0=0.5e-6, start="dc", reltol=1e-4)
    seen, reinit = [], tr._reinit

    def watched(*a):
        reinit(*a)
        seen.append(tr.x.copy())
    tr._reinit = watched
    tr.run()
    assert abs(seen[0][c.node("V.i")]) == pytest.approx(1e-10 * 2 * math.pi * 1e5 * 10.0, rel=1e-3), seen[0]
    assert tr.x[c.node("a")] == pytest.approx(10.0 * math.sin(2 * math.pi * 1e5 * 0.5e-6), rel=1e-9), tr.x


def test_a_small_capacitance_in_a_floating_group_keeps_its_current_at_a_restart():
    """(review circuit-newton, F-1) 10 V through 10 Ω onto a node with 1 mF and 1 pF, each to 10 Ω to ground; beside
    them 1 mF in series with 1 nF, a weakly grounded pair whose small singular value is not the first group's. At the
    step the capacitors are shorts, so v_s = 10/(3 + 10⁻⁵) V: the 1 pF's 0.33 A counts in full. A version of the split
    that dropped small entries gave 5.0 V."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Step(1e-6, 0.0, 10.0), r_out=10.0), K.Capacitor("C1", "s", "e", 1e-3),
          K.Resistor("RE", "e", "0", 10.0), K.Capacitor("CS", "s", "a", 1e-12), K.Resistor("RA", "a", "0", 10.0),
          K.Resistor("R2", "s", "x", 1e6), K.Capacitor("C2", "x", "y", 1e-3), K.Capacitor("CW", "y", "0", 1e-9),
          K.Resistor("RY", "y", "0", 1e6))
    tr = c.transient(1.1e-6, start="zero", reltol=1e-3, error_norm="states")
    tr.x[:] = 0.0
    tr.t = 1e-6
    tr._reinit()
    assert tr.x[c.node("s")] == pytest.approx(10.0 / (3.0 + 1e-5), rel=1e-6), tr.x


def test_the_factored_solver_measures_the_rounding_by_the_present_matrix(monkeypatch):
    """(review circuit-newton, N-1, F-3) The matrix by which ``_newton`` calls a residual rounding is the stage's own
    Jacobian, not that of the last factorisation (made where a junction overshot, it passed 270 A)."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.Sine(1e5, peak=5.0), r_out=10.0), K.Capacitor("CO", "k", "0", 1e-9),
          CD.as_element(CD.Diode(CD.D1N4007, 300.15), "D", "a", "k"),
          K.Resistor("R", "k", "0", 1e3))
    tr = c.transient(1e-5, start="dc", reltol=1e-4, solver="factored")
    newton, now, seen, at_roundoff = tr._newton, {}, [], K._at_roundoff

    def watched(x, t, left, a, rhs, base):
        now.update(t=t, left=left, a=a)
        return newton(x, t, left, a, rhs, base)

    def spy(R, J, x, rhs, atol):
        if now:
            _, _, Jq, Jf = c._eval(x, now["t"], K.Ctx(left=now["left"], nolimit=True))
            seen.append(np.max(np.abs(J - (Jq + now["a"] * Jf)) / (np.abs(J).max(axis=1)[:, None])))
        return at_roundoff(R, J, x, rhs, atol)
    tr._newton = watched
    monkeypatch.setattr(K, "_at_roundoff", spy)
    tr.run()
    assert len(seen) > 100 and max(seen) < 1e-9, (len(seen), max(seen))


def test_a_jump_of_an_ideal_source_across_capacitances_is_refused_by_name():
    """[error in earlier] (review circuit-newton, R-4) The bus itself steps 400 → 410 V across the output capacitances:
    no finite current does that. It was refused as a stall («the end of a charge-control diode's recovery»); now
    ``circuit.singular_restart`` names the source's current."""
    from lfphys.codes import code_of as _code
    from lfphys.theories.approx import circuits as K
    with pytest.raises(RuntimeError) as e:
        _restarts(_half_bridge(K.DC(12.0), bus=K.Step(1e-6, 400.0, 410.0)))
    assert _code(e.value) == "circuit.singular_restart" and "VB.i" in e.value.data["unknowns"], e.value


@pytest.mark.parametrize("r_out", [0.0, 1e-3, 0.1])
@pytest.mark.parametrize("rs", [0.0415, 0.5])
def test_a_junction_that_an_edge_turns_on_takes_no_charge_from_the_bus(rs, r_out):
    """[error in earlier] (review circuit-newton, the fifth round) An edge of 8 V through 50 Ω and 1 µF onto a node held
    1.5 V below a 70 V bus through 50 Ω and joined to the bus by a diode with RS and TT, without CJO: the diode turns
    on. Its junction is quasi-static before the edge; the restart gave it at once the diffusion charge of its new
    current, out of the bus's 16 pF: the bus rose by 2.16 V, −2156 A in its 1 mΩ. Now the junction's charge grows over
    the steps after the edge: right after it the diode takes the current of the two resistors (0.11 A) and the bus
    stands at 70 V; an ideal bus gives that current (refused by the published engine). A microsecond later the diode
    carries what Shockley's law gives."""
    from lfphys.theories.approx import circuits as K
    diode = CD.Diode(CD.DiodeModel(IS=1e-9, N=1.0, TT=1e-7, RS=rs), 298.15)
    c = K.Circuit()
    c.add(K.VSource("V", "bus", "0", 70.0, r_out=r_out),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, CJO=1e-10, VJ=0.7, M=0.4), 298.15), "DB", "0", "bus"),
          K.VSource("G", "g", "0", K.Step(1e-6, 0.0, 8.0)), K.Resistor("RX", "g", "x", 50.0),
          K.Capacitor("C2", "x", "y", 1e-6), K.Resistor("RY", "bb", "y", 50.0), K.VSource("B", "bb", "0", 68.5),
          CD.as_element(diode, "D", "y", "bus"))
    c.compile()
    start = np.array([{"bus": 70.0, "y": 68.5, "bb": 68.5, "D.j": 68.5}.get(n, 0.0) for n in c.unknowns])
    tr = c.transient(2e-6, t0=0.9e-6, start=start, reltol=1e-4, error_norm="states")
    seen, reinit = [], tr._reinit

    def watched(*a):
        reinit(*a)
        seen.append(tr.x.copy())
    tr._reinit = watched
    tr.run()
    bus, x, y, i, j = (c.node(n) for n in ("bus", "x", "y", "V.i", "D.j"))
    a, e = seen[0], tr.x
    i_d = (8.0 - a[x]) / 50.0 + (68.5 - a[y]) / 50.0
    assert len(seen) == 1 and 0.10 < i_d < 0.12 and a[y] - a[j] == pytest.approx(rs * i_d, rel=1e-6), (a, i_d)
    assert a[bus] == pytest.approx(70.0, abs=1e-6) and -1.5 < a[j] - a[bus] < 0.0, a
    assert a[i] == pytest.approx(-i_d if r_out == 0.0 else 0.0, abs=1e-6), (a[i], i_d)
    i_d = (e[y] - e[j]) / rs
    assert i_d == pytest.approx(diode.IS * math.expm1((e[j] - e[bus]) / diode.nvt), rel=0.01) and i_d > 0.07, e
    assert tr.energy()["relative"] < 1e-7, tr.energy()["relative"]


@pytest.mark.parametrize("on_the_bus", ["1n4007", "100 pF"])
def test_a_clamp_beside_an_ideal_bus_is_solved_at_the_edge(on_the_bus):
    """(review circuit-newton, the fourth round) An ideal 10 V bus with a junction across it; beside it 0 → 5 V through
    1 kΩ onto a clamp diode without charges: right after the edge and to the end 0.59769 V, (5 V − v)/R = I_S(e^((v −
    R_S i)/(N V_t)) − 1), and the diode takes v·i for 2 µs. A version of the fix stopped Newton at one linearised step
    (4.9999 V; 8·10¹⁹ J in the ledger): with the bus's source missing from the residual it had called it rounding."""
    from scipy.optimize import brentq
    from lfphys.theories.approx import circuits as K
    bus = CD.D1N4007 if on_the_bus == "1n4007" else CD.DiodeModel(IS=1e-12, CJO=1e-10, VJ=0.7, M=0.4)
    clamp = CD.Diode(CD.DiodeModel(IS=1e-9, N=1.5, RS=0.05), 298.15)
    c = K.Circuit()
    c.add(K.VSource("VB", "bus", "0", 10.0), CD.as_element(CD.Diode(bus, 298.15), "DB", "0", "bus"),
          K.Resistor("RB", "bus", "0", 1e3), K.VSource("G", "g", "0", K.Step(1e-6, 0.0, 5.0)),
          K.Resistor("RG", "g", "y", 1e3), CD.as_element(clamp, "D", "y", "0"))
    seen, tr = _restarts(c)
    v = brentq(lambda v: clamp.IS * math.expm1((v - 0.05 * (5.0 - v) / 1e3) / clamp.nvt) - (5.0 - v) / 1e3, 0.0, 1.0)
    y = c.node("y")
    assert v == pytest.approx(0.59769, abs=1e-5) and len(seen) == 1
    assert seen[0][2][y] == pytest.approx(v, abs=1e-7) and tr.x[y] == pytest.approx(v, abs=1e-7), (seen, tr.x)
    assert tr.energy()["elements"]["D"]["dissipated"] == pytest.approx(v * (5.0 - v) / 1e3 * 2e-6, rel=1e-6)


def _limited_supply(before, after, limit=1.0, turned=False):
    """A supply without output resistance that steps at 1 µs, across a junction (C_j0 1 nF, reverse-biased) and 100
    Ω."""
    from lfphys.theories.approx import circuits as K
    d = CD.Diode(CD.DiodeModel(IS=1e-12, CJO=1e-9, VJ=0.7, M=0.4), 298.15)
    c = K.Circuit()
    c.add(K.VSource("P", *(("0", "s") if turned else ("s", "0")), K.Step(1e-6, before, after), i_limit=limit),
          CD.as_element(d, "D", *(("s", "0") if turned else ("0", "s"))), K.Resistor("R", "s", "0", 100.0))
    return c


@pytest.mark.parametrize("before, after", [(0.0, 10.0), (5.0, 5.5), (0.0, 0.5)])
@pytest.mark.parametrize("norm, turned", [("all", False), ("states", False), ("all", True)])
def test_a_supply_with_a_current_limit_charges_a_capacitance_at_its_limit(before, after, norm, turned):
    """[error in earlier] (review circuit-newton, the fourth to sixth rounds) A supply without output resistance, 1 A at
    most, is switched to a higher voltage across a junction and 100 Ω: no impulse, its current limit forbids it. It
    starts in constant current, the voltage follows an independent integration of q̇ = 1 A − v/R (scipy), and it is at
    its voltage after ∫C dv/(1 A − v/R): 5.04 ns for 0 to 10 V. There its current falls at once to v/R; the run
    re-initialises at that moment. The published engine refused the circuit. A version of the fix stepped over the whole
    charging with the error test of the states (the ledger off by 1.1 % to 160 %), and with the other stalled at the
    arrival. An ideal source without a limit is refused still, and so is this one when its voltage steps down: it takes
    no charge back."""
    c = _limited_supply(before, after, turned=turned)
    s, i, sign = c.node("s"), c.node("P.i"), -1.0 if turned else 1.0
    C = lambda v: 1e-9 * (1.0 + v / 0.7) ** -0.4
    arrival = quad(lambda v: C(v) / (1.0 - v / 100.0), before, after)[0]
    ts = 1e-6 + np.append(arrival * np.array([0.2, 0.4, 0.6, 0.8, 0.9]), 2e-8)
    tr = c.transient(1.1e-6, t0=0.9e-6, start="dc", reltol=1e-6, t_points=ts, error_norm=norm)
    seen, reinit = [], tr._reinit

    def watched(*a):
        reinit(*a)
        seen.append((tr.t, tr.x.copy()))
    tr._reinit = watched
    out = tr.run()
    (t0, x0), (t1, x1) = seen
    assert t0 == 1e-6 and sign * x0[s] == pytest.approx(before, abs=1e-9) and x0[i] == pytest.approx(1.0, rel=1e-9), seen
    assert t1 - 1e-6 == pytest.approx(arrival, rel=1e-5) and sign * x1[s] == pytest.approx(after, rel=1e-9), seen
    assert x1[i] == pytest.approx(after / 100.0, rel=1e-6), seen
    sol = solve_ivp(lambda t, v: [(1.0 - v[0] / 100.0) / C(v[0])], (0.0, arrival), [before], rtol=1e-10, atol=1e-12,
                    dense_output=True)
    at = [np.flatnonzero(out["t"] == t)[0] for t in ts]
    assert sign * out["v"]["s"][at[:5]] == pytest.approx(sol.sol(ts[:5] - 1e-6)[0], rel=1e-4)
    assert sign * out["v"]["s"][at[5]] == pytest.approx(after, rel=1e-9)
    assert out["i"]["P"][at[5]] == pytest.approx(-after / 100.0, rel=1e-6)        # (into its positive terminal)
    assert not tr.stall_times and not out["events"] and tr.energy()["relative"] < 1e-3, (tr.stall_times, tr.energy())


def test_a_supply_gives_no_impulse_and_takes_none():
    """Beside the test above: without a current limit, and with one when its voltage steps down."""
    for c in (_limited_supply(0.0, 10.0, None), _limited_supply(5.5, 5.0)):
        with pytest.raises(RuntimeError) as e:
            c.transient(1.1e-6, t0=0.9e-6, start="dc", reltol=1e-6).run()
        assert code_of(e.value) == "circuit.singular_restart" and "P.i" in e.value.data["unknowns"], e.value


@pytest.mark.parametrize("reltol", [1e-3, 1e-4, 1e-6])
@pytest.mark.parametrize("volts, amps", [(12.0, 1.0), (300.0, 2.0)])
def test_a_limited_supply_switched_on_across_a_mosfet_arrives_once(volts, amps, reltol):
    """[error in earlier] (review circuit-newton, the sixth round) A supply with a current limit switched on across an
    off IPP60R180P7: at its limit until the MOSFET's output charge is full, ∫C_oss dv/I. A version of the fix stalled at
    the arrival without end, 10⁻¹⁸ s further each time (the current's fall from the limit passes no error test, and the
    step across it left a q̇ that threw the next one back); the published engine refused it."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("P", "s", "0", K.Step(1e-6, 0.0, volts), i_limit=amps),
          CD.as_element(CD.DEVICES["ipp60r180p7"]["make"](25.0), "Q", "s", "g", "0"), K.Resistor("RG", "g", "0", 0.1),
          K.Resistor("RL", "s", "0", 1e6))
    tr = c.transient(2e-6, t0=0.5e-6, start="dc", reltol=reltol)
    out = tr.run()
    v, k = out["v"]["s"], int(np.argmax(out["v"]["s"] >= volts * (1.0 - 1e-9)))
    given = -np.trapezoid(out["i"]["P"], out["t"])
    assert not tr.stall_times and tr.stats["steps"] < 1000, tr.stats
    assert v[-1] == pytest.approx(volts, rel=1e-9) and np.max(v) < volts * (1.0 + 1e-6)
    assert np.all(-out["i"]["P"][k + 1:] < 1e-3 * amps) and given == pytest.approx(amps * (out["t"][k] - 1e-6), rel=0.02)
    assert tr.energy()["relative"] < 0.01, tr.energy()["relative"]


@pytest.mark.parametrize("beside", ["nothing", "bus"])
@pytest.mark.parametrize("volts, amps, farads, ohms, reltol", [
    (1.4994953645395002, 1.8767435029010826, 2.3659168689182937e-11, 3729.76, 1e-4),
    (0.263265425111125, 0.10513534162519371, 2.8465744774952043e-12, 494.702, 1e-6)])
def test_a_limited_supply_arrives_late_in_a_run(volts, amps, farads, ohms, reltol, beside):
    """[error in earlier] (found 2026-12-28 on random supplies, 39 of 1105) At t = 1 s the shortest step is 10⁻¹⁵ s, and
    the arrival of a supply at its voltage is located to four of them: at its limit it has then gone 0.1 mV past it. A
    version of the fix took that charge, 2·10⁻¹⁵ C, for an impulse and refused the run (``circuit.singular_restart``);
    ``beside`` a bus on the other side of a blocking junction, whose source takes its share of it."""
    from lfphys.theories.approx import circuits as K

    def diode(name, a, b):
        return CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, CJO=farads, VJ=0.7, M=0.4), 298.15), name, a, b)
    span = farads * volts / amps
    c = K.Circuit()
    c.add(K.VSource("P", "s", "0", K.Step(1.0, 0.0, volts), i_limit=amps), diode("D", "0", "s"),
          K.Resistor("R", "s", "0", ohms))
    if beside == "bus":
        c.add(K.VSource("VB", "bus", "0", 10.0), diode("DB", "s", "bus"))
    tr = c.transient(1.0 + 3 * span, t0=1.0 - span, start="dc", reltol=reltol, error_norm="states")
    out = tr.run()
    v, i = out["v"]["s"], -out["i"]["P"]
    assert v[-1] == pytest.approx(volts, rel=1e-9) and np.max(v) < volts * (1.0 + 1e-3), np.max(v) / volts - 1.0
    assert np.max(i) == pytest.approx(amps, rel=1e-9) and i[-1] == pytest.approx(volts / ohms, rel=1e-3)


@pytest.mark.parametrize("norm", ["all", "states"])
def test_an_action_at_a_limited_supplys_own_edge_is_applied(norm):
    """[error in earlier] (review circuit-newton, the seventh round) A supply at its current limit whose voltage falls
    from 10 V to 1 V when the user acts on the circuit: the event of its arrival, taken at the voltage after the edge,
    took the edge's place, and the action was never called. A PWM of the same voltages with an action at every edge."""
    from lfphys.theories.approx import circuits as K

    def fired(w, times, t_end):
        seen = []
        c = K.Circuit()
        c.add(K.VSource("P", "s", "0", w, i_limit=0.05), K.Resistor("R", "s", "0", 100.0), K.Resistor("R2", "s", "x", 1e3),
              K.Capacitor("C", "x", "0", 1e-7))
        tr = c.transient(t_end, start="dc", reltol=1e-5, error_norm=norm,
                         events=[(t, lambda c_, t=t: seen.append(t)) for t in times])
        out = tr.run()
        return seen, [e["t"] for e in out["events"] if e["kind"] == "action"]
    assert fired(K.Step(1e-3, 10.0, 1.0), [1e-3], 1.2e-3) == ([1e-3], [1e-3])
    pwm, t, edges = K.PWM(1e4, 0.5, high=10.0, low=1.0), 0.0, []
    while (t := pwm.next_break(t)) < 1e-3:
        edges.append(t)
    assert len(edges) >= 18 and fired(pwm, edges, 1e-3) == (edges, edges)


@pytest.mark.parametrize("again", [1.05, 1.5, 3.0])
def test_a_limited_supply_that_steps_up_again(again):
    """[error in earlier] (review circuit-newton, the seventh round) A supply of 1 A at most steps to 5 V and then to
    10 V, after 1.05, 1.5 or 3 times what the first charging takes: a re-initialisation at each step and at each
    arrival. With the error test of the states an arrival within the step that ends at the second edge was stepped
    over (the energy it gives 2 % off)."""
    from lfphys.theories.approx import circuits as K
    C = lambda v: 1e-9 * (1.0 + v / 0.7) ** -0.4
    first = quad(lambda v: C(v) / (1.0 - v / 100.0), 0.0, 5.0)[0]
    t2 = 1e-6 + again * first
    c = _limited_supply(0.0, 5.0)
    c["P"].w = _stairs(t2)
    tr = c.transient(t2 + 2e-8, t0=0.9e-6, start="dc", reltol=1e-5, error_norm="states")
    out = tr.run()
    second = quad(lambda v: C(v) / (1.0 - v / 100.0), 5.0, 10.0)[0]
    # 1 A at the node's voltage while it charges, v²/R at rest
    charging = quad(lambda v: v * C(v) / (1.0 - v / 100.0), 0.0, 10.0, points=[5.0])[0]
    given = charging + 0.25 * (again - 1.0) * first + 1.0 * (2e-8 - second)
    assert tr.stats["restarts"] == 5 and not tr.stall_times and not out["events"], tr.stats
    assert tr.energy()["generated"] == pytest.approx(given, rel=2e-3) and tr.energy()["relative"] < 1e-3


def _stairs(t2):
    """0 V, 5 V from 1 µs on, 10 V from t2 on."""
    from lfphys.theories.approx import circuits as K

    class Stairs(K.Waveform):
        def value(self, t, left=False):
            return 5.0 * sum(t > b or (t == b and not left) for b in (1e-6, t2))

        def next_break(self, t):
            return next((b for b in (1e-6, t2) if b > t), math.inf)

        def slope(self, t, h=0.0):
            return 0.0
    return Stairs()


def test_an_ideal_sine_across_a_junction_with_the_default_error_test():
    """[error in earlier] (review circuit-newton, the seventh round) 5 V + 3 V sin at 1 MHz across 1 nF and 100 Ω, 1 ms
    after the time's origin, with a step of 10⁻¹⁴ s between two breakpoints. The time is rounded to 2·10⁻¹⁹ s there, and
    the source's current C·dv/dt with it: refused as a stall by a version of the fix that knew the charge's rounding
    only (and by the published engine at the start)."""
    c = _limited_supply(0.0, 0.0, None)
    from lfphys.theories.approx import circuits as K
    c["P"].w = K.Sine(1e6, peak=3.0, offset=5.0)
    tr = c.transient(1e-3 + 1e-6, t0=1e-3, start="dc", reltol=1e-6, breakpoints=[1e-3 + 2e-7, 1e-3 + 2e-7 + 1e-14])
    out = tr.run()
    assert not tr.stall_times and tr.stats["steps"] < 2000 and tr.energy()["relative"] < 1e-3, tr.stats
    t, v = out["t"], out["v"]["s"]
    want = v / 100.0 + 1e-9 * (1.0 + v / 0.7) ** -0.4 * 3.0 * 2e6 * math.pi * np.cos(2e6 * math.pi * t)
    k = (t > 1e-3 + 1e-8) & ((t < 1e-3 + 1.9e-7) | (t > 1e-3 + 2.1e-7))
    assert np.max(np.abs(-out["i"]["P"] - want)[k]) < 2e-3 * np.max(want)


def _stacked(first, second, limits, farads, ohms):
    """Two limited ideal supplies one on the other, a diode's junction capacitance and a load at each."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("P0", "a", "0", first, i_limit=limits[0]), K.VSource("P1", "b", "a", second, i_limit=limits[1]))
    for n, cj, r in zip("ab", farads, ohms):
        c.add(CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-18, CJO=cj, VJ=0.7, M=0.4), 298.15), "D" + n, "0", n),
              K.Resistor("R" + n, n, "0", r))
    return c


def test_a_supply_at_its_limit_stays_there_while_another_arrives():
    """[error in earlier] (review circuit-newton, the eighth round) Two stacked supplies, 9.7 V (1.9 A at most) and 6.7
    V (3.7 A), on 0.7 and 0.8 µF; the first begins a sine of 5 MHz and 5.6 V, both are at their limits at once, 10⁻¹³ V
    below their voltages, and the second arrives. The re-initialisation left the first one's mode to the state it was
    solving for: the rounding of that turned it over, and no equation was left for its current (refused, index 2)."""
    from lfphys.theories.approx import circuits as K
    c = _stacked(K.Sine(5e6, peak=5.6, offset=9.7, start=1e-3), 6.7, (1.9, 3.7), (7e-7, 8e-7), (1e6, 21.0))
    tr = c.transient(1e-3 + 1e-6, t0=1e-3 - 1e-7, start="dc", reltol=1e-6, error_norm="states")
    out = tr.run()
    late = out["t"] > 1e-3
    assert np.all(out["x"][late, c.unknowns.index("P0.i")] < 1.9 * (1 + 1e-9))
    assert not tr.stall_times and tr.stats["steps"] < 5000 and tr.energy()["relative"] < 1e-3, tr.stats


def test_a_supply_that_cannot_jump_hundreds_of_volts_goes_to_its_limit():
    """[error in earlier] (review circuit-newton, the eighth round) 3 A into 50 nF, a second supply (4 A) from there
    into 1 µF steps from 100 to 400 V. The state in which it would have jumped, with the first node 280 V below the
    ground behind a junction without series resistance, is only looked at: Newton's step there is limited to N·V_t ln(…)
    an iteration, and the run was refused as not converging. The supply charges its node at 4 A."""
    from lfphys.theories.approx import circuits as K
    c = _stacked(K.Step(1e-6, 0.0, 400.0), K.Step(1.2e-6, 100.0, 400.0), (3.0, 4.0), (5e-8, 1e-6), (300.0, 64.0))
    c["P1"].r_scale = 1e3
    tr = c.transient(1e-5, t0=0.5e-6, start="dc", reltol=1e-4, error_norm="states")
    out = tr.run()
    i = out["x"][out["t"] > 1.2e-6, c.unknowns.index("P1.i")]
    assert i == pytest.approx(4.0, rel=1e-6) and tr.energy()["relative"] < 1e-3 and not tr.stall_times, tr.stats


def test_supplies_go_to_their_limits_and_back_one_at_a_time():
    """[error in earlier] (review circuit-newton, the ninth round) Two supplies, 10 and 15 V, 1 A at most each, charge 10
    µF each; their returns meet, over 0.1 Ω each, at a node that 1 Ω holds to the ground until 10 µs. Then only 1 kΩ is
    left, and the first one stands at its voltage and takes back the second one's 1 A. A version of the fix changed both
    over at once, let none change back, and refused the circuit; the published engine runs it."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    for k, volts in (("0", 10.0), ("1", 15.0)):
        c.add(K.VSource("P" + k, "a" + k, "n" + k, volts, i_limit=1.0), K.Resistor("RL" + k, "a" + k, "0", 1e3),
              CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-18, CJO=1e-5, VJ=0.7, M=0.4), 298.15), "D" + k, "0", "a" + k),
              K.Resistor("Rn" + k, "n" + k, "m", 0.1))
    c.add(K.Resistor("Rm", "m", "0", 1e3),
          K.Switch("S", "m", "0", r_on=1.0, r_off=1e12, schedule=[(1e-5, False)], closed=True))
    tr = c.transient(2e-5, start="zero", reltol=1e-6, error_norm="states")
    out = tr.run()
    k = np.searchsorted(out["t"], 1.0000001e-5)
    v = {n: out["v"]["a" + n][k] - out["v"]["n" + n][k] for n in "01"}
    i = {n: out["x"][k, c.unknowns.index("P" + n + ".i")] for n in "01"}
    assert v["0"] == pytest.approx(10.0, rel=1e-6) and i["1"] == pytest.approx(1.0, rel=1e-6), (v, i)
    # Kirchhoff's law at m: what the two do not give each other goes through 1 kΩ, on which a common 9 V stand
    assert i["0"] == pytest.approx(-0.9911, abs=1e-4) and v["1"] == pytest.approx(10.2541, abs=1e-3), (v, i)


def test_a_supply_leaves_its_limit_where_a_nodes_voltage_may_jump():
    """A supply of 10 V, 1 A at most, charges 1 µF whose other side hangs on the ground by 1 Ω; at 10 µs a switch puts 1
    kΩ there. At 1 A the supply would stand at 1010 V: it goes over to its voltage at once, and what the load draws."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("P", "a", "n", 10.0, i_limit=1.0),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-18, CJO=1e-5, VJ=0.7, M=0.4), 298.15), "D", "0", "a"),
          K.Resistor("RL", "a", "0", 1e3), K.Resistor("Rn", "n", "0", 1e3),
          K.Switch("S", "n", "0", r_on=1.0, r_off=1e12, schedule=[(1e-5, False)], closed=True))
    tr = c.transient(2e-5, start="zero", reltol=1e-6, error_norm="states")
    out = tr.run()
    v = out["v"]["a"] - out["v"]["n"]
    before, after = out["t"] < 1e-5, out["t"] > 1e-5
    assert out["x"][before, c.unknowns.index("P.i")][5:] == pytest.approx(1.0, rel=1e-9) and np.all(v[before] < 9.0)
    assert v[after] == pytest.approx(10.0, rel=1e-9) and np.all(out["x"][after, c.unknowns.index("P.i")] < 0.02)


@pytest.mark.parametrize("other", ["reverse", "idle"])
@pytest.mark.parametrize("reltol", [1e-4, 1e-6])
def test_a_limited_supply_charges_a_capacitor_with_a_series_resistance_through_a_diode(other, reltol):
    """[error in earlier] (review circuit-newton, the seventh round) 5 V, 1 A at most, through a 1N4007 into 200 nF with
    50 mΩ in series, and a second 1N4007 at the output that blocks: from the ground, or from a second supply still at
    0 V. The supply is held at its limit within a step and its arrival at 5 V is an event: before, the fall of its
    current refused every step across it, or Newton did not converge at the corner. With the idle supply no stage at
    its rounding was accepted (the terms of its row are 0). The published engine refused most pairs of supplies."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("P1", "a", "0", K.Step(1e-5, 0.0, 5.0), i_limit=1.0),
          CD.as_element(CD.Diode(CD.D1N4007, 298.15), "D1", "a", "o"),
          K.Capacitor("Co", "o", "0", 2e-7, esr=0.05), K.Resistor("R", "o", "0", 220.0), K.Resistor("Ra", "a", "0", 1e4),
          CD.as_element(CD.Diode(CD.D1N4007, 298.15), "D2", "b" if other == "idle" else "0", "o"))
    if other == "idle":
        c.add(K.VSource("P2", "b", "0", K.Step(1.0, 0.0, 6.0), i_limit=0.65), K.Resistor("Rb", "b", "0", 1e4))
    tr = c.transient(2.5e-5, start="zero", reltol=reltol, error_norm="states")
    out = tr.run()
    v, i = out["v"]["a"], -out["i"]["P1"]
    k = int(np.argmax(v >= 5.0 * (1.0 - 1e-9)))
    assert not tr.stall_times and tr.stats["steps"] < 1000 and tr.energy()["relative"] < 1e-3, tr.stats
    assert np.max(v) < 5.0 * (1.0 + 1e-6) and i[(out["t"] > 1e-5) & (v < 4.99)] == pytest.approx(1.0, rel=1e-6)
    # 1 A less the leaks of the two resistors has charged the capacitor to 5 V less the diode's 0.8 V
    q = np.trapezoid(i[:k + 1] - out["i"]["R"][:k + 1] - out["i"]["Ra"][:k + 1], out["t"][:k + 1])
    assert q / 2e-7 == pytest.approx(out["v"]["o"][k] - 0.05 * (1.0 - out["i"]["R"][k] - out["i"]["Ra"][k]), rel=0.02)


@pytest.mark.parametrize("start, volts, cap", [("zero", 48.0, 1e-7), ("dc", 48.0, 1e-7), ("dc", 12.0, 2.35e-9)])
def test_a_capacitor_charged_beside_a_blocking_mosfet(start, volts, cap):
    """[error in earlier] (review circuit-newton, the seventh round) A capacitor charged from an ideal source through a
    1N4007, an off IPP60R180P7 across it. At a stall the second backward Euler step held the slow charges, and the
    junction of the MOSFET's body diode, relaxing towards nodes that stood still, lost its C·dv/dt: refused (39 of 84
    such circuits)."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", volts if start == "zero" else K.Step(1e-3, 0.0, volts)),
          CD.as_element(CD.Diode(CD.D1N4007, 298.15), "D", "a", "o"), K.Resistor("R", "o", "0", 1e6),
          K.Capacitor("C", "o", "0", cap), CD.as_element(CD.DEVICES["ipp60r180p7"]["make"](25.0), "Q", "o", "g", "0"),
          K.Resistor("Rg", "g", "0", 30.0))
    tr = c.transient(5e-3, start=start, reltol=1e-4, error_norm="states")
    out = tr.run()
    assert volts - 0.9 < out["v"]["o"][-1] < volts and len(tr.stall_times) <= 2, (out["v"]["o"][-1], tr.stall_times)
    assert tr.energy()["relative"] < 5e-3 and tr.tellegen_excess < 1e-6


@pytest.mark.parametrize("part, volts, reltol", [("ipp60r180p7", 12.0, 1e-3), ("ipp60r180p7", 12.0, 1e-4),
                                                 ("ipp60r180p7", 400.0, 1e-4), ("ipa60r280cfd7", 48.0, 1e-3)])
def test_a_half_bridge_on_an_ideal_bus_runs_with_the_default_error_test(part, volts, reltol):
    """[error in earlier] (review circuit-newton, the sixth round) Two MOSFETs across an ideal source, their gates on a
    PWM of 12 and −5 V behind 8 Ω, every unknown in the error test. The source's current is C·dv/dt of its node: on a
    step of 10⁻²⁰ s the rounding of the charge is 0.08 A of it, which no step passes at a tolerance of 10⁻³ A. The
    published engine refused such runs as a stall, and a version of the fix stalled again and again, 10⁻²⁰ s further
    each time, without end. Now the estimate of an algebraic unknown (no charge depends on it) that is within a bound of
    its own rounding refuses no step: the same waveforms as with the error test of the states."""
    from lfphys.theories.approx import circuits as K

    def run(norm, tol):
        q = [CD.as_element(CD.DEVICES[part]["make"](25.0), n, *w) for n, w in
             (("QH", ("bus", "gH", "m")), ("QL", ("m", "gL", "0")))]
        gate = dict(high=12.0, low=-5.0, dead=2e-7)
        c = K.Circuit()
        c.add(K.VSource("VB", "bus", "0", volts), *q, K.Resistor("RO", "m", "0", volts / 4.0),
              K.VSource("GH", "dH", "m", K.PWM(5.8e4, 0.5, **gate)), K.Resistor("RH", "dH", "gH", 8.0),
              K.VSource("GL", "dL", "0", K.PWM(5.8e4, 0.5, complement=True, **gate)), K.Resistor("RL", "dL", "gL", 8.0))
        tr = c.transient(1e-7, start="dc", reltol=tol, error_norm=norm, t_points=np.linspace(1e-8, 1e-7, 10))
        return tr, tr.run()
    tr, out = run("all", reltol)
    assert not tr.stall_times and tr.t == 1e-7 and tr.stats["steps"] < 1000, tr.stats
    assert tr.energy()["relative"] < 1e-3 and tr.tellegen_excess < 1e-9
    ref = run("states", 1e-6)[1]
    for n in ("m", "gH", "gL"):
        assert out["v"][n] == pytest.approx(ref["v"][n], abs=20.0 * reltol * volts + 1e-3), n


def _coupled_clamp(rs, cjo, cap):
    """A coupling capacitor between two resistors, a clamp diode through 100 kΩ at its other side: (the diode, the
    circuit). At 1 µs the source steps by −5 V."""
    from lfphys.theories.approx import circuits as K
    d = CD.Diode(CD.DiodeModel(IS=1e-9, N=1.0, RS=rs, CJO=cjo, TT=1e-6), 298.15)
    c = K.Circuit()
    c.add(K.VSource("G", "g", "0", K.Step(1e-6, 0.0, -5.0), r_out=50.0), K.Resistor("RG", "g", "x", 1e3),
          K.VSource("B", "b", "0", 1.0, r_out=50.0), K.Resistor("RB", "b", "y", 1e3), K.Capacitor("CC", "x", "y", cap),
          CD.as_element(d, "D", "z", "y"), K.Resistor("RZ", "z", "0", 1e5))
    return d, c


@pytest.mark.parametrize("rs, cjo, cap", [(0.0, 0.0, 1e-5), (0.05, 0.0, 1e-5), (0.0, 1e-12, 1e-5), (0.0, 1e-12, 4e-3),
                                          (0.0, 0.0, 1e-4)])
def test_a_large_capacitance_beside_a_junctions_small_one(rs, cjo, cap):
    """[error in earlier] (review circuit-newton, the sixth and seventh rounds) A coupling capacitor of 10 µF and a
    clamp diode at its other side, whose own node holds nothing while it blocks. The rounding of the large charge, 10⁻²¹
    C, stood at the two nodes the capacitor joins as a voltage of 5 mV on a step of 10⁻¹⁵ s, and an ideal junction needs
    such steps to turn on: the published engine refused such runs or ended in nonsense, versions of the fix crept on or
    were excused from the error test. Now each element's charge is differenced before it is added at the nodes, where
    its rounding cancels. The diode begins to conduct: the capacitor keeps its voltage (but for 2 mV of the 10 µF), and
    the node stands where Kirchhoff's law puts it. (The cases with 1 pF at the junction ran before.)"""
    from scipy.optimize import brentq
    d, c = _coupled_clamp(rs, cjo, cap)
    tr = c.transient(1e-5, t0=0.5e-6, start="dc", reltol=1e-4, error_norm="states")
    out = tr.run()
    # y: (1 V − y)/1050 Ω + (−5 V − (y − 1 V))/1050 Ω + i = 0, the diode's i from the ground through 100 kΩ
    current = lambda y: brentq(lambda i: -y - i * (1e5 + rs) - d.nvt * math.log1p(i / d.IS), 0.0, -y / 1e5, xtol=1e-18)
    y = brentq(lambda y: (2.0 - 5.0 - 2.0 * y) / 1050.0 + current(y), -3.0, -0.5)
    drift = 0.5 * (5.0 + (y - 1.0)) / 1050.0 * 9e-6 / cap       # (half of what 2.4 mA take from the capacitor in 9 µs)
    assert y == pytest.approx(-1.4935, abs=1e-4) and out["v"]["y"][-1] == pytest.approx(y + drift, abs=2e-5)
    assert tr.stats["steps"] < 100 and len(tr.stall_times) <= 1, tr.stats
    assert tr.tellegen_excess < 1e-3, tr.tellegen_excess


def test_the_error_of_a_high_impedance_node_is_tested_beside_a_small_resistance():
    """[error in earlier] (review circuit-newton, the seventh round) 1 µF behind its 5 mΩ of series resistance
    discharges through 30 GΩ. A version of the fix excused every error estimate below a bound of its rounding that did
    not see the current through the 5 mΩ cancel: 1.3·10⁻³ of the voltage off, in 20 steps."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.Capacitor("C", "a", "0", 1e-6, esr=5e-3, r_leak=3e10), K.Resistor("M", "a", "0", 1e12))
    c.compile()
    tau = 1e-6 / (1.0 / 3e10 + 1e-12)
    ts = tau * np.array([0.25, 0.5, 1.0, 2.0])
    for norm in ("all", "states"):
        tr = c.transient(2.0 * tau, start=np.full(c.N, 100.0), t_points=ts, reltol=1e-6, error_norm=norm)
        out = tr.run()
        at = [np.flatnonzero(out["t"] == t)[0] for t in ts]
        assert out["v"]["a"][at] / 100.0 == pytest.approx(np.exp(-ts / tau), abs=1e-4), norm


@pytest.mark.parametrize("tie", [("C", 1e-11), ("R", 1e7), ("R", 1e9)])
def test_a_weakly_tied_group_is_right_or_refused(tie):
    """[error in earlier] (review circuit-newton, the seventh round) A 400 V bank of 1 mF, an IPP60R180P7 and its
    driver, all returned to a node that hangs on the ground by 10 pF, 10 MΩ or 1 GΩ only. By a resistance the common
    voltage of the group is lost in the rounding of its matrix, and a version of the fix excused with it the errors
    inside the group: 235 V (10 MΩ) and 207 V (1 GΩ) at the drain instead of 246 V, without a sign."""
    from lfphys.theories.approx import circuits as K

    def run(n, *more):
        c = K.Circuit()
        c.add(K.Capacitor("Cb", "p", n, 1e-3), K.Resistor("Rb", "p", n, 1e6), K.Resistor("Rd", "p", "x", 200.0),
              CD.as_element(CD.DEVICES["ipp60r180p7"]["make"](25.0), "Q", "x", "g", n), K.Capacitor("C2", "x", n, 1e-9),
              K.VSource("G", "d", n, K.Step(2e-6, 0.0, 12.0)), K.Resistor("Rg", "d", "g", 10.0), *more)
        c.compile()
        x0 = np.zeros(c.N)
        x0[[c.node("p"), c.node("x")]] = 400.0
        out = c.transient(2.1e-6, t0=1.9e-6, start=x0, reltol=1e-4, error_norm="states", t_points=[2.02e-6]).run()
        return out["v"]["x"][0] - (out["v"][n][0] if n != "0" else 0.0)
    ref = run("0")
    assert ref == pytest.approx(245.7, abs=0.3)
    kind, value = tie
    more = K.Capacitor("T", "n", "0", value) if kind == "C" else K.Resistor("T", "n", "0", value)
    if kind == "C":
        assert run("n", more) == pytest.approx(ref, abs=0.05)
    else:
        try:
            assert run("n", more) == pytest.approx(ref, abs=0.3)
        except RuntimeError as e:
            assert code_of(e) == "circuit.stall", e


def test_a_floating_rectifier_with_a_large_reservoir():
    """[error in earlier] (review circuit-newton, the sixth round) A rectifier (1N4007, 10 µF ∥ 100 Ω) whose secondary
    side hangs on the ground by 1 pF and 1 GΩ only: refused as a stall by the published engine and by the versions of
    the fix. It gives what the same rectifier with its secondary side on the ground gives."""
    from lfphys.theories.approx import circuits as K

    def run(tie):
        c = K.Circuit()
        c.add(K.VSource("V", "p", "0", K.Sine(5e3, peak=20.0), r_out=1.0),
              K.Coupled("T", [("p", "0"), ("a", "n")], [1e-3, 1e-3], 0.99, dcr=[0.1, 0.1]),
              CD.as_element(CD.Diode(CD.D1N4007, 298.15), "D", "a", "o"), K.Capacitor("CF", "o", "n", 1e-5),
              K.Resistor("RL", "o", "n", 100.0), *tie)
        tr = c.transient(5e-5, reltol=1e-4, error_norm="states")
        out = tr.run()
        return tr, out["v"]["o"][-1] - out["v"]["n"][-1]
    tr, v = run([K.Capacitor("CS", "n", "0", 1e-12), K.Resistor("RS", "n", "0", 1e9)])
    ref = run([K.Resistor("RS", "n", "0", 1e-3)])[1]
    assert v == pytest.approx(ref, rel=1e-3) and v > 10.0, (v, ref)
    assert not tr.stall_times and tr.tellegen_excess < 1e-3 and tr.energy()["relative"] < 1e-3, tr.stats


def test_a_run_that_creeps_on_is_refused():
    """(review circuit-newton, the sixth to eighth rounds) A run that stalls again and again, a few time floors (10⁻¹³
    t) further each time, has no end: with 30 stalls behind it within 3000 floors the next one is refused; in a circuit
    of 40 nonlinear elements with 80 within 8000. Stalls farther apart are not counted together, nor are short steps
    without a stall."""
    from lfphys.theories.approx import circuits as K

    def stalls(apart, n, more=0, count=30):
        c = _limited_supply(0.0, 0.0, None)
        for k in range(more):
            c.add(K.Resistor(f"Ri{k}", f"i{k}", "0", 1.0), CD.as_element(CD.Diode(CD.D1N4007, 298.15), f"Di{k}", f"i{k}", "0"))
        tr = c.transient(1.0, start="dc")
        assert max(30, 2 * len(tr.c.nonlinear)) == count
        tr.t = 0.5
        cause = coded(RuntimeError("no step"), "circuit.step_too_small")
        for k in range(n):
            tr.t += apart * tr._t_floor(tr.t)
            try:
                tr._stalled(cause)
            except RuntimeError as e:
                assert code_of(e) == "circuit.stall" and f"{count} stalls within" in str(e), e
                return k
        return None
    assert stalls(120.0, 200) is None and stalls(50.0, 200) == 30
    assert stalls(120.0, 100, 39, 80) is None and stalls(50.0, 100, 39, 80) == 80


@pytest.mark.parametrize("at", [1.0, 10.0])
def test_a_switch_off_late_in_a_run(at):
    """[error in earlier] (review circuit-newton, the eighth round) 300 V, 1 mH and 300 Ω, an IPP60R180P7 turned off
    through 10 Ω with a 1N4007 to take the current over: every setting the default. The edge asks for steps of 10⁻¹³ s
    wherever it stands on the time axis; at 1 s that is the time's rounding (``_t_floor``), and a version of the fix took
    300 of them in a row for a run without an end. It runs, and the drain rises as it does at 1 ms."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("S", "s", "0", 300.0), CD.as_element(CD.DEVICES["ipp60r180p7"]["make"](25.0), "Q", "d", "g", "0"),
          K.VSource("G", "dr", "0", K.Step(at, 12.0, 0.0)), K.Resistor("Rg", "dr", "g", 10.0),
          K.Inductor("L", "s", "n", 1e-3), K.Resistor("R", "n", "d", 300.0), CD.as_element(CD.Diode(CD.D1N4007, 298.15), "D", "d", "s"))
    tr = c.transient(at + 2e-7, start="dc", t_points=[at + 1e-7, at + 1.5e-7, at + 2e-7])
    out = tr.run()
    assert out["v"]["d"][-3:] == pytest.approx([5.2829, 17.5756, 300.6556], abs=1e-3)     # at 1 ms, reltol 1e-7
    assert tr.energy()["relative"] < 1e-3 and tr.stats["steps"] < 6000, tr.stats


def test_a_users_waveform_late_in_a_run():
    """[error in earlier] (review circuit-newton, the eighth round) The sine across 1 nF and 100 Ω again, at 1 s and as
    a waveform that gives its values only. The source's slope in the bound of the estimate's rounding was taken over 1
    µs there, a whole period: 0, and the run was refused as a stall."""
    from lfphys.theories.approx import circuits as K

    class Wave(K.Waveform):
        def value(self, t, left=False):
            return 5.0 + 3.0 * math.sin(2e6 * math.pi * (t - 1.0))
    c = _limited_supply(0.0, 0.0, None)
    c["P"].w = Wave()
    tr = c.transient(1.0 + 1e-6, t0=1.0, start="dc", reltol=1e-6)
    out = tr.run()
    assert not tr.stall_times and tr.stats["steps"] < 2000 and tr.energy()["relative"] < 1e-3, tr.stats
    assert out["v"]["s"][-1] == pytest.approx(5.0, abs=1e-6)


@pytest.mark.parametrize("part, amps, start, diode", [
    ("ipa60r280cfd7", 0.2, 1e-3, True), ("ipp60r180p7", 0.7, 1e-3, False), ("ipp60r180p7", 0.3, 1e-2, False)])
def test_the_supply_of_a_high_side_switch_at_its_turn_off(part, amps, start, diode):
    """[error in earlier] (review circuit-newton, the eighth round) 12 V behind 50 mΩ with 1 µF (20 mΩ) beside it, a
    MOSFET to a resistive load, its gate driven against its source (and a blocking 1N4007 across the supply). The nodes
    round the MOSFET float for their charges, and Kirchhoff's law of them together is an equation of the
    re-initialisation at the gate's edge. The fast charge of the body diode, 10⁻¹⁸ F, was left out of its own row but
    not of its neighbour's: it tied them to the ground, and the law was lost: in a version of the fix the drain stood at
    7.94 and −13.9 V for a step in the last two cases, and the first was refused; the published engine has the second at
    12.14 V instead of 11.97."""
    from lfphys.theories.approx import circuits as K
    edge = start + 1e-6
    c = K.Circuit()
    c.add(K.VSource("S", "a", "0", 12.0, r_out=0.05), K.Capacitor("Ca", "a", "0", 1e-6, esr=0.02),
          CD.as_element(CD.DEVICES[part]["make"](25.0), "Q", "a", "g", "m"),
          K.VSource("G", "d", "m", K.Step(edge, 12.0, 0.0)), K.Resistor("Rg", "d", "g", 10.0), K.Resistor("RL", "m", "0", 12.0 / amps))
    if diode:
        c.add(CD.as_element(CD.Diode(CD.D1N4007, 298.15), "D", "0", "a"))
    tr = c.transient(start + 2e-6, t0=start, start="dc", reltol=1e-4, error_norm="states")
    tr.advance(edge)
    x = dict(zip(c.unknowns, tr.x))
    want = (12.0 / 0.05 + x["Ca.m"] / 0.02 - x["m"] * amps / 12.0) / (1.0 / 0.05 + 1.0 / 0.02)
    assert x["a"] == pytest.approx(want, abs=1e-6), x


@pytest.mark.parametrize("farads, beside", [(1e-12, None), (1e-10, None), (1e-12, 1e-14)])
def test_a_node_that_hangs_on_a_fast_one_follows_it(farads, beside):
    """A step of 1 V at 10 s, through 10 µΩ and a capacitor to a node with 1 GΩ: the capacitor's other side relaxes
    faster than the shortest step there, and its charge is not held. The node's own is, against the source."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("S", "s", "0", K.Step(10.0, 0.0, 1.0)), K.Resistor("R", "s", "k", 1e-5),
          K.Capacitor("C", "k", "i", farads), K.Resistor("Ri", "i", "0", 1e9))
    if beside:
        c.add(CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-15, CJO=beside), 298.15), "D", "0", "i"))
    tr = c.transient(10.0 + 1e-6, t0=10.0 - 1e-6, start="dc", reltol=1e-6, error_norm="states")
    out = tr.run()
    assert out["v"]["i"][-1] == pytest.approx(1.0, abs=0.01) and not tr.stall_times


@pytest.mark.parametrize("farads, esr, at", [(1e-9, 1e-6, 1.0), (1e-9, 1e-6, 100.0), (1e-10, 1e-3, 100.0)])
def test_a_snubber_takes_a_current_step_late_in_a_run(farads, esr, at):
    """[error in earlier] (review circuit-newton, the ninth round) 1 A steps into 50 Ω with a snubber beside it, a
    capacitor (1 µΩ in series with 1 nF, 1 mΩ with 100 pF) and 100 Ω. The capacitor's inner node relaxes faster than
    the shortest step there; the versions of the fix and the published engine took its charge out before the two nodes
    of the capacitor were put together, and the current through it was lost: 50 V at the edge instead of 33.3 V."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.ISource("I", "0", "a", K.Step(at, 0.0, 1.0)), K.Resistor("RL", "a", "0", 50.0),
          K.Capacitor("C", "a", "i", farads, esr=esr), K.Resistor("Ri", "i", "0", 100.0))
    tr = c.transient(at + 1e-9, t0=at - 1e-9, start="dc", reltol=1e-6, error_norm="states")
    tr.advance(at)
    assert dict(zip(c.unknowns, tr.x))["a"] == pytest.approx(1.0 / (1.0 / 50.0 + 1.0 / (100.0 + esr)), rel=1e-5)


@pytest.mark.parametrize("at", [1e-3, 1.0, 10.0])
@pytest.mark.parametrize("volts, ohms, floating", [(325.0, 650.0, False), (325.0, 65.0, True), (20.0, 4.0, False)])
def test_a_bridge_rectifier_at_a_reversal_late_in_a_run(volts, ohms, floating, at):
    """[error in earlier] (review circuit-newton, the ninth round) Four 1N4007 on a source that reverses at once (0.1 Ω),
    10 µF (50 mΩ) and a load, returned to the ground or to a node tied to it by 1 MΩ. The conducting pair recovers and
    the run stalls. A version of the fix found «no equation» for the output's nodes there, another refused the stall at
    10 s for 1 µV at a blocking diode's own node, and the published engine refuses most of these at any time. The output
    does not depend on the time at which the source reverses, and both returns give the same voltage across the load."""
    from lfphys.theories.approx import circuits as K

    def run(at, back):
        c = K.Circuit()
        c.add(K.VSource("S", "a", "b", K.Step(at, volts, -volts), r_out=0.1), K.Resistor("Rb", "b", "0", 1e6),
              *(CD.as_element(CD.Diode(CD.D1N4007, 298.15), n, a, b)
                for n, a, b in (("D1", "a", "o"), ("D2", "b", "o"), ("D3", back, "a"), ("D4", back, "b"))),
              K.Capacitor("Co", "o", back, 1e-5, esr=0.05), K.Resistor("Ro", "o", back, ohms))
        if back != "0":
            c.add(K.Resistor("Rn", back, "0", 1e6))
        tr = c.transient(at + 5e-6, t0=at - 1e-7, start="dc", reltol=1e-4, error_norm="states")
        out = tr.run()
        return tr, out["v"]["o"][-1] - (0.0 if back == "0" else out["v"][back][-1])
    tr, v = run(at, "n" if floating else "0")
    assert v == pytest.approx(run(1e-3, "0")[1], abs=2e-3 * volts), v
    assert tr.energy()["relative"] < 1e-3, tr.energy()


def test_a_junctions_displacement_current_at_an_edge_is_kept():
    """[error in earlier] (review circuit-newton, the tenth round) A step of 10 V through 1 nF onto a floating group, a
    blocking diode with 10⁻¹⁸ F beside it: its own node stands near 0 V while the other side of its capacitance is still
    moving after the edge. A version of the fix measured that charge by the node's own potential, took it for gone, and
    1.24 A were missing in Kirchhoff's law there."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("S", "s", "0", K.Step(1e-3, 0.0, 10.0)), K.Resistor("R", "s", "p", 1.0), K.Capacitor("C", "p", "q", 1e-9),
          K.VSource("F", "q", "w", 5.0), K.Capacitor("Cw", "w", "0", 1e-18), K.Resistor("Rw", "w", "z", 10.0),
          K.Capacitor("Cz", "z", "0", 1e-10), K.Resistor("Rz", "z", "0", 1e4),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, RS=0.01, CJO=1e-18, TT=1e-8), 300.0), "D", "0", "q"))
    tr = c.transient(1e-3 + 1e-6, t0=1e-3 - 1e-7, start="dc", reltol=1e-6, error_norm="states")
    tr.advance(1e-3)
    f = c._eval(tr.x, tr.t, K.Ctx(nolimit=True))[1]
    assert np.max(np.abs(f + tr.k)) < 1e-9 * np.max(np.abs(f)), (f, tr.k)


@pytest.mark.parametrize("before", [0.0, 0.5])
def test_a_ramping_ideal_bus_at_a_stop_within_the_time_floor(before):
    """[error in earlier] (review circuit-newton, the tenth round) An ideal bus rises by 325 V in 1 µs at t = 1 s, a half
    bridge across it switches in the middle of the rise, and a point is asked for half a time floor (5·10⁻¹⁴ s) before.
    The time moves on to the edge without a step; the 16 µV the bus rose by meanwhile were refused as its jump."""
    from lfphys.theories.approx import circuits as K
    p, c = CD.DEVICES["ipp60r180p7"]["make"](25.0), K.Circuit()
    c.add(K.VSource("S", "s", "0", K.Step(1.0 - 0.4e-6, 0.0, 325.0, rise=1e-6)), CD.as_element(p, "Q1", "s", "g1", "m"),
          K.VSource("G1", "d1", "m", K.Step(1.0, 0.0, 12.0)), K.Resistor("Rg1", "d1", "g1", 10.0),
          CD.as_element(p, "Q2", "m", "g2", "0"), K.VSource("G2", "d2", "0", 0.0), K.Resistor("Rg2", "d2", "g2", 10.0),
          K.Resistor("RL", "m", "0", 100.0))
    tr = c.transient(1.0 + 2e-6, t0=1.0 - 0.5e-6, start="dc", reltol=1e-4, error_norm="states",
                     t_points=np.array([1.0 - before * 1e-13, 1.0 + 2e-6]))
    out = tr.run()
    assert out["v"]["m"][-1] == pytest.approx(325.0, abs=1.0) and tr.energy()["relative"] < 1e-3, out["v"]["m"]


@pytest.mark.parametrize("wave", ["the start of a ramp", "5e-14 s", "values only"])
def test_a_source_that_moves_within_the_time_floor(wave):
    """(review circuit-newton, the eleventh round) 1 µF of a junction across an ideal source, a gate's edge half a time
    floor after the source has begun to rise. By 325 V/µs, 16 µV from 0 V: it runs. By 24 V within those 5·10⁻¹⁴ s, or at
    once in a waveform that knows neither its break nor its left limit: a jump, refused naming the source. A version of
    the fix let the two through with their charge missing in the energy (relative 1)."""
    from lfphys.theories.approx import circuits as K

    class Values(K.Waveform):
        def value(self, t, left=False):
            return 24.0 if t >= 1.0 + 5e-14 else 0.0
    w = {"the start of a ramp": K.Step(1.0, 0.0, 325.0, rise=1e-6), "5e-14 s": K.Step(1.0, 0.0, 24.0, rise=5e-14),
         "values only": Values()}[wave]
    c = K.Circuit()
    c.add(K.VSource("S", "a", "0", w), K.Resistor("R", "a", "0", 1e3),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, RS=0.0, CJO=1e-6, TT=1e-9), 300.0), "D", "0", "a"),
          K.VSource("G", "g", "0", K.Step(1.0 + 5e-14, 0.0, 5.0)), K.Resistor("Rg", "g", "h", 10.0),
          K.Capacitor("Cg", "h", "0", 1e-9))
    tr = c.transient(1.0 + 2e-6, t0=1.0 - 1e-6, start="dc", reltol=1e-5, breakpoints=[1.0])
    if wave == "the start of a ramp":
        out = tr.run()
        assert tr.stats["snapped"] >= 1 and out["v"]["a"][-1] == pytest.approx(325.0, rel=1e-9), tr.stats
        assert tr.energy()["relative"] < 1e-4, tr.energy()
        return
    with pytest.raises(RuntimeError) as e:
        tr.run()
    assert code_of(e.value) == "circuit.singular_restart" and "S.i" in str(e.value), e.value


@pytest.mark.parametrize("offset", [0.0, 24.0])
def test_a_waveform_is_not_asked_for_a_time_before_the_run(offset):
    """(review circuit-newton, the eleventh round) A source defined from the run's start on, √t. A version of the fix
    asked it for its value one time floor before: a bare ValueError, or with a NaN no check of impulses at all. From 0
    V it runs; 24 V at once on 1 µF at rest are refused."""
    from lfphys.theories.approx import circuits as K

    class Root(K.Waveform):
        def value(self, t, left=False):
            return offset + 5.0 * math.sqrt(t / 1e-6)
    c = K.Circuit()
    c.add(K.VSource("S", "a", "0", Root()), K.Resistor("R", "a", "0", 1e3),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, RS=0.0, CJO=1e-6, TT=1e-9), 300.0), "D", "0", "a"))
    if offset:
        with pytest.raises(RuntimeError) as e:
            c.transient(1e-6, start="zero", reltol=1e-4, error_norm="states")
        assert code_of(e.value) == "circuit.singular_restart", e.value
    else:
        out = c.transient(1e-6, start="zero", reltol=1e-4, error_norm="states").run()
        assert out["v"]["a"][-1] == pytest.approx(5.0, rel=1e-9)


def test_many_recoveries_one_after_the_other_are_not_a_run_without_an_end():
    """(review circuit-newton, the tenth round) 40 diodes on one source that reverses at t = 1 s recover within 0.13 ns, 33
    time floors apart, each with a stall of its own: more than 30 stalls, and the run ends."""
    from lfphys.theories.approx import circuits as K
    c, n = K.Circuit(), 40
    c.add(K.VSource("V", "s", "0", K.Step(1.0, 20.0, -100.0)))
    for k in range(n):
        d = CD.Diode(CD.DiodeModel(IS=1e-9, N=1.8, RS=0.05, CJO=0.0, TT=1e-7 * (1 + 0.01 * k / n)), 300.15)
        c.add(K.Resistor(f"R{k}", "s", f"a{k}", 10.0), CD.as_element(d, f"D{k}", f"a{k}", "0"))
    tr = c.transient(1.0 + 5e-8, t0=1.0 - 1e-8, start="dc", reltol=1e-3, error_norm="states")
    out = tr.run()
    assert len(tr.stall_times) > 30
    assert all(out["v"][f"a{k}"][-1] == pytest.approx(-100.0, abs=1e-3) for k in range(n))


def test_a_junction_without_series_resistance_is_limited():
    """[error in earlier] (found 2026-12-28) Newton's step across a junction is limited at its terminal when it has no
    inner node: it was not, and came down the exponential by N·V_t an iteration."""
    for rs in (0.0, 0.05):
        d = CD.Diode(CD.DiodeModel(IS=1e-9, N=1.0, RS=rs, CJO=0.0), 298.15)
        old = np.array([-2.0, -1.5, -2.0][:d_size(d)])
        new = np.array([2.0, -1.5, 2.0][:d_size(d)])
        lim = d.limit(new, old)
        j = 2 if rs else 0
        assert lim[j] - lim[1] == pytest.approx(d.nvt * math.log(3.5 / d.nvt), rel=1e-12) and lim[1] == new[1]
        assert np.array_equal(d.limit(old, new), old)


def d_size(d):
    return len(d.terminals) + len(d.internal)


def test_a_stall_moves_a_slow_charge_by_its_time_and_keeps_its_current():
    """[error in earlier] (review circuit-newton, the sixth round) At t = 1 s a stall takes the charges through 10⁻¹² s
    in two backward Euler steps. One that relaxes in 10⁻⁹ s moves by what it moves in that time (a version of the fix:
    twice that), and its current stays in Kirchhoff's law (−0.018 A of 100 A was missing: C dv/dt of 10 nF)."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.Step(1.0, 0.0, 100.0)), K.Resistor("R", "s", "a", 1.0),
          K.Capacitor("C", "a", "0", 1e-9),
          K.ISource("I", "0", "b", K.Step(1.0, 100.0, 100.05)), K.Resistor("RB", "b", "0", 0.1),
          K.Capacitor("CB", "b", "0", 1e-8), CD.as_element(CD.Diode(CD.D1N4007, 298.15), "D", "0", "b"))
    tr = c.transient(1.0 + 1e-8, t0=1.0 - 1e-9, start="dc", reltol=1e-6)
    tr.advance(1.0 + 1e-9)
    a, before, span = c.node("a"), tr.x.copy(), 1e-12
    tr._restart(span)
    rate = (100.0 - before[a]) / 1e-9
    assert tr.x[a] - before[a] == pytest.approx(rate * span, rel=2e-3)
    f = c._eval(tr.x, tr.t, K.Ctx(nolimit=True))[1]
    b = c.node("b")
    assert abs(tr.k[b]) > 1e-3 and np.max(np.abs(f + tr.k)[np.asarray(c.node_row, bool)]) < 1e-9, (f, tr.k)


@pytest.mark.parametrize("t_end", [2e-6, 1e-3, 10.0])
def test_an_ideal_sines_current_at_a_restart_does_not_depend_on_the_runs_length(t_end):
    """(review circuit-newton, the fourth round) 10 V, 100 kHz across a junction and 1 kΩ, a source of another part
    steps at 1 µs: v/R + C_j(v) dv/dt with the sine's own slope. A version of the fix took the slope over a millionth of
    the run: 5.88 mA instead of 6.085 mA in a run of 10 s."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.Sine(1e5, peak=10.0)), K.Resistor("R", "a", "0", 1e3),
          K.VSource("S", "b", "0", K.Step(1e-6, 0.0, 1.0)), K.Resistor("R2", "b", "0", 1.0),
          CD.as_element(CD.Diode(CD.DiodeModel(IS=1e-12, CJO=1e-10, VJ=0.7, M=0.4), 298.15), "D", "0", "a"))
    tr = c.transient(t_end, t0=0.9e-6, start="dc", reltol=1e-6)
    seen, reinit = [], tr._reinit

    def watched(*a):
        reinit(*a)
        seen.append(tr.x.copy())
    tr._reinit = watched
    tr.advance(1.05e-6)
    w = 2 * math.pi * 1e5
    v = 10.0 * math.sin(w * 1e-6)
    i = v / 1e3 + 1e-10 * (1 + v / 0.7) ** -0.4 * 10.0 * w * math.cos(w * 1e-6)
    assert len(seen) == 1 and seen[0][c.node("V.i")] == pytest.approx(i, rel=1e-6), (seen, i)


@pytest.mark.parametrize("cjo", [0.0, 1e-11])
@pytest.mark.parametrize("after", [-5.0, -50.0, 0.3])
def test_an_ideal_source_that_empties_a_diode_at_once_is_refused_by_name(after, cjo):
    """(review circuit-newton, the fifth round) 0.7 V on a diode with TT and without RS steps to −5, −50 or 0.3 V: the
    stored charge (TT·i, 0.57 µC) can leave only as an impulse through the source. At the new state the junction holds
    nothing, and a version of the fix that looked only there let the charge vanish."""
    from lfphys.theories.approx import circuits as K

    def run(v):
        c = K.Circuit()
        d = CD.Diode(CD.DiodeModel(IS=1e-12, N=1.0, RS=0.0, CJO=cjo, TT=1e-6), 300.15)
        c.add(K.VSource("V", "s", "0", K.Step(1e-6, 0.7, v)), CD.as_element(d, "D", "s", "0"),
              K.Resistor("R", "s", "0", 1e3))
        tr = c.transient(3e-6, start="dc", reltol=1e-4)
        return tr.run(), tr
    out, tr = run(0.7)                   # a breakpoint without a jump: nothing to refuse
    assert tr.stats["restarts"] >= 1 and np.ptp(out["i"]["D"]) < 1e-9 * np.max(out["i"]["D"])
    with pytest.raises(RuntimeError) as e:
        run(after)
    assert code_of(e.value) == "circuit.singular_restart" and e.value.data["unknowns"] == ["V.i"], e.value
    assert "t = 1e-06 s" in str(e.value)


@pytest.mark.parametrize("chain", [(1e-3, 1e-17, 1e-9), (1e-3, 3e-14, 3e-3), (1e-9, 1e-9), (0.1, 0.2, 0.3, 1e-10)])
def test_the_split_of_a_floating_chain_of_capacitances(chain):
    """(review circuit-newton, the fourth round, M-1) Capacitances in a row between n + 1 nodes, none to ground: one
    combination without a charge, Kirchhoff's law of the whole chain, each node with the weight 1 exactly (an
    elimination with differences on the diagonal had them off by up to 10⁻⁵); n charges, and a current through one
    capacitance charges it alone, at i/C."""
    from lfphys.theories.approx import circuits as K
    n = len(chain) + 1
    Q = np.zeros((n, n))
    for i, C in enumerate(chain):
        Q[i:i + 2, i:i + 2] += C * np.array([[1.0, -1.0], [-1.0, 1.0]])
    sp = K._Split(Q)
    assert sp.P1.shape == (n - 1, n) and sp.P2.shape == (1, n)
    assert np.all(sp.P2 == sp.P2[0, 0]) and sp.P2[0, 0] != 0.0, sp.P2
    for i, C in enumerate(chain):
        k = np.zeros(n)
        k[i], k[i + 1] = 1e-3, -1e-3
        assert np.array_equal(sp.project(k), k)
        rate = np.diff(sp.solve(k))
        assert -rate[i] == pytest.approx(1e-3 / C, rel=1e-12), (i, rate)
        # the others rest, to the rounding of the largest rate over them
        assert np.max(np.abs(np.delete(rate, i)), initial=0.0) <= 1e-15 * np.max(np.abs(sp.solve(k))), (i, rate)
    k = np.ones(n)
    assert abs(sp.project(k).sum()) < 1e-15 * n


def test_the_split_of_a_joined_group_forgets_the_capacitances_inside_it():
    """(review circuit-newton, the fourth round, M-2) Nodes that an ideal source joins move together: the capacitances
    between them take no charge from the joined move, and only their rounding is left on the group's row, which must
    not count as a charge. With a capacitance out of the group, ten orders smaller, that one is its charge."""
    from lfphys.theories.approx import circuits as K

    def two(inner, out):
        Q = np.zeros((3, 3))
        for C in inner:
            Q[:2, :2] += C * np.array([[1.0, -1.0], [-1.0, 1.0]])
        Q[1:, 1:] += out * np.array([[1.0, -1.0], [-1.0, 1.0]])
        Q[2, 2] += out
        return Q
    S = np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    sp = K._Split(two((1e-6 / 3, 0.7e-9, 1.1e-7), 0.0), S)
    assert sp.P1.shape[0] == 0 and sp.P2.shape == (2, 2)
    sp = K._Split(two((1e-6 / 3, 0.7e-9, 1.1e-7), 1e-16), S)
    assert sp.P1.shape[0] == 2 and sp.P2.shape[0] == 0
    # 1 mA into the group, out of the far node: C dv/dt between them, nothing to ground
    assert sp.solve(np.array([1e-3, -1e-3])) == pytest.approx([1e-3 / 1e-16, 0.0], rel=1e-9, abs=1e-3)


def test_tellegens_measure_of_a_state_that_is_not_finite_is_infinite():
    """(review circuit-newton, the fourth round) A NaN among the elements' powers passed for a balance (max(NaN) is no
    larger than anything)."""
    from lfphys.theories.approx import circuits as K
    assert K.Circuit._tellegen({"a": 1.0, "b": -1.0}) == 0.0
    for bad in (math.nan, math.inf):
        assert K.Circuit._tellegen({"a": bad, "b": -1.0}) == math.inf
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", 1.0), K.Resistor("R", "a", "b", 1.0), K.Capacitor("C", "b", "0", 1e-6))
    tr = c.transient(1e-3, start="dc")
    tr._tellegen_run({"V": -1.0, "R": math.nan})
    assert tr.tellegen == math.inf and tr.tellegen_excess == math.inf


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
    # (review circuit-newton, R-3) beside an ideal source across capacitances the first version of its fix let the
    # inductors' node pass
    c = _half_bridge(K.Step(1e-6, 12.0, -5.0), extra=[
        K.Inductor("L1", "m", "b", 21e-6), K.Inductor("L2", "b", "d", 4.3e-6), K.Resistor("RD", "d", "0", 10.0)])
    with pytest.raises(RuntimeError) as e:
        _restarts(c)
    assert _code(e.value) == "circuit.singular_restart" and "b" in e.value.data["unknowns"], e.value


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
