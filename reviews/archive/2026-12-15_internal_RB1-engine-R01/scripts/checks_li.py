# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-E1, checks L1-L4 of ``theories.approx.ab_line_integral`` (independent of the module's own quadrature).

L1  the deficit of a sudden switch a distance D before the passage (and the remainder a distance D after it), straight
    paths and r12's bench paths: by the geometry alone (the winding still to come at the switch is the angle the
    paths still have to sweep, atan2), against d/(2 pi D) (step E) and d/(pi D) (the design's text);
L2  the Lorentzian's normalisation, half-width and the switch formula by scipy.integrate.quad;
L3  the literal readings for a flux switched on BEFORE the emission (the flux static through the whole flight): every
    published reading then gives the static shift, F = 1;
L4  the module's line integral on the bench paths against the geometric winding of L1 for a switch (any time).
Usage (Docker, snapshot at /lf):  python checks_li.py"""
import argparse
import math

import numpy as np
from scipy import integrate

argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()

from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402
from lfphys.theories.approx import ab_line_integral as LI  # noqa: E402

d, v, tp = 8.0, 2 * math.pi, 3.9
print("L1: deficit of a switch at distance D before the passage / remainder after it (d = 8)")
print(f"{'D/d':>8s} {'geometry 1-F':>14s} {'d/(2 pi D)':>12s} {'d/(pi D)':>12s} {'module 1-F':>12s}"
      f" {'geometry F(after)':>18s} {'module F(after)':>16s}")
for Dd in (10.0, 100.0, 1000.0):
    D = Dd * d
    # straight paths at x = -+d/2 along z: at the switch the particle is at z = -D; the winding still to come per path is
    # the angle from (x, -D) to (x, +inf) about the origin, pi/2 + atan(D/(d/2)); two paths: 2 x that of 2 pi in all
    left = 2 * (0.5 * math.pi + math.atan2(D, 0.5 * d)) / (2 * math.pi)
    after = 2 * (0.5 * math.pi - math.atan2(D, 0.5 * d)) / (2 * math.pi)
    m_before = LI.shift_straight(S.switch(tp - D / v), tp, d, v)
    m_after = LI.shift_straight(S.switch(tp + D / v), tp, d, v)
    print(f"{Dd:8.0f} {1 - left:14.6e} {d / (2 * math.pi * D):12.6e} {d / (math.pi * D):12.6e} {1 - m_before:12.6e}"
          f" {after:18.6e} {m_after:16.6e}")

print("\nL2: the Lorentzian by quad")
a = 0.5 * d / v
tot, _ = integrate.quad(lambda t: LI.passage_rate(t, tp, d, v), -np.inf, np.inf, epsabs=1e-14, limit=400)
hm = LI.passage_rate(tp + a, tp, d, v) / LI.passage_rate(tp, tp, d, v)
print(f"  integral {tot:.15f} (1), value at t_p + d/2v over the peak {hm:.15f} (1/2): half-width d/2v = {a:.6f}")
for dts in (-3.0, 0.0, 0.75):
    F, _ = integrate.quad(lambda t: LI.passage_rate(t, tp, d, v), tp + dts, np.inf, epsabs=1e-14, limit=400)
    print(f"  switch at t_p{dts:+.2f}: quad {F:.15f}, module {LI.shift_straight(S.switch(tp + dts), tp, d, v):.15f}")

print("\nL3: the literal readings for a flux switched on before the emission (t_emit = 0, t_s = -1.2, t_arr = 9;")
print("    the flux is static at s1 throughout the flight, so every reading should give the static shift, F = 1)")
for ts in (-1.2, -0.01, 0.0, 0.01, 2.0):
    p = S.switch(ts, 0.0, 0.25)
    vals = {n: LI.reading(n, p, 0.0, 9.0, 0.25) for n in LI.READINGS}
    print(f"  t_s = {ts:+5.2f}: " + ", ".join(f"{n} {vals[n]:.4f}" for n in vals))
p = S.switch(-1.2, 0.0, 0.25)
mix = LI.readings_pattern(p, 0.0, np.linspace(7, 11, 9), np.ones(9), 0.25)
print("  readings_pattern, switch at -1.2: " + ", ".join(f"{n} F_mix {mix[n]['F_mix']:.4f}" for n in mix))
P = LI.bench_paths(d, 30.0)
print(f"  line integral (bench paths), switch at -1.2, arrival 9: F = {LI.shift(p, P, 9.0, v, 0.25):.6f}")
# a switch OFF before the emission: the flux is 0 throughout the flight
q = S.switch(-1.2, 0.25, 0.0)
print("  switch OFF at -1.2 (no flux during the flight): " + ", ".join(
    f"{n} {LI.reading(n, q, 0.0, 9.0, 0.25):.4f}" for n in LI.READINGS))

print("\nL4: bench paths (d = 8, L = 30, detector on the axis), switch at t_s: module vs the winding still to come")
L = 30.0
leg = math.hypot(0.5 * d, L)
t_arr = tp + leg / v      # the slit at t_p, the detector after one leg
for ts in (tp - 5.0, tp - 0.5, tp, tp + 0.5, tp + 3.0):
    # brute force: sample each path from the particle's position at t_s to the detector and sum the angle increments
    def path_pts(sign):
        x0 = sign * 0.5 * d
        out = []
        if ts < tp:
            z = np.linspace(-v * (tp - ts), 0.0, 200001)
            out.append(np.stack([np.full_like(z, x0), z], 1))
            u = np.linspace(0.0, 1.0, 200001)
        else:
            u0 = min(1.0, v * (ts - tp) / leg)
            u = np.linspace(u0, 1.0, 200001)
        out.append(np.stack([x0 * (1 - u), L * u], 1))
        P_ = np.concatenate(out)
        th = np.unwrap(np.arctan2(P_[:, 1], P_[:, 0]))
        return th[-1] - th[0]
    rem = path_pts(-1) - path_pts(+1)
    full = -2 * math.pi
    geo = rem / full
    mod = LI.shift(S.switch(ts), P, t_arr, v, 1.0)
    print(f"  t_s - t_p = {ts - tp:+5.2f}: winding to come / static {geo:.9f}, module F {mod:.9f}, diff {mod - geo:.2e}")

print("\nL5: the line integral on r12's bench paths (rays from z = -infinity) for the world's planned switch times")
print("    (design §1.7: (t_s - t_p) v/d in {-4, -2, -1}, sigma_z in {2.5, 5, 10}; r12's source at z_src = -(4.5 sigma_z +")
print("    w/2 + 1), the packet prepared at t = 0, t_p = -z_src/v): where t_s < 0 the flux is static through the whole")
print("    flight (the run prepares the packet in it), yet the module counts the paths' winding before the emission")
w, L = 2.0, 30.0
leg = math.hypot(0.5 * d, L)
for sz in (2.5, 5.0, 10.0):
    z_src = -(4.5 * sz + 0.5 * w + 1.0)
    tpp = -z_src / v
    for k in (-4.0, -2.0, -1.0):
        ts = tpp + k * d / v
        F = LI.shift(S.switch(ts, 0.0, 0.25), LI.bench_paths(d, L), tpp + leg / v, v, 0.25)
        tag = "BEFORE the emission: the run is the static one (F = 1)" if ts < 0 else "after the emission"
        print(f"  sigma_z {sz:4.1f}: t_p {tpp:6.3f}, (t_s - t_p) v/d = {k:+.0f}: t_s = {ts:+7.3f} ({tag}); "
              f"module F = {F:.5f}" + (f", spurious deficit {1 - F:.4f}" if ts < 0 else ""))

print("\nL6: a sinusoid s = sin(omega t + phase) slow against the passage (omega d/2v << 1e-4): closed form")
print("    exp(-omega d/2v) sin(omega t_p + phase); the module's tail (the last 1e-4 rad at the mean) claims an error")
print("    of order eps^2/(omega d/2v) of the amplitude, which exceeds eps itself here")
a_ = 0.5 * d / v
for wTh in (1e-1, 1e-3, 1e-4, 1e-5, 1e-7):
    om = wTh / a_
    worst = 0.0
    for ph in np.linspace(0, 2 * math.pi, 9)[:-1]:
        F = LI.shift_straight(S.sinusoid(1.0, om, ph), tp, d, v)
        ex = math.exp(-om * a_) * math.sin(om * tp + ph)
        worst = max(worst, abs(F - ex))
    print(f"  omega d/2v = {wTh:7.0e}: max |F - closed form| over 8 phases = {worst:.3e}"
          f"   (eps^2/(omega d/2v) = {1e-8 / wTh:.1e}, eps = 1e-4)")
