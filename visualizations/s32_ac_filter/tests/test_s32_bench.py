# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S32's benches against second methods (EX3 electricity design §3.3; rule 5: every computed result against an
independent computation): the half-wave rectifier on the school's transformer (the T-network, the 1N4007 with its
series resistance, depletion and diffusion charges, the electrolytic capacitor with its ESR and leakage, the probes and
the meters) against a Radau integration of the same circuit written as an ODE here (SciPy, in the tests only), from
the world's steady start over one period; the AC bench without a filter against phasors; the DC bench against its own
nodal equations; the RC bench against the closed form of its Thevenin equivalent; the oscilloscope's AC coupling in
its periodic steady state against the closed form of a one-pole high-pass on a square wave; the multimeters' AC
conversions against their definitions."""

import math

import numpy as np
import pytest
from scipy.integrate import solve_ivp

trapezoid = getattr(np, "trapezoid", None) or np.trapz

from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import instruments_electric as M
from s32_ac_filter import viz as VZ
from s32_ac_filter.engine import bench as B


@pytest.fixture(scope="module")
def half_wave():
    return VZ.rectifier(B.Setup("ac", "diode_c", 470, "r1k"))


def test_half_wave_rectifier_against_an_independent_radau_integration(half_wave):
    """The steady period of the half-wave rectifier (470 µF, 1 kΩ) against the same circuit as an ODE integrated by
    Radau from the world's start state: the transformer's two leakage currents, the terminal's voltage (the winding's,
    the probe's and the meter's capacitances), the junction's voltage (its static law, depletion and diffusion
    charges behind RS), the output node (the probe's and the meter's capacitances) and the capacitor's own voltage
    behind its ESR. The output and the terminal's voltage agree to 2·10⁻⁵ of their peaks at every sample; the
    reference's period closes on its start too (the world's start is the reference's steady state)."""
    b = half_wave
    U = b.unknowns
    x0 = b.x_start
    t = M.transformer_t_equivalent(B.SUPPLY, B.F_MAINS)
    d = CD.Diode(CD.D1N4007, 300.15)
    pr = M.INSTRUMENTS["tek_p2220"]["data"][10]
    mm = M.INSTRUMENTS["fluke_87v"]["data"]
    cap = b.cap
    Rh, Lh, Rfe, Cw = t["R_half"], t["L_half"], t["R_fe"], t["C_w"]
    Ep = t["E_rms"] * math.sqrt(2.0)
    ph = math.radians(t["E_phase_deg"])
    w = 2.0 * math.pi * B.F_MAINS
    Ca = Cw + pr["C"] + mm["C_in"]
    Ga = 1.0 / pr["R"] + 1.0 / mm["R_in"]
    Cp = pr["C"] + mm["C_in"]
    Gp = 1.0 / 1000.0 + 1.0 / pr["R"] + 1.0 / mm["R_in"]
    rs = d.rs

    def rhs(tt, y):
        i1, i2, va, u, vp, vc = y
        vm = Rfe * (i1 - i2)
        vn = Ep * math.sin(w * tt + ph) - Rh * i1
        di1 = (vn - vm) / Lh
        di2 = (vm - va - Rh * i2) / Lh
        i_d = (va - vp - u) / rs
        ij, _ = (float(a) for a in d.junction_current(u))
        _, cq = (float(a) for a in d._charge(u))
        du = (i_d - ij) / cq
        ic = (vp - vc) / cap["esr"]
        dva = (i2 - Ga * va - i_d) / Ca
        dvp = (i_d - Gp * vp - ic) / Cp
        dvc = (ic - vc / cap["r_leak"]) / cap["C"]
        return [di1, di2, dva, du, dvp, dvc]

    y0 = [x0[U.index("AC.L1.i")], x0[U.index("AC.L2.i")], x0[U.index("a")], x0[U.index("D1.j")] - x0[U.index("p")],
          x0[U.index("p")], x0[U.index("C1.m")]]
    sol = solve_ivp(rhs, (0.0, B.PERIOD), y0, method="Radau", t_eval=b.t, rtol=1e-9, atol=[1e-9, 1e-9, 1e-7, 1e-7, 1e-7,
                                                                                           1e-7])
    assert sol.success
    va, vp = sol.y[2], sol.y[4]
    assert np.max(np.abs(vp - b.v["p"])) < 2e-5 * np.max(np.abs(vp))
    # the terminal rings at about 126 kHz after the diode turns off (the leakage inductance with the winding's and the
    # junction's capacitances; it decays as e^(−t/76 µs)): sampled every 10 µs, the ringing's phase is the most
    # sensitive number of the period; over the 1.5 ms after the turn-off it agrees to 2·10⁻³ of the peak (0.02 V of a
    # ±1 V ringing), the rest of the period to 2·10⁻⁵
    off = int(np.argmax(b.i["D1"])) + int(np.argmax(b.i["D1"][int(np.argmax(b.i["D1"])):] < 0.0))
    ring = (b.t >= b.t[off] - 1e-4) & (b.t <= b.t[off] + 1.5e-3)
    assert np.max(np.abs(va - b.v["a"])[~ring]) < 2e-5 * np.max(np.abs(va))
    assert np.max(np.abs(va - b.v["a"])[ring]) < 2e-3 * np.max(np.abs(va))
    assert abs(sol.y[5][-1] - y0[5]) < 1e-6 * abs(y0[5])


def test_ac_bench_without_a_filter_against_phasors():
    """The transformer on 1 kΩ (no filter): the rms of the steady samples against the phasor solution of the
    T-network with the load, the probes and the meters, to 10⁻⁵ (the world's own check, recomputed here)."""
    b = VZ.rectifier(B.Setup("ac", "none", 0, "r1k"))
    va = B._phasor(b)
    rms = M.window_stats(b.t, b.v["a"], 0.0, B.PERIOD)["rms"]
    assert rms == pytest.approx(abs(va), rel=1e-5)
    # and the amplitude of the fundamental by the discrete Fourier sum against the phasor's (the shape is a sine)
    k = np.arange(B.N_PER)
    c1 = 2.0 / B.N_PER * np.sum(b.v["a"][:-1] * np.exp(-2j * np.pi * k / B.N_PER))
    assert abs(c1) / math.sqrt(2.0) == pytest.approx(abs(va), rel=1e-6)


@pytest.mark.parametrize("flt", ["diode", "bridge_c"])
def test_dc_bench_against_its_own_nodal_equations(flt):
    """On the laboratory supply at 9 V DC: the output against Newton's method on the node voltages with each diode's
    static law by Lambert's W (one diode: 9 V less its drop at 8.2 mA on 1 kΩ; a bridge: two drops)."""
    b = VZ.rectifier(B.Setup("dc", flt, 470, "r1k"))
    x = B._dc_newton(b)
    assert b.v["p"][0] == pytest.approx(x["p"], rel=1e-9)
    drop = 9.0 - x["p"]
    assert (0.55 < drop < 0.75) if flt == "diode" else (1.1 < drop < 1.5)


@pytest.mark.parametrize("R,C,probe,afg", [(10e3, 0.1, "x10", "highz"), (1e6, 1.0, "x1", "50"), (1e5, 0.1, "x10", "50")])
def test_rc_bench_against_the_thevenin_closed_form(R, C, probe, afg):
    """The capacitor's steady periodic voltage against the closed form of the bench's Thevenin equivalent at every
    sample of the period, to 10⁻⁵ of the final value; at 1 MΩ with a 1X probe the final value is half the EMF
    (Thevenin: 1 MΩ ∥ 1 MΩ) and τ half of R·C."""
    b = VZ.rc_bench(B.RCSetup(R, C, probe, afg, "dc"))
    th = b.thevenin()
    ref = np.array([B.rc_closed_form(th, b.period, tt) for tt in b.t[:-1]])
    assert np.max(np.abs(b.v["c"][:-1] - ref)) < 1e-5 * th["v_final"]
    if probe == "x1" and R == 1e6:
        # (the generator's 50 Ω and the film's 1.25 GΩ insulation take 5·10⁻⁴ more)
        assert th["v_final"] / th["E"] == pytest.approx(0.5, rel=1e-3)
        assert th["tau"] / (R * C * 1e-6) == pytest.approx(0.5, rel=1e-3)


def test_ac_coupling_in_its_periodic_steady_state_against_the_closed_form():
    """The scope's AC coupling (one pole at 1 Hz with a 10X probe) on a 0/1 V square wave of period T: in its periodic
    steady state the trace just after a rising edge is 1/(1 + e^(−T/2τ)) and decays as e^(−t/τ) (the bandwidth's
    60 MHz pole leaves it unchanged at this sampling); the sampled edge is a ramp over one sample (10⁻⁴ s), which
    shifts the trace by about 10⁻⁴/(2τ) = 3·10⁻⁴ of the step: the tolerance."""
    sc = M.Oscilloscope(B.SCOPE, "tek_p2220")
    T_ = 2.0
    t = np.linspace(0.0, T_, 20001)
    v = np.where((t % T_) < T_ / 2, 1.0, 0.0)
    v[-1] = v[0]
    tau = 1.0 / (2.0 * math.pi * 1.0)
    y = B.periodic_trace(sc, t, v, T_, attenuation=10, coupling="ac")
    a = math.exp(-T_ / (2.0 * tau))
    y0 = 1.0 / (1.0 + a)
    j = 5000  # t = 0.5 s into the high half
    assert y[1] == pytest.approx(y0 * math.exp(-t[1] / tau), abs=5e-4)
    assert y[j] == pytest.approx(y0 * math.exp(-t[j] / tau), abs=5e-4)


def test_the_multimeters_conversions(half_wave):
    """The 87V's AC volts is the rms of the signal less its mean, the 83V's the mean |x − mean| times π/(2√2), over one
    whole period (by their definitions, computed here on a fine resampling of the computed samples); the DC volts the
    mean; the 83V reads the ripple lower than the 87V by its form factor's ratio."""
    b = half_wave
    tt = np.linspace(0.0, B.PERIOD, 200001)
    v = np.interp(tt, b.t, b.v["p"])
    mean = trapezoid(v, tt) / B.PERIOD
    ac_rms = math.sqrt(trapezoid((v - mean) ** 2, tt) / B.PERIOD)
    mabs = trapezoid(np.abs(v - mean), tt) / B.PERIOD
    r87 = M.Multimeter("fluke_87v").read_ac(b.t, b.v["p"], 0.0, B.PERIOD, frequency=50.0)
    r83 = M.Multimeter("fluke_83v").read_ac(b.t, b.v["p"], 0.0, B.PERIOD, frequency=50.0)
    assert r87.value == pytest.approx(ac_rms, rel=1e-6)
    assert r83.value == pytest.approx(math.pi / (2.0 * math.sqrt(2.0)) * mabs, rel=1e-6)
    assert r83.value / r87.value == pytest.approx(math.pi / (2.0 * math.sqrt(2.0)) * mabs / ac_rms, rel=1e-6)
    assert r83.value < r87.value and "non_sinusoidal" in r87.flags
    assert b.stats()["out_mean"] == pytest.approx(mean, rel=1e-9)


def test_the_ac_rectifiers_second_method_passes_and_catches_the_reviews_mutations(half_wave, monkeypatch):
    """(review EX3-circuits S4) the AC rectifiers' check against an independent integration (``bench.radau_period``,
    the world's «second» check) holds on the bench, and fails for each of the review's three mutations, which had kept
    every check green: the capacitor built at half its value, the diode's IS ×100, a 2 kΩ load labelled 1 kΩ."""
    r = B.second_method(half_wave)
    assert r["id"] == "second" and r["ok"] and r["value"] <= B.RADAU_TOL
    s = B.Setup("ac", "diode_c", 470, "r1k")

    def mutated():
        VZ._RECT_CACHE.clear()
        return B.second_method(B.Rectifier(s))
    orig_el = CD.electrolytic
    with monkeypatch.context() as m:
        m.setattr(CD, "electrolytic", lambda part, f=100.0: dict(orig_el(part, f), C=orig_el(part, f)["C"] * 0.5))
        assert not mutated()["ok"]
    orig_make = CD.DEVICES[B.DIODE]["make"]

    def make100(*a, **k):
        d = orig_make(*a, **k)
        d.IS *= 100.0
        return d
    with monkeypatch.context() as m:
        m.setitem(CD.DEVICES[B.DIODE], "make", make100)
        assert not mutated()["ok"]
    with monkeypatch.context() as m:
        m.setitem(B.LOADS, "r1k", 2000.0)
        assert not mutated()["ok"]
    VZ._RECT_CACHE.clear()
