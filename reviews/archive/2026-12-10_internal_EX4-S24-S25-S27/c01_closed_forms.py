# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C01 (review R-S4a): the numbers S24, S25 and S27 state, recomputed by routes independent of the worlds' and the
engine's code. Nothing here imports the worlds or the engine's models; the parts' data are typed in from the values the
engine's modules quote from their sources (each named below), so that a transcription in a world would show.

(a) the shared parts: a lead 0.5 m of 0.5 mm² annealed copper (IACS ρ 1.7241e-8 Ω m); the E3610A's output resistance
    (load regulation 0.01 % + 2 mV over the range's current, its manual); the 87V's burdens (1.8 Ω, 0.03 Ω, 100 Ω),
    input 10 MΩ, display response 80 % in 100 ms (τ = 0.1 s / ln 5).
(b) S24 by closed forms: the wires' R20; way 1 (U/I across the wire and the ammeter); way 3 (the ohmmeter's display);
    way 7 (the rheostat); way 8 (the 0.44 A fuse's clearing time by a log–log reading of Bussmann's curve written here);
    ways 9, 10 (a PR02's power, film and band); part 1's slope R ∥ 10 MΩ; the Watch «ohm» currents.
(c) S24's warm wires by an energy balance written here (air from Sutherland's law and the ideal gas, Churchill and
    Chu's horizontal-cylinder correlation, grey radiation, a fin correction for the two cold sockets), and a lumped
    transient of the mean temperature by Radau: brass at 3 A (way 5), brass on 1 V (Watch «warm»), constantan 0.35 mm
    at 2 A (way 6).
(d) S25 by the rules of series and parallel connection, each way of its README.
(e) S27: the E91's fitted equivalent circuit (the data of ``cell.E91`` typed in) integrated here by scipy's Radau
    (rtol 1e-10) as the full nonlinear ODE, including the charge's E(Q) and g(Q) — not the bench's linearised second
    method: the Watch's numbers, ways 1–4, 7, 8, 9, the half-discharged cell; and whether the slope of a line through
    U(I) at 1 s equals −r(1 s) of the closed form, as the drawer's «how» says.

Run: ./drun.sh c01 python /lf/reviews/2026-12-10_internal_EX4-S24-S25-S27/c01_closed_forms.py
"""
import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--part", default="abcde", help="which parts to run (default abcde)")
args = ap.parse_args()

SIG = 5.670374419e-8
# ---------------------------------------------------------------------------------------------------------------- (a)
RHO_CU = 1.7241e-8                       # Ω m, IACS annealed copper at 20 °C (NBS Handbook 100)
R_LEAD = RHO_CU * 0.5 / 0.5e-6
R_V = 10e6
BURDEN = {"uA": 100.0, "mA": 1.8, "A": 0.03}
TAU_D = 0.1 / math.log(5.0)


def r_out(U, I_max):
    return (1e-4 * U + 2e-3) / I_max


def rng(U):
    return 3.0 if U <= 8.0 else 2.0


def par(*rs):
    return 1.0 / sum(1.0 / r for r in rs)


if "a" in args.part:
    print("(a) shared parts")
    print(f"  lead 0.5 m of 0.5 mm² Cu: {R_LEAD:.6f} Ω; two leads {2 * R_LEAD:.6f} Ω")
    print(f"  E3610A r_out at 1.5 V {r_out(1.5, 3) * 1e3:.4f} mΩ, 6 V {r_out(6, 3) * 1e3:.4f} mΩ, 12 V (15 V range) "
          f"{r_out(12, 2) * 1e3:.4f} mΩ")
    print(f"  87V display τ = {TAU_D:.6f} s; 80 % at 0.1 s: {1 - math.exp(-0.1 / TAU_D):.4f}; at 0.05 s "
          f"{1 - math.exp(-0.05 / TAU_D):.4f}; at 10 ms {1 - math.exp(-0.01 / TAU_D):.4f}")

# ---------------------------------------------------------------------------------------------------------------- (b)
RHO_ISO = 49e-8                            # ISOTAN 49 µΩ cm (Isabellenhütte)
RHO_BR = 1 / 15e6                          # CuZn37, 15 MS/m (Matthey)
WIRES = {"c035": (RHO_ISO, 0.35e-3), "c05": (RHO_ISO, 0.5e-3), "c07": (RHO_ISO, 0.7e-3), "c10": (RHO_ISO, 1.0e-3),
         "brass": (RHO_BR, 0.5e-3)}


def r20(key, l=1.0):
    rho, d = WIRES[key]
    return rho * l / (math.pi * d * d / 4)


# Bussmann DMM-B-44/100 total clearing (t s, I A), as instruments_electric.FUSE_CURVES quotes it (BIF Doc #1047)
F44 = ((0.01, 2.296), (0.02, 2.155), (0.03, 2.076), (0.05, 1.973), (0.1, 1.851), (0.2, 1.743), (0.3, 1.684),
       (0.5, 1.620), (1.0, 1.547), (2.0, 1.489), (3.0, 1.472), (5.0, 1.431), (10.0, 1.387), (20.0, 1.349),
       (30.0, 1.324), (50.0, 1.297), (100.0, 1.266), (200.0, 1.243), (293.3, 1.2354))


def t_clear(I):
    pts = sorted(F44, key=lambda p: p[1])
    if I < pts[0][1]:
        return math.inf
    if I >= pts[-1][1]:
        return pts[-1][1] ** 2 * pts[-1][0] / I ** 2
    for (t0, i0), (t1, i1) in zip(pts, pts[1:]):
        if i0 <= I <= i1:
            x = (math.log(I) - math.log(i0)) / (math.log(i1) - math.log(i0))
            return math.exp(math.log(t0) + x * (math.log(t1) - math.log(t0)))


def pr02(R, U_supply, series_extra):
    """A PR02 (75 K/W, 2 W to 70 °C) of R on a supply through series_extra (Ω): its voltage, power, film, ±5 %/±250 ppm/K."""
    I = U_supply / (R + series_extra + r_out(U_supply, rng(U_supply)))
    U = I * R
    P = U * I
    tf = 20 + 75 * P
    d = 250e-6 * (tf - 20)
    return U, P, tf, R * 0.95 * (1 - d), R * 1.05 * (1 + d)


if "b" in args.part:
    print("\n(b) S24 by closed forms")
    for k in WIRES:
        print(f"  R20 {k}: {r20(k):.5f} Ω")
    print(f"  pair 0.7 mm: series {2 * r20('c07'):.5f}, parallel {r20('c07') / 2:.5f} Ω")
    for k in ("c10", "brass"):
        R = r20(k)
        print(f"  way 1 cold {k}: A input +{0.03 / R * 100:.2f} %, mA input +{1.8 / R * 100:.1f} %")
    I = 1.0 / (r20("c10") + 1.8 + 2 * R_LEAD + r_out(1, 3))
    print(f"  way 1/11: c10 on 1 V through the mA input {I:.4f} A (cold); with the A input "
          f"{1.0 / (r20('c10') + 0.03 + 2 * R_LEAD + r_out(1, 3)):.4f} A")
    for k in ("c10", "brass", "c035"):
        v = r20(k) + 2 * R_LEAD
        print(f"  way 3 ohmmeter {k}: R + 2 leads = {v:.4f} Ω → display {v:.1f}; ±(0.2 % + 2 counts) = ±{0.002 * round(v, 1) + 0.2:.4f}")
    # way 7: PHYWE 100 Ω on 4 V, mA input, the load 10 Ω, leads
    rest = 2 * R_LEAD + 1.8 + r_out(4, 3)
    RL = par(10.0, R_V)
    print(f"  way 7 ends: {4 / (100 + RL + rest):.5f} A at every x; series x=0 {4 / (RL + rest):.4f} A, x=1 "
          f"{4 / (100 + RL + rest):.5f} A")
    # divider x = 0: the load (with ammeter) in parallel with the whole winding from the slider at A
    zl = 1.8 + RL + R_LEAD                       # load branch: ammeter, load (∥ VM), lead LB (to end B)
    ztot = R_LEAD + r_out(4, 3) + par(100.0, zl) + R_LEAD
    Ia = 4 / ztot
    u_branch = Ia * par(100.0, zl)
    print(f"  way 7 divider x=0: load voltage {u_branch * RL / zl:.4f} V")
    for U in (0.5, 1.0, 2.0, 3.0, 6.0):
        for R in (20.0,):
            z = R_LEAD * 2 + r_out(U, 3) + par(R, 1.8, R_V)
            Isup = U / z
            lim = Isup > 3.0
            if lim:
                Isup = 3.0
            If = Isup * par(R, R_V) / (par(R, R_V) + 1.8)
            print(f"  way 8 ammeter across 20 Ω, mA input, {U:g} V: supply {Isup:.4f} A{' (limit)' if lim else ''}, "
                  f"fuse {If:.4f} A, clears in {t_clear(If):.4g} s")
    for R in (10.0, 20.0, 47.0, 100.0):
        If = 3.0 * R / (R + 1.8)
        print(f"  way 8 at 6 V (3 A limit), {R:g} Ω: fuse {If:.4f} A, clears in {t_clear(If) * 1e3:.3g} ms")
    print(f"  the 0.44 A fuse at 1.235 A clears in {t_clear(1.2354):.4g} s (the curve's end)")
    print(f"  way 8 A input across 20 Ω on 3 V: ammeter {3.0 * 20 / 20.03:.4f} A")
    U, P, tf, lo, hi = pr02(10.0, 4.0, 1.8 + 2 * R_LEAD)
    print(f"  way 9: 10 Ω on 4 V through the mA input: U {U:.4f} V, P {P:.4f} W, film {tf:.1f} °C, band {lo:.3f}–{hi:.3f} Ω")
    for Us in (5.0, 5.5, 6.0):
        U, P, tf, lo, hi = pr02(10.0, Us, 0.03 + 2 * R_LEAD)
        print(f"  way 10: 10 Ω on {Us:g} V through the A input: U {U:.4f} V (limit √(2·10) = {math.sqrt(20):.3f}), "
              f"P {P:.4f} W, film {tf:.1f} °C")
    for R in (10.0, 20.0, 47.0, 100.0):
        print(f"  part 1 slope {R:g} Ω: R ∥ 10 MΩ = {par(R, R_V):.7f} Ω")
    R05 = r20("c05")
    for U in (1, 2, 4, 6):
        print(f"  Watch ohm: c05 on {U} V, A input, cold: {U / (R05 + 0.03 + 2 * R_LEAD + r_out(U, 3)):.4f} A")

# ---------------------------------------------------------------------------------------------------------------- (c)


def air(T):
    """Air at 1 atm: Sutherland's viscosity, a Sutherland-type conductivity (Kadoya-free textbook form), ideal gas."""
    mu = 1.458e-6 * T ** 1.5 / (T + 110.4)
    k = 2.646e-3 * T ** 1.5 / (T + 245.4 * 10 ** (-12 / T))
    rho = 101325 / (287.05 * T)
    cp = 1006.0
    return mu / rho, k / (rho * cp), k, mu * cp / k


def h_cc(d, Ts, Ta):
    Tf = 0.5 * (Ts + Ta)
    nu, al, k, Pr = air(Tf)
    Ra = 9.80665 * (1 / Tf) * (Ts - Ta) * d ** 3 / (nu * al)
    Nu = (0.60 + 0.387 * Ra ** (1 / 6) / (1 + (0.559 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2
    return Nu * k / d


def wire_steady(d, l, P_of_T, k_w, eps=0.56, Ta=293.15):
    """The mean temperature of a wire heated by P_of_T(T) (W), lateral convection and radiation, its two ends at Ta
    (fin correction θ̄ = θ∞ (1 − tanh x / x), x = m l / 2)."""
    A = math.pi * d * d / 4
    S = math.pi * d * l

    def lat(T):
        return S * (h_cc(d, T, Ta) * (T - Ta) + eps * SIG * (T ** 4 - Ta ** 4))

    Tinf = brentq(lambda T: P_of_T(T) - lat(T), Ta + 1e-6, Ta + 900)
    Hlin = lat(Tinf) / (Tinf - Ta) / l               # W/(m K), lateral, linearised
    m = math.sqrt(Hlin / (k_w * A))
    x = m * l / 2
    return Ta + (Tinf - Ta) * (1 - math.tanh(x) / x), Tinf, Hlin * l


if "c" in args.part:
    print("\n(c) S24's warm wires by an energy balance written here (ε 0.56, the band's high end the world uses)")
    a_br = 0.0017
    Rb = r20("brass")
    Tm, Ti, G = wire_steady(0.5e-3, 1.0, lambda T: 9.0 * Rb * (1 + a_br * (T - 293.15)), 120.0)
    C = 8440 * 377 * math.pi * 0.25e-6 / 4
    print(f"  way 5 brass at 3 A: mean {Tm - 273.15:.1f} °C (infinite wire {Ti - 273.15:.1f}), R/R20 − 1 = "
          f"{a_br * (Tm - 293.15) * 100:.2f} %; heat capacity {C:.4f} J/K, τ ≈ C/(G − I²R20α) = "
          f"{C / (G - 9 * Rb * a_br):.2f} s")
    S_ = math.pi * 0.5e-3

    def latT(T):
        return S_ * (h_cc(0.5e-3, T, 293.15) * (T - 293.15) + 0.56 * SIG * (T ** 4 - 293.15 ** 4))
    dT = 1e-3
    Ginf = (latT(Ti + dT) - latT(Ti - dT)) / (2 * dT)
    print(f"    small-signal: d(lateral)/dT at the infinite wire's {Ti - 273.15:.1f} °C = {Ginf:.5f} W/K; "
          f"τ = C/(dlat/dT / fin − I²R20α) = {C / (Ginf * (Ti - 293.15) / (Tm - 293.15) - 9 * Rb * a_br):.2f} s")
    for eps in (0.03,):
        Tm2, _, _ = wire_steady(0.5e-3, 1.0, lambda T: 9.0 * Rb * (1 + a_br * (T - 293.15)), 120.0, eps=eps)
        print(f"    with ε {eps}: {Tm2 - 273.15:.1f} °C")
    # Watch «warm»: brass on 1 V through the A input and the leads: a lumped transient of the mean temperature
    Rs = 0.03 + 2 * R_LEAD + r_out(1, 3)

    def P_br(T):
        R = Rb * (1 + a_br * (T - 293.15))
        return (1.0 / (R + Rs)) ** 2 * R
    Tm1, Ti1, G1 = wire_steady(0.5e-3, 1.0, P_br, 120.0)
    fin = (Tm1 - 293.15) / (Ti1 - 293.15)

    def rhs(t, y):
        T = y[0]
        _tm, _ti, Glat = None, None, None
        S = math.pi * 0.5e-3
        lat = S * (h_cc(0.5e-3, T, 293.15) * (T - 293.15) + 0.56 * SIG * (T ** 4 - 293.15 ** 4)) if T > 293.15 + 1e-9 else 0.0
        return [(P_br(T) - lat / fin) / C]
    sol = solve_ivp(rhs, (0, 30), [293.15], method="Radau", rtol=1e-9, atol=1e-9, dense_output=True)
    for tt in (1.0, 30.0):
        T = float(sol.sol(tt)[0])
        R = Rb * (1 + a_br * (T - 293.15))
        print(f"  Watch warm: brass on 1 V at {tt:g} s: {T - 273.15:.1f} °C, I = {1.0 / (R + Rs):.4f} A "
              f"(lumped, ends folded in as a constant fin factor {fin:.4f})")
    R1 = Rb * (1 + a_br * (float(sol.sol(1.0)[0]) - 293.15))
    R30 = Rb * (1 + a_br * (float(sol.sol(30.0)[0]) - 293.15))
    print(f"    R(30 s)/R(1 s) − 1 = {(R30 / R1 - 1) * 100:.2f} %; steady {Tm1 - 273.15:.1f} °C")
    Rc = r20("c035")
    Tm3, Ti3, _ = wire_steady(0.35e-3, 1.0, lambda T: 4.0 * Rc, 23.0)
    print(f"  way 6 constantan 0.35 mm at 2 A (R taken constant, ISOTAN): mean {Tm3 - 273.15:.1f} °C (infinite "
          f"{Ti3 - 273.15:.1f}); with ε 0.03: "
          f"{wire_steady(0.35e-3, 1.0, lambda T: 4.0 * Rc, 23.0, eps=0.03)[0] - 273.15:.1f} °C")
    print(f"    the supply at 12 V on the 15 V range would drive {12 / (Rc + 0.03 + 2 * R_LEAD):.3f} A cold: limited to 2 A")

# ---------------------------------------------------------------------------------------------------------------- (d)


def s25(U, topo, R, vm, am, inp):
    """The S25 bench by the rules of connection: returns (I main, U at vm's place, I at am's place)."""
    RA = BURDEN[inp]
    z = {k: (par(v, R_V) if vm == k else v) for k, v in R.items()}
    zb = {k: z[k] + (RA if am == k else 0.0) for k in R}
    if topo == "series":
        znet = z["R1"] + z["R2"]
    elif topo == "parallel":
        znet = par(zb["R1"], zb["R2"])
    else:
        znet = z["R1"] + par(zb["R2"], zb["R3"])
    zab = par(znet, R_V) if vm == "all" else znet
    I = U / (r_out(U, 3) + 2 * R_LEAD + (RA if am == "main" else 0) + zab)
    Uab = I * zab
    In = Uab / znet
    out_v, out_i = None, None
    if topo == "series":
        Ur = {k: In * z[k] for k in ("R1", "R2")}
        br = {}
    elif topo == "parallel":
        br = {k: Uab / zb[k] for k in ("R1", "R2")}
        Ur = {k: br[k] * z[k] for k in ("R1", "R2")}
    else:
        Ur = {"R1": In * z["R1"]}
        u23 = In * par(zb["R2"], zb["R3"])
        br = {k: u23 / zb[k] for k in ("R2", "R3")}
        Ur.update({k: br[k] * z[k] for k in ("R2", "R3")})
    out_v = Uab if vm == "all" else Ur.get(vm)
    out_i = I if am == "main" else br.get(am)
    return I, out_v, out_i


if "d" in args.part:
    print("\n(d) S25 by the rules of series and parallel connection")
    LOW = {"R1": 10.0, "R2": 20.0}
    HIGH = {"R1": 1e6, "R2": 1e6}
    MID = {"R1": 100e3, "R2": 200e3}
    for U in (3.0, 6.0, 9.0):
        u = [s25(U, "series", LOW, v, "none", "mA")[1] for v in ("R1", "R2", "all")]
        h = [s25(U, "series", HIGH, v, "none", "mA")[1] for v in ("R1", "R2", "all")]
        m = [s25(U, "series", MID, v, "none", "mA")[1] for v in ("R1", "R2", "all")]
        print(f"  way 1/2 at {U:g} V: low {u[0]:.5f} + {u[1]:.5f} = {u[0] + u[1]:.5f} vs {u[2]:.5f}; 1 MΩ "
              f"{h[0]:.5f} + {h[1]:.5f} = {h[0] + h[1]:.5f} vs {h[2]:.5f} ({(h[0] + h[1]) / h[2] - 1:+.4%}); "
              f"100/200 kΩ {(m[0] + m[1]) / m[2] - 1:+.4%}")
    for inp in ("mA", "A"):
        mm = s25(3.0, "parallel", LOW, "all", "main", inp)
        b1 = s25(3.0, "parallel", LOW, "all", "R1", inp)
        b2 = s25(3.0, "parallel", LOW, "all", "R2", inp)
        print(f"  way 3/4 {inp} input: main {mm[2]:.5f} A (U {mm[1]:.4f}), branches {b1[2]:.5f} + {b2[2]:.5f} = "
              f"{b1[2] + b2[2]:.5f} ({(b1[2] + b2[2]) / mm[2] - 1:+.3%}); U with the ammeter in R1's branch {b1[1]:.4f}")
    for U in (0.5, 1.0, 3.0):
        print(f"  way 5 µA input main line on the 10 Ω pair at {U:g} V: {s25(U, 'parallel', LOW, 'all', 'main', 'uA')[2] * 1e3:.4f} mA;"
              f" R1 branch {s25(U, 'parallel', LOW, 'all', 'R1', 'uA')[2] * 1e3:.4f} mA; mA input main "
              f"{s25(U, 'parallel', LOW, 'all', 'main', 'mA')[2] * 1e3:.3f} mA")
    print(f"  way 6 100k ∥ 200k at 3 V, µA input: main {s25(3, 'parallel', MID, 'all', 'main', 'uA')[2] * 1e6:.3f} µA, "
          f"R1 {s25(3, 'parallel', MID, 'all', 'R1', 'uA')[2] * 1e6:.3f}, R2 {s25(3, 'parallel', MID, 'all', 'R2', 'uA')[2] * 1e6:.3f} µA")
    print(f"  way 7 1M ∥ 1M at 3 V, µA input: main {s25(3, 'parallel', HIGH, 'all', 'main', 'uA')[2] * 1e6:.3f} µA, "
          f"R1 {s25(3, 'parallel', HIGH, 'all', 'R1', 'uA')[2] * 1e6:.3f} µA")
    U0 = s25(3, "parallel", LOW, "all", "main", "mA")[1]
    print(f"  way 8: the voltmeter at 0.1 s {U0 * (1 - math.exp(-0.1 / TAU_D)):.4f} of {U0:.4f} V")
    MIX = {"R1": 10.0, "R2": 20.0, "R3": 47.0}
    w = s25(6, "mixed", MIX, "all", "main", "mA")
    print(f"  way 9: U {w[1]:.4f} V, I {w[2]:.5f} A, U/I {w[1] / w[2]:.4f} Ω (R1 + R2∥R3 = {10 + par(20, 47):.4f}); "
          f"U1 {s25(6, 'mixed', MIX, 'R1', 'main', 'mA')[1]:.4f}, U23 {s25(6, 'mixed', MIX, 'R2', 'main', 'mA')[1]:.4f}; "
          f"branches {s25(6, 'mixed', MIX, 'all', 'R2', 'mA')[2]:.5f} + {s25(6, 'mixed', MIX, 'all', 'R3', 'mA')[2]:.5f}")
    M3 = {"R1": 1e6, "R2": 1e6, "R3": 1e6}
    u1, u2, u = (s25(6, "mixed", M3, v, "main", "uA")[1] for v in ("R1", "R2", "all"))
    print(f"  way 10: {u1:.4f} + {u2:.4f} = {u1 + u2:.4f} vs {u:.4f} ({(u1 + u2) / u - 1:+.3%})")
    st = [s25(6, "series", LOW, "R1", "main", "mA"), s25(6, "series", LOW, "R2", "main", "mA")]
    print(f"  Watch story: U1 {st[0][1]:.4f}, I {st[0][2] * 1e3:.2f} mA, U2 {st[1][1]:.4f}, all "
          f"{s25(6, 'series', LOW, 'all', 'main', 'mA')[1]:.4f}; 1 MΩ µA: U1 {s25(6, 'series', HIGH, 'R1', 'main', 'uA')[1]:.4f}, all "
          f"{s25(6, 'series', HIGH, 'all', 'main', 'uA')[1]:.5f}")
    print(f"  the refusal 10 Ω ∥ 20 Ω on 6 V, A input main: P(10 Ω) = "
          f"{s25(6, 'parallel', LOW, 'R1', 'main', 'A')[1] ** 2 / 10:.3f} W (voltmeter on R1), film "
          f"{20 + 75 * s25(6, 'parallel', LOW, 'all', 'main', 'A')[1] ** 2 / 10:.1f} °C")

# ---------------------------------------------------------------------------------------------------------------- (e)
# the E91 as lfphys.theories.models.cell.E91 states it (fitted by ecell_fit.py; typed in here)
FAST = {"R0": 0.083036, "R1": 0.034134, "tau1": 0.006511, "R2": 0.074511, "tau2": 0.317554}
R_T = ([-39.9, -34.8, -30.0, -24.8, -22.4, -17.7, -10.1, -5.3, -0.2, 9.8, 20.1, 25.3, 30.9, 35.6, 40.0, 43.2, 47.6, 50.0],
       [0.9038, 0.77078, 0.63776, 0.50405, 0.45111, 0.37103, 0.30022, 0.27377, 0.24733, 0.18513, 0.14076, 0.12288,
        0.11361, 0.105, 0.09643, 0.08712, 0.07855, 0.07855])
GQ = ([0.0, 0.0759, 0.2278, 0.3797, 0.5316, 0.6834, 0.8353, 0.9872, 1.1391, 1.2909, 1.4428, 1.5947, 1.7466, 1.8984,
       2.0503, 2.2022, 2.3541, 2.5059, 2.6578],
      [1.0, 1.0, 1.11755, 1.21542, 1.31329, 1.41117, 1.50878, 1.50878, 1.58225, 1.70453, 1.99789, 2.40135, 3.12252,
       3.61163, 3.85618, 3.92643, 4.07617, 4.61713, 4.78507])
EQ = ([0.0, 0.02, 0.05, 0.15, 0.3, 0.5, 0.8, 1.1, 1.4, 1.7, 2.0, 2.25, 2.45, 2.6, 2.75],
      [1.61446, 1.58069, 1.48696, 1.46729, 1.44066, 1.41533, 1.39117, 1.36528, 1.34662, 1.32596, 1.26621, 1.19545,
       1.11884, 1.06832, 1.01922])
SLOW = {"Q": [0.0, 0.75, 1.5, 2.0, 2.4, 2.75], "R": [0.7017, 0.88443, 1.1456, 1.84051, 3.2093, 5.51075], "C": 13869.0,
        "Ea": 28244.4}
Q_END = 2.7165


class Cell:
    def __init__(self, Q0_Ah=0.0, T_C=21.0):
        fT = PchipInterpolator(*R_T)
        self.ff = float(fT(T_C)) / float(fT(21.0))
        self.fs = math.exp(SLOW["Ea"] / 8.314462618 * (1 / (T_C + 273.15) - 1 / 294.15))
        self.E = PchipInterpolator(*EQ)
        self.g = PchipInterpolator(*GQ)
        self.R3 = PchipInterpolator(SLOW["Q"], np.log10(SLOW["R"]))
        self.Q0 = Q0_Ah * 3600
        self.C = [FAST["tau1"] / (FAST["R1"] * self.ff), FAST["tau2"] / (FAST["R2"] * self.ff), SLOW["C"] / self.fs]

    def R(self, q):
        qa = (self.Q0 + q) / 3600
        g = float(self.g(qa))
        return [FAST["R0"] * self.ff * g, FAST["R1"] * self.ff * g, FAST["R2"] * self.ff * g,
                self.fs * 10 ** float(self.R3(qa))]

    def emf(self, q):
        return float(self.E((self.Q0 + q) / 3600))

    def r_step(self, t):
        R = self.R(0.0)
        return R[0] + sum(R[k + 1] * (1 - math.exp(-t / (R[k + 1] * self.C[k]))) for k in range(3))


def run_cell(cell, Rext, t_end, t_open=None, ts=(), displays=False):
    """The loop cell + Rext (closed at 0; opened at t_open: then only the voltmeter's 10 MΩ) by Radau. y = v1, v2, v3,
    q (and the two displays). Returns {t: (U, I, E(q))} at ts."""
    state = {"open": False}

    def cur(t, y):
        R = cell.R(y[3])
        rl = R_V if state["open"] else Rext
        return (cell.emf(y[3]) - y[0] - y[1] - y[2]) / (R[0] + rl), R

    def rhs(t, y):
        i, R = cur(t, y)
        dy = [(i - y[k] / R[k + 1]) / cell.C[k] for k in range(3)] + [i]
        if displays:
            U = cell.emf(y[3]) - y[0] - y[1] - y[2] - R[0] * i
            dy += [(U - y[4]) / TAU_D, (i - y[5]) / TAU_D]
        return dy

    y0 = [0, 0, 0, 0] + ([cell.emf(0.0), 0.0] if displays else [])
    out = {}
    segs = [(0.0, t_open if t_open else t_end)] + ([(t_open, t_end)] if t_open else [])
    y = y0
    for j, (a, b) in enumerate(segs):
        state["open"] = j == 1
        tin = sorted(x for x in ts if a <= x <= b and (j == 0 or x > a))
        sol = solve_ivp(rhs, (a, b), y, method="Radau", rtol=1e-10, atol=1e-13, t_eval=tin or None, first_step=1e-9,
                        max_step=max(1e-3, (b - a) / 200))
        for k, t in enumerate(sol.t):
            yy = sol.y[:, k]
            i, R = cur(t, yy)
            U = cell.emf(yy[3]) - yy[0] - yy[1] - yy[2] - R[0] * i
            out[float(t)] = (U, i, cell.emf(yy[3]), list(yy[4:6]) if displays else None)
        y = sol.y[:, -1]
    return out


if "e" in args.part:
    print("\n(e) S27: the E91's fitted circuit as a full nonlinear ODE (scipy Radau)")
    fresh = Cell()
    E0 = fresh.emf(0)
    print(f"  fresh: E(0) {E0:.5f} V, r(1 ms) {fresh.r_step(1e-3):.5f}, r(0.1 s) {fresh.r_step(0.1):.5f}, "
          f"r(1 s) {fresh.r_step(1.0):.5f}, r(60 s) {fresh.r_step(60.0):.5f} Ω; τ3 {fresh.R(0)[3] * fresh.C[2] / 3600:.3f} h")
    LOOP_A = 2 * R_LEAD + 0.03
    o = run_cell(fresh, 1.0 + LOOP_A, 60.0, t_open=20.0, ts=(1e-6, 1e-3, 1.0, 20.0, 21.0))
    for t in (1e-6, 1e-3, 1.0, 20.0):
        U, I, E, _ = o[t]
        print(f"  Watch: fresh on 1 Ω, t = {t:g} s: U {U:.4f} V, I {I:.4f} A, (E0 − U)/I {(E0 - U) / I:.4f} Ω, E(q) {E:.4f} V")
    U, I, E, _ = o[21.0]
    print(f"  Watch: opened at 20 s, at 21 s: U {U:.4f} V (E(q) {E:.4f} V)")
    U1, I1, E1, _ = o[1.0]
    U20, I20, E20, _ = o[20.0]
    print(f"    between 1 s and 20 s U fell {(U1 - U20) * 1e3:.2f} mV, of which E(q) {(E1 - E20) * 1e3:.2f} mV")
    o10 = run_cell(fresh, 10.0 + LOOP_A, 1.0, ts=(1.0,))
    print(f"  fresh on 10 Ω (+ loop) at 1 s: {o10[1.0][0]:.4f} V")
    # way 1, 3: the line through U(I) at 1 s and at 60 s over the six loads
    for tt in (1.0, 60.0):
        us, ii = [], []
        for RL in (20.0, 10.0, 5.0, 2.0, 1.0, 0.5):
            oo = run_cell(fresh, RL + LOOP_A, tt, ts=(tt,))
            us.append(oo[tt][0])
            ii.append(oo[tt][1])
        a, b = np.polyfit(ii, us, 1)
        print(f"  ways 1/3: the true U(I) at {tt:g} s over the six loads: least-squares line slope {a:.5f} Ω, intercept "
              f"{b:.5f} V; −r({tt:g} s) of the closed form {-fresh.r_step(tt):.5f}; (E0−U)/I per load "
              f"{', '.join(f'{(E0 - u) / i:.4f}' for u, i in zip(us, ii))}")
    # way 9: the displays at 10 ms
    us, ii = [], []
    for RL in (20.0, 10.0, 5.0, 2.0, 1.0, 0.5):
        oo = run_cell(fresh, RL + LOOP_A, 0.01, ts=(0.01,), displays=True)
        us.append(oo[0.01][3][0])
        ii.append(oo[0.01][3][1])
        if RL == 10.0:
            print(f"  way 9: on 10 Ω at 10 ms the ammeter's display {oo[0.01][3][1]:.4f} A where {oo[0.01][1]:.4f} A flows")
    a, b = np.polyfit(ii, us, 1)
    print(f"  way 9: the line through the displays at 10 ms: slope {a:.4f} Ω (r(10 ms) closed form {fresh.r_step(0.01):.4f})")
    # way 4: the short through the A input
    o = run_cell(fresh, LOOP_A, 60.0, ts=(1.0, 60.0))
    print(f"  way 4: short (A input + leads {LOOP_A:.5f} Ω): I(1 s) {o[1.0][1]:.4f} A, E0/I {E0 / o[1.0][1]:.4f} Ω, "
          f"(E0 − U)/I {(E0 - o[1.0][0]) / o[1.0][1]:.4f} Ω; I(60 s) {o[60.0][1]:.4f} A, charge {0:.0f}")
    o = run_cell(fresh, 2 * R_LEAD + 1.8, 1.0, ts=(1.0,))
    print(f"  way 5: short through the mA input at 1 s: {o[1.0][1]:.4f} A (the fuse's curve ends at 1.2354 A)")
    cold = Cell(T_C=-20.0)
    o = run_cell(cold, 1.0 + LOOP_A, 1.0, ts=(1.0,))
    print(f"  way 7: −20 °C on 1 Ω at 1 s: (E − U)/I {(cold.emf(0) - o[1.0][0]) / o[1.0][1]:.4f} Ω "
          f"(fast ×{cold.ff:.4f}, slow ×{cold.fs:.4f})")
    half = Cell(Q0_Ah=0.5 * Q_END)
    o = run_cell(half, 1.0 + LOOP_A, 1.0, ts=(1.0,))
    print(f"  half: E {half.emf(0):.5f} V, on 1 Ω at 1 s (E − U)/I {(half.emf(0) - o[1.0][0]) / o[1.0][1]:.4f} Ω")
    # way 8: the artificial cell's power into the rheostat at 1 s
    for RL in (20.0, 10.0, 5.0, 2.0, 1.0, 0.5):
        oo = run_cell(fresh, RL + LOOP_A + 4.7, 1.0, ts=(1.0,))
        I = oo[1.0][1]
        print(f"  way 8: artificial cell, load {RL:g} Ω: P_load {I * I * RL:.4f} W")
    print(f"  way 2: −(r(1 s) + 0.03 + R_lead) = {-(fresh.r_step(1.0) + 0.03 + R_LEAD):.4f}; mA "
          f"{-(fresh.r_step(1.0) + 1.8 + R_LEAD):.4f}; artificial −(r + 4.7) = {-(fresh.r_step(1.0) + 4.7):.4f} Ω")
    I05 = run_cell(fresh, 0.5 + 2 * R_LEAD + 1.8, 1.0, ts=(1.0,))[1.0][1]
    print(f"  way 2 mA at 0.5 Ω: {I05:.4f} A (OL above 0.6 A)")
    # the heat inside the cell during the 60 s short through the A input (R0 i² + Σ v_k²/R_k), and the adiabatic rise of a
    # 23 g cell (the E91 sheet's typical weight) at about 1 J/(g K) (an estimate for an alkaline cell, not a sheet value)
    def heat(Rext, t_end):
        o = run_cell(fresh, Rext, t_end, ts=tuple(np.linspace(0, t_end, 2001)[1:]))
        ts = sorted(o)
        Q = 0.0
        prev = None
        for t in ts:
            U, I, E, _ = o[t]
            p = (E - U) * I                     # E·I − U·I: the internal dissipation plus the branches' charging
            if prev is not None:
                Q += 0.5 * (p + prev[1]) * (t - prev[0])
            prev = (t, p)
        return Q
    Qh = heat(LOOP_A, 60.0)
    fT = PchipInterpolator(*R_T)
    dT = Qh / 23.0
    print(f"  the 60 s short (A input): (E − U)·I over 60 s = {Qh:.0f} J; a 23 g cell at ~1 J/(g K) would warm by up to "
          f"{dT:.0f} K (adiabatic); fig. 2's fast resistances at {21 + dT:.0f} °C are ×{float(fT(21 + dT)) / float(fT(21)):.2f}")
    print(f"  way 6: the supply shorted at its 3 A limit: E/I = 1.5/3 = 0.5 Ω, the loop's resistance {LOOP_A:.4f} Ω, "
          f"U = {3 * LOOP_A:.4f} V")
