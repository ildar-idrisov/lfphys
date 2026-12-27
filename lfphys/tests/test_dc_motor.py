# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB3 E-LOR: the DC motor from its sheet, the lift, the motor in a circuit and the turning coil
(theories.approx.dc_motor) against closed forms, an independent integration, the energy ledgers and the design's §6.4
numbers (PHYWE 09475-01 lifting 100 g, r 7 mm assumed)."""
import math

import numpy as np
import pytest
from scipy import constants as sc
from scipy.integrate import solve_ivp

from lfphys.codes import data_of
from lfphys.theories.approx import circuits as CI
from lfphys.theories.approx import dc_motor as DM

SHEET = DM.MOTORS["phywe_09475_01"]["sheet"]
RPM = 2 * math.pi / 60
G = 9.81                                     # the design's prototypes used 9.81 (the engine's default is sc.g)
R_, J_, L_ = 0.007, 1.0e-6, 3e-3              # the design's assumptions: pulley radius, rotor inertia, inductance


@pytest.fixture(scope="module")
def motor():
    return DM.MotorLine.from_sheet(**SHEET)


def _raises(code, f, *a, **kw):
    with pytest.raises((ValueError, RuntimeError)) as e:
        f(*a, **kw)
    assert e.value.code == code
    return e.value


# --- the line ---------------------------------------------------------------------------------------------------------

def test_the_line_goes_through_the_sheet_and_predicts_the_rest(motor):
    """k 0.01875 V s, R 7.636 Ω; both printed points on the line; not used in the fit: 5.063 mN m (printed 5.0,
    +1.3 %) and 2.518 W (2.5); the viscous loss gives 5.334 mN m (+6.7 %)."""
    m = motor
    assert m.k == pytest.approx(0.01875, abs=5e-6) and m.R == pytest.approx(7.636, abs=5e-4)
    for n, I in ((5800, 0.08), (4750, 0.35)):
        assert m.R * I + m.k * n * RPM == pytest.approx(12.0, rel=1e-13)
    p = m.predict()
    assert p["torque"]["model"] == pytest.approx(5.063e-3, abs=5e-7) and p["torque"]["off"] == pytest.approx(0.0126, abs=1e-4)
    assert p["power"]["model"] == pytest.approx(2.518, abs=5e-4)
    v = m.with_loss("viscous").predict()
    assert v["torque"]["model"] == pytest.approx(5.334e-3, abs=5e-7) and v["torque"]["off"] == pytest.approx(0.0669, abs=1e-4)
    # at the sheet's points the steady state is the sheet's
    s = m.steady(12.0, 0.0)
    assert s.I == pytest.approx(0.08, rel=1e-12) and s.omega == pytest.approx(5800 * RPM, rel=1e-12) and s.eta == 0.0
    s = m.steady(12.0, p["torque"]["model"])
    assert s.I == pytest.approx(0.35, rel=1e-12) and s.omega == pytest.approx(4750 * RPM, rel=1e-12)


def test_stall_and_the_best_efficiency(motor):
    """12 / 6 / 4 V: 1.57 / 0.79 / 0.52 A, 28.0 / 13.2 / 8.3 mN m, 18.9 / 4.7 / 2.1 W; the best efficiency 0.600 at
    0.355 A (printed 0.35 A), found again by a search over loads, for both loss models."""
    for V, I, M, P in ((12, 1.57, 28.0, 18.9), (6, 0.79, 13.2, 4.7), (4, 0.52, 8.3, 2.1)):
        s = motor.stall(V)
        assert (s["I"], 1e3 * s["torque"], s["heat"]) == (pytest.approx(I, abs=5.1e-3), pytest.approx(M, abs=0.051),
                                                          pytest.approx(P, abs=0.051))
        # just below the stall torque it turns, just above it does not
        assert motor.steady(V, s["torque"] * 0.999).omega > 0 and motor.steady(V, s["torque"] * 1.001) is None
    b = motor.best(12.0)
    assert b["I"] == pytest.approx(math.sqrt(0.08 * 12 / motor.R), rel=1e-12) and b["I"] == pytest.approx(0.355, abs=5e-4)
    assert b["eta"] == pytest.approx((1 - math.sqrt(0.08 * motor.R / 12)) ** 2, rel=1e-12)
    assert b["eta"] == pytest.approx(0.600, abs=5e-4)
    for m in (motor, motor.with_loss("viscous")):
        for V in (4.0, 12.0):
            b = m.best(V)
            M = np.linspace(0.02, 0.98, 4001) * m.stall(V)["torque"]
            eta = np.array([m.steady(V, x).eta for x in M])
            assert eta.max() == pytest.approx(b["eta"], abs=1e-7) and eta.max() <= b["eta"] * (1 + 1e-12)
            assert M[eta.argmax()] == pytest.approx(b["torque"], rel=1e-2)
    _raises("motor.bad_input", motor.best, 0.5)


def test_the_steady_lift_of_the_design(motor):
    """§6.4: I 0.446 A whatever the voltage at 100 g; v, the time over 0.80 m and the efficiency at 4, 5, 6 V; the
    viscous loss's 27.9 / 40.2 / 47.9 %; 50 g at 3 V; the stall and the best loads; 200 g at 4 V does not leave the
    table."""
    W = 0.1 * G * R_
    for V, v, t, eta, ev in ((4, 0.221, 3.62, 12.2, 27.9), (5, 0.595, 1.35, 26.1, 40.2), (6, 0.968, 0.827, 35.5, 47.9)):
        s = motor.steady(V, W)
        assert s.I == pytest.approx(0.446, abs=5e-4)
        assert s.omega * R_ == pytest.approx(v, abs=6e-4)
        assert 0.8 / (s.omega * R_) == pytest.approx(t, abs=6e-3)
        assert 100 * s.eta == pytest.approx(eta, abs=0.051)
        assert 100 * motor.with_loss("viscous").steady(V, W).eta == pytest.approx(ev, abs=0.051)
        assert V * s.I == pytest.approx(motor.R * s.I ** 2 + (W + motor.dry) * s.omega, rel=1e-12)
    s = motor.steady(3.0, W / 2)
    assert 0.8 / (s.omega * R_) == pytest.approx(2.16, abs=5e-3) and 100 * s.eta == pytest.approx(23.0, abs=0.051)
    assert [round(1e3 * motor.stall(V)["torque"] / (G * R_)) for V in (4, 5, 6, 12)] == [121, 157, 193, 407]
    assert [round(1e3 * motor.best(V)["torque"] / (G * R_)) for V in (4, 5, 6, 12)] == [34, 41, 47, 75]
    assert motor.steady(4.0, 2 * W) is None


def test_what_the_sheet_leaves_open(motor):
    """The digits' rounding: 4561 of 14 641 sets keep 5.0 mN m and 2.5 W, k 0.01856–0.01889, R 7.35–8.07 Ω; at 4 V and
    100 g 2.96–5.94 s and 7.3–15.0 %; the winding 10 and 20 K warmer 9.4 and 6.7 %; r 5 mm 26.6 %, r 9 mm stalls."""
    band = DM.rounding_band(SHEET)
    assert len(band) == 4561
    assert (min(m.k for m in band), max(m.k for m in band)) == (pytest.approx(0.01856, abs=5e-6), pytest.approx(0.01889, abs=5e-6))
    assert (min(m.R for m in band), max(m.R for m in band)) == (pytest.approx(7.35, abs=5e-3), pytest.approx(8.07, abs=5e-3))
    st = [m.steady(4.0, 0.1 * G * R_) for m in band]
    t = [0.8 / (s.omega * R_) for s in st]
    assert (min(t), max(t)) == (pytest.approx(2.96, abs=5e-3), pytest.approx(5.94, abs=5e-3))
    assert (100 * min(s.eta for s in st), 100 * max(s.eta for s in st)) == (pytest.approx(7.3, abs=0.051),
                                                                           pytest.approx(15.0, abs=0.051))
    for dT, eta in ((10, 9.4), (20, 6.7)):
        assert 100 * motor.warmer(dT).steady(4.0, 0.1 * G * R_).eta == pytest.approx(eta, abs=0.051)
    assert 100 * motor.steady(4.0, 0.1 * G * 0.005).eta == pytest.approx(26.6, abs=0.051)
    assert motor.steady(4.0, 0.1 * G * 0.009) is None


def test_the_printed_torque_bounds_the_loss_model(motor):
    """A loss with the viscous share s: M = k(I₁ − I₀(1 − s + s ω₁/ω₀)). PHYWE's 5.0 mN m excludes the purely viscous loss
    (5.115–5.556 mN m within the rounding) and leaves s up to 0.782 open; over these shares 100 g at 4, 5, 6 V has 7.2–21.5,
    22.0–34.4 and 31.9–42.8 % (the ends by an optimisation without a grid; review R-ELOR S-1). The sets against loops
    written here."""
    def own(s, n):
        q = [-1 + 2 * j / (n - 1) for j in range(n)]
        out = []
        for a in q:
            for b in q:
                for c in q:
                    for d in q:
                        w0, I0, w1, I1 = (5800 + 25 * a) * RPM, 0.08 + 0.005 * b, (4750 + 25 * c) * RPM, 0.35 + 0.005 * d
                        k = 12 * (I1 - I0) / (I1 * w0 - I0 * w1)
                        M = k * I1 - k * I0 * ((1 - s) + s * w1 / w0)
                        if 4.95e-3 <= M * (1 + 1e-12) and M <= 5.05e-3 * (1 + 1e-12) and 2.45 <= M * w1 <= 2.55:
                            out.append(k)
        return out

    for s, name in ((0.0, "constant"), (0.5, 0.5), (0.75, 0.75)):
        band = DM.rounding_band(SHEET, n=7, loss=name)
        assert sorted(m.k for m in band) == pytest.approx(sorted(own(s, 7)), rel=1e-12) and len(band) > 0
        assert all(m.loss == name for m in band)
    assert own(1.0, 7) == []
    e = _raises("motor.sheet_inconsistent", DM.rounding_band, SHEET, loss="viscous")
    assert (data_of(e)["lo"], data_of(e)["hi"]) == (pytest.approx(5.115e-3, abs=1e-6), pytest.approx(5.556e-3, abs=1e-6))
    lo, hi = DM.open_shares(SHEET)
    assert lo == 0.0 and hi == pytest.approx(0.78206, abs=1e-5)
    assert len(DM.rounding_band(SHEET, loss=hi * (1 - 1e-6))) >= 1
    _raises("motor.sheet_inconsistent", DM.rounding_band, SHEET, loss=hi * (1 + 1e-6))
    assert DM.open_shares(SHEET, n=21)[1] == pytest.approx(hi, rel=1e-9)      # the extreme set is a corner of the box
    fine = {**SHEET, "power": 2.48}                      # a power printed to 0.01 W bounds the share from above as well
    top = DM.open_shares(fine, dP=0.005)[1]
    assert top < hi - 0.01 and len(DM.rounding_band(fine, dP=0.005, loss=top * (1 - 1e-6))) >= 1
    _raises("motor.sheet_inconsistent", DM.rounding_band, fine, dP=0.005, loss=top * (1 + 1e-6))
    least, most = DM.open_shares({**SHEET, "torque": 5.4e-3, "power": 2.69})       # a sheet that excludes the constant loss
    assert 0.0 < least < most <= 1.0
    _raises("motor.sheet_inconsistent", DM.rounding_band, {**SHEET, "torque": 5.4e-3, "power": 2.69}, loss=least * (1 - 1e-6))
    assert DM.open_shares({**SHEET, "torque": 4.0e-3}) is None
    band = [m for s in np.linspace(0.0, hi * (1 - 1e-9), 14) for m in DM.rounding_band(SHEET, loss=float(s))]
    for V, a, b in ((4.0, 7.21, 21.48), (5.0, 22.03, 34.38), (6.0, 31.91, 42.80)):
        eta = [100 * m.steady(V, 0.1 * G * R_).eta for m in band]
        assert a <= min(eta) < a + 0.15 and b - 0.4 < max(eta) <= b          # the grid's ends inside the true ones
    # the line itself: both operating points kept, the torque between the two models', the loss split
    m = motor.with_loss(0.5)
    assert m.predict()["torque"]["model"] == pytest.approx((5.0631e-3 + 5.3345e-3) / 2, abs=2e-7)
    s = m.steady(12.0, 0.0)
    assert s.I == pytest.approx(0.08, rel=1e-12) and s.omega == pytest.approx(5800 * RPM, rel=1e-12)
    assert m.dry == pytest.approx(motor.dry / 2, rel=1e-14)
    for x in (motor, m, motor.with_loss("viscous")):
        assert x.loss_torque(0.0) == 0.0 and x.loss_torque(x.w0) == pytest.approx(x.k * x.I0, rel=1e-14)
        assert x.loss_torque(-0.5 * x.w0) == -x.loss_torque(0.5 * x.w0) < 0.0
    assert m.loss_torque(0.5 * m.w0) == pytest.approx(0.75 * m.k * m.I0, rel=1e-14)
    for bad in ("dry", 1.01, -0.01, float("nan")):
        _raises("motor.bad_input", motor.with_loss, bad)


def test_how_far_a_sheet_s_own_numbers_may_differ():
    """10 %: a torque printed 9 % beside the line's 5.063 mN m is taken, one 11 % beside it is refused, either way."""
    for off, ok in ((0.09, True), (-0.09, True), (0.11, False), (-0.11, False)):
        kw = {**SHEET, "torque": 5.0631e-3 / (1 + off)}
        if ok:
            assert DM.MotorLine.from_sheet(**kw).predict()["torque"]["off"] == pytest.approx(off, abs=1e-4)
        else:
            _raises("motor.sheet_inconsistent", DM.MotorLine.from_sheet, **kw)


def test_a_hanging_weight_drives_the_motor_back(motor):
    """100 g with the supply replaced by a short circuit or 10 Ω: 0.286 A backwards, 0.82 and 1.88 m/s, 0.819 W in the
    resistor; the balance m g v = (R + R_ext) I² + friction."""
    W = 0.1 * G * R_
    for Rx, v in ((0.0, 0.82), (10.0, 1.88)):
        s = motor.steady(0.0, W, hanging=True, R_ext=Rx)
        assert s.I == pytest.approx(0.286, abs=5e-4) and s.omega * R_ == pytest.approx(-v, abs=5.1e-3)
        assert W * -s.omega == pytest.approx((motor.R + Rx) * s.I ** 2 + motor.dry * -s.omega, rel=1e-12)
    assert 10.0 * s.I ** 2 == pytest.approx(0.819, abs=5e-4)
    assert motor.steady(0.0, W) is None                                     # on the table it stays
    assert motor.steady(0.0, 0.9 * motor.dry, hanging=True) is None          # the friction holds a light one
    s = motor.steady(-4.0, W)                                                # reversed: the thread unwinds, no load
    f = motor.steady(4.0, 0.0)
    assert (s.I, s.omega) == (pytest.approx(-f.I, rel=1e-12), pytest.approx(-f.omega, rel=1e-12))


# --- the lift ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("V,m,t_all,eta", [(4.0, 0.1, 3.745, 11.7), (6.0, 0.1, 0.955, 27.9)])
def test_the_lift_with_its_start(motor, V, m, t_all, eta):
    """§6.4: 3.75 s and 0.96 s with the start, 11.7 % and 27.9 % over the whole lift; at the end the steady speed; the
    peak current at 6 V 0.781 A; the ledger closes to 1e-10 of the electrical energy."""
    run = DM.hoist(motor, R_, m, 0.8, V, J_, L_, g=G)
    assert not run.stalled and run.time == pytest.approx(t_all, abs=1.1e-3)
    assert 100 * run.eta == pytest.approx(eta, abs=0.051)
    assert run.x[-1] == pytest.approx(0.8, rel=1e-12) and run.t[-1] == run.time
    if V == 6.0:
        assert run.I.max() == pytest.approx(0.781, abs=1e-3)
    assert abs(run.ledger["residual"]) < 1e-10 * run.ledger["electrical"]
    assert run.ledger["lifted"] == pytest.approx(m * G * 0.8, rel=1e-12)
    assert run.ledger["kinetic"] > 0 and run.ledger["friction"] == pytest.approx(motor.dry * 0.8 / R_, rel=1e-12)
    # the moment of the lift-off is one of the reported times: there the current carries the weight and the friction
    at = np.flatnonzero(run.t == run.t_start)
    assert at.size == 1 and run.I[at[0]] == pytest.approx((m * G * R_ + motor.dry) / motor.k, rel=1e-12)
    assert run.omega[at[0]] == 0.0 < run.omega[at[0] + 1]


@pytest.mark.parametrize("loss,J,L", [("constant", J_, L_), ("viscous", J_, L_), ("constant", 1e-8, 0.5),
                                      ("constant", J_, 0.0), ("viscous", 2e-6, 5e-3), (0.4, J_, L_), (0.4, J_, 0.0)])
def test_the_closed_form_against_an_independent_integration(motor, loss, J, L):
    """The motion after the lift-off by DOP853 (the equations written here), for real and complex rates and L = 0; the
    lift-off's time and current; the ledger of each."""
    m, r, h, V = motor.with_loss(loss), 0.007, 0.5 if L == 0.5 else 0.05, 6.0
    run = DM.hoist(m, r, 0.1, h, V, J, L, g=G)
    share = {"constant": 0.0, "viscous": 1.0}.get(loss, loss)
    Mc, b = m.k * m.I0 * (1 - share), share * m.k * m.I0 / m.w0
    W, Je = 0.1 * G * r, J + 0.1 * r * r
    if L > 0:
        assert m.k * V / m.R * (1 - math.exp(-m.R * run.t_start / L)) == pytest.approx(W + Mc, rel=1e-12)
        f = lambda t, y: [(V - m.R * y[0] - m.k * y[1]) / L, (m.k * y[0] - W - Mc - b * y[1]) / Je, r * y[1]]  # noqa: E731
        y0 = [(W + Mc) / m.k, 0.0, 0.0]
    else:
        assert run.t_start == 0.0
        f = lambda t, y: [0.0, (m.k * (V - m.k * y[1]) / m.R - W - Mc - b * y[1]) / Je, r * y[1]]  # noqa: E731
        y0 = [0.0, 0.0, 0.0]
    s = solve_ivp(f, (run.t_start, run.time), y0, method="DOP853", rtol=1e-11, atol=1e-13, dense_output=True,
                  max_step=run.time / 400)            # (the dense output is of a lower order than the steps)
    t = np.linspace(run.t_start, run.time, 60)
    I, w, x = run.at(t)
    Y = s.sol(t)
    if L > 0:
        assert np.max(np.abs(I - Y[0])) < 1e-8
    else:
        assert np.max(np.abs(I - (V - m.k * Y[1]) / m.R)) < 1e-8
    assert np.max(np.abs(w - Y[1])) < 1e-7 * np.max(w) and np.max(np.abs(x - Y[2])) < 1e-9 * h
    assert abs(run.ledger["residual"]) < 1e-9 * run.ledger["electrical"]
    # a complex pair of rates in the third case: the speed overshoots
    assert (np.max(w) > run.steady.omega * 1.01) == (L == 0.5)


def test_a_weight_too_heavy_stays_on_the_table(motor):
    run = DM.hoist(motor, R_, 0.2, 0.8, 4.0, J_, L_, g=G)
    assert run.stalled and run.time is None and run.steady is None and run.eta == 0.0
    assert np.all(run.x == 0) and np.all(run.omega == 0)
    assert run.I[-1] == pytest.approx(4.0 / motor.R, rel=1e-4) and run.I[0] == 0.0
    assert abs(run.ledger["residual"]) < 1e-10 * run.ledger["electrical"]
    _raises("motor.bad_input", DM.hoist, motor, R_, 0.1, 0.8, 0.0, J_, L_)
    _raises("motor.bad_input", DM.hoist, motor, 0.0, 0.1, 0.8, 4.0, J_, L_)
    _raises("motor.bad_input", run.at, 1.0)


# --- the motor in a circuit -------------------------------------------------------------------------------------------

def _circuit(motor, V, *, i_limit=None, r_out=0.0, waveform=None, **kw):
    c = CI.Circuit()
    c.add(CI.VSource("sup", "p", "0", waveform or CI.DC(V), r_out=r_out, i_limit=i_limit))
    c.add(DM.MotorElement("M", "p", "0", motor, **kw))
    return c


def _u(c, res, nm):
    return res["x"][..., res["names"].index(nm)]


def test_the_operating_point_is_the_steady_state(motor):
    """DC points against ``steady``: lifting, stalled, reversed, hanging; with a supply's output resistance; with a
    brake; both losses."""
    W = DM.Weight(0.1, R_, g=G)
    tau = 0.1 * G * R_
    for m in (motor, motor.with_loss("viscous"), motor.with_loss(0.6)):
        for V, r_out in ((4.0, 0.0), (6.0, 0.0), (12.0, 1.5), (-5.0, 0.0), (1.0, 0.0)):
            c = _circuit(m, V, r_out=r_out, J=J_, L=L_, weight=W)
            res = c.dc()
            s = m.steady(V, tau, R_ext=r_out)
            if s is None:
                assert V == 1.0 and _u(c, res, "M.w") == 0.0
                assert _u(c, res, "M.i") == pytest.approx(V / m.R, rel=1e-9)
            else:
                assert _u(c, res, "M.w") == pytest.approx(s.omega, rel=1e-9)
                assert _u(c, res, "M.i") == pytest.approx(s.I, rel=1e-9)
    hang = _circuit(motor, 1e-9, r_out=10.0, J=J_, weight=DM.Weight(0.1, R_, start=0.5, g=G))
    res, s = hang.dc(), motor.steady(1e-9, tau, hanging=True, R_ext=10.0)
    assert _u(hang, res, "M.w") == pytest.approx(s.omega, rel=1e-9) and s.omega < 0
    c = _circuit(motor, 12.0, J=J_, brake=5.0e-3)
    assert _u(c, c.dc(), "M.w") == pytest.approx(motor.steady(12.0, 5.0e-3).omega, rel=1e-9)


def test_the_lift_in_a_circuit_is_the_closed_lift(motor):
    """Switched on at 1 ms at 6 V: ω, i and the height against ``hoist`` (1e-5 of their largest); the lift-off's event;
    the ledger."""
    run = DM.hoist(motor, R_, 0.1, 0.05, 6.0, J_, L_, g=G)
    t0 = 1e-3
    c = _circuit(motor, None, waveform=CI.Step(t0, 0.0, 6.0), J=J_, L=L_, weight=DM.Weight(0.1, R_, height=0.05, g=G))
    tr = c.transient(t0 + run.time * 1.001, reltol=1e-8)
    res = tr.run()
    ev = {e["kind"]: e["t"] for e in res["events"] if e["element"] == "M"}
    assert ev["starts"] - t0 == pytest.approx(run.t_start, rel=1e-6)
    assert ev["top"] - t0 == pytest.approx(run.time, rel=1e-6)
    on = (res["t"] >= t0) & (res["t"] <= t0 + run.time)
    I, w, x = run.at(res["t"][on] - t0)
    assert np.max(np.abs(_u(c, res, "M.i")[on] - I)) < 1e-5 * I.max()
    assert np.max(np.abs(_u(c, res, "M.w")[on] - w)) < 1e-5 * w.max()
    assert np.max(np.abs(R_ * _u(c, res, "M.phi")[on] - x)) < 1e-6 * 0.05
    e = tr.energy()
    assert abs(e["residual"]) < 1e-6 * e["generated"]
    assert tr.tellegen_excess < 1e-9


def test_a_motor_without_dry_friction_starts_turns_back_and_holds_nothing(motor):
    """The viscous line has no dry friction: the rotor at rest starts at any current, either way (a zero threshold must not
    hold it), ω = ω∞(1 − exp(−t/τ)), τ = J/(k²/R + b); a sine drives it through its zeros; a hanging weight falls."""
    m = motor.with_loss("viscous")
    assert m.dry == 0.0
    tau = J_ / (m.k ** 2 / m.R + m.viscous)
    for V, kind in ((6.0, "starts"), (-6.0, "backs")):
        for start, t0 in (("zero", 0.0), ("dc", 1e-3)):
            c = _circuit(m, V, J=J_) if start == "zero" else _circuit(m, None, waveform=CI.Step(t0, 0.0, V), J=J_)
            res = c.transient(5 * tau, reltol=1e-7, start=start).run()
            assert [(e["kind"], e["t"]) for e in res["events"]] == [(kind, pytest.approx(t0, abs=1e-12))]
            t, om = res["t"], _u(c, res, "M.w")
            want = np.where(t > t0, -np.expm1(-(t - t0) / tau), 0.0) * m.steady(V).omega
            assert np.max(np.abs(om - want)) < 1e-5 * abs(m.steady(V).omega)
    # a slow sine: the speed follows V sin(2πft)/(k + Rb/k) through a first-order lag
    f, W = 0.5 / tau / math.pi, 6.0 / (m.k + m.R * m.viscous / m.k)
    c = _circuit(m, None, waveform=CI.Sine(f, peak=6.0), J=J_)
    res = c.transient(2 / f, reltol=1e-7).run()
    t, om, x = res["t"], _u(c, res, "M.w"), 2 * math.pi * f * tau
    want = W / (1 + x * x) * (np.sin(2 * math.pi * f * t) - x * np.cos(2 * math.pi * f * t) + x * np.exp(-t / tau))
    assert np.max(np.abs(om - want)) < 1e-4 * W
    w = DM.Weight(0.1, R_, start=0.5, g=G)
    c = _circuit(m, 0.0, J=J_, weight=w)
    res = c.transient(0.2, start=[w.start / R_ if n == "M.phi" else 0.0 for n in c.unknowns], reltol=1e-7).run()
    assert [e["kind"] for e in res["events"]] == ["backs"]
    want = m.steady(0.0, w.mass * G * R_, hanging=True).omega * -np.expm1(-res["t"] / (tau * (1 + w.mass * R_ ** 2 / J_)))
    assert np.max(np.abs(_u(c, res, "M.w") - want)) < 1e-5 * abs(want[-1])


def test_the_ledger_of_a_brake_and_of_a_mixed_loss(motor):
    """12 V on a motor with a brake of 5 mN m and a loss half dry, half viscous, 0.1 s from rest: heat RI², the dry torques' and
    the viscous loss's work, each by quadrature of the closed form here, make up what the element books (1e-5)."""
    m, brake = motor.with_loss(0.5), 5.0e-3
    c = _circuit(m, None, waveform=CI.Step(1e-3, 0.0, 12.0), J=J_, brake=brake)
    tr = c.transient(0.101, reltol=1e-8)
    tr.run()
    e = tr.energy()
    assert abs(e["residual"]) < 1e-6 * e["generated"]
    s = m.steady(12.0, brake)
    t = np.linspace(0.0, 0.1, 40001)
    w = s.omega * -np.expm1(-t * (m.k ** 2 / m.R + m.viscous) / J_)
    I = (12.0 - m.k * w) / m.R
    heat, dry, visc = (np.trapezoid(y, t) for y in (m.R * I * I, (m.dry + brake) * w, m.viscous * w * w))
    assert min(heat, dry, visc) > 5e-3 * e["generated"]
    assert e["elements"]["M"]["dissipated"] == pytest.approx(heat + dry + visc, rel=1e-5)


def test_the_three_starts_of_a_weight_in_the_air(motor):
    """100 g held 0.5 m above the table, the motor shorted: "zero" would put it on the table and is refused; ``at_rest`` lets it
    go from rest, ω = ω∞(1 − exp(−t/T)), T = (J + mr²)R/k²; "dc" begins at the steady ω∞ (review R-ELOR S-4)."""
    w = DM.Weight(0.1, R_, start=0.5, g=G)
    c = CI.Circuit()
    el = DM.MotorElement("M", "p", "0", motor, J=J_, weight=w)
    c.add(CI.VSource("sup", "p", "0", CI.DC(0.0)), el)
    e = _raises("motor.bad_input", lambda: c.transient(0.2, start="zero"))
    assert data_of(e)["h"] == 0.5
    end, T_ = motor.steady(0.0, w.mass * G * R_, hanging=True).omega, (J_ + 0.1 * R_ ** 2) * motor.R / motor.k ** 2
    x0 = el.at_rest(c)
    assert {n: v for n, v in zip(c.unknowns, x0) if v} == {"M.phi": 0.5 / R_}
    res = c.transient(0.2, start=x0, reltol=1e-8).run()
    t = res["t"]
    assert [(e["kind"], e["t"]) for e in res["events"]] == [("backs", 0.0)]
    assert np.max(np.abs(_u(c, res, "M.w") + end * np.expm1(-t / T_))) < 1e-5 * abs(end)
    h = 0.5 + R_ * end * (t + T_ * np.expm1(-t / T_))
    assert np.max(np.abs(R_ * _u(c, res, "M.phi") - h)) < 1e-6 and h[-1] == pytest.approx(0.419, abs=1e-3)
    res = c.transient(0.2, reltol=1e-8).run()
    assert _u(c, res, "M.w")[0] == pytest.approx(end, rel=1e-9) and R_ * _u(c, res, "M.phi")[0] == pytest.approx(0.5, rel=1e-12)
    assert el.commit(np.zeros(5), 1.0) == 0.0            # only the first state is asked: a rotor may rest on the table later
    assert _raises("motor.bad_input", lambda: c.transient(0.2, start="zero").run())       # after a run too
    # a weight that the friction carries stays where it is held; one that stands on the table may start from "zero"
    c = CI.Circuit()
    el = DM.MotorElement("M", "p", "0", motor, J=J_, weight=DM.Weight(0.01, R_, start=0.5, g=G))
    c.add(CI.VSource("sup", "p", "0", CI.DC(0.0)), el)
    res = c.transient(0.2, start=el.at_rest(c)).run()
    assert np.all(_u(c, res, "M.w") == 0.0) and np.all(_u(c, res, "M.phi") == 0.5 / R_) and res["events"] == []
    c = _circuit(motor, 0.0, J=J_, weight=DM.Weight(0.1, R_, g=G))
    assert np.all(_u(c, c.transient(0.01, start="zero").run(), "M.phi") == 0.0)


def test_a_supply_turned_down_takes_the_current_back_unless_a_diode_stops_it(motor):
    """The E3610A from 6 to 3 V under the running motor: in the circuit (3 V − kω)/R = −0.31 A flow into the supply, which a
    real one does not take (``MotorElement``'s docstring); with a 1N4007 in series none does once its stored charge is gone
    (below τ I₀ = 0.33 µC, within a microsecond), and the motor runs down on its friction alone, dω/dt = −k I₀/J, until its
    EMF falls below the supply (review R-ELOR N-4)."""
    from lfphys.theories.models.circuit_devices import Diode, as_element
    from lfphys.theories.models.instruments_electric import LabSupply
    for diode in (False, True):
        c = CI.Circuit()
        c.add(*LabSupply("agilent_e3610a", "8V").elements("sup", "s", "0", v_set=6.0, i_limit=1.0, waveform=CI.Step(0.01, 6.0, 3.0)))
        c.add(as_element(Diode(), "D", "s", "p") if diode else CI.Resistor("D", "s", "p", 1e-3))
        c.add(DM.MotorElement("M", "p", "0", motor, J=J_))
        res = c.transient(0.06, reltol=1e-7).run()
        t, i, w = res["t"], _u(c, res, "M.i"), _u(c, res, "M.w")
        if not diode:
            assert i.min() == pytest.approx((3.0 - motor.k * w[0]) / motor.R, rel=0.03) and i.min() < -0.30
            continue
        back = np.trapezoid(np.where(i < 0, i, 0.0), t)
        assert i[t > 0.010002].min() > -1e-5 and -4.10886e-6 * motor.I0 < back < 0.0
        on = (t > 0.0101) & (t < 0.06)
        assert np.max(np.abs(w[on] - (w[t <= 0.01][-1] - motor.dry / J_ * (t[on] - 0.01)))) < 1e-2 * w[0]
        assert motor.k * w[-1] > 3.0


def test_a_supply_at_its_current_limit(motor):
    """A supply of 12 V limited to 0.5 A starts 100 g: the current stays at the limit until the speed has risen, the
    acceleration is (k I_lim − M₀ − m g r)/(J + m r²); a limit below the lifting current holds the weight at rest and
    the supply's voltage falls to R I_lim."""
    lim = 0.5
    c = _circuit(motor, 12.0, i_limit=lim, r_out=0.05, J=J_, L=0.0, weight=DM.Weight(0.1, R_, g=G))
    tr = c.transient(0.25, start="zero", reltol=1e-8)
    res = tr.run()
    i, w, t = _u(c, res, "M.i"), _u(c, res, "M.w"), res["t"]
    a = (motor.k * lim - motor.dry - 0.1 * G * R_) / (J_ + 0.1 * R_ ** 2)
    early = t < 0.1
    assert np.max(np.abs(i[early] - lim)) < 1e-9 and np.max(np.abs(w[early] - a * t[early])) < 1e-6 * w.max()
    assert abs(tr.energy()["residual"]) < 1e-6 * tr.energy()["generated"]
    s = motor.steady(12.0, 0.1 * G * R_, R_ext=0.05)
    assert _u(c, c.dc(), "M.w") == pytest.approx(s.omega, rel=1e-9) and s.I < lim
    c = _circuit(motor, 12.0, i_limit=0.40, J=J_, weight=DM.Weight(0.1, R_, g=G))
    res = c.dc()
    assert _u(c, res, "M.w") == 0.0 and res["v"]["p"] == pytest.approx(0.40 * motor.R, rel=1e-9)
    res = c.transient(0.05, start="zero").run()
    assert np.all(_u(c, res, "M.w") == 0.0)
    # with L > 0 a source in constant current and the winding fix the same current twice: the solver says so; a
    # capacitor across the supply's terminals (10 µF) makes it a proper circuit with the same end
    kw = dict(i_limit=lim, r_out=0.05, J=J_, L=L_, weight=DM.Weight(0.1, R_, g=G))
    _raises("circuit.singular_restart", lambda: _circuit(motor, 12.0, **kw).transient(0.25, start="zero").run())
    c = _circuit(motor, 12.0, **kw)
    c.add(CI.Capacitor("Co", "p", "0", 10e-6))
    res = c.transient(0.25, start="zero").run()
    assert _u(c, res, "M.w")[-1] == pytest.approx(w[-1], rel=5e-3)


def test_the_supply_falls_the_weight_comes_down_and_lands(motor):
    """Lifting at 6 V from the steady state; at 0.05 s the supply goes to 0 V: the rotor stops, the weight pulls it back
    (the motor brakes as a generator), sinks at the closed-form speed and lands; the rotor then runs out alone. The
    ledger accounts for the landing."""
    w = DM.Weight(0.1, R_, start=1.0, g=G)
    c = _circuit(motor, None, waveform=CI.Step(0.05, 6.0, 0.0), J=J_, L=L_, weight=w)
    tr = c.transient(2.0, reltol=1e-7)
    res = tr.run()
    kinds = [e["kind"] for e in res["events"] if e["element"] == "M"]
    assert kinds == ["stops", "backs", "lands", "stops"]
    om, phi, t = _u(c, res, "M.w"), _u(c, res, "M.phi"), res["t"]
    assert om[0] == pytest.approx(motor.steady(6.0, w.mass * G * R_).omega, rel=1e-6)
    t_land = [e["t"] for e in res["events"] if e["kind"] == "lands"][0]
    v = motor.steady(0.0, w.mass * G * R_, hanging=True)
    assert om[np.searchsorted(t, t_land) - 1] == pytest.approx(v.omega, rel=1e-3)
    assert om[-1] == 0.0 and phi[-1] < 0 and phi.max() * R_ > 1.04
    e = tr.energy()
    lost = 0.5 * w.mass * (R_ * v.omega) ** 2
    assert lost > 1e-2 * e["generated"] and abs(e["residual"]) < 1e-4 * lost


def test_reversed_polarity_unwinds_the_thread_and_a_taut_thread_is_refused(motor):
    """−4 V with the weight on the table: the rotor turns back alone (J without the weight) to the no-load speed; +4 V
    afterwards winds the loose thread up until it is taut: refused."""
    c = _circuit(motor, None, waveform=CI.Step(1e-3, 0.0, -4.0), J=J_, L=0.0, weight=DM.Weight(0.1, R_, g=G))
    tr = c.transient(0.5, reltol=1e-7)
    res = tr.run()
    assert [e["kind"] for e in res["events"] if e["element"] == "M"] == ["backs"]
    s = motor.steady(-4.0, 0.0)
    tau = J_ * motor.R / motor.k ** 2
    t, om = res["t"], _u(c, res, "M.w")
    on = t > 1e-3
    assert np.max(np.abs(om[on] - s.omega * -np.expm1(-(t[on] - 1e-3) / tau))) < 1e-5 * abs(s.omega)
    assert abs(tr.energy()["residual"]) < 1e-5 * tr.energy()["generated"]
    # a second run on the same circuit does not inherit the first run's end (a loose thread, a rotor that turns): from its
    # operating point, from rest, and from the first run's last state, where it goes on
    x_end = res["x"][-1]
    for start in ("dc", "zero"):
        again = c.transient(0.5, reltol=1e-7, start=start).run()
        assert [e["kind"] for e in again["events"] if e["element"] == "M"] == ["backs"]
        assert np.array_equal(again["t"], t) and np.array_equal(_u(c, again, "M.w"), om)
    c.transient(5e-4, start="zero").run()                       # leaves the rotor held (the step comes at 1 ms)
    on = c.transient(0.6, t0=0.5, start=x_end, reltol=1e-7).run()
    assert [e for e in on["events"] if e["element"] == "M"] == []
    phi = _u(c, on, "M.phi")
    assert phi[-1] - phi[0] == pytest.approx(0.1 * s.omega, rel=1e-3) and phi[0] == _u(c, res, "M.phi")[-1]
    c = _circuit(motor, None, waveform=CI.Table([0, 1e-3, 1.1e-3, 0.1, 0.1001, 1.0], [0, 0, -4, -4, 4, 4]), J=J_,
                 weight=DM.Weight(0.1, R_, g=G))
    e = _raises("motor.thread_jerk", lambda: c.transient(1.0).run())
    assert data_of(e)["t"] > 0.2


def test_the_laboratory_supply_and_the_ammeter(motor):
    """The bench of the lift: an Agilent E3610A on its 8 V range at 5 V, limited to 1 A, and a Fluke 87V in the amperes
    jack in series: the display gives the steady current of the motor with the meter's own resistance in the loop."""
    from lfphys.theories.models.instruments_electric import LabSupply, Multimeter
    sup, mm = LabSupply("agilent_e3610a", "8V"), Multimeter("fluke_87v")
    c = CI.Circuit()
    c.add(*sup.elements("sup", "p", "0", v_set=5.0, i_limit=1.0))
    c.add(*mm.ammeter("A", "p", "q", terminal="A"))
    c.add(DM.MotorElement("M", "q", "0", motor, J=J_, weight=DM.Weight(0.1, R_, g=G)))
    res = c.dc()
    i = _u(c, res, "M.i")
    assert i == pytest.approx((0.1 * G * R_ + motor.dry) / motor.k, rel=1e-9)
    drop = float(res["v"]["p"] - res["v"]["q"])
    assert 0.0 < drop < 0.05
    want = motor.steady(5.0, 0.1 * G * R_)
    assert 0.0 < 1 - _u(c, res, "M.w") / want.omega < 0.02


def test_element_refusals(motor):
    _raises("motor.bad_input", DM.MotorElement, "M", "a", "b", motor, J=0.0)
    _raises("motor.bad_input", DM.MotorElement, "M", "a", "b", motor, J=J_, L=-1.0)
    _raises("motor.bad_input", DM.Weight, 0.0, R_)
    e = _raises("motor.sheet_inconsistent", DM.MotorLine.from_sheet, **{**SHEET, "torque": 4.4e-3})
    assert data_of(e)["quantity"] == "torque"
    _raises("motor.sheet_inconsistent", DM.MotorLine.from_sheet, **{**SHEET, "power": 3.0})
    _raises("motor.bad_input", DM.MotorLine.from_sheet, 12.0, 4750, 0.08, 5800, 0.35)
    _raises("motor.bad_input", DM.MotorLine, 0.02, 7.0, 0.08, 600.0, "dry")
    _raises("motor.bad_input", DM.MotorLine(0.02, 7.0, 0.08, 600.0).predict)
    _raises("motor.bad_input", motor.steady, 4.0, -1e-3)
    for bad in (float("nan"), float("inf")):
        _raises("motor.bad_input", motor.steady, bad)
        _raises("motor.bad_input", motor.stall, bad)
    ideal = DM.MotorLine(0.02, 7.0, 0.0, 600.0)                 # without losses: a steady state, but no best load
    assert ideal.steady(6.0, 1e-3).I == pytest.approx(0.05, rel=1e-12)
    _raises("motor.bad_input", ideal.best, 6.0)


# --- the coil ---------------------------------------------------------------------------------------------------------

COIL = DM.RectCoil(0.0135, 0.041, 10, tuple(np.linspace(-0.005, 0.005, 5)), axis=(0, -1, 0), ref=(1, 0, 0))
COM = DM.Commutator(dead_arc=math.radians(15))
B0 = 0.03


def uniform(*v):
    v = np.array(v, float)
    return lambda r: np.broadcast_to(v, np.shape(r)).copy()


def loops_field(r, R=0.018, x0=0.022, NI=4000.0, n=48):
    """Two circular loops facing each other along x (a field like a pair of magnets'), by the Biot–Savart sum over
    ``n`` chords (its divergence and curl vanish as those of closed polygons)."""
    r = np.asarray(r, float)
    ph = 2 * math.pi * np.arange(n + 1) / n
    out = np.zeros(r.shape)
    for s in (-1, 1):
        Q = np.stack([np.full(n + 1, s * x0), R * np.cos(ph), R * np.sin(ph)], 1)
        A, D = Q[:-1], np.diff(Q, axis=0)
        # a finite straight segment, exactly: µ0 NI/4π (l × a)(…)
        a = r[..., None, :] - A
        b = a - D
        na, nb = np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1)
        k = (na + nb) / (na * nb * (na * nb + np.einsum("...i,...i->...", a, b)))
        out += sc.mu_0 * NI / (4 * math.pi) * np.sum(np.cross(np.broadcast_to(D, a.shape), a) * k[..., None], axis=-2)
    return out


def test_a_coil_in_a_uniform_field():
    """Ψ = N A B₀ cos θ, M = −N I A B₀ sin θ (towards the flat position), the same by the path integral with its sign; the
    commutated mean (2/π)·cos(dead arc) of the peak; the brushes turned by 45°, 90°, 180°."""
    N, A, I = 10, 0.027 * 0.041, 3.0
    ct = DM.CoilTorque.of(COIL, uniform(B0, 0, 0), n=36)
    th = np.linspace(0, 2 * math.pi, 13)
    assert np.allclose(ct.Psi(th), N * A * B0 * np.cos(th), rtol=0, atol=1e-12 * N * A)
    assert np.allclose(ct.dPsi(th), -N * A * B0 * np.sin(th), rtol=0, atol=1e-12 * N * A)
    for t in (0.3, 1.2, 4.0):
        assert COIL.torque_path(uniform(B0, 0, 0), t, I) == pytest.approx(-N * I * A * B0 * math.sin(t), rel=1e-12)
    assert ct.peak() == pytest.approx(N * A * B0, rel=1e-12)
    assert DM.mean_torque(ct, I) == pytest.approx(0.0, abs=1e-15)
    pk = I * ct.peak()
    m0 = DM.mean_torque(ct, I, DM.Commutator())
    assert m0 == pytest.approx(2 / math.pi * pk, rel=1e-12)
    assert DM.mean_torque(ct, I, COM) == pytest.approx(2 / math.pi * math.cos(COM.dead_arc) * pk, rel=1e-12)
    for d, f in ((45, math.cos(math.pi / 4)), (90, 0.0), (180, -1.0)):
        assert DM.mean_torque(ct, I, DM.Commutator(0.0, math.radians(d))) == pytest.approx(f * m0, abs=1e-12 * pk)
    # an axis pointing the other way turns the angle's sense, not the physics
    back = DM.RectCoil(0.0135, 0.041, 10, axis=(0, 1, 0), ref=(1, 0, 0))
    assert back.torque_path(uniform(B0, 0, 0), 0.5, I) == pytest.approx(-N * I * A * B0 * math.sin(0.5), rel=1e-12)


def test_virtual_work_equals_the_path_integral_in_a_field_that_is_not_uniform():
    """Two coaxial loops as magnets: I dΨ/dθ from the table (Fourier) against ∮ r × (I dl × B) at ten angles, off the
    centre too (1e-6 of the peak); one mean turn in the coil's plane gives another curve."""
    off = DM.RectCoil(0.0135, 0.041, 10, COIL.offsets, axis=(0, -1, 0), ref=(1, 0, 0), centre=(0.002, 0.003, 0.001))
    for coil in (COIL, off):
        ct = DM.CoilTorque.of(coil, loops_field, n=72, nodes=14)
        assert ct.tail < 1e-9
        pk = ct.peak()
        for t in np.radians([0, 10, 33, 60, 88, 120, 175, 200, 271, 340]):
            assert ct.dPsi(t) == pytest.approx(coil.torque_path(loops_field, t, 1.0, nodes=20), abs=1e-6 * pk)
    flat = DM.CoilTorque.of(DM.RectCoil(0.0135, 0.041, 10, axis=(0, -1, 0)), loops_field, n=72, nodes=14)
    ct = DM.CoilTorque.of(COIL, loops_field, n=72, nodes=14)
    assert abs(flat.dPsi(math.radians(40)) / flat.peak() - ct.dPsi(math.radians(40)) / ct.peak()) > 0.02


def test_where_it_starts_and_the_flick(motor):
    """In a uniform field the coil starts by itself where N I A B₀ sin θ exceeds the friction, but not inside the dead
    arc; the flick from the flat position in closed form, checked by running the coil just above and just below it."""
    N, A, I, J = 10, 0.027 * 0.041, 3.0, 1.16e-6
    pk = N * I * A * B0
    ct = DM.CoilTorque.of(COIL, uniform(B0, 0, 0), n=36)
    for fr, a in ((0.4 * pk, math.asin(0.4)), (0.1 * pk, COM.dead_arc)):
        iv = DM.self_start(ct, I, fr, COM)
        assert np.allclose(iv, [(a, math.pi - a), (math.pi + a, 2 * math.pi - a)], atol=1e-9)
    assert DM.self_start(ct, I, 1.01 * pk, COM) == []
    fr, d = 0.3 * pk, COM.dead_arc
    # friction over the dead arc and on to the angle where the torque equals it
    c = math.asin(0.3)
    need = fr * c - pk * (math.cos(d) - math.cos(c))
    w = DM.flick_speed(ct, J, I, fr, COM)
    assert w == pytest.approx(math.sqrt(2 * need / J), rel=1e-9)
    over = DM.rotor_run(ct, J, fr, I, commutator=COM, theta0=0.0, omega0=w * 1.001, t_end=1.0)
    under = DM.rotor_run(ct, J, fr, I, commutator=COM, theta0=0.0, omega0=w * 0.999, t_end=1.0)
    assert over.time_at(math.pi) is not None and under.rest["theta"] < c and under.time_at(math.pi) is None
    still = DM.rotor_run(ct, J, fr, I, commutator=COM, theta0=0.1, t_end=1.0)
    assert still.rest == {"theta": 0.1, "why": "dead"} and still.t.size == 1


def test_a_coil_held_at_the_commutator_s_edge():
    """No dead arc and the brushes turned back by 90° or 135°: in a uniform field the current changes its sense where it drives
    the coil back from both sides. Its swings shrink by a fixed factor, infinitely many in a finite time, and it rests at
    the edge; the time against a sum written here, the friction's work against ΔΨ (review R-ELOR S-3)."""
    N, A, I, J = 10, 0.027 * 0.041, 3.0, 1.16e-6
    pk = N * I * A * B0
    ct = DM.CoilTorque.of(COIL, uniform(B0, 0, 0), n=36)
    fr = 0.3 * pk
    for b, th0 in ((-90, 80), (-135, 80), (-90, 110)):
        com = DM.Commutator(0.0, math.radians(b))
        e = math.radians(b + 180)
        r = DM.rotor_run(ct, J, fr, I, commutator=com, theta0=math.radians(th0), t_end=1.0)
        assert r.rest == {"theta": pytest.approx(e, abs=1e-12), "why": "edge"} and len(r.events) < 200
        assert r.events[-1]["kind"] == "rest" and r.theta[-1] == pytest.approx(e, abs=1e-12) and r.omega[-1] == 0.0
        assert r.ledger["work"] == pytest.approx(pk * abs(math.cos(math.radians(th0)) - math.cos(e)), rel=1e-5)
        assert r.ledger["friction"] == pytest.approx(r.ledger["work"], rel=1e-6) and r.ledger["kinetic"] == 0.0
        assert r.at(0.9)[1][0] == 0.0 and r.at(0.9)[0][0] == pytest.approx(e, abs=1e-12)
        if b == -90:                                # near its peak the torque is constant to 1.5 %: the sum of the swings
            w, t = 0.0, 0.0
            x = math.radians(10 if th0 == 80 else 20)
            for _ in range(60):
                w = math.sqrt(2 * (pk - fr) * x / J)
                t += 2 * x / w
                x = J * w * w / (2 * (pk + fr))
                t += 2 * x / w
            assert r.t[-1] == pytest.approx(t, rel=2e-2)
    com = DM.Commutator(0.0, -math.pi / 2)
    still = DM.rotor_run(ct, J, fr, I, commutator=com, theta0=com.edges()[1][0], t_end=1.0)           # set down on the edge
    assert still.rest["why"] == "edge" and still.t.size == 1
    # an edge from which the coil enters the dead arc drives it from one side only: it rests in the arc
    arc = DM.Commutator(math.radians(15), 0.0)
    dead = [q for q, s in arc.edges() if s == 0]
    assert [DM.rotor_run(ct, J, 0.1 * pk, I, commutator=arc, theta0=q, t_end=1.0).rest["why"] for q in dead] == ["dead", "dead"]
    # not held: friction above the torque; the brushes turned forward by 90° (the edge drives the coil away)
    assert DM.rotor_run(ct, J, 1.1 * pk, I, commutator=com, theta0=com.edges()[1][0], t_end=1.0).rest["why"] == "friction"
    fwd = DM.Commutator(0.0, math.pi / 2)
    assert DM.rotor_run(ct, J, fr, I, commutator=fwd, theta0=fwd.edges()[0][0], t_end=0.05).rest is None


def test_the_commutator_s_sign_at_its_edges_and_a_step_back_across_one():
    """The sign just before and after every edge; a coil that stands on an edge and is pushed back moves by the sector behind it:
    in the dead arc friction alone stops it after Jω²/(2 friction)."""
    d, b = COM.dead_arc, 0.4
    for com, want in ((DM.Commutator(d, b), ((b + d, 0, -1), (b + math.pi - d, -1, 0), (b + math.pi + d, 0, 1),
                                             (b + 2 * math.pi - d, 1, 0))),
                      (DM.Commutator(0.0, b), ((b, 1, -1), (b + math.pi, -1, 1)))):
        for a, before, after in want:
            for turn in (-2 * math.pi, 0.0, 4 * math.pi):
                assert (com.sign(a + turn - 1e-9), com.sign(a + turn + 1e-9)) == (before, after)
    J, I = 1.16e-6, 3.0
    ct = DM.CoilTorque.of(COIL, uniform(B0, 0, 0), n=36)
    fr = 0.3 * I * ct.peak()
    w = math.sqrt(2 * fr * 0.1 / J)
    r = DM.rotor_run(ct, J, fr, I, commutator=COM, theta0=COM.edges()[0][0], omega0=-w, t_end=1.0)
    assert r.rest["why"] == "dead" and r.rest["theta"] == pytest.approx(d - 0.1, rel=1e-6)
    assert [e["kind"] for e in r.events] == ["rest"]                             # it stood on the edge: no contact changes


def test_the_rotor_runs_by_its_energy():
    """From 90° with the commutator: ½Jω² = Σ s I ΔΨ − friction·θ at every edge (the exact first integral), the ledger;
    flexible leads: it swings about the stable position and rests within |M| ≤ friction of it."""
    N, A, I, J = 10, 0.027 * 0.041, 3.0, 1.16e-6
    pk = N * I * A * B0
    ct = DM.CoilTorque.of(COIL, uniform(B0, 0, 0), n=36)
    fr = 0.2 * pk
    r = DM.rotor_run(ct, J, fr, I, commutator=COM, theta0=math.pi / 2, t_end=0.4)
    assert r.rest is None and r.theta[-1] > 6 * math.pi
    edges = [e for e in r.events if e["kind"] == "contact"]
    th0 = math.pi / 2
    for e in edges[:9]:
        W, a = 0.0, th0                       # the work of −s N I A B₀ sin θ between the edges passed
        for b in [x["theta"] for x in edges if x["theta"] <= e["theta"]]:
            W += I * float(COM.sign(0.5 * (a + b))) * (ct.Psi(b) - ct.Psi(a))
            a = b
        w = r.at(e["t"])[1][0]
        assert 0.5 * J * w * w == pytest.approx(W - fr * (e["theta"] - th0), rel=1e-7)
    assert abs(r.ledger["residual"]) < 1e-8 * r.ledger["work"]
    s = DM.rotor_run(ct, J, fr, I, theta0=1.5, t_end=5.0)
    assert s.rest["why"] == "friction" and abs(math.sin(s.rest["theta"])) <= 0.2 and s.rest["theta"] < 1.5
    assert any(e["kind"] == "turns back" for e in s.events)
    assert s.ledger["friction"] == pytest.approx(s.ledger["work"], rel=1e-7) and s.ledger["kinetic"] == 0.0
    # a half swing without friction: the period of a pendulum with N I A B₀ in place of m g l, amplitude 0.1
    p = DM.rotor_run(ct, J, 0.0, I, theta0=0.1, t_end=0.3)
    back = [e["t"] for e in p.events if e["kind"] == "turns back"]
    assert back[1] - back[0] == pytest.approx(math.pi * math.sqrt(J / pk) * (1 + 0.1 ** 2 / 16), rel=1e-5)
    # the state at a time: outside the run only for a coil that has come to rest (review R-ELOR N-3)
    for run in (r, p):
        _raises("motor.bad_input", run.at, run.t[-1] * 1.001)
        _raises("motor.bad_input", run.at, -1e-9)
        assert run.at(run.t[-1])[0][0] == pytest.approx(run.theta[-1], rel=1e-12)
    assert s.at(4.9)[0][0] == s.rest["theta"] and s.t[-1] < 4.9
    _raises("motor.bad_input", s.at, -1e-9)


def test_the_supply_limits_until_the_emf_takes_over():
    """V and R with a limit: at every step the current is (V − |e|)/R between 0 and the limit, e = ω dΨ/dθ; the coil at
    rest draws the limit; fast, it draws none where the EMF exceeds V; without the EMF it would run away faster."""
    ct = DM.CoilTorque.of(COIL, uniform(1.0, 0, 0), n=36)          # a strong field, so that the EMF matters
    J = 1.16e-6
    r = DM.rotor_run(ct, J, 1e-4, 0.5, commutator=COM, theta0=math.pi / 2, V=1.0, R=1.0, drag=1e-6, t_end=1.0)
    assert np.max(np.abs(r.I)) == pytest.approx(0.5, rel=1e-12) and np.min(np.abs(r.I)) == 0.0
    on = np.abs(COM.sign(r.theta)) > 0
    e = np.abs(r.omega * ct.dPsi(r.theta))
    inner = on & (np.abs(np.mod(r.theta + 0.3, math.pi) - 0.3) > COM.dead_arc + 1e-6)     # away from the edges
    assert np.allclose(np.abs(r.I[inner]), np.clip((1.0 - e[inner]) / 1.0, 0.0, 0.5), atol=1e-12)
    assert np.max(e) > 1.0 and abs(r.I[0]) == 0.5
    free = DM.rotor_run(ct, J, 1e-4, 0.5, commutator=COM, theta0=math.pi / 2, drag=1e-6, t_end=1.0)
    assert free.omega[-1] > 3 * r.omega[-1]
    assert abs(r.ledger["residual"]) < 1e-6 * r.ledger["work"] and r.ledger["drag"] > 0


def test_coil_refusals():
    ct = DM.CoilTorque.of(COIL, uniform(B0, 0, 0), n=36)
    _raises("motor.bad_input", DM.RectCoil, 0.01, 0.04, 10, axis=(1, 0, 0), ref=(1, 0, 0))
    _raises("motor.bad_input", DM.CoilTorque, np.linspace(0, 3, 20), np.zeros(20))
    _raises("motor.bad_input", DM.CoilTorque, [0, 1], [0, 1])
    _raises("motor.bad_input", DM.Commutator, 2.0)
    nan = float("nan")
    _raises("motor.bad_input", DM.Commutator, 0.1, nan)
    for kw in (dict(I=nan), dict(theta0=nan), dict(omega0=float("inf"))):
        _raises("motor.bad_input", DM.rotor_run, ct, 1e-6, 1e-4, **{"I": 3.0, **kw})
    _raises("motor.bad_input", DM.mean_torque, ct, nan, COM)
    _raises("motor.bad_input", DM.self_start, ct, nan, 1e-4, COM)
    _raises("motor.bad_input", DM.flick_speed, ct, 1e-6, nan, 1e-4, COM)
    _raises("motor.bad_input", DM.flick_speed, ct, 1e-6, 3.0, 1e-4, COM, theta1=float("inf"))
    _raises("motor.bad_input", DM.rotor_run, ct, 1e-6, 1e-4, 3.0, V=2.0)
    _raises("motor.bad_input", DM.flick_speed, ct, 1e-6, 3.0, 1e-4, COM, theta0=1.0, theta1=0.5)
    _raises("motor.max_events", DM.rotor_run, ct, 1e-6, 1e-5, 3.0, commutator=COM, theta0=1.5, t_end=2.0, max_events=5)
    # the endpoint may be repeated; the inertia of the turns: two long sides at a and the cross sides
    th = 2 * math.pi * np.arange(37) / 36
    assert DM.CoilTorque(th, np.cos(th)).dPsi(1.0) == pytest.approx(-math.sin(1.0), rel=1e-12)
    assert DM.CoilTorque(th, np.cos(17 * th)).dPsi(1.0) == pytest.approx(-17 * math.sin(17.0), rel=1e-12)     # the highest one
    c = DM.RectCoil(0.0135, 0.041, 10)
    assert c.inertia(1e-3) == pytest.approx(10 * 1e-3 * (2 * 0.041 * 0.0135 ** 2 + 2 * 2 * 0.0135 ** 3 / 3), rel=1e-12)
    assert c.wire_length() == pytest.approx(10 * 2 * (0.027 + 0.041), rel=1e-12)
