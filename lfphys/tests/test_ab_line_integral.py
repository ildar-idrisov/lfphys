# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.theories.approx.ab_line_integral (RB1 design R01-E4): the first-order line integral of a flux that changes in
time, against closed forms and a second quadrature.

* the Lorentzian of half-width d/2v and the fraction of the winding still to come;
* straight paths: a switch leaves F = f(t_s) (far away 1 - F = d/(2 pi D)), a rectangular pulse f(t1) - f(t2), a
  sinusoid is followed with exp(-omega d/2v) and no lag, a ramp symmetric about the passage gives 1/2 at any length
  (also a 10 ns ramp against a 0.13 ps passage), a constant gives 1;
* the bench's paths (r12's: up to the slits along z, then to the detection point): the static winding is 2 pi exactly,
  far screens approach the straight paths, and a sinusoid's phase agrees with a brute-force time quadrature;
* the arrival-time mixture in closed form; the four literal readings in closed form, each with its citation;
* the emission (review R-E1, E1-1, E1-2): a change before it is a static flux for the whole flight (the line integral
  and every reading give F = s(t_emit)/s_ref), a change after it changes nothing against a source that has existed
  forever; the world's planned points before the emission (sigma_z 2.5 at -4 and -2 d/v, 5 at -4) give F = 1.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfphys.core.quantum import schrodinger_nd as S
from lfphys.theories.approx import ab_line_integral as LI

D, V, TP = 8.0, 2 * math.pi, 3.9  # r01's d = 8 lambda, v = h/(m lambda) = 2 pi, the passage at t_p


def test_the_lorentzian_and_the_winding_still_to_come():
    t = np.linspace(TP - 40, TP + 40, 400001)
    w = LI.passage_rate(t, TP, D, V)
    a = 0.5 * D / V
    assert abs(np.trapezoid(w, t) - 2 * math.atan(40 / a) / math.pi) < 1e-8
    f = LI.fraction_left(t, TP, D, V)
    assert np.max(np.abs(-np.gradient(f, t) - w)) < 1e-6 * w.max()
    assert LI.fraction_left(TP, TP, D, V) == 0.5 and abs(LI.passage_rate(TP, TP, D, V) - 1 / (math.pi * a)) < 1e-15


@pytest.mark.parametrize("dts", [-3.0, -0.75, 0.0, 0.3, 3.0, 40.0])
def test_a_switch_leaves_the_winding_still_to_come(dts):
    F = LI.shift_straight(S.switch(TP + dts), TP, D, V)
    assert abs(F - float(LI.fraction_left(TP + dts, TP, D, V))) < 1e-14


def test_far_switches_and_pulses():
    """1 - F = d/(2 pi D) a distance D = v |t_s - t_p| >> d before the passage, F = d/(2 pi D) after it (the RB1
    design's text says d/(pi D); its computed numbers, e.g. 4.26e-5 for the biprism 1 ns away, are d/(2 pi D) [error in
    earlier, in the text only]); the biprism row of ``r01_scales.txt`` (d/2v = 0.1338 ps): 1 - F = 4.258e-5 at 1 ns. A
    rectangular pulse from t1 to t2: F = f(t1) - f(t2)."""
    for Dist in (1e3 * D, 1e5 * D):
        dt = Dist / V
        assert abs((1 - LI.shift_straight(S.switch(TP - dt), TP, D, V)) / (D / (2 * math.pi * Dist)) - 1) < 1e-6
        assert abs(LI.shift_straight(S.switch(TP + dt), TP, D, V) / (D / (2 * math.pi * Dist)) - 1) < 1e-6
    Th = 0.1338e-12  # s
    deficit = 1 - LI.shift_straight(S.switch(2.7e-9 - 1e-9), 2.7e-9, 2 * Th, 1.0)
    assert abs(deficit - math.atan(Th / 1e-9) / math.pi) < 1e-14   # arctan(d/2D)/pi, D = v x 1 ns (review E1-10)
    assert abs(deficit / 4.258e-5 - 1) < 3e-4  # r01_scales.txt's 4.258e-5 (from d/2v unrounded; here 4 digits of it)
    t1, t2 = TP - 0.4, TP + 1.1
    F = LI.shift_straight(S.pulse(t1, t2 - t1, 0.25), TP, D, V, s_ref=0.25)
    assert abs(F - float(LI.fraction_left(t1, TP, D, V) - LI.fraction_left(t2, TP, D, V))) < 1e-14


@pytest.mark.parametrize("om,phase", [(0.5, 0.0), (2.0, 1.0), (7.0, 0.3), (30.0, -1.2), (0.1 * V / (0.5 * D), 2.0),
                                      (1e-3 * V / (0.5 * D), 0.4), (1e-5 * V / (0.5 * D), -2.5),
                                      (1e-7 * V / (0.5 * D), 1.1)])
def test_a_sinusoid_is_followed_with_the_lorentzians_factor(om, phase):
    """s = sin(omega t + phase): F = exp(-omega d/2v) sin(omega t_p + phase) (the Lorentzian's characteristic function:
    no lag). The quadrature's tail (the profile's mean value over the last eps = min(1e-4, 1e-3 omega d/2v) rad of each
    infinite end) errs by ~ eps^2/(omega d/2v) of the amplitude: measured <= 5.2e-8 over omega d/2v = 1e-7 ... 19, the
    largest at 0.1 (review R-E1, E1-7: with eps fixed at 1e-4 a profile slow against the passage, omega d/2v = 1e-5 or
    1e-7, erred by 5.4e-5, 6.4e-5; now 5e-12, 5e-14)."""
    F = LI.shift_straight(S.sinusoid(1.0, om, phase), TP, D, V)
    assert abs(F - math.exp(-om * D / (2 * V)) * math.sin(om * TP + phase)) < 1e-7


@pytest.mark.parametrize("tau", [0.01, 0.4, 1.27, 30.0, 1e4])
def test_a_ramp_symmetric_about_the_passage_gives_one_half(tau):
    for shape in (S.ramp, S.sin2_rise):
        assert abs(LI.shift_straight(shape(TP - 0.5 * tau, tau, 0.0, 0.25), TP, D, V, 0.25) - 0.5) < 1e-12
    # a 10 ns ramp of a real micro-coil centred on a 0.13 ps passage (times in seconds)
    assert abs(LI.shift_straight(S.ramp(2.7e-9 - 5e-9, 1e-8), 2.7e-9, 2 * 0.1338e-12, 1.0) - 0.5) < 1e-12
    assert LI.shift_straight(S.constant(0.25), TP, D, V, 0.25) == 1.0


def test_the_bench_paths():
    """r12's bench: each path comes along z from -infinity at x = -+d/2 to its slit, then straight to the detection
    point: the static winding is -2 pi (path 1 - path 2) exactly; a far screen approaches the straight paths; a
    sinusoid's phase agrees with a brute-force trapezoid quadrature of s(t) d theta/dt over the time (the second
    method: measured 1.5e-7 off with 4e6 points on the ray, 3.8e-8 with twice as many)."""
    L = 30.0
    P = LI.bench_paths(D, L)
    assert abs(LI.line_integral_phase(S.constant(1.0), P, 10.0, V) + 2 * math.pi) < 1e-12
    assert abs(LI.path_phase(S.constant(1.0), LI.Path([(-4.0, 0.0)], ray=(0.0, 1.0)), 3.0, V) + 0.5 * math.pi) < 1e-14
    far = LI.bench_paths(D, 1e7)
    t_arr = TP + 1e7 * math.hypot(1.0, 0.5 * D / 1e7) / V
    assert abs(LI.shift(S.switch(TP + 0.5), far, t_arr, V) - float(LI.fraction_left(TP + 0.5, TP, D, V))) < 1e-5
    prof = S.sinusoid(0.3, 2.0, 0.7)
    t_arr = 9.0
    phase = LI.line_integral_phase(prof, P, t_arr, V)
    ref = 0.0
    for sign, x0 in ((1, -0.5 * D), (-1, 0.5 * D)):
        leg = math.hypot(x0, L)
        tq = t_arr - leg / V                           # at the slit
        t = np.linspace(tq - 4000.0, tq, 4_000_001)    # the ray: x = x0, z = v (t - tq)
        z = V * (t - tq)
        dth = x0 * V / (x0**2 + z**2)                  # d theta/dt of theta = atan2(z, x) along x = x0
        ref += sign * np.trapezoid(prof(t) * dth, t)
        u = np.linspace(0.0, 1.0, 400001)               # the leg: from (x0, 0) to (0, L)
        x, zz = x0 * (1 - u), L * u
        th = np.unwrap(np.arctan2(zz, x))
        ref += sign * np.trapezoid(prof(tq + u * leg / V), th)
    assert abs(phase - ref) < 2e-6, (phase, ref)
    with pytest.raises(ValueError):
        LI.path_phase(prof, LI.Path([(0.0, -5.0), (0.0, 5.0)]), 3.0, V)  # through the axis


def test_the_arrival_time_mixture():
    """Fringes shifted by phase_b with weights w_b: equal phases keep the visibility; two equal halves pi/2 apart leave
    cos(pi/4) at the mean phase."""
    assert LI.mixture([0.3, 0.3], [1, 2]) == pytest.approx((0.3, 1.0), abs=1e-15)
    ph, v = LI.mixture([0.0, 0.5 * math.pi], [1.0, 1.0])
    assert abs(ph - 0.25 * math.pi) < 1e-15 and abs(v - math.cos(0.25 * math.pi)) < 1e-15
    ph, _ = LI.mixture([3.0, 3.4], [1.0, 1.0])  # the branch nearest the mean phase (beyond pi)
    assert abs(ph - 3.2) < 1e-14
    P = LI.bench_paths(D, 30.0)
    t = np.linspace(6.0, 12.0, 25)
    w = np.exp(-((t - 8.75) / 1.5) ** 2)
    out = LI.pattern(S.switch(TP, 0.0, 0.25), t, w, P, V, 0.25)
    ref_ph, ref_v = LI.mixture(2 * math.pi * 0.25 * out["F"], w)
    assert abs(out["F_mix"] - ref_ph / (2 * math.pi * 0.25)) < 1e-12 and abs(out["V_rel"] - ref_v) < 1e-15
    assert 0 < out["V_rel"] < 1 and np.all(np.diff(out["F"]) > 0)  # a later arrival passed the slits later: more flux
    with pytest.raises(ValueError):
        LI.mixture([0.0, 1.0], [-1.0, 2.0])


def test_the_literal_readings():
    """In closed form, each with its citation: a switch on at t_s between emission and detection gives 0 (no
    time-dependent shift), 1 (at detection), 0 (at emission), (t_arr - t_s)/(t_arr - t_emit) (uniform average); a
    switch off the reverse; a sinusoid's average over the flight is its integral's closed form."""
    te, ta, ts = 0.0, 9.0, 3.9
    on, off = S.switch(ts), S.switch(ts, 1.0, 0.0)
    assert [LI.reading(n, on, te, ta) for n in LI.READINGS] == [0.0, 1.0, 0.0, pytest.approx((ta - ts) / (ta - te))]
    assert [LI.reading(n, off, te, ta) for n in LI.READINGS] == [1.0, 0.0, 1.0, pytest.approx((ts - te) / (ta - te))]
    sn = S.sinusoid(0.5, 2.0, 0.3, 0.1)
    avg = 0.1 + 0.5 * (math.cos(0.3) - math.cos(2 * ta + 0.3)) / (2 * ta)
    assert abs(LI.reading("flight_average", sn, te, ta) - avg) < 1e-13 and LI.reading("no_change", sn, te, ta) == 0.1
    assert all(r["basis"] and r["label"] for r in LI.READINGS.values())
    out = LI.readings_pattern(on, te, [8.0, 10.0], [1.0, 1.0])
    assert out["detection"]["F_mix"] == pytest.approx(1.0) and out["detection"]["V_rel"] == pytest.approx(1.0)
    assert out["flight_average"]["F"] == pytest.approx([(8.0 - ts) / 8.0, (10.0 - ts) / 10.0])
    with pytest.raises(ValueError):
        LI.reading("at_noon", on, te, ta)


def test_a_change_before_the_emission_is_a_static_flux():
    """The particle is prepared in the flux of its emission time (as the exact runs prepare their packet at t = 0) and
    passes every point after it: a switch, a pulse or a ramp completed before the emission, or a switch exactly at it
    (right-continuous), leaves a static flux for the whole flight, F = s(t_emit)/s_ref exactly, on straight paths and
    on the bench's paths; a change after the emission gives the result of a source that has existed forever (only a
    knot at t_emit is added: equal to round-off). Without ``t_emit`` the module counted the paths' winding before the
    source existed: F = 0.9604 and 0.9220 at the world's planned points before the emission (review R-E1, E1-2)."""
    P = LI.bench_paths(D, 30.0)
    te, ta = 0.0, 9.0
    for ts in (-1.2, -1e-9, 0.0):
        assert LI.shift(S.switch(ts, 0.0, 0.25), P, ta, V, 0.25, t_emit=te) == pytest.approx(1.0, abs=1e-15)
        assert abs(LI.shift(S.switch(ts, 0.25, 0.0), P, ta, V, 0.25, t_emit=te)) < 1e-15
        assert LI.shift_straight(S.switch(ts, 0.0, 0.25), TP, D, V, 0.25, t_emit=te) == pytest.approx(1.0, abs=1e-15)
    assert abs(LI.shift(S.pulse(-3.0, 2.0, 0.25), P, ta, V, 0.25, t_emit=te)) < 1e-15
    assert LI.shift(S.ramp(-3.0, 2.5, 0.0, 0.25), P, ta, V, 0.25, t_emit=te) == pytest.approx(1.0, abs=1e-15)
    # a ramp in progress at the emission: the value then for the part before it, the ramp's own after it
    rp = S.ramp(-1.0, 2.0, 0.0, 0.25)
    assert abs(LI.shift_straight(rp, TP, D, V, 0.25, t_emit=te) - LI.shift_straight(S.ramp(0.0, 1.0, 0.125, 0.25),
                                                                                    TP, D, V, 0.25)) < 1e-12
    # changes after the emission: as without it
    for p in (S.switch(1e-9, 0.0, 0.25), S.switch(2.0, 0.0, 0.25), S.pulse(1.0, 4.0, 0.25),
              S.sinusoid(0.25, 2.0, 0.3, t_on=0.5), S.sin2_rise(0.3, 6.0, 0.0, 0.25)):
        assert abs(LI.shift(p, P, ta, V, 0.25, t_emit=te) - LI.shift(p, P, ta, V, 0.25)) < 1e-13
        assert abs(LI.shift_straight(p, TP, D, V, 0.25, t_emit=te) - LI.shift_straight(p, TP, D, V, 0.25)) < 1e-13
    # the world's planned points (design §1.7) with r12's source: z_src = -(4.5 sigma_z + w/2 + 1), t_p = -z_src/v
    leg = math.hypot(0.5 * D, 30.0)
    for sz, k, before in ((2.5, -4, 0.96042), (2.5, -2, 0.92202), (5.0, -4, 0.96042)):
        tpp = (4.5 * sz + 1.0 + 1.0) / V
        ts = tpp + k * D / V
        assert ts < 0
        p = S.switch(ts, 0.0, 0.25)
        assert LI.shift(p, P, tpp + leg / V, V, 0.25, t_emit=0.0) == pytest.approx(1.0, abs=1e-15)
        assert abs(LI.shift(p, P, tpp + leg / V, V, 0.25) - before) < 1e-5   # the source "since -infinity"
    out = LI.pattern(S.switch(-1.2, 0.0, 0.25), [8.0, 9.0, 10.0], [1.0, 2.0, 1.0], P, V, 0.25, t_emit=0.0)
    assert out["F"] == pytest.approx([1.0] * 3, abs=1e-15) and out["V_rel"] == pytest.approx(1.0, abs=1e-15)
    with pytest.raises(ValueError):
        LI.shift(S.switch(1.0), P, 0.5, V, t_emit=0.5)


def test_the_readings_for_a_change_before_or_at_the_emission():
    """The flux static through the whole flight (a change before the emission, or exactly at it) gives every reading
    the static shift: a switch on 1, a switch off 0 (before review R-E1's E1-1, "no_change" gave 0 and 1: it took the
    value before any change, not the flux the particle starts in). A ramp or a sinusoid still changing at the emission:
    "no_change" is its static part (the ramp's value before it, the sinusoid's offset; Macdougall & Singleton 2014);
    sums part by part. For switches and rectangular pulses "no_change" equals "emission" (the design's table §1.3)."""
    te, ta = 0.0, 9.0
    for ts in (-1.2, -1e-9, 0.0):
        on, off = S.switch(ts, 0.0, 0.25), S.switch(ts, 0.25, 0.0)
        assert [LI.reading(n, on, te, ta, 0.25) for n in LI.READINGS] == [1.0, 1.0, 1.0, pytest.approx(1.0)]
        assert [LI.reading(n, off, te, ta, 0.25) for n in LI.READINGS] == [0.0, 0.0, 0.0, pytest.approx(0.0)]
        mix = LI.readings_pattern(on, te, [8.0, 10.0], [1.0, 1.0], 0.25)
        assert all(mix[n]["F_mix"] == pytest.approx(1.0) and mix[n]["V_rel"] == pytest.approx(1.0) for n in mix)
    for p in (S.switch(-2.0, 0.1, 0.3) + S.switch(3.0, 0.0, 0.5), S.pulse(-2.0, 1.0, 0.7), S.pulse(-2.0, 3.0, 0.7),
              S.pulse(2.0, 3.0, 0.7), S.constant(0.4)):
        assert LI.reading("no_change", p, te, ta) == LI.reading("emission", p, te, ta) == p(te)
    assert LI.reading("no_change", S.ramp(-1.0, 2.0, 0.1, 0.3), te, ta) == 0.1   # in progress at the emission
    assert LI.reading("no_change", S.ramp(-3.0, 2.0, 0.1, 0.3), te, ta) == 0.3   # completed before it
    assert LI.reading("no_change", S.sinusoid(0.5, 2.0, 0.3, 0.1, t_on=-4.0), te, ta) == 0.1
    mixed = S.switch(-1.0, 0.0, 0.2) + 2 * S.sinusoid(0.5, 2.0, 0.3, 0.1)
    assert LI.reading("no_change", mixed, te, ta) == pytest.approx(0.2 + 2 * 0.1, abs=1e-15)
    assert LI.static_part(S.ramp(1.0, 2.0, 0.1, 0.3), 1.0) == 0.1 and LI.static_part(S.switch(1.0), 1.0) == 1.0
