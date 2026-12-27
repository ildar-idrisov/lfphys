# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``lfphys.theories.models.instruments_electric`` against closed forms and second methods (EX3 design §2.2, §3.2,
§3.3, §10 row E-M).

The loading of every placement in the circuit solver against its closed form (a voltmeter on a divider, an ammeter's
burden, a voltmeter in series, an ammeter across the load with a supply's current limit, an ohmmeter's test current, a
probe on an RC circuit, a generator's 50 Ω); the fuses' clearing against their digitised curves for a constant current
and against an independent quadrature of the damage integral for a decaying one; the AC conversions (true rms,
average responding) against the closed forms of a sine, a square, a triangle and a half-wave rectified sine; the
one-pole filter against its closed forms and an independent integration; the display's ranges, counts and the
manual's accuracy; the oscilloscope's bandwidth, sample rate, probe setting and AC coupling; the transformer's
equivalent against its data sheet's rated point; every catalogue value read back from its quoted text."""

import math

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq

from lfphys.codes import code_of
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import instruments_electric as M

F87, F83 = M.Multimeter("fluke_87v"), M.Multimeter("fluke_83v")
TELL = 1e-9


def _close(a, b, rel, scale=None):
    s = abs(b) if scale is None else scale
    assert abs(a - b) <= rel * s, (a, b, abs(a - b) / s)


# ---------------------------------------------------------------------------------------------------- catalogue

@pytest.mark.parametrize("key, path, text", [
    ("fluke_87v", ("R_in",), "10 MΩ"), ("fluke_87v", ("C_in",), "< 100 pF"),
    ("fluke_87v", ("burden", "uA"), "100 µV/µA"), ("fluke_87v", ("burden", "mA"), "1.8 mV/mA"),
    ("fluke_87v", ("burden", "A"), "0.03 V/A"), ("fluke_87v", ("counts",), "6000 counts"),
    ("fluke_87v", ("ohm_v_oc",), "< 7.3 V"), ("fluke_87v", ("peak",), "250 µs"),
    ("fluke_83v", ("burden", "mA"), "1.8 mV/mA"),
    ("tek_tds2002b", ("R_in",), "1 MΩ ± 2 %"), ("tek_tds2002b", ("C_in",), "20 pF ± 3 pF"),
    ("tek_tds2002b", ("bandwidth",), "60 MHz"), ("tek_tds2002b", ("bw_limit",), "20 MHz"),
    ("tek_tds2002b", ("bandwidth_1x",), "6 MHz with a 1X probe"), ("tek_tds2002b", ("record",), "2500 points"),
    ("tek_tds2002b", ("dc_gain",), "±3 %"), ("tek_tds2002b", ("rise",), "< 5.8 ns"),
    ("tek_p2220", (10, "R"), "10 MΩ"), ("tek_p2220", (10, "C"), "17.0 pF"), ("tek_p2220", (1, "C"), "110 pF"),
    ("tek_p2220", (10, "bandwidth"), "200 MHz"),
    ("agilent_e3610a", ("ranges", "8V"), "0 to 8 V at 0 to 3 A"),
    ("agilent_e3610a", ("ranges", "15V"), "0 to 15 V at 0 to 2 A"),
    ("agilent_e3610a", ("load_reg",), "0.01 % plus 2 mV"),
    ("threeb_1003308", ("ranges", "500V"), "0 to 500 V at up to 50 mA"),
    ("threeb_1003308", ("ranges", "50V"), "0 to 50 V at up to 50 mA"),
    ("threeb_1003308", ("ranges", "8V"), "0 to 8 V at up to 3 A"),
    ("threeb_1003308", ("ranges", "12V"), "0 to 12 V at up to 4 A"),
    ("threeb_1003308", ("load_reg", "500V"), "0.01 % ± 100 mV"), ("threeb_1003308", ("load_reg", "50V"), "0.1 % ± 30 mV"),
    ("threeb_1003308", ("load_reg", "12V"), "0.1 % ± 30 mV"), ("threeb_1003308", ("load_reg", "8V"), "0.1 % ± 30 mV"),
    ("threeb_1003308", ("display", "class"), "class 2.5"), ("threeb_1003308", ("display", "class_in_text"), "class 2 in the"),
    ("threeb_1003308", ("display", "division", "8V"), "20, 2, 0.4 and 0.6 V"),
    ("threeb_1003308", ("ripple", "500V"), "ripple 20 mV"), ("threeb_1003308", ("ripple", "50V"), "ripple 5 mV"),
    ("threeb_1003312", ("ranges", "20V"), "0 to 20 V at 0 to 5 A"), ("threeb_1003312", ("load_reg",), "0.01 % + 5 mV"),
    ("threeb_1003312", ("current_reg",), "0.2 % + 5 mA"), ("threeb_1003312", ("ripple", "20V"), "ripple 1 mV"),
    ("threeb_1003312", ("display", "digits"), "3 digits"),
    ("block_vc_10_1_9", ("eta",), "74.0 %"), ("block_vc_10_1_9", ("P0",), "1.60 W"),
    ("block_vc_10_1_9", ("uk",), "uk 24 %"), ("block_vc_10_1_9", ("noload_factor",), "1.25 times"),
    ("tek_afg1022", ("r_out",), "50 Ω typical"), ("tek_afg1022", ("rise",), "< 12 ns"),
    ("mitutoyo_103_137", ("range",), "range 0 - 25 mm"), ("mitutoyo_103_137", ("graduation",), "graduation 0.01 mm"),
    ("mitutoyo_103_137", ("mpe",), "±2 µm"), ("mitutoyo_103_137", ("force",), "5 - 10 N"),
    ("mitutoyo_103_137", ("flatness",), "flatness 0.6 µm"), ("mitutoyo_103_137", ("parallelism",), "parallelism 2 µm"),
])
def test_every_catalogue_value_is_the_quoted_one(key, path, text):
    e = M.INSTRUMENTS[key]
    assert text in str(e["values"])
    expect = {"10 MΩ": 10e6, "< 100 pF": 100e-12, "100 µV/µA": 100.0, "1.8 mV/mA": 1.8, "0.03 V/A": 0.03,
              "6000 counts": 6000, "< 7.3 V": 7.3, "250 µs": 250e-6, "1 MΩ ± 2 %": 1e6, "20 pF ± 3 pF": 20e-12,
              "60 MHz": 60e6, "20 MHz": 20e6, "6 MHz with a 1X probe": 6e6, "2500 points": 2500, "±3 %": 0.03,
              "< 5.8 ns": 5.8e-9, "17.0 pF": 17.0e-12, "110 pF": 110e-12, "200 MHz": 200e6,
              "0 to 8 V at 0 to 3 A": (8.0, 3.0), "0 to 15 V at 0 to 2 A": (15.0, 2.0),
              "0.01 % plus 2 mV": (1e-4, 2e-3), "74.0 %": 0.74, "1.60 W": 1.60, "uk 24 %": 0.24,
              "1.25 times": 1.25, "50 Ω typical": 50.0, "< 12 ns": 12e-9, "range 0 - 25 mm": (0.0, 25e-3),
              "graduation 0.01 mm": 0.01e-3, "±2 µm": 2e-6, "5 - 10 N": (5.0, 10.0), "flatness 0.6 µm": 0.6e-6,
              "parallelism 2 µm": 2e-6,
              "0 to 500 V at up to 50 mA": (500.0, 0.05), "0.01 % ± 100 mV": (1e-4, 0.1),
              "0 to 50 V at up to 50 mA": (50.0, 0.05), "0 to 8 V at up to 3 A": (8.0, 3.0),
              "0 to 12 V at up to 4 A": (12.0, 4.0), "0.1 % ± 30 mV": (1e-3, 0.03), "class 2.5": 2.5, "class 2 in the": 2.0,
              "20, 2, 0.4 and 0.6 V": 0.4,
              "ripple 20 mV": 20e-3, "ripple 5 mV": 5e-3, "0 to 20 V at 0 to 5 A": (20.0, 5.0),
              "0.01 % + 5 mV": (1e-4, 5e-3), "0.2 % + 5 mA": (2e-3, 5e-3), "ripple 1 mV": 1e-3,
              "3 digits": 3}[text]
    v = e["data"]
    for k in path:
        v = v[k]
    assert v == expect


def test_the_fuse_curves_are_the_quoted_points():
    for key, pts in (("fuse_dmm_b_44_100", ((0.01, "2.296"), (0.1, "1.851"), (1.0, "1.547"), (10.0, "1.387"),
                                            (100.0, "1.266"))),
                     ("fuse_dmm_b_11a", ((0.01, "159.2"), (0.1, "103.3"), (1.0, "70.43"), (10.0, "43.54"),
                                         (100.0, "25.71")))):
        e = M.INSTRUMENTS[key]
        curve = dict(M.FUSE_CURVES[e["curve"]]["points"])
        for t, I in pts:
            assert f"{I} A in" in str(e["values"]) and curve[t] == float(I)
    for c in M.FUSE_CURVES.values():
        t, I = np.array(c["points"]).T
        assert np.all(np.diff(t) > 0) and np.all(np.diff(I) < 0) and I[-1] > c["rated"]


# ---------------------------------------------------------------------------------------------------- the fuses

def test_clearing_time_reproduces_the_curve_and_its_two_limits():
    for key, c in M.FUSE_CURVES.items():
        for t, I in c["points"]:
            _close(M.clearing_time(key, I), t, 1e-12)
            _close(M.clearing_time(key, -I), t, 1e-12)
        t10, I10 = c["points"][0]
        for k in (1.5, 3.0, 10.0):               # adiabatic above the 10 ms point: I²t constant
            _close(M.clearing_time(key, k * I10) * (k * I10) ** 2, I10 ** 2 * t10, 1e-12)
        tend, Iend = c["points"][-1]
        assert M.clearing_time(key, Iend * (1 - 1e-9)) == math.inf
        assert M.clearing_time(key, c["rated"]) == math.inf
        # between two points: log-log interpolation
        (ta, Ia), (tb, Ib) = c["points"][3], c["points"][4]
        Im = math.sqrt(Ia * Ib)
        _close(M.clearing_time(key, Im), math.sqrt(ta * tb), 1e-12)
    # not a constant I²t: the 0.44 A fuse's I²t grows 45 times from 10 ms to 1 s
    i2t = [I * I * t for t, I in M.FUSE_CURVES["dmm_b_44_100"]["points"]]
    assert 0.052 < i2t[0] < 0.053 and 2.39 < i2t[8] < 2.40


def _series(I, terminal="mA", meter=F87, t_end=None):
    """A source V behind R driving the constant current I through an ammeter."""
    r = meter.d["burden"][terminal]
    R = 10.0
    V = I * (R + r)
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.DC(V)), K.Resistor("R", "a", "b", R), *meter.ammeter("AM", "b", "0",
                                                                                             terminal=terminal))
    return c


@pytest.mark.parametrize("I, terminal", [(1.3, "mA"), (1.6, "mA"), (2.0, "mA"), (3.0, "mA"), (25.0, "A"),
                                         (80.0, "A"), (300.0, "A")])
def test_a_constant_current_clears_the_meters_fuse_at_the_printed_time(I, terminal):
    c = _series(I, terminal)
    key = F87.d["fuse"][terminal]
    tc = M.clearing_time(key, I)
    tr = c.transient(1.5 * tc, start="dc", reltol=1e-8)
    ch = tr.run()
    ev = [e for e in ch["events"] if e["kind"] == "blown"]
    assert len(ev) == 1
    _close(ev[0]["t"], tc, 1e-6)
    _close(ch["i"]["AM"][0], I, 1e-12)
    assert abs(ch["i"]["AM"][-1]) < 1e-9 * I          # open afterwards
    assert tr.tellegen < TELL


def test_a_current_below_the_curve_never_clears_and_dc_holds_the_damage():
    c = _series(1.2, "mA")
    tr = c.transient(400.0, start="dc")
    ch = tr.run()
    assert not ch["events"] and abs(ch["i"]["AM"][-1] - 1.2) < 1e-9
    d = c.dc()
    assert d["x"][c.node("AM.d")] == 0.0


@pytest.mark.parametrize("V0, R, C", [(10.0, 2.2, 0.05), (8.0, 2.4, 1.0)])
def test_a_decaying_current_clears_where_the_damage_integral_reaches_one(V0, R, C):
    """A capacitor discharging through R and the ammeter: i = V0/(R + r) e^(−t/τ) until the fuse clears; the clearing
    time from an independent quadrature (scipy's quad and brentq) of ∫ 1/t_c(i(t)) dt = 1."""
    r = F87.d["burden"]["mA"]
    tau = (R + r) * C
    curve = M._Curve("dmm_b_44_100")
    i0 = V0 / (R + r)

    def D(T_):
        brk = [tau * math.log(i0 / I) for _, I in M.FUSE_CURVES["dmm_b_44_100"]["points"] if 0 < I < i0]
        return quad(lambda t: curve.rate(i0 * math.exp(-t / tau))[0], 0.0, T_, points=[b for b in brk if b < T_],
                    epsabs=1e-13, epsrel=1e-12, limit=400)[0] - 1.0

    t_ref = brentq(D, 1e-9, tau * math.log(i0 / curve.I_min) * (1 - 1e-12), xtol=1e-14, rtol=1e-13)
    c = K.Circuit()
    c.add(K.Capacitor("C", "a", "0", C), K.Resistor("R", "a", "b", R),
          *F87.ammeter("AM", "b", "0", terminal="mA"))
    x0 = np.zeros(len(c.unknowns))
    x0[c.node("a")] = V0
    x0[c.node("b")] = V0 * r / (R + r)
    # a first step of 0.1 ms: the solver's q̇ of a farad at 8 V from a 1 µs step would carry a round-off of
    # ~eps·q/h, 1e-9 of the power (Tellegen's floor, not the fuse's)
    tr = c.transient(1.2 * t_ref, start=x0, reltol=1e-9, h0=1e-4)
    ch = tr.run()
    ev = [e for e in ch["events"] if e["kind"] == "blown"]
    assert len(ev) == 1
    _close(ev[0]["t"], t_ref, 1e-5)
    assert tr.tellegen < TELL


# ---------------------------------------------------------------------------------------------------- placements

def test_a_voltmeter_on_a_divider_reads_the_loaded_voltage():
    for R in (1e3, 1e5, 1e6, 1e7):
        c = K.Circuit()
        c.add(K.VSource("V", "a", "0", K.DC(10.0)), K.Resistor("R1", "a", "b", R), K.Resistor("R2", "b", "0", R),
              *F87.voltmeter("VM", "b", "0"))
        d = c.dc()
        p = R * 10e6 / (R + 10e6)
        _close(d["v"]["b"], 10.0 * p / (R + p), 1e-12)
    # 1 MΩ + 1 MΩ: 4.762 V instead of 5 V, as the display shows it
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.DC(10.0)), K.Resistor("R1", "a", "b", 1e6), K.Resistor("R2", "b", "0", 1e6),
          *F87.voltmeter("VM", "b", "0"))
    r = F87.read_dc([0.0, 1.0], [c.dc()["v"]["b"]] * 2, response=False)
    assert r.text == "4.762" and r.err_high == pytest.approx(0.0005 * 4.761904761904762 + 0.001, rel=1e-12)


@pytest.mark.parametrize("terminal", ["uA", "mA", "A"])
def test_an_ammeter_in_series_adds_its_burden(terminal):
    rb = F87.d["burden"][terminal]
    V, R = {"uA": (1.0, 2000.0), "mA": (3.5, 13.46), "A": (3.5, 1.0)}[terminal]
    c = K.Circuit()
    c.add(K.VSource("V", "p", "0", K.DC(V)), *F87.ammeter("AM", "p", "x", terminal=terminal),
          K.Resistor("R", "x", "0", R), *F87.voltmeter("V1", "x", "0", capacitance=False),
          *F87.voltmeter("V2", "p", "0", capacitance=False))
    d = c.dc()
    Rl = R * 10e6 / (R + 10e6)
    I = V / (rb + Rl)
    _close(d["i"]["AM"], I, 1e-12)
    _close(d["v"]["p"] - d["v"]["x"], I * rb, 1e-12)          # the burden voltage
    # the voltmeter across the load and the ammeter reads the source, the one across the load the load
    _close(d["v"]["p"], V, 1e-12)
    _close(d["v"]["x"], V * Rl / (rb + Rl), 1e-12)


def test_the_400_mA_range_on_a_lamp_current_of_0_26_A_shows_its_resolution_and_accuracy():
    r = F87.read_dc([0, 1], [0.2415] * 2, quantity="A", terminal="mA", response=False)
    assert r.range == 0.4 and r.text == "0.2415" and r.err_high == pytest.approx(0.002 * 0.2415 + 2e-4)
    r = F87.read_dc([0, 1], [0.2597] * 2, quantity="A", terminal="A", response=False)
    assert r.range == 6.0 and r.text == "0.260" and r.err_high == pytest.approx(0.002 * 0.2597 + 4e-3)
    r = F83.read_dc([0, 1], [0.2415] * 2, quantity="A", terminal="mA", response=False)
    assert r.err_high == pytest.approx(0.004 * 0.2415 + 2e-4)
    r = F87.read_dc([0, 1], [0.7] * 2, quantity="A", terminal="mA", response=False)
    assert r.text == "OL" and r.shown is None and "overload" in r.flags
    r = F87.read_dc([0, 1], [0.5] * 2, quantity="A", terminal="mA", response=False)
    assert r.text == "0.5000" and "above_rating" in r.flags


def test_a_voltmeter_in_series_passes_almost_nothing():
    c = K.Circuit()
    c.add(K.VSource("V", "p", "0", K.DC(3.5)), *F87.voltmeter("VM", "p", "x", capacitance=False),
          K.Resistor("R", "x", "0", 13.46))
    d = c.dc()
    _close(d["i"]["R"], 3.5 / (10e6 + 13.46), 1e-12)
    _close(d["v"]["p"] - d["v"]["x"], 3.5 * 10e6 / (10e6 + 13.46), 1e-12)


@pytest.mark.parametrize("terminal, limit", [("mA", 3.0), ("mA", 2.0), ("A", 3.0)])
def test_an_ammeter_across_the_load_shorts_it_and_its_fuse_clears(terminal, limit):
    """The supply in constant current at its limit, the current divided by conductances; the mA input's fuse clears
    at the curve's time for its share, the A input's carries it."""
    ps = M.LabSupply("agilent_e3610a", "8V")
    rb, RL = F87.d["burden"][terminal], 13.46
    c = K.Circuit()
    c.add(*ps.elements("PS", "p", "0", v_set=3.5, i_limit=limit),
          K.Switch("S", "p", "q", r_on=1e-3, r_off=math.inf, schedule=[(1e-3, True)]),
          K.Resistor("L", "q", "0", RL), *F87.ammeter("AM", "q", "0", terminal=terminal))
    R_par = rb * RL / (rb + RL)
    r_out = ps.r_out(3.5)
    I_cv = 3.5 / (r_out + 1e-3 + R_par)
    I_tot = min(I_cv, limit)
    I_am = I_tot * RL / (rb + RL)
    tc = M.clearing_time(F87.d["fuse"][terminal], I_am)
    t_end = min(1e-3 + 1.2 * tc, 30.0) if math.isfinite(tc) else 30.0
    tr = c.transient(t_end, start="dc", reltol=1e-8)
    ch = tr.run()
    k = np.searchsorted(ch["t"], 2e-3)
    _close(ch["i"]["AM"][k], I_am, 1e-9)
    _close(ch["i"]["L"][k], I_tot * rb / (rb + RL), 1e-9)
    ev = [e for e in ch["events"] if e["kind"] == "blown"]
    if math.isfinite(tc) and tc < 29.0:
        assert len(ev) == 1
        _close(ev[0]["t"] - 1e-3, tc, 1e-6)
    else:
        assert not ev
    assert tr.tellegen < TELL


def test_the_ohmmeter_drives_its_test_current_and_shows_the_resistance():
    for R, rng, I in ((100.0, 600.0, 1e-3), (0.963, 600.0, 1e-3), (2000.0, 6e3, 100e-6), (40e3, 60e3, 10e-6)):
        c = K.Circuit()
        c.add(*F87.ohmmeter("OM", "p", "0", range=rng), K.Resistor("R", "p", "0", R))
        d = c.dc()
        _close(-d["i"]["OM"], I, 1e-12)
        r = F87.read_ohms(d["v"]["p"], -d["i"]["OM"], range=rng)
        _close(r.value, R, 1e-12)
    assert r.text == "40000" and r.unit == "Ω"                 # the base unit at the range's resolution (10 Ω)
    # the cold lamp's ~0.96 Ω on the 600.0 Ω range: 1.0 Ω ± 0.2 Ω (resolution 0.1 Ω, ±(0.2 % + 2))
    r = F87.read_ohms(0.963e-3, 1e-3, range=600.0)
    assert r.text == "1.0" and r.err_high == pytest.approx(0.002 * 0.963 + 0.2)
    # above the compliance (7.3 V at 1 mA = 7.3 kΩ) the source is the test voltage; the range overflows
    c = K.Circuit()
    c.add(*F87.ohmmeter("OM", "p", "0", range=600.0), K.Resistor("R", "p", "0", 10e3))
    d = c.dc()
    _close(d["v"]["p"], 7.3, 1e-12)
    assert F87.read_ohms(d["v"]["p"], -d["i"]["OM"], range=600.0).text == "OL"


# ---------------------------------------------------------------------------------------------------- conversions

def _pl(t, x):
    return np.asarray(t, float), np.asarray(x, float)


def test_ac_conversions_of_piecewise_linear_waveforms_are_exact():
    A, T_ = 1.7, 0.02
    # square (vertical edges as repeated times), triangle
    t = np.array([0, 0.25, 0.25, 0.75, 0.75, 1.0]) * T_
    sq = np.array([A, A, -A, -A, A, A])
    t2 = np.array([0, 0.25, 0.75, 1.0]) * T_
    tri = np.array([0, A, -A, 0])
    for meter, f_sq, f_tri in ((F87, A, A / math.sqrt(3)), (F83, M.AVG_TO_RMS * A, M.AVG_TO_RMS * A / 2)):
        _close(meter.convert_ac(*_pl(t, sq + 5.0), 0, T_), f_sq, 1e-14)      # ac-coupled: the 5 V offset ignored
        _close(meter.convert_ac(*_pl(t2, tri), 0, T_), f_tri, 1e-14)
    # the average-responding meter reads a square 11.07 % high and a triangle 3.81 % low
    _close(M.AVG_TO_RMS, 1.1107207345395915, 1e-15)
    _close(M.AVG_TO_RMS / 2 * math.sqrt(3), 0.9619123726213980, 1e-15)


def test_ac_conversions_of_a_sine_and_a_half_wave_rectified_sine():
    Vp, f = 12.73, 50.0
    t = np.linspace(0, 1 / f, 200001)
    s = Vp * np.sin(2 * np.pi * f * t)
    for meter in (F87, F83):
        _close(meter.convert_ac(t, s + 3.0, 0, 1 / f), Vp / math.sqrt(2), 1e-9)
    h = np.maximum(s, 0.0)
    m = Vp / math.pi
    th = math.asin(1 / math.pi)
    mean_abs = (2 * Vp * math.cos(th) - m * (math.pi - 2 * th)) / math.pi
    st = M.window_stats(t, h, 0, 1 / f)
    _close(st["mean"], m, 1e-9)
    _close(st["ac_rms"], Vp * math.sqrt(0.25 - 1 / math.pi ** 2), 1e-9)
    _close(st["mean_abs_ac"], mean_abs, 1e-8)
    _close(F87.convert_ac(t, h, 0, 1 / f), Vp * math.sqrt(0.25 - 1 / math.pi ** 2), 1e-9)
    _close(F83.convert_ac(t, h, 0, 1 / f), M.AVG_TO_RMS * mean_abs, 1e-8)


def test_ac_readings_with_ranges_accuracy_and_flags():
    t = np.linspace(0, 0.02, 20001)
    s = 9 * math.sqrt(2) * np.sin(2 * np.pi * 50 * t)
    r = F87.read_ac(t, s, 0, 0.02, frequency=50.0)
    assert r.text == "9.00" and r.range == 60.0 and r.flags == ()
    assert r.err_high == pytest.approx(0.007 * r.value + 0.02, rel=1e-12)
    r = F83.read_ac(t, s, 0, 0.02, frequency=50.0)
    assert r.text == "9.00" and r.err_high == pytest.approx(0.005 * r.value + 0.02, rel=1e-12)
    r = F87.read_ac(t, s, 0, 0.02, frequency=300.0)
    assert r.err_high == pytest.approx(0.010 * r.value + 0.04, rel=1e-12)
    # [error in earlier] (EX4 E-M4) 9 V at 8 kHz was «unspecified» from the unbordered 2005 table: the 60 V range is
    # specified to 20 kHz, ±(2.0 % + 20) (Calibration Manual Supplement, Table 2); beyond 20 kHz nothing is
    r = F87.read_ac(t, s, 0, 0.02, frequency=8000.0)
    assert r.err_high == pytest.approx(0.020 * r.value + 0.20, rel=1e-12) and r.flags == ()
    r = F87.read_ac(t, s, 0, 0.02, frequency=25000.0)
    assert r.err_high is None and "unspecified" in r.flags and "outside_band" in r.flags
    # a square: non-sinusoidal, the typical addition −(2 % Rdg + 2 % full scale) on the low side
    tq = np.array([0, 0.25, 0.25, 0.75, 0.75, 1.0]) * 0.02
    r = F87.read_ac(tq, np.array([2.0, 2, -2, -2, 2, 2]), 0, 0.02, frequency=50.0)
    assert "non_sinusoidal" in r.flags and r.range == 6.0
    assert r.err_low == pytest.approx(r.err_high + 0.02 * 2.0 + 0.02 * 6.0)
    # a narrow pulse train: crest factor above 3 at full scale
    tp = np.array([0, 0.004, 0.004, 0.0042, 0.0042, 0.02])
    r = F87.read_ac(tp, np.array([0, 0, 50.0, 50.0, 0, 0]), 0, 0.02, frequency=50.0, range=6.0)
    assert "crest_factor" in r.flags
    r = F87.read_ac(t, 0.01 * s, 0, 0.02, frequency=50.0, range=6.0)
    assert "below_valid_fraction" in r.flags
    # [error in earlier] (EX3 s32): a constant signal (a supply's DC on the AC function) raised ZeroDivisionError
    # (its ms − mean² left ~1e-8 V of rounding, its mean |x − mean| exactly 0); the ac-coupled reading is 0, below the
    # specification's 3 % of range
    for meter in (F87, F83):
        tc = np.linspace(0, 0.02, 2001)
        r = meter.read_ac(tc, np.full(tc.size, 13.94), 0, 0.02, frequency=50.0)
        assert r.value == 0.0 and r.shown == 0.0 and "non_sinusoidal" not in r.flags
        assert ("below_valid_fraction" in r.flags) == (meter is F87)
        assert M.window_stats(tc, np.full(tc.size, 13.94), 0, 0.02)["ac_rms"] == 0.0
    # the deviations' formula on a large offset: a 1 mV triangle on 10 kV (ms − mean² lost 3 % of it to rounding)
    t2 = np.array([0, 0.25, 0.75, 1.0]) * 0.02
    st = M.window_stats(t2, 1e4 + 1e-3 * np.array([0, 1, -1, 0]), 0, 0.02)
    _close(st["ac_rms"], 1e-3 / math.sqrt(3), 1e-9)
    _close(st["mean"], 1e4, 1e-15)


def test_the_display_response_is_one_pole_reaching_80_percent_in_the_printed_time():
    t = np.array([0.0, 1.0])
    y = np.array([1.0, 1.0])
    r = F87.read_dc(t, y, at=0.1, y0=0.0)
    _close(r.value, 0.8, 1e-12)
    _close(F87.response_tau("ac"), 0.120 / math.log(5), 1e-15)
    assert F87.read_dc(t, y, at=0.0, y0=0.0).value == 0.0


def test_first_order_is_exact_on_ramps_and_agrees_with_an_independent_integration():
    tau = 0.37
    t = np.linspace(0, 2.0, 41)
    s = 3.0
    y = M.first_order(t, s * t, tau, 0.0)
    _close(np.max(np.abs(y - s * (t - tau * (1 - np.exp(-t / tau))))), 0.0, 1e-14, scale=1.0)
    t = np.linspace(0, 2.0, 200001)
    x = np.sin(7 * t) + 0.3 * np.cos(19 * t)
    y = M.first_order(t, x, tau)
    sol = solve_ivp(lambda tt, yy: [(math.sin(7 * tt) + 0.3 * math.cos(19 * tt) - yy[0]) / tau], (0, 2.0), [x[0]],
                    method="DOP853", rtol=1e-12, atol=1e-14, t_eval=t[::1000])
    assert np.max(np.abs(y[::1000] - sol.y[0])) < 1e-8
    # tiny steps relative to τ: no cancellation
    t = np.linspace(0, 1e-6, 11)
    y = M.first_order(t, t, 1.0, 0.0)
    _close(y[-1], 1e-6 + math.expm1(-1e-6), 1e-9, scale=1e-12)


def test_peak_min_max_takes_the_extremes_lasting_250_us():
    t = np.array([0, 0.01, 0.01, 0.011, 0.011, 0.02])
    y = np.array([0, 0, 2.0, 2.0, 0, 0])                        # 1 ms of 2 A
    hi, lo = F87.read_peak(t, y, 0, 0.02, terminal="A")
    _close(hi.value, 2.0, 1e-12)
    assert lo.value == 0.0 and hi.err_high == pytest.approx(100 * 1e-3)
    t = np.array([0, 0.01, 0.01, 0.0101, 0.0101, 0.02])          # 100 µs of 2 A: 0.8 A over 250 µs
    hi, _ = F87.read_peak(t, np.array([0, 0, 2.0, 2.0, 0, 0]), 0, 0.02, terminal="A")
    _close(hi.value, 0.8, 1e-12)
    with pytest.raises(ValueError) as e:
        F83.read_peak(t, y, 0, 0.02)
    assert code_of(e.value) == "instrument.bad_setting"


# ---------------------------------------------------------------------------------------------------- oscilloscope

@pytest.mark.parametrize("att", [1, 10])
def test_a_probe_on_an_rc_circuit_changes_the_final_value_and_the_time_constant(att):
    """The design's RC bench (§3.3 part 2): R = 1 MΩ, C = 0.1 µF, a step of 1 V; with the probe (R_p ∥ C_p) the
    capacitor's voltage tends to V R_p/(R + R_p) with τ = (R ∥ R_p)(C + C_p) (Thevenin)."""
    sc = M.Oscilloscope()
    R, C = 1e6, 0.1e-6
    Rp, Cp = sc.p[att]["R"], sc.p[att]["C"]
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.Step(1e-3, 0.0, 1.0)), K.Resistor("R", "a", "b", R), K.Capacitor("C", "b", "0", C),
          *sc.probe("P", "b", "0", attenuation=att))
    tp = 1e-3 + np.linspace(0, 0.5, 501)
    tr = c.transient(tp[-1], t_points=np.concatenate(([0.0], tp)), reltol=1e-9, vabstol=1e-12)
    ch = tr.run()
    k = ch["t"] >= 1e-3
    tt = ch["t"][k] - 1e-3
    vinf = Rp / (R + Rp)
    tau = (R * Rp / (R + Rp)) * (C + Cp)
    ref = vinf * (1 - np.exp(-tt / tau))
    assert np.max(np.abs(ch["v"]["b"][k] - ref)) < 1e-6
    assert tr.tellegen < TELL
    tr_ = sc.trace(ch["t"], ch["v"]["b"], attenuation=att)
    assert np.max(np.abs(tr_["v"][k] - ch["v"]["b"][k])) < 1e-6   # the bandwidth does not matter at ms
    # the design's numbers: half the final value and half τ at 1X; 10/11 at 10X
    _close(vinf, {1: 0.5, 10: 10 / 11}[att], 1e-15)
    _close(tau / (R * C), {1: 0.5 * (1 + 110e-12 / 0.1e-6), 10: (10 / 11) * (1 + 17e-12 / 0.1e-6)}[att], 1e-12)


def test_the_bandwidth_rise_time_sample_rate_setting_and_coupling():
    sc = M.Oscilloscope()
    assert sc.bandwidth(10) == 60e6 and sc.bandwidth(0) == 60e6 and sc.bandwidth(1) == 6e6
    assert sc.bandwidth(10, bw_limit=True) == 20e6 and sc.bandwidth(1, bw_limit=True) == 6e6
    # the 10 %–90 % rise of a step through one pole at 60 MHz: ln 9/(2π·60 MHz) = 5.83 ns (printed: < 5.8 ns)
    t = np.concatenate(([0.0, 1e-9], 1e-9 + np.linspace(0, 50e-9, 50001)))
    v = np.concatenate(([0.0, 0.0], np.ones(50001)))
    v[2] = 0.0
    t[2] = 1e-9
    t = np.insert(t, 3, 1e-9)
    v = np.insert(v, 3, 1.0)
    out = sc.trace(t, v, attenuation=10)
    y = out["v"]
    t10 = np.interp(0.1, y[3:], t[3:]) - 1e-9
    t90 = np.interp(0.9, y[3:], t[3:]) - 1e-9
    _close(t90 - t10, math.log(9) / (2 * math.pi * 60e6), 1e-6)
    assert abs((t90 - t10) / 5.8e-9 - 1) < 0.006
    # the sample-rate table (User Manual, «Time base … Samples per second»)
    for s_div, fs in ((10e-3, 25e3), (100e-3, 2.5e3), (1e-6, 250e6), (500e-9, 500e6), (250e-9, 1e9), (2.5, 100.0)):
        _close(sc.sample_rate(s_div), fs, 1e-12)
    # the probe setting: a 10X probe with the scope set to 1X shows a tenth
    t = np.linspace(0, 1e-3, 1001)
    v = np.full_like(t, 5.0)
    out = sc.trace(t, v, attenuation=10, setting=1, s_div=10e-6)
    _close(out["v"][-1], 0.5, 1e-12)
    assert out["t"].size == 2500 and out["sample_rate"] == 25e6
    # AC coupling: a DC level decays with the coupling's time constant (≤ 1 Hz with the 10X probe: the bound)
    t = np.concatenate(([0.0], np.linspace(1e-4, 1.0, 10000)))
    v = np.concatenate(([0.0], np.full(10000, 2.0)))
    t = np.insert(t, 1, 1e-4)
    v = np.insert(v, 1, 0.0)
    out = sc.trace(t, v, attenuation=10, coupling="ac")
    tau = 1 / (2 * math.pi * 1.0)
    _close(out["v"][-1], 2.0 * math.exp(-(1.0 - 1e-4) / tau), 1e-7, scale=2.0)
    # the bandwidth's pole and the coupling's in cascade against an independent integration of the two equations
    fl = 1e6
    t = np.linspace(0, 3e-6, 30001)
    x = 1.5 + np.sin(2 * np.pi * 0.5e6 * t) + 0.2 * np.sin(2 * np.pi * 7e6 * t)
    out = sc.trace(t, x, attenuation=10, coupling="ac", f_low=fl)
    tb, th = 1 / (2 * np.pi * 60e6), 1 / (2 * np.pi * fl)

    def xf(tt):
        return 1.5 + math.sin(2 * math.pi * 0.5e6 * tt) + 0.2 * math.sin(2 * math.pi * 7e6 * tt)

    sol = solve_ivp(lambda tt, y: [(xf(tt) - y[0]) / tb, (y[0] - y[1]) / th], (0, 3e-6), [x[0], x[0]],
                    method="DOP853", rtol=1e-11, atol=1e-13, t_eval=t[::1000], max_step=2e-10)
    # the piecewise-linear input's own error (samples every 0.1 ns, 7 MHz): below 1e-6 of the amplitude
    assert np.max(np.abs(out["v"][::1000] - (sol.y[0] - sol.y[1]))) < 1e-6


# ---------------------------------------------------------------------------------------------------- sources

def test_the_supply_output_resistance_current_limit_and_ranges():
    ps = M.LabSupply("agilent_e3610a", "8V")
    _close(ps.r_out(3.5), (1e-4 * 3.5 + 2e-3) / 3.0, 1e-15)
    c = K.Circuit()
    c.add(*ps.elements("PS", "p", "0", v_set=3.5, i_limit=0.2), K.Resistor("R", "p", "0", 13.46))
    d = c.dc()
    _close(d["i"]["R"], 0.2, 1e-12)                       # constant current
    c = K.Circuit()
    c.add(*ps.elements("PS", "p", "0", v_set=3.5, i_limit=1.0), K.Resistor("R", "p", "0", 13.46))
    _close(c.dc()["v"]["p"], 3.5 * 13.46 / (13.46 + ps.r_out(3.5)), 1e-12)
    ps.elements("PS", "p", "0", v_set=8.4, i_limit=3.15)  # 5 % above the rating is allowed
    for kw in ({"v_set": 8.5, "i_limit": 1.0}, {"v_set": 3.0, "i_limit": 3.2}, {"v_set": 3.0, "i_limit": 0.0}):
        with pytest.raises(ValueError) as e:
            ps.elements("PS", "p", "0", **kw)
        assert code_of(e.value) == "instrument.bad_setting"
    assert M.LabSupply(range="15V").I_max == 2.0


def test_the_school_transformer_reproduces_its_rated_point_and_short_circuit_voltage():
    e = M.transformer_equivalent()
    V, I = 9.0, 10.0 / 9.0
    _close(e["R_k"], (10 / 0.74 - 10 - 1.60) / I ** 2, 1e-14)
    _close(abs(complex(V + I * e["R_k"], I * e["X_k"])), e["V20"], 1e-14)        # the rated point
    _close(e["Z_k"] * I / e["V20"], 0.24, 1e-14)                                  # u_k
    assert abs(e["noload_factor"] / 1.25 - 1) < 0.035                            # the sheet's «app. × 1.25»
    # in the circuit: the periodic steady state on the rated resistive load gives 9 V rms (a second method)
    c = K.Circuit()
    c.add(*M.school_ac_supply("AC", "a", "0"), K.Resistor("RL", "a", "0", V / I))
    # (L_k/(R_k + R_L) = 0.58 ms: after 5 periods the start has decayed by e^(−170))
    tr = c.transient(0.1, start="zero", t_points=np.linspace(0.08, 0.1, 4001), reltol=1e-9)
    ch = tr.run()
    k = ch["t"] >= 0.08 - 1e-15
    st = M.window_stats(ch["t"][k], ch["v"]["a"][k], 0.08, 0.1)
    _close(st["rms"], 9.0, 1e-6)
    assert tr.tellegen < TELL
    _close(e["V20"], 10.90157574351306, 1e-12)
    _close(e["L_k"], 0.005642683339089031, 1e-12)


def test_the_school_transformer_t_network_keeps_its_thevenin_and_damps_the_rectifier_ringing():
    """EX3 E-D2: the T-network (core loss R_fe = V₂₀²/P₀ = 74.28 Ω at the midpoint, the series impedance halved,
    a typical winding capacitance 550 pF after Hagerman 1994) has at 50 Hz the Thevenin equivalent of the data sheet's
    (V₂₀ behind R_k + jX_k, to 1e-12), and the ringing of the leakage inductance with the winding and a 1N4007's
    junction capacitance after the diode's recovery: 126 kHz with Q ≈ 30 (the eigenvalues of the network with the
    source shorted), where the former EMF behind R_k, L_k gave 0.61 MHz with Q ≈ 1.4·10⁴ and a half-wave rectifier
    on it did not get past its first turn-off. A rectifier on the supply (1N4007, 470 µF, 1 kΩ) now runs a period."""
    t = M.transformer_t_equivalent()
    e = M.transformer_equivalent()
    _close(t["R_fe"], e["V20"] ** 2 / 1.60, 1e-14)
    _close(abs(t["Z_th"] - complex(e["R_k"], e["X_k"])), 0.0, 1e-12, scale=abs(complex(e["R_k"], e["X_k"])))
    Z = complex(t["R_half"], 2 * math.pi * 50.0 * t["L_half"])
    oc = complex(t["E_rms"] * math.cos(math.radians(t["E_phase_deg"])),
                 t["E_rms"] * math.sin(math.radians(t["E_phase_deg"]))) * t["R_fe"] / (Z + t["R_fe"])
    _close(abs(oc), e["V20"], 1e-12)
    assert abs(math.atan2(oc.imag, oc.real)) < 1e-12
    from lfphys.theories.models import circuit_devices as CD
    C = t["C_w"] + CD.Diode().junction_capacitance(-7.0)
    R, L, Rfe = t["R_half"], t["L_half"], t["R_fe"]
    A = np.array([[-(R + Rfe) / L, Rfe / L, 0.0], [Rfe / L, -(R + Rfe) / L, -1.0 / L], [0.0, 1.0 / C, 0.0]])
    lam = [x for x in np.linalg.eigvals(A) if x.imag > 0][0]
    f_ring, q_ring = lam.imag / (2 * math.pi), abs(lam) / (-2 * lam.real)
    assert 1.1e5 < f_ring < 1.4e5 and 20.0 < q_ring < 40.0
    c = K.Circuit()
    c.add(*M.school_ac_supply("AC", "a", "0"), CD.as_element(CD.Diode(), "D", "a", "k"),
          K.Capacitor("C", "k", "0", 470e-6, esr=1e-3), K.Resistor("RL", "k", "0", 1e3))
    tr = c.transient(0.02, start="zero", reltol=1e-6, hmin=1e-12)
    ch = tr.run()
    assert ch["t"][-1] == pytest.approx(0.02, abs=1e-15) and tr.stats["steps"] < 40000 and tr.tellegen < TELL


def test_the_ld_726890_supply_and_its_assumed_regulation():
    """AB3 E-MAG-B: 1 to 32 V, 20 A as printed, 5 A from the front sockets; not printed and said so: 50 mV of regulation from 10 to 100 % of the load
    (Manson's), 2.78 mΩ, i.e. 27.94 V at 20 A from 28 V, 0.1 A in constant current, the displays' ±(0.2 % + 3 counts); the limit holds a coil of
    0.1 Ω at 10 A; below 1 V, above 32 V and above 20 A refused. Another supply's regulation counts over its whole range."""
    row = M.INSTRUMENTS["ld_726890"]
    ps = M.LabSupply("ld_726890", "32V")
    assert (ps.V_max, ps.I_max) == (32.0, 20.0) and "1 to 32 V at 0 to 20 A" in str(row["values"])
    assert row["data"]["load_reg_assumed"] and "assumed" in str(row["values"]) and row["data"]["V_min"] == 1.0
    d = row["data"]
    assert (d["I_front"], d["load_span"], d["I_reg_assumed"], d["display"]["error_assumed"]) == (5.0, 0.9, 0.1, (0.002, 3))
    assert "at most 5 A from the front sockets, 20 A from the rear ones" in str(row["values"]) and "100 mA" in str(row["values"])
    _close(ps.r_out(28.0), 0.050 / 18.0, 1e-12)
    other = M.LabSupply("agilent_e3610a", "8V")
    a, b = other.d["load_reg"]
    assert "load_span" not in other.d and other.r_out(5.0) == (a * 5.0 + b) / other.I_max
    c = K.Circuit()
    c.add(*ps.elements("PS", "p", "0", v_set=28.0, i_limit=20.0), K.Resistor("R", "p", "0", 27.95 / 19.99))
    _close(c.dc()["v"]["p"], 28.0 - 0.050 / 18.0 * c.dc()["i"]["R"], 1e-9)
    assert c.dc()["v"]["p"] == pytest.approx(27.944, abs=1e-3)
    c = K.Circuit()
    c.add(*ps.elements("PS", "p", "0", v_set=5.0, i_limit=10.0), K.Resistor("R", "p", "0", 0.1))
    _close(c.dc()["i"]["R"], 10.0, 1e-9)
    for v, i in ((0.5, 1.0), (32.1, 1.0), (5.0, 20.1)):
        with pytest.raises(ValueError) as e:
            ps.elements("PS", "p", "0", v_set=v, i_limit=i)
        assert code_of(e.value) == "instrument.bad_setting"
    M.LabSupply("agilent_e3610a", "8V").elements("PS", "p", "0", v_set=0.0, i_limit=1.0)     # no lower limit there
    assert M.return_kind("ld_726890") == "floating"
    # its own displays: three digits, so 0.1 A from 10 A on; the assumed ±(0.2 % + 3 counts)
    d = ps.display(20.0, "A")
    assert d == {"shown": 20.0, "step": 0.1, "error": pytest.approx(0.34, rel=1e-12)}
    assert ps.display(-12.34, "A") == {"shown": -12.3, "step": 0.1, "error": pytest.approx(0.002 * 12.34 + 0.3, rel=1e-12)}
    assert ps.display(0.0)["error"] == pytest.approx(0.3, rel=1e-12)


def test_the_generator_doubles_its_emf_for_a_50_ohm_setting_and_its_50_ohms_change_tau():
    g = M.FunctionGenerator()
    assert g.emf_factor(50.0) == 2.0 and g.emf_factor("highz") == 1.0
    _close(g.emf_factor(10e3), 10050 / 10e3, 1e-15)
    R, C = 10e3, 0.1e-6
    c = K.Circuit()
    c.add(*g.elements("G", "a", "0", waveform=K.Step(1e-4, 0.0, 1.0), load_setting=50.0),
          K.Resistor("R", "a", "b", R), K.Capacitor("C", "b", "0", C))
    tp = 1e-4 + np.linspace(0, 5e-3, 501)
    tr = c.transient(tp[-1], t_points=np.concatenate(([0.0], tp)), reltol=1e-9, vabstol=1e-12)
    ch = tr.run()
    k = ch["t"] >= 1e-4
    tau = (R + 50.0) * C                                    # 0.5 % longer than RC
    assert np.max(np.abs(ch["v"]["b"][k] - 2.0 * (1 - np.exp(-(ch["t"][k] - 1e-4) / tau)))) < 2e-6
    assert tr.tellegen < TELL
    with pytest.raises(ValueError) as e:
        g.emf_factor(0.5)
    assert code_of(e.value) == "instrument.bad_setting"


# ---------------------------------------------------------------------------------------------------- EX4 E-M4

# every cell of the 87V's AC volts table, Fluke 80 Series V Calibration Manual Supplement (PN 2102915, Issue 4, 11/08),
# Change #3 «replace Table 2» (each cell bordered): (range, a frequency inside the cell, (% of reading, counts) or None)
ACV87 = [(0.6, 50.0, (0.7, 4)), (6.0, 50.0, (0.7, 2)), (60.0, 50.0, (0.7, 2)), (600.0, 50.0, (0.7, 2)),
         (1000.0, 50.0, (0.7, 2)),
         (0.6, 100.0, (1.0, 4)), (6.0, 300.0, (1.0, 4)), (60.0, 800.0, (1.0, 4)), (600.0, 35.0, (1.0, 4)),
         (1000.0, 900.0, (1.0, 4)),
         (0.6, 3000.0, (2.0, 4)), (6.0, 4000.0, (2.0, 4)), (60.0, 3000.0, (2.0, 4)), (600.0, 2000.0, (2.0, 4)),
         (600.0, 3000.0, None), (1000.0, 2000.0, None),
         (0.6, 10000.0, (2.0, 20)), (6.0, 15000.0, (2.0, 20)), (60.0, 19000.0, (2.0, 20)), (600.0, 10000.0, None),
         (1000.0, 10000.0, None),
         (6.0, 25.0, None), (6.0, 25000.0, None)]


def _sine(rms, f=50.0, n=4001):
    t = np.linspace(0.0, 1.0 / f, n)
    return t, rms * math.sqrt(2.0) * np.sin(2.0 * np.pi * f * t)


@pytest.mark.parametrize("rng, f, spec", ACV87)
def test_the_87v_ac_volts_accuracy_is_the_calibration_supplements_table(rng, f, spec):
    """A sine at half the range (above the 10 % footnote, inside 3–100 %) read with the range fixed: the error is
    ±(% of reading + counts) of the cell, or none and «no specified accuracy» where the table says «unspecified» or has
    no band."""
    t, y = _sine(0.5 * rng)
    r = F87.read_ac(t, y, 0.0, t[-1], frequency=f, range=rng)
    if spec is None:
        assert r.err_high is None and r.err_low is None and {"unspecified", "outside_band"} <= set(r.flags)
        n = F87.note(r, frequency=f)
        assert n is not None and n.msgid.startswith("no specified accuracy") and n.args["f"] == f
    else:
        assert r.err_high == pytest.approx(spec[0] / 100.0 * r.value + spec[1] * r.resolution, rel=1e-12)
        assert r.flags == () and F87.note(r, frequency=f) is None


def test_the_ten_percent_footnote_stands_on_the_5_to_20_khz_band_only():
    """«[1] Below 10 % of range, add 12 counts.» (on the 5 - 20 kHz¹ column); [error in earlier] 6 counts were added at
    every frequency."""
    t, y = _sine(0.3)                                     # 5 % of the 6 V range
    for f, (pct, cnt) in ((50.0, (0.7, 2)), (300.0, (1.0, 4)), (3000.0, (2.0, 4)), (10000.0, (2.0, 32))):
        r = F87.read_ac(t, y, 0.0, t[-1], frequency=f, range=6.0)
        assert r.err_high == pytest.approx(pct / 100.0 * r.value + cnt * 1e-3, rel=1e-12), f
    t, y = _sine(0.7)                                     # 11.7 % of the 6 V range: no addition at 10 kHz
    r = F87.read_ac(t, y, 0.0, t[-1], frequency=10000.0, range=6.0)
    assert r.err_high == pytest.approx(0.02 * r.value + 20 * 1e-3, rel=1e-12)


def test_below_3_percent_the_87v_has_no_specified_accuracy_and_the_83v_adds_its_counts():
    t, y = _sine(0.12)                                    # 2 % of the 6 V range, 120 counts
    r = F87.read_ac(t, y, 0.0, t[-1], frequency=50.0, range=6.0)
    assert r.err_high is None and {"below_valid_fraction", "unspecified"} <= set(r.flags)
    n = F87.note(r, frequency=50.0)
    assert n.msgid.startswith("no specified accuracy: the reading is below") and n.args["p"] == pytest.approx(3.0)
    r83 = F83.read_ac(t, y, 0.0, t[-1], frequency=50.0, range=6.0)    # «Below a reading of 200 counts, add 10 counts»
    assert r83.err_high == pytest.approx(0.005 * r83.value + 12 * 1e-3, rel=1e-12)
    assert "unspecified" not in r83.flags and F83.note(r83) is None
    # AC amperes on the 87V below 3 % of the 400 mA range, and outside 45 Hz to 2 kHz
    t, y = _sine(0.008)
    r = F87.read_ac(t, y, 0.0, t[-1], quantity="A", frequency=50.0, range=0.4)
    assert r.err_high is None and "below_valid_fraction" in r.flags
    t, y = _sine(0.2)
    r = F87.read_ac(t, y, 0.0, t[-1], quantity="A", frequency=3000.0, range=0.4)
    assert r.err_high is None and "outside_band" in r.flags
    n = F87.note(r, frequency=3000.0)
    assert (n.args["lo"], n.args["hi"]) == (45.0, 2000.0)
    assert F87.note(r).msgid.startswith("no specified accuracy: the frequency lies outside")


@pytest.mark.parametrize("rng, frac", [(600e-6, 0.03), (6000e-6, 0.03), (0.06, 0.03), (0.4, 0.05), (6.0, 0.03),
                                       (10.0, 0.15)])
def test_the_87v_ac_amperes_are_valid_from_their_ranges_fraction(rng, frac):
    """Review R-E4a M1: the Users Manual's footnote 2 (typed here from the manual, 80 Series V Users Manual, May 2004,
    the AC current table): «valid from 3 % to 100 % of range, except 400 mA range (5 % to 100 % of range) and 10 A range
    (15 % to 100 % or range)». A sine at 0.8 and at 1.2 times the range's limit: no accuracy below, the table's above.
    Before the fix 0.4 A at 4 % read ±0.36 mA and 10 A at 10 % ±0.03 A with no flag: this test failed."""
    assert F87.valid_fraction("A", rng) == frac and F87.valid_fraction("V", 6.0) == 0.03
    assert F83.valid_fraction("A", rng) is None
    term = "uA" if rng < 0.01 else ("mA" if rng < 1.0 else "A")
    for k, specified in ((0.8, False), (1.2, True)):
        t, y = _sine(k * frac * rng)
        r = F87.read_ac(t, y, 0.0, t[-1], quantity="A", terminal=term, frequency=50.0, range=rng)
        assert r.range == rng
        if specified:
            assert r.err_high == pytest.approx(0.01 * r.value + 2 * r.resolution, rel=1e-12) and r.flags == ()
        else:
            assert r.err_high is None and {"below_valid_fraction", "unspecified"} <= set(r.flags)
            assert F87.note(r).args["p"] == pytest.approx(100.0 * frac)


def test_an_ac_reading_needs_the_signals_frequency():
    """Review R-E4a M3: the frequency is the signal's, not the window's: five 50 Hz periods read at 50 Hz are specified;
    without a frequency the reading is refused (before: 1/(t1 − t0) = 10 Hz made it «no specified accuracy»)."""
    t = np.linspace(0.0, 0.1, 50001)
    y = 9 * math.sqrt(2) * np.sin(2 * np.pi * 50 * t)
    r = F87.read_ac(t, y, 0.0, 0.1, frequency=50.0)
    assert r.flags == () and r.err_high == pytest.approx(0.007 * r.value + 0.02, rel=1e-12)
    for f in (None, 0.0, -50.0):
        with pytest.raises(ValueError) as e:
            F87.read_ac(t, y, 0.0, 0.1, frequency=f)
        assert code_of(e.value) == "instrument.bad_setting"
    with pytest.raises(TypeError):
        F87.read_ac(t, y, 0.0, 0.1)                       # pylint: disable=missing-kwoa


def test_the_specified_spans_of_the_ac_ranges():
    assert F87.ac_span("V", 0.6) == (30.0, 20000.0) and F87.ac_span("V", 60.0) == (30.0, 20000.0)
    assert F87.ac_span("V", 600.0) == (30.0, 2500.0) and F87.ac_span("V", 1000.0) == (30.0, 1000.0)
    assert F83.ac_span("V", 60.0) == (30.0, 5000.0) and F83.ac_span("V", 600.0) == (30.0, 2500.0)
    assert F83.ac_span("V", 1000.0) == (30.0, 1000.0) and F87.ac_span("A", 0.4) == (45.0, 2000.0)


# --- the meters as parts

def test_a_meter_part_puts_the_multimeters_own_elements_and_reads_like_it():
    am = M.MeterPart(F87, "AM", "x", "y", role="ammeter", terminal="mA")
    (e,) = am.elements()
    (e0,) = F87.ammeter("AM", "x", "y", terminal="mA")
    assert type(e) is type(e0) and e.nodes == e0.nodes and e.r == e0.r == 1.8 and e.curve_key == "dmm_b_44_100"
    assert am.r == 1.8 and am.quantity == "A" and M.MeterPart(F87, "A2", "x", "y", role="ammeter", terminal="A").r == 0.03
    vm = M.MeterPart(F87, "VM", "x", "y", role="voltmeter")
    assert [type(x) for x in vm.elements()] == [K.Resistor] and vm.r == 10e6 and vm.quantity == "V"
    vc = M.MeterPart(F87, "VM", "x", "y", role="voltmeter", capacitance=True)
    assert [type(x) for x in vc.elements()] == [K.Resistor, K.Capacitor] and vc.elements()[1].C == 100e-12
    for y in (0.2415, 0.7, -0.05):
        assert am.reading(y) == F87.read_dc([0.0, 1.0], [y, y], quantity="A", terminal="mA", response=False)
    assert vm.reading(4.7619) == F87.read_dc([0.0, 1.0], [4.7619] * 2, quantity="V", response=False)


def test_chain_nodes_and_meters_in_series_reproduce_the_burdens_closed_form():
    assert M.chain_nodes("s2", "a", 0) == ["a"] and M.chain_nodes("s2", "a", 1) == ["s2", "a"]
    assert M.chain_nodes("s2", "a", 3) == ["s2", "c1", "c2", "a"]
    U, R, ro = 3.5, 13.46, 0.01
    for terminal in ("mA", "A"):
        parts, nodes = M.in_series(F87, [("AM", "ammeter", {"terminal": terminal})], "s", "a")
        assert nodes == ["s", "a"] and parts[0].a == "s" and parts[0].b == "a"
        vm = M.MeterPart(F87, "VM", "a", "0", role="voltmeter")
        c = K.Circuit()
        c.add(K.VSource("V", "s", "0", K.DC(U), r_out=ro), *parts[0].elements(), K.Resistor("R", "a", "0", R),
              *vm.elements())
        d = c.dc()
        Rl = R * 10e6 / (R + 10e6)
        I = U / (ro + parts[0].r + Rl)
        _close(float(parts[0].signal(d["v"], d["i"])), I, 1e-12)
        _close(float(vm.signal(d["v"], d["i"])), I * Rl, 1e-12)
    # a voltmeter and an ammeter both in series (s26's «voltmeter in series»): 0.35 µA through 10 MΩ
    parts, nodes = M.in_series(F87, [("VM", "voltmeter", {}), ("AM", "ammeter", {"terminal": "A"})], "s", "a")
    assert nodes == ["s", "c1", "a"]
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", K.DC(U)), *[x for p in parts for x in p.elements()], K.Resistor("R", "a", "0", R))
    d = c.dc()
    I = U / (10e6 + 0.03 + R)
    _close(float(parts[1].signal(d["v"], d["i"])), I, 1e-12)
    _close(float(parts[0].signal(d["v"], d["i"])), I * 10e6, 1e-12)


def test_the_display_through_chunks_is_the_display_of_the_whole_run_to_the_last_bit():
    rng = np.random.default_rng(7)
    t = np.cumsum(rng.uniform(1e-4, 3e-2, 400))
    x = np.sin(9.0 * t) + 0.2 * rng.standard_normal(t.size)
    tau = F87.response_tau("dc")
    whole = M.first_order(t, x, tau)
    for cuts in ([1, 2, 3], [57, 58, 200, 399], list(range(1, 400, 13))):
        d = M.Display(tau)
        out = [d.push(t[a:b], x[a:b]) for a, b in zip([0] + cuts, cuts + [t.size])]
        np.testing.assert_array_equal(np.concatenate(out), whole)
        np.testing.assert_array_equal(d.y, whole)
    assert M.Display(tau).push([], []).size == 0


def test_the_display_of_a_streamed_transient_follows_the_voltage_it_measures():
    """A voltmeter on a charging RC (the run delivered by ``Transient.advance`` in chunks): its display is one pole
    behind the capacitor's voltage, u(t) = U(1 − (τ e^(−t/τ) − τ_m e^(−t/τ_m))/(τ − τ_m)) (closed form)."""
    R, C, U = 1e5, 2e-6, 5.0
    vm = M.MeterPart(F87, "VM", "b", "0", role="voltmeter")
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.Step(0.0, 0.0, U)), K.Resistor("R", "a", "b", R), K.Capacitor("C", "b", "0", C),
          *vm.elements())
    tp = np.linspace(0.0, 1.0, 2001)
    tr = c.transient(1.0, t_points=tp, reltol=1e-10, vabstol=1e-13)
    disp = M.Display(F87.response_tau("dc"))
    ts = []
    for t_to in (0.013, 0.2, 0.2005, 0.61, 1.0):
        ch = tr.advance(t_to)
        disp.push(ch["t"], vm.signal(ch["v"], ch["i"]))
        ts.append(np.asarray(ch["t"]))
    ts = np.concatenate(ts)
    Rp = R * 10e6 / (R + 10e6)
    Uinf, tau, tm = U * 10e6 / (R + 10e6), Rp * C, F87.response_tau("dc")
    k = ts > 0
    u = Uinf * (1.0 - (tau * np.exp(-ts[k] / tau) - tm * np.exp(-ts[k] / tm)) / (tau - tm))
    assert np.max(np.abs(disp.y[k] - u)) < 2e-6 * U          # the linear display of the sampled run, exact on segments


# --- the earth

def test_the_returns_of_the_instruments_are_their_documents():
    assert M.return_kind("tek_afg1022") == "earth" and M.return_kind("tek_tds2002b") == "earth"
    for k in ("agilent_e3610a", "fluke_87v", "fluke_83v", "block_vc_10_1_9", "threeb_1003308", "threeb_1003312"):
        assert M.return_kind(k) == "floating"
        assert M.INSTRUMENTS[k]["data"]["return"] == "floating"
    assert "No floating ground, signal ground connected to chassis ground" in M.RETURNS["tek_afg1022"][1]
    assert "Connect the probe reference lead to earth ground only." in M.RETURNS["tek_tds2002b"][1]
    assert M.earth_bonds("PE", {"agilent_e3610a": "x", "fluke_87v": "y"}, r=0.1) == []
    two = M.earth_bonds("PE", [("tek_tds2002b", "n"), ("tek_tds2002b", "m"), ("fluke_87v", "x")], r={"tek_tds2002b": 0.2},
                        inductance=1e-6)
    assert [(e.name, e.nodes, type(e), e.dcr, e.L) for e in two] == [
        ("PE.0.tek_tds2002b", ("n", "pe"), K.Inductor, 0.2, 1e-6), ("PE.1.tek_tds2002b", ("m", "pe"), K.Inductor, 0.2, 1e-6)]


def test_a_probe_reference_away_from_the_generators_return_shorts_the_part_between_through_the_earth():
    """DC: the generator (50 Ω, its return at node 0) → R1 → R2 → R3 → 0, CH2's tip on the R1–R2 node, its reference
    clip on the R2–R3 node: R3 is in parallel with the two earth paths (closed form); the clip at 0 changes nothing."""
    E, R1, R2, R3, re = 2.0, 10.0, 47.0, 9.5, 0.05
    scope, gen = M.Oscilloscope(), M.FunctionGenerator()
    Rp = 10e6

    def run(ref):
        c = K.Circuit()
        c.add(*gen.elements("G", "g", "0", waveform=K.DC(E), load_setting="highz"), K.Resistor("R1", "g", "m", R1),
              K.Resistor("R2", "m", "n", R2), K.Resistor("R3", "n", "0", R3), *scope.probe("P2", "m", ref),
              *M.earth_bonds("PE", {"tek_afg1022": "0", "tek_tds2002b": ref}, r=re))
        return c.dc()

    par = lambda a, b: a * b / (a + b)
    d = run("n")
    I = E / (50.0 + R1 + par(R2, Rp) + par(R3, 2 * re))
    _close(d["v"]["n"], I * par(R3, 2 * re), 1e-11)
    _close(d["v"]["m"], I * (par(R3, 2 * re) + par(R2, Rp)), 1e-11)
    _close(d["i"]["PE.tek_tds2002b"], d["v"]["n"] / (2 * re), 1e-9)   # node n to the earth, the earth to 0
    assert d["v"]["n"] < 0.02 * E * R3 / (50.0 + R1 + R2 + R3)        # R3 all but shorted: 1.1 % of its voltage
    d0 = run("0")                                                       # the clip at the generator's return
    vm = E * par(R2 + R3, Rp) / (50.0 + R1 + par(R2 + R3, Rp))
    _close(d0["v"]["n"], vm * R3 / (R2 + R3), 1e-11)
    assert abs(d0["i"]["PE.tek_tds2002b"]) < 1e-15


@pytest.mark.parametrize("f", [200.0, 838.8, 3000.0])
def test_the_earth_loop_in_a_series_rlc_against_its_phasor_closed_form(f):
    """S46's way 5: the generator → 10 Ω → the coil (36 mH, 9.5 Ω) → 1 µF → the generator's return, CH2's reference clip
    at the coil's far end: the capacitor is in parallel with the two earth paths (each 0.05 Ω and 1 µH), the probe
    (10 MΩ ∥ 17 pF) across the coil; the AC solution against the phasor closed form."""
    R, L, Rl, C, re, le = 10.0, 36e-3, 9.5, 1e-6, 0.05, 1e-6
    pr = M.INSTRUMENTS["tek_p2220"]["data"][10]
    c = K.Circuit()
    c.add(K.VSource("G", "g", "0", 0.0, r_out=M.INSTRUMENTS["tek_afg1022"]["data"]["r_out"], ac=1.0),
          K.Resistor("R", "g", "m", R), K.Inductor("L", "m", "n", L, dcr=Rl), K.Capacitor("C", "n", "0", C),
          *M.Oscilloscope().probe("P2", "m", "n"),
          *M.earth_bonds("PE", {"tek_afg1022": "0", "tek_tds2002b": "n"}, r=re, inductance=le))
    a = c.ac([f])
    w = 2 * math.pi * f
    par = lambda x, y: x * y / (x + y)
    Zmn = par(Rl + 1j * w * L, par(pr["R"], 1 / (1j * w * pr["C"])))
    Zn0 = par(1 / (1j * w * C), 2 * (re + 1j * w * le))
    I = 1.0 / (50.0 + R + Zmn + Zn0)
    vn = complex(a["v"]["n"][0])
    assert abs(vn - I * Zn0) <= 1e-10 * abs(I * Zn0)
    assert abs(complex(a["v"]["m"][0]) - I * (Zmn + Zn0)) <= 1e-10 * abs(I * (Zmn + Zn0))
    # against the circuit with the clip at the return: the capacitor's voltage is gone
    Z0 = 50.0 + R + Rl + 1j * w * L + 1 / (1j * w * C)
    assert abs(vn) < 0.05 * abs(1 / (1j * w * C) / Z0)


# --- the micrometer

def test_the_micrometer_reads_to_its_graduation_with_its_maximum_permissible_error():
    """The reading is the nearest graduation; its band is the MPE (±2 µm) plus half a graduation (±5 µm) and contains
    the true diameter everywhere (review R-E4a M2: with the MPE alone a true 0.3549 mm read «0.35 ± 0.002 mm», 2.9 µm
    outside, and this test's sweep failed)."""
    m = M.Micrometer()
    for d, text in ((0.5e-3, "0.50"), (0.354e-3, "0.35"), (0.356e-3, "0.36"), (0.0, "0.00"), (25e-3, "25.00"),
                    (0.7e-3, "0.70"), (1.0e-3, "1.00")):
        r = m.read(d)
        assert r.text == text and r.unit == "mm" and r.resolution == 1e-5 and r.err_high == r.err_low == pytest.approx(7e-6, rel=1e-12), d
        assert abs(r.shown - d) <= 0.5e-5 * (1 + 1e-9) and r.value == d and r.flags == ()
    for d in np.linspace(0.300e-3, 0.400e-3, 10001):
        r = m.read(float(d))
        assert r.shown - r.err_low <= d <= r.shown + r.err_high, d


# --- 3B Scientific's supplies (AB3 E-LOR)

def test_the_supply_of_the_beam_tube_and_its_fixed_limit():
    """1003308: r_out from the printed stability over the output's full current (500 V: (0.05 + 0.1) V/50 mA = 3 Ω at
    500 V); it limits at the printed maximum, which cannot be set; the four outputs float: two in series add; its
    pointer voltmeters of class 2.5 (their dials' mark) are ±12.5 V on 500 V, read against divisions of 20 V, and it has
    no ammeter; above the rating it is refused."""
    s = M.LabSupply("threeb_1003308", "500V")
    assert (s.V_max, s.I_max, s.adjustable) == (500.0, 0.05, False)
    _close(s.r_out(500.0), 3.0, 1e-12)
    _close(M.LabSupply("threeb_1003308", "12V").r_out(10.0), (0.01 + 0.03) / 4.0, 1e-12)
    c = K.Circuit()
    c.add(*s.elements("A", "p", "0", v_set=300.0), K.Resistor("R", "p", "0", 1e6))
    _close(c.dc()["v"]["p"], 300.0 * 1e6 / (1e6 + s.r_out(300.0)), 1e-12)
    c = K.Circuit()
    c.add(*s.elements("A", "p", "0", v_set=300.0, i_limit=0.05), K.Resistor("R", "p", "0", 1e3))
    _close(c.dc()["i"]["R"], 0.05, 1e-12)
    lo = M.LabSupply("threeb_1003308", "50V")
    c = K.Circuit()
    c.add(*s.elements("A", "p", "m", v_set=300.0), *lo.elements("G", "m", "0", v_set=20.0), K.Resistor("R", "p", "0", 1e6))
    _close(c.dc()["v"]["p"], 320.0 * 1e6 / (1e6 + s.r_out(300.0) + lo.r_out(20.0)), 1e-9)
    assert s.display(300.0) == {"shown": 300.0, "step": 20.0, "error": 12.5}
    for r, end, step in (("50V", 50.0, 2.0), ("8V", 8.0, 0.4), ("12V", 12.0, 0.6)):       # 25, 20, 20 divisions a dial
        o = M.LabSupply("threeb_1003308", r)
        assert o.display(0.31 * end) == {"shown": 0.31 * end, "step": step, "error": pytest.approx(0.025 * end, rel=1e-14)}
        assert end == o.V_max
    for f in (lambda: s.elements("A", "p", "0", v_set=300.0, i_limit=0.02), lambda: s.elements("A", "p", "0", v_set=501.0),
              lambda: s.display(0.01, "A"), lambda: M.LabSupply("threeb_1003308")):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "instrument.bad_setting"


def test_the_twenty_volt_supply():
    """1003312: 20 V, 5 A, constant voltage or current; r_out (0.002 + 0.005) V/5 A at 20 V; displays of three digits
    (0.1 V, 0.01 A) without a printed accuracy."""
    s = M.LabSupply("threeb_1003312")
    assert (s.V_max, s.I_max, s.adjustable, s.range) == (20.0, 5.0, True, "20V")
    _close(s.r_out(20.0), 1.4e-3, 1e-12)
    c = K.Circuit()
    c.add(*s.elements("S", "p", "0", v_set=6.0, i_limit=3.0), K.Resistor("R", "p", "0", 0.5))
    _close(c.dc()["i"]["R"], 3.0, 1e-12)
    assert s.display(12.3456) == {"shown": 12.3, "step": 0.1, "error": None}
    assert s.display(3.14159) == {"shown": 3.1, "step": 0.1, "error": None}       # one decimal point for the whole range
    assert s.display(3.14159, "A") == {"shown": 3.14, "step": 0.01, "error": None}
    for f in (lambda: s.elements("S", "p", "0", v_set=6.0), lambda: s.elements("S", "p", "0", v_set=20.5, i_limit=1.0),
              lambda: s.elements("S", "p", "0", v_set=6.0, i_limit=5.1), lambda: M.LabSupply().display(3.0)):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "instrument.bad_setting"


# ---------------------------------------------------------------------------------------------------- refusals

@pytest.mark.parametrize("call", [
    lambda: M.Multimeter("fluke_999"), lambda: F87.ammeter("A", "a", "b", terminal="B"),
    lambda: F87.ohmmeter("O", "a", "b", range=700.0), lambda: F87.read_dc([0, 1], [1, 1], range=7.0),
    lambda: F87.read_dc([0, 1], [1, 1], at=2.0), lambda: F87.read_dc([0, 1], [1, 1], quantity="W"),
    lambda: M.Oscilloscope(probe="fluke_87v"), lambda: M.Oscilloscope().probe("P", "a", attenuation=100),
    lambda: M.Oscilloscope().trace([0, 1], [0, 0], coupling="gnd"),
    lambda: M.Oscilloscope().trace([0, 1e-6], [0, 0], s_div=1e-3), lambda: M.LabSupply(range="30V"),
    lambda: M.transformer_equivalent("tek_afg1022"), lambda: M.clearing_time("dmm_x", 1.0),
    lambda: M.first_order([1, 0], [0, 0], 1.0), lambda: M.window_stats([0, 1], [0, 0], 0.5, 2.0),
    lambda: M.MeterPart(F87, "X", "a", "b", role="ohmmeter"),
    lambda: M.MeterPart(F87, "X", "a", "b", role="ammeter", terminal="B"), lambda: M.chain_nodes("a", "b", -1),
    lambda: M.Display(0.0), lambda: M.return_kind("tek_x"), lambda: F87.ac_span("W", 6.0),
    lambda: M.earth_bonds("E", {"tek_afg1022": "0"}, r=0.0),
    lambda: M.earth_bonds("E", {"tek_afg1022": "0"}, r=0.1, inductance=-1e-6),
    lambda: M.Micrometer("fluke_87v"), lambda: M.Micrometer().read(26e-3), lambda: M.Micrometer().read(-1e-6),
])
def test_refusals_carry_their_code(call):
    with pytest.raises(ValueError) as e:
        call()
    assert code_of(e.value) == "instrument.bad_setting"
