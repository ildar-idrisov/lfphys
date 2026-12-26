# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: the DC motor PHYWE 09475-01 from its printed data (12 V: 5800 rpm at 0.08 A; 4750 rpm, 0.35 A, 5.0 mN m,
2.5 W at the best efficiency) as V = R I + k w, M = k (I - I0); it lifts a weight on a thread (PHYWE P9501400): speed,
time, current, efficiency against the load and the voltage; start, stall, what the start and the stop do to a measured
efficiency; what the sheet's rounding and a warmer winding leave open at 4-6 V; what a Fluke 87V shows in the short run.
Checks: the printed point not used in the fit, the ODE against the closed form, the energy ledger."""
from __future__ import annotations

import argparse
import itertools
import math

import numpy as np
from scipy.integrate import solve_ivp

from lfphys.core.data import COPPER_IACS as CU
from lfphys.theories.models.instruments_electric import INSTRUMENTS, Multimeter

RPM = 2 * math.pi / 60
G = 9.81


def from_sheet(V, n0, I0, n1, I1):
    """k (V s/rad) and R (ohm) from two printed points at the voltage V: V = R I + k w at both."""
    w0, w1 = n0 * RPM, n1 * RPM
    k = V * (I1 - I0) / (I1 * w0 - I0 * w1)
    return k, (V - k * w0) / I0


def steady(V, m, r, k, R, I0, viscous=False, w0=5800 * RPM):
    """The steady lift: (I, w, v, eta); None if it stalls. ``viscous``: the no-load torque k I0 taken as proportional to
    the speed instead of constant (the other end of what the two printed points allow)."""
    M = m * G * r
    if viscous:
        b = k * I0 / w0
        w = (k * V / R - M) / (b + k * k / R)
        I = (V - k * w) / R
    else:
        I = M / k + I0
        w = (V - R * I) / k
    if w <= 0:
        return None
    return I, w, w * r, M * w / (V * I)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--r", type=float, default=0.007, help="the pulley's radius at the thread, m (ASSUMED from the photograph; band 5-9 mm)")
    ap.add_argument("--J", type=float, default=1.0e-6, help="the rotor's inertia, kg m^2 (ASSUMED, band 0.5-2e-6)")
    ap.add_argument("--L", type=float, default=3e-3, help="the winding's inductance, H (ASSUMED, band 1-5 mH)")
    a = ap.parse_args()
    k, R = from_sheet(12, 5800, .08, 4750, .35)
    I0 = .08
    print("(1) k %.5f V s/rad, R %.3f ohm; not used: M(0.35 A) = k (I - I0) = %.3f mN m (printed 5.0); P_out %.3f W (2.5);"
          " best-efficiency current sqrt(I0 I_stall) %.3f A (0.35); eta_max %.3f" % (k, R, 1e3 * k * .27, k * .27 * 4750 * RPM,
          math.sqrt(I0 * 12 / R), (1 - math.sqrt(I0 * R / 12)) ** 2))
    print("    which loss the sheet's torque prefers: constant gives %.3f mN m (%+.1f %%), proportional to the speed %.3f (%+.1f %%)" % (
        1e3 * k * .27, 100 * (k * .27 / 5e-3 - 1), 1e3 * k * (.35 - .08 * 4750 / 5800), 100 * (k * (.35 - .08 * 4750 / 5800) / 5e-3 - 1)))
    print("    stall at 12 / 6 / 4 V: I %.2f / %.2f / %.2f A, torque %.1f / %.1f / %.1f mN m, heat %.1f / %.1f / %.1f W" % (
        12 / R, 6 / R, 4 / R, *(1e3 * k * (v / R - I0) for v in (12, 6, 4)), *(v * v / R for v in (12, 6, 4))))
    print("(2) steady lift, r %.1f mm, h 0.80 m: V, m -> I (A), v (m/s), t (s), eta (%%) [friction constant | viscous]" % (a.r * 1e3))
    for V in (3., 4., 5., 6., 8., 12.):
        for m in (.02, .05, .1, .15, .2):
            o = []
            for vis in (False, True):
                s = steady(V, m, a.r, k, R, I0, vis)
                o.append("stalls, I %.3f" % (V / R) if s is None else "%.3f %.3f %.2f %.1f" % (s[0], s[2], .8 / s[2], 100 * s[3]))
            print(f"    {V:4.1f} V {m*1e3:3.0f} g: {o[0]} | {o[1]}")
    print("    stall load at 4, 5, 6, 12 V, g:", [round(1e3 * k * (v / R - I0) / (G * a.r)) for v in (4, 5, 6, 12)],
          "; load of the best efficiency, g:", [round(1e3 * k * (math.sqrt(I0 * v / R) - I0) / (G * a.r)) for v in (4, 5, 6, 12)],
          "eta there, %:", [round(100 * (1 - math.sqrt(I0 * R / v)) ** 2, 1) for v in (4, 5, 6, 12)])
    print("    the pulley's band at 100 g: r 5 / 7 / 9 mm:", {V: [None if (s := steady(V, .1, r, k, R, I0)) is None else (round(s[2], 2), round(100 * s[3], 1)) for r in (.005, .007, .009)] for V in (4., 5., 6.)})
    # the start: L I' = V - R I - k w; (J + m r^2) w' = k I - k I0 - m g r, the weight on the table till the torque lifts it
    def run(V, m, r=a.r, J=a.J, L=a.L, h=.8, rt=1e-10):
        Je = J + m * r * r

        hold = m * G * r + k * I0                 # the torque that starts the lift (static friction = running)
        ts = -L / R * math.log(1 - hold * R / (k * V))   # phase 1, closed form: the rotor at rest, I = V/R (1 - e^(-Rt/L))
        i1 = hold / k
        W1 = V * V / R * (ts - L / R * (1 - math.exp(-R * ts / L)))
        H1 = W1 - .5 * L * i1 * i1

        def f(t, y):
            I, w, x, W, H = y
            return [(V - R * I - k * w) / L, (k * I - hold) / Je, w * r, V * I, R * I * I]
        ev = lambda t, y: y[2] - h
        ev.terminal = True
        s = solve_ivp(f, (ts, 60), [i1, 0, 0, W1, H1], method="LSODA", rtol=rt, atol=1e-11, events=ev)
        return s, Je
    for V, m in ((4., .1), (6., .1), (6., .05)):
        s, Je = run(V, m)
        I, w, x, W, H = s.y[:, -1]
        st = steady(V, m, a.r, k, R, I0)
        E = m * G * x + .5 * Je * w * w + H + .5 * a.L * I * I + k * I0 * x / a.r
        i95 = np.argmax(s.y[1] > .95 * st[1])
        print("(3) start %.0f V %.0f g: peak I %.3f A at %.1f ms, 95 %% of the speed after %.0f ms and %.1f mm; lift %.3f s (steady %.3f); final w %.2f (closed %.2f);"
              " ledger %.1e; eta over the whole lift %.1f %%, steady %.1f %%" % (V, m * 1e3, s.y[0].max(), 1e3 * s.t[np.argmax(s.y[0])], 1e3 * s.t[i95], 1e3 * s.y[2][i95],
              s.t[-1], .8 / st[2], w, st[1], (W - E) / W, 100 * m * G * .8 / W, 100 * st[3]))
    for J, L in ((.5e-6, 1e-3), (2e-6, 5e-3)):
        s, _ = run(4., .1, J=J, L=L); print("    band J %.1e L %.0e: peak I %.3f A, lift %.3f s" % (J, L, s.y[0].max(), s.t[-1]))
    # reading errors of the student's efficiency: a stopwatch 0.1-0.2 s, a ruler 5 mm
    for V in (4., 5., 6.):
        st = steady(V, .1, a.r, k, R, I0)
        print("(4) %.0f V, 100 g: t %.2f s, eta %.1f %%; a stopwatch's +-0.2 s changes it by %.0f %% of itself, 5 mm of 0.8 m by 0.6 %%" % (V, .8 / st[2], 100 * st[3], 100 * .2 * st[2] / .8))
    # what the printed digits leave open: n to +-25 rpm (5800, 4750 are multiples of 50), I to +-0.005 A, the sets whose torque and power print as 5.0 mN m and 2.5 W
    q = np.linspace(-1, 1, 11); sets = []
    for u in itertools.product(q, repeat=4):
        n1 = 4750 + 25 * u[2]; kk, RR = from_sheet(12, 5800 + 25 * u[0], .08 + .005 * u[1], n1, .35 + .005 * u[3])
        M = kk * (.27 + .005 * (u[3] - u[1]))
        if 4.95e-3 <= M <= 5.05e-3 and 2.45 <= M * n1 * RPM <= 2.55:
            sets.append((kk, RR, .08 + .005 * u[1]))
    print("(6) the sheet's rounding: %d of %d sets keep 5.0 mN m and 2.5 W: k %.5f-%.5f, R %.2f-%.2f ohm" % (len(sets), len(q) ** 4, min(t[0] for t in sets), max(t[0] for t in sets), min(t[1] for t in sets), max(t[1] for t in sets)))
    f = lambda o: "t %.2f-%.2f s, eta %.1f-%.1f %%%s" % (min(.8 / x[2] for x in o if x), max(.8 / x[2] for x in o if x), 100 * min(x[3] for x in o if x), 100 * max(x[3] for x in o if x), "" if all(o) else " (some stall)")
    for V, m in ((4., .1), (5., .1), (6., .1), (3., .05), (4., .05), (5., .05), (12., .1)):
        o = [steady(V, m, a.r, *t) for t in sets]
        w = [steady(V, m, a.r, k, R * (1 + CU["alpha20"] * dT), I0) for dT in (10, 20)]
        r_ = [steady(V, m, r, k, R, I0) for r in (.005, .009)]
        st = steady(V, m, a.r, k, R, I0)
        print("    %.0f V %.0f g: t %.2f s, eta %.1f %% | rounding: %s | the winding 10, 20 K warmer: %s | r 5, 9 mm: %s" % (V, m * 1e3, .8 / st[2], 100 * st[3], f(o),
              ["%.2f s %.1f %%" % (.8 / x[2], 100 * x[3]) if x else "stalls" for x in w], ["%.2f s %.1f %%" % (.8 / x[2], 100 * x[3]) if x else "stalls" for x in r_]))
    # the 87V in a run: its one-pole display, read at 4 updates a second whose phase against the switch is free
    mm = Multimeter("fluke_87v"); tau = mm.response_tau("dc"); up = INSTRUMENTS["fluke_87v"]["data"]["updates_per_s"]
    print("(7) the ammeter (87V, 6 A range, a pole of %.0f ms, %.0f updates a second) from the switch; the steady current in brackets" % (1e3 * tau, up))
    for V, m in ((4., .1), (5., .1), (6., .1), (4., .05), (3., .05)):
        s, Je = run(V, m); st = steady(V, m, a.r, k, R, I0)
        ts = -a.L / R * math.log(1 - (m * G * a.r + k * I0) * R / (k * V)); t0 = np.linspace(0, ts, 40)[:-1]
        t = np.concatenate([[-1.0, -1e-9], t0, s.t]); y = np.concatenate([[0, 0], V / R * (1 - np.exp(-R * t0 / a.L)), s.y[0]])
        rd = lambda x: mm.read_dc(t, y, at=x, quantity="A", terminal="A", range=6.0).value
        near = [x for x in np.arange(0, s.t[-1], .01) if all(abs(rd(z) - st[0]) < .02 * st[0] for z in np.arange(x, s.t[-1], .02))]
        print("    %.0f V %.0f g: lift %.2f s, updates in it %d or %d; readings 0.25 s apart, the first after 0.05 s: %s (%.3f A); after 0.20 s: %s; within 2 %% of the steady value from %s s on" % (
            V, m * 1e3, s.t[-1], int(s.t[-1] * up), int(s.t[-1] * up) + 1, [round(rd(x), 3) for x in np.arange(.05, s.t[-1], .25)][:6], st[0], [round(rd(x), 3) for x in np.arange(.20, s.t[-1], .25)][:6], "%.2f" % near[0] if near else "never"))
        xs = np.interp([s.t[-1] - .5, s.t[-1]], s.t, s.y[2]) if s.t[-1] > .5 else [0, .8]
        half = np.interp(.4, s.y[2], s.t); t2 = s.t[-1] - half
        print("        timed over the upper 0.40 m only: %.2f s, eta %.1f %% (steady %.1f %%); a stopwatch's +-0.2 s is %.0f %% of it" % (t2, 100 * m * G * .4 / (V * st[0] * t2), 100 * st[3], 20 / t2))
    print("(5) reversed polarity: M and w change sign, the weight side: the thread unwinds; lowering 100 g with the supply off through R_ext: w = ")
    for Rx in (0., 10.):
        I = max(m0 := (.1 * G * a.r / k - I0), 0); w = I * (R + Rx) / k
        print("    R_ext %.0f ohm: generator current %.3f A, v %.2f m/s, power out %.3f W" % (Rx, I, w * a.r, I * I * Rx))
