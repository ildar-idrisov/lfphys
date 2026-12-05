# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S26's bench against independent computations (EX3 electricity design §3.2; RULES.md §10: every computed value of a
bench against an independent computation).

The bench (``engine/bench.py``) is the engine's network solver (MNA, TR-BDF2 with error control) on the circuit of a
set-up. Here the same physics is integrated a second way: the circuit reduced by hand to its resistances (the supply's
EMF behind its output resistance with its current limit, the leads, the meters' burdens and inputs) and the filaments'
heat equations m c_p(T) dT/dt = i² R(T) − P_rad(T) (with a fuse's damage dD/dt = 1/t_c(|i|) where a fuse may clear)
integrated by SciPy's Radau at rtol 10⁻¹⁰, the filament's properties and the fuse's curve taken from the engine's data;
the meters' displays by quadrature of the one-pole response; the electrons' drift by its closed form; the design's and
the engine steps' numbers (E-D, E-M, E-E) reproduced."""

import math

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp

from lfphys.core import data as D
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import instruments_electric as M
from s26_lamp_circuit.engine import bench as B

FL = CD.lamp(B.LAMP)
METER = M.INSTRUMENTS[B.METER]["data"]
R_LEAD = D.copper_wire_resistance(B.LEAD_LENGTH, B.LEAD_AREA, 20.0)
R_V = METER["R_in"]


def _r_out(U):
    return M.LabSupply(B.SUPPLY, B.supply_range(U)[0]).r_out(U)


def _supply(U, r_load_total):
    """The supply's current into a load of r_load_total (everything after its terminals): constant voltage, or its
    current limit."""
    i = U / (_r_out(U) + r_load_total)
    lim = B.supply_range(U)[1]
    return min(i, lim)


def _series_lamp(U, burden, voltmeter=True, t_end=0.5, events=None, T0=B.T_AMB):
    """A lamp behind the leads (and an ammeter's burden), the voltmeter across it: its temperature by Radau."""
    def rhs(t, y):
        T = min(max(y[0], 200.0), CD.Filament.T_MELT)  # Radau's trial states may step past the melting point
        R = FL.resistance(T)
        RL = 1.0 / (1.0 / R + 1.0 / R_V) if voltmeter else R
        i = _supply(U, 2 * R_LEAD + burden + RL)
        v = i * RL
        return [(v * v / R - FL.radiated_power(T)) / (FL.mass * D.tungsten_cp(T))]
    return solve_ivp(rhs, (0.0, t_end), [T0], method="Radau", rtol=1e-10, atol=1e-8, dense_output=True,
                     events=events)


def _bench(**kw):
    t_end = kw.pop("t_end", 0.5)
    b = B.Bench(B.Setup(**kw))
    b.advance(b.s.t_on + t_end)
    return b


# --- the circuit's numbers ------------------------------------------------------------------------------------------------
def test_the_lamp_the_leads_and_the_design_numbers():
    """E-D's corrected lamp (rectifier_fix: R_cold 0.9609 Ω, inrush 3.643 A at 3.5 V on an ideal source, ratio 14.01) and
    the design's steady states (§3.2 way 1: 13.46 Ω at 3.5 V, 2500 K; way 8: P(3 V) 0.7159 W, P(4 V) 1.1203 W, exponent
    1.557; way 9: 10.17 V for the melting point); copper's 0.5 m of 0.5 mm² from NBS HB100's 1.7241 µΩ·cm."""
    d = FL.describe()
    assert d["R_cold"] == pytest.approx(0.9609, abs=5e-5) and d["ratio"] == pytest.approx(14.01, abs=5e-3)
    assert d["inrush"] == pytest.approx(3.643, abs=5e-4)
    assert R_LEAD == pytest.approx(1.7241e-8 * 0.5 / 0.5e-6, rel=1e-4)
    T35 = FL.steady_temperature(3.5)
    assert T35 == pytest.approx(2500.0, abs=0.05) and 3.5 / (3.5 / FL.resistance(T35)) == pytest.approx(13.462, abs=5e-4)
    P = lambda u: u * u / FL.resistance(FL.steady_temperature(u))
    assert P(3.0) == pytest.approx(0.7159, abs=5e-5) and P(4.0) == pytest.approx(1.1203, abs=5e-5)
    assert math.log(P(4.0) / P(3.0)) / math.log(4.0 / 3.0) == pytest.approx(1.557, abs=5e-4)


@pytest.mark.parametrize("kw", [dict(U=3.5), dict(U=1.0, ammeter="series", input="mA", voltmeter="lamp"),
                                dict(U=6.0, ammeter="series", input="A", voltmeter="lamp"),
                                dict(U=12.0, ammeter="series", input="A", voltmeter="lamp"),
                                dict(U=2.0, element="resistor", ammeter="series", input="mA", voltmeter="lamp")])
def test_the_inrush_against_the_series_circuit_by_hand(kw):
    """The supply's current 1 µs after the switch closes: U over r_out + 2 r_lead + the burden + (the filament at its
    computed temperature then ∥ the voltmeter), or the supply's limit (3 A to 8 V, 2 A above): 3.0 A at 3.5 V (the limit;
    3.51 A otherwise), 2.0 A at 12 V."""
    b = _bench(t_end=0.002, **kw)
    k = int(np.searchsorted(b.t, 1e-6 - 1e-12))
    assert b.t[k] == pytest.approx(1e-6, abs=1e-12)
    burden = METER["burden"][kw.get("input", "A")] if kw.get("ammeter") == "series" else 0.0
    R = B.R_RESISTOR if kw.get("element") == "resistor" else FL.resistance(float(b.T["L1"][k]))
    RL = 1.0 / (1.0 / R + 1.0 / R_V) if kw.get("voltmeter") == "lamp" else R
    ref = _supply(kw["U"], 2 * R_LEAD + burden + RL)
    assert b.supply_current(k) == pytest.approx(ref, rel=2e-5)


@pytest.mark.parametrize("kw", [dict(U=0.5, ammeter="series", input="mA", voltmeter="lamp"),
                                dict(U=3.5, ammeter="series", input="mA", voltmeter="lamp"),
                                dict(U=3.5, ammeter="series", input="A", voltmeter="lamp"),
                                dict(U=6.0)])
def test_the_filament_warms_as_radau_integrates_it(kw):
    """The filament's temperature over 0.5 s (the inrush at the supply's limit, its warm-up) against Radau on the circuit
    reduced by hand: within 2·10⁻⁵ of T at every reported sample (the solver's reltol is 10⁻⁶ per step)."""
    b = _bench(**kw)
    burden = METER["burden"][kw.get("input", "A")] if kw.get("ammeter") == "series" else 0.0
    sol = _series_lamp(kw["U"], burden, voltmeter=kw.get("voltmeter") == "lamp")
    sel = b.t >= 0.0
    ref = sol.sol(b.t[sel])[0]
    assert np.max(np.abs(b.T["L1"][sel] / ref - 1.0)) < 2e-5


def test_two_lamps_in_series_and_in_parallel():
    """Two equal lamps: in series each has half the element's voltage and both the same temperature; in parallel each
    has the element's voltage; both against Radau on the reduced circuit."""
    for el in ("two_series", "two_parallel"):
        b = _bench(U=6.0, element=el, t_end=0.25)
        assert np.max(np.abs(b.T["L1"] / b.T["L2"] - 1.0)) < 1e-9

        def rhs(t, y, el=el):
            T = min(max(y[0], 200.0), CD.Filament.T_MELT)  # Radau's trial states may step past the melting point
            R = FL.resistance(T)
            RL = 2 * R if el == "two_series" else R / 2
            i = _supply(6.0, 2 * R_LEAD + RL)
            il = i if el == "two_series" else i / 2
            return [(il * il * R - FL.radiated_power(T)) / (FL.mass * D.tungsten_cp(T))]
        sol = solve_ivp(rhs, (0.0, 0.25), [B.T_AMB], method="Radau", rtol=1e-10, atol=1e-8, dense_output=True)
        sel = b.t >= 0
        assert np.max(np.abs(b.T["L1"][sel] / sol.sol(b.t[sel])[0] - 1.0)) < 2e-5, el


def test_12_volts_burn_the_filament_out_when_radau_says():
    """At 12 V on the 15 V range (limit 2 A) the filament reaches tungsten's melting point (3695 K) at 15.80 ms, later
    than the design's 13.85 ms on an ideal source because the supply's limit holds the inrush at 2 A; afterwards the
    lamp is open and the voltmeter reads the supply."""
    b = _bench(U=12.0, ammeter="series", input="A", voltmeter="lamp", t_end=0.2)
    ev = [e for e in b.events if e["kind"] == "burnt"]
    assert len(ev) == 1

    def melt(t, y):
        return y[0] - CD.Filament.T_MELT
    melt.terminal = True
    sol = _series_lamp(12.0, METER["burden"]["A"], t_end=0.1, events=melt)
    # the solver's reltol of 10⁻⁶ per step, accumulated over the warm-up: 1.3·10⁻⁵ of the time here
    assert ev[0]["t"] == pytest.approx(float(sol.t_events[0][0]), rel=5e-5)
    assert ev[0]["t"] == pytest.approx(15.80e-3, abs=5e-5)
    # on an ideal source (the design's way 9): 13.85 ms
    def ideal(t, y):
        T = min(max(y[0], 200.0), CD.Filament.T_MELT)  # Radau's trial states may step past the melting point
        return [(144.0 / FL.resistance(T) - FL.radiated_power(T)) / (FL.mass * D.tungsten_cp(T))]
    s2 = solve_ivp(ideal, (0, 0.1), [B.T_AMB], method="Radau", rtol=1e-10, atol=1e-8, events=melt)
    assert float(s2.t_events[0][0]) == pytest.approx(13.85e-3, abs=5e-5)
    k = b.index_at(0.2)
    assert b.volt("a", k) - b.volt("b", k) == pytest.approx(12.0, rel=1e-3)


def test_the_meters_fuse_clears_as_its_damage_integral_says():
    """The ammeter's mA input across the lamp at 3.5 V: the lamp, the 1.8 Ω burden and the voltmeter in parallel behind
    the leads; the fuse's damage D = ∫ dt / t_c(|i|) on the DMM-B-44/100's curve reaches 1 at 77.3 ms (Radau with the
    filament's heat equation), when the engine's fuse clears."""
    b = _bench(U=3.5, ammeter="across", input="mA", voltmeter="lamp", t_end=0.3)
    ev = [e for e in b.events if e["kind"] == "blown"]
    assert len(ev) == 1
    curve = M._Curve(METER["fuse"]["mA"])
    rb = METER["burden"]["mA"]

    def rhs(t, y):
        T = min(max(y[0], 200.0), CD.Filament.T_MELT)  # Radau's trial states may step past the melting point
        R = FL.resistance(T)
        RL = 1.0 / (1.0 / R + 1.0 / rb + 1.0 / R_V)
        i = _supply(3.5, 2 * R_LEAD + RL)
        v = i * RL
        return [(v * v / R - FL.radiated_power(T)) / (FL.mass * D.tungsten_cp(T)), curve.rate(v / rb)[0]]

    def done(t, y):
        return y[1] - 1.0
    done.terminal = True
    sol = solve_ivp(rhs, (0, 0.3), [B.T_AMB, 0.0], method="Radau", rtol=1e-10, atol=1e-10, events=done)
    assert ev[0]["t"] == pytest.approx(float(sol.t_events[0][0]), rel=1e-5)
    assert ev[0]["t"] == pytest.approx(77.3e-3, abs=1e-4)


def test_a_meters_display_is_its_one_pole_response():
    """The ammeter's display (A input, 3.5 V) at 2, 10, 40, 100 ms: ∫₀ᵗ i(s) e^(−(t−s)/τ) ds / τ by quadrature of the
    computed current, τ = 0.1 s / ln 5 (80 % in 100 ms, the manual); the display reads 0.127 A at 10 ms while 0.50 A
    flows (E-M's 0.127 A without the leads; 0.129 A here, the leads and the supply's limit in the circuit)."""
    b = _bench(U=3.5, ammeter="series", input="A", voltmeter="lamp", t_end=0.2)
    tau = 0.1 / math.log(5.0)
    sel = b.t >= 0
    tt, ii = b.t[sel], b.i["AM"][sel]
    for at in (2e-3, 10e-3, 40e-3, 0.1):
        k = b.index_at(at)
        ref = quad(lambda s: np.interp(s, tt, ii) * math.exp(-(at - s) / tau) / tau, 0.0, at, limit=2000,
                   points=list(tt[tt < at]))[0]
        assert b.disp["AM"][k] == pytest.approx(ref, rel=1e-6, abs=1e-9)
    k10 = b.index_at(0.010)
    r = b.reading("AM", k10)
    assert r.text == "0.129" and r.range == 6.0 and b.i["AM"][k10] == pytest.approx(0.50, abs=0.005)


def test_the_readings_as_the_manual_writes_them():
    """The 87V's display and accuracy (E-M's numbers): on the mA input in series at 3.5 V the ammeter shows 241.2 mA on
    the 400 mA range ±(0.2 % + 2 counts) (E-M: 241.5 mA without the leads), the voltmeter across the lamp 3.06 V ±(0.05 % + 1); the voltmeter across the
    lamp and the ammeter reads the supply's voltage less the leads' drop, 3.491 V; the ohmmeter on the cold lamp 1.0 Ω ± 0.2 Ω on the 600 Ω range."""
    b = _bench(U=3.5, ammeter="series", input="mA", voltmeter="lamp", t_end=6.0)
    k = b.index_at(6.0)
    ra, rv = b.reading("AM", k), b.reading("VM", k)
    assert ra.range == 0.4 and ra.resolution == pytest.approx(1e-4) and ra.text == f"{round(ra.value / 1e-4) * 1e-4:.4f}"
    assert ra.value == pytest.approx(0.2412, abs=5e-4) and b.disp["AM"][k] == pytest.approx(b.i["AM"][k], rel=1e-9)
    assert ra.err_high == pytest.approx(0.002 * ra.value + 2e-4, rel=1e-9)
    assert rv.range == 6.0 and rv.text == f"{round(rv.value / 1e-3) * 1e-3:.3f}" and rv.value == pytest.approx(3.057, abs=2e-3) and rv.err_high == pytest.approx(0.0005 * rv.value + 1e-3, rel=1e-9)
    b5 = _bench(U=3.5, ammeter="series", input="mA", voltmeter="lamp_ammeter", t_end=6.0)
    k5 = b5.index_at(6.0)  # the supply's 3.5 V less the drop in its output resistance and the two leads
    i5 = b5.supply_current(k5)
    assert b5.reading("VM", k5).value == pytest.approx(3.5 - i5 * (2 * R_LEAD + _r_out(3.5)), rel=1e-6)
    assert b5.reading("VM", k5).text == "3.491"
    bo = _bench(U=3.5, ammeter="series", input="mA", voltmeter="lamp", ohmmeter=True, t_end=0.0)
    ro = bo.ohm_reading(bo.index_at(0.05))
    # the ohmmeter's 1 mA warms the cold filament until its 1 µW is radiated: by bisection on the filament's balance
    lo, hi = B.T_AMB, 400.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if 1e-6 * FL.resistance(mid) > FL.radiated_power(mid) else (lo, mid)
    assert ro.value == pytest.approx(FL.resistance(lo) + B.R_SO, rel=2e-6) and ro.text == "1.0"
    assert ro.err_high == pytest.approx(0.002 * ro.value + 0.2, rel=1e-9)


def test_the_electrons_drift_by_its_closed_form():
    """The electrons of the 0.5 mm² lead: v_d = I/(n e A), n = ρ N_A / M of copper (8.89 g/cm³, 63.546 g/mol: one
    electron per atom) = 8.425·10²⁸ m⁻³; 38.5 µm/s at 0.26 A (design §3.1: 0.04 mm/s); their mean displacement is the
    charge passed over n e A (2.3 mm in a minute at the lamp's steady current)."""
    n = 8890.0 * 6.02214076e23 / (63.546 * 0.99999999965e-3)  # the molar mass constant of CODATA 2022
    assert B.N_CU == pytest.approx(n, rel=1e-8)
    b = _bench(U=3.5, t_end=60.0)
    k = b.index_at(60.0)
    i = float(b.i["S"][k])
    assert b.drift_velocity_um_s(k) == pytest.approx(-i / (n * 1.602176634e-19 * 0.5e-6) * 1e6, rel=1e-8)
    assert abs(b.drift_velocity_um_s(k)) == pytest.approx(38.5, abs=0.05)
    sel = b.t <= 60.0 + 1e-9
    q = np.trapezoid(b.i["S"][sel], b.t[sel])
    assert b.drift_shift_um(k) == pytest.approx(-q / (n * 1.602176634e-19 * 0.5e-6) * 1e6, rel=1e-8)
    assert abs(b.drift_shift_um(k)) / 1e3 == pytest.approx(2.31, abs=0.01)
