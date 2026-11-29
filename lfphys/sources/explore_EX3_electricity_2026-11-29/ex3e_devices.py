# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 electricity design (2026-11-29): the expected numbers of the school and university benches.
(A) Conduction electrons in copper: n from the standard density 8.89 g/cm3 (NBS Handbook 100) and A_r(Cu) = 63.546
    (CIAAW), one conduction electron per atom; drift velocity, Fermi speed, Drude relaxation time and mean free path
    from the resistivity 100/58 microhm cm (NBS Handbook 100).
(B) A real filament lamp from tungsten data: resistivity and heat capacity (White & Minges 1997 fits as quoted by
    Tolias, arXiv:1703.06302), density 19.25 g/cm3 (ibid.), A_r(W) = 183.84 (CIAAW), hemispherical total emittance
    0.2627 + 2.770e-5 T (Cezairliyan & McClure 1971, 2300-3400 K; extrapolated below 2300 K, stated). The filament's
    length and diameter follow from the lamp's rating and an assumed operating temperature (straight, uncoiled filament
    in vacuum, no lead losses: stated idealisations). Inrush ratio, warm-up in time (Radau), the visible share.
(C) A half-wave rectifier with a smoothing capacitor and the Vishay/Thomatronik 1N4007 SPICE parameters (IS, N, RS),
    the diode solved exactly by the Lambert W function; ripple against the closed form I/(fC); peak against RMS.
(D) Soft switching: the charge and energy a ZVS transition of a half bridge needs for two superjunction MOSFETs (Infineon
    IPP60R180P7 and IPA60R280CFD7 data sheets: Co(tr), Co(er), Eoss), and for the 800 W phase-shift full bridge of
    Infineon AN201709 (L_lkg 4.3 uH + 21 uH, n = 22, 400 V); the "wrong" energy estimate 2 Eoss beside the right Qoss V.
argv[1]: the report file."""
import math
import sys

import numpy as np
from scipy import constants as K
from scipy.integrate import solve_ivp
from scipy.special import lambertw

OUT = open(sys.argv[1], "w") if len(sys.argv) > 1 else sys.stdout


def say(*a):
    print(*a, file=OUT)


e, me, hbar, NA, kB, SB = K.e, K.m_e, K.hbar, K.N_A, K.k, K.Stefan_Boltzmann

# ------------------------------------------------------------------ (A) copper
rho_cu = 100 / 58 * 1e-8
n = 8890.0 / 63.546e-3 * NA
say("== (A) copper")
say(f"n = {n:.4e} m^-3; electrons per metre of 1 mm^2 wire {n * 1e-6:.3e}; their charge {n * 1e-6 * e:.4e} C/m")
for I, A, lab in ((1.0, 1e-6, "1 A in 1 mm^2"), (0.26, 0.5e-6, "0.26 A (MN 3.5-0.26 lamp) in 0.5 mm^2"),
                  (10.0, 2.5e-6, "10 A in 2.5 mm^2")):
    vd = I / (n * e * A)
    say(f"{lab}: v_d = {vd * 1e3:.4f} mm/s; in one minute {vd * 60 * 1e3:.2f} mm; field rho J = {rho_cu * I / A * 1e3:.3f} mV/m")
kF = (3 * math.pi ** 2 * n) ** (1 / 3)
vF = hbar * kF / me
tau = me / (n * e * e * rho_cu)
say(f"Fermi speed {vF:.4e} m/s; Drude tau = m/(n e^2 rho) = {tau:.4e} s; mean free path v_F tau = {vF * tau * 1e9:.2f} nm")
say(f"v_d / v_F at 1 A/mm^2 = {1 / (n * e * 1e-6) / vF:.3e}; electrons through a cross-section per second at 1 A: {1 / e:.4e}")
Dc = vF * vF * tau / 3
say(f"diffusion constant D = v_F^2 tau / 3 = {Dc:.5f} m^2/s; in 1 s a tagged electron wanders sqrt(2Dt) = "
    f"{math.sqrt(2 * Dc):.3f} m while drifting {1 / (n * e * 1e-6) * 1e6:.1f} um (1 A in 1 mm^2)")
for N, t in ((1e10, 1.0), (1e8, 60.0), (1e6, 1.0), (1.0, 1.0)):
    vd = 1 / (n * e * 1e-6)
    sig = math.sqrt(2 * Dc * t / N)
    say(f"  N = {N:.0e} tagged electrons for {t:g} s: sigma of the mean {sig * 1e6:.3g} um against the drift "
        f"{vd * t * 1e6:.4g} um ({sig / (vd * t) * 100:.3g} %)")

# ------------------------------------------------------------------ (B) lamp
def rho_w(T):     # ohm m, White-Minges, 100-3600 K
    return (-0.9680 + 1.9274e-2 * T + 7.8260e-6 * T ** 2 - 1.8517e-9 * T ** 3 + 2.0790e-13 * T ** 4) * 1e-8


def cp_w(T):      # J/(kg K), White-Minges 300-3400 K (J/(mol K) / M)
    T = max(T, 300.0)
    c = 21.868372 + 8.068661e-3 * T - 3.756196e-6 * T ** 2 + 1.075862e-9 * T ** 3 + 1.406637e4 / T ** 2
    return c / 183.84e-3


def eps_w(T):     # hemispherical total, Cezairliyan & McClure 1971 (2300-3400 K; below: extrapolated)
    return 0.2627 + 2.770e-5 * T


RHO_M = 19250.0
T0 = 293.15


def filament(V, P, Top):
    R = V * V / P
    dl = P / (eps_w(Top) * SB * math.pi * (Top ** 4 - T0 ** 4))        # d * l
    l_over_d2 = R * math.pi / (4 * rho_w(Top))
    d = (dl / l_over_d2) ** (1 / 3)
    return d, dl / d, R


def lamp(V, P, Top, label):
    d, l, R = filament(V, P, Top)
    m = RHO_M * math.pi * d * d / 4 * l
    Rc = rho_w(T0) * 4 * l / (math.pi * d * d)
    say(f"{label}: T_op {Top:.0f} K -> d = {d * 1e6:.2f} um, l = {l * 1e3:.2f} mm, mass {m * 1e9:.2f} ug; "
        f"R_hot {R:.3f} ohm, R_cold(20 °C) {Rc:.4f} ohm, ratio {R / Rc:.2f}; inrush {V / Rc:.3f} A vs {P / V:.3f} A")

    def rhs(t, y):
        T = y[0]
        Rt = rho_w(T) * 4 * l / (math.pi * d * d)
        return [(V * V / Rt - eps_w(T) * SB * math.pi * d * l * (T ** 4 - T0 ** 4)) / (m * cp_w(T))]

    sol = solve_ivp(rhs, (0, 2.0), [T0], method="Radau", rtol=1e-9, atol=1e-6, dense_output=True)
    ts = np.linspace(0, 2.0, 200001)
    Ts = sol.sol(ts)[0]
    t90 = ts[np.argmax(Ts >= T0 + 0.9 * (Top - T0))]
    tau_c = m * cp_w(Top) / (4 * eps_w(Top) * SB * math.pi * d * l * Top ** 3)     # small-signal cooling time
    i = V / (rho_w(Ts) * 4 * l / (math.pi * d * d))
    tI = ts[np.argmax(i <= 1.1 * P / V)]
    say(f"   warm-up (constant V): T reaches 90 % of the rise at {t90 * 1e3:.2f} ms; current within 10 % of the rated at "
        f"{tI * 1e3:.2f} ms; small-signal thermal time constant at T_op {tau_c * 1e3:.2f} ms; T(2 s) = {Ts[-1]:.1f} K")
    # visible share (grey body in 380-780 nm with the total emittance: an idealisation; the engine uses the spectral one)
    lam = np.linspace(380e-9, 780e-9, 2001)

    def planck(lam, T):
        return 2 * K.h * K.c ** 2 / lam ** 5 / np.expm1(K.h * K.c / (lam * K.k * T))
    for T in (1200, 1800, 2200, Top):
        vis = np.trapezoid(planck(lam, T), lam) * math.pi
        say(f"   T {T:.0f} K: visible (380-780 nm) share of the black-body exitance {vis / (SB * T ** 4) * 100:.3f} %")
    return R, Rc


say("\n== (B) filament lamps (tungsten data; straight filament in vacuum; T_op assumed)")
for (V, P, Top, lab) in ((3.5, 3.5 * 0.26, 2500.0, "MN 3.5-0.26 (school), 3.5 V 0.26 A"),
                         (3.5, 3.5 * 0.26, 2700.0, "MN 3.5-0.26 at 2700 K"),
                         (12.0, 5.0, 2700.0, "12 V 5 W (research bench)")):
    lamp(V, P, Top, lab)

# ------------------------------------------------------------------ (C) rectifier
say("\n== (C) half-wave rectifier, 1N4007 (Vishay/Thomatronik SPICE: IS 1.43733e-8 A, N 1.80829, RS 0.0414712 ohm)")
IS, N, RS = 1.43733e-8, 1.80829, 0.0414712
Vt = K.k * 300.15 / K.e
nVt = N * Vt


def i_diode(v):
    """Current of the diode with its series resistance at total voltage v (exact, Lambert W)."""
    a = IS * RS / nVt
    x = (v + IS * RS) / nVt
    if x > 600:   # asymptotic W(a e^x) for huge arguments
        lw = x + math.log(a) - math.log(x + math.log(a))
        for _ in range(4):
            lw = lw - (lw + math.log(lw) - x - math.log(a)) / (1 + 1 / lw)
    else:
        lw = float(lambertw(a * math.exp(x)).real)
    return nVt / RS * lw - IS


for I in (0.01, 0.1, 1.0):
    # invert by bisection for the voltage at I
    lo, hi = 0.0, 2.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if i_diode(mid) < I else (lo, mid)
    say(f"V_F({I} A) = {lo:.4f} V (data sheet: max 1.1 V at 1 A)")
cj4 = 2.8119e-11 / (1 + 4 / 0.700053) ** 0.346714
say(f"C_j(4 V) from CJO, VJ, M = {cj4 * 1e12:.2f} pF (data sheet: typical 15 pF at 4 V, 1 MHz)")
Vrms, f, Rsrc, Rl = 9.0, 50.0, 1.0, 1000.0
for C in (100e-6, 470e-6, 1000e-6):
    def rhs(t, y):
        vs = Vrms * math.sqrt(2) * math.sin(2 * math.pi * f * t)
        # diode in series with the source resistance: solve i = i_d(vs - vc - i Rsrc) by bisection on i
        vc = y[0]
        if vs - vc <= 0:
            idd = i_diode(vs - vc)
        else:
            lo, hi = -1e-6, (vs - vc) / Rsrc + 1e-9
            for _ in range(80):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if i_diode(vs - vc - mid * Rsrc) > mid else (lo, mid)
            idd = (lo + hi) / 2
        return [(idd - vc / Rl) / C]
    sol = solve_ivp(rhs, (0, 2.0), [0.0], method="LSODA", rtol=1e-8, atol=1e-10, max_step=2e-5, dense_output=True)
    t = np.linspace(1.8, 2.0, 40001)
    v = sol.sol(t)[0]
    vpp = v.max() - v.min()
    mean = v.mean()
    rms = math.sqrt((v ** 2).mean())
    Vp = Vrms * math.sqrt(2)
    say(f"C = {C * 1e6:.0f} uF, R_L 1 kOhm, 9 V RMS 50 Hz, source 1 ohm: mean {mean:.4f} V, ripple p-p {vpp * 1e3:.2f} mV "
        f"(closed form (V_p - V_F)/(R f C) = {(Vp - 0.8) / (Rl * f * C) * 1e3:.2f} mV with V_F 0.8 V), max {v.max():.4f} V, "
        f"RMS {rms:.4f} V; V_peak of the source {Vp:.4f} V")

# ------------------------------------------------------------------ (D) ZVS
say("\n== (D) ZVS of a half-bridge leg (two equal MOSFETs) at 400 V")
for name, cotr, coer, eoss in (("IPP60R180P7", 314e-12, 33e-12, 2.6e-6), ("IPA60R280CFD7", 249e-12, 25e-12, 2.0e-6)):
    V = 400.0
    Qoss = cotr * V
    Eright = Qoss * V                     # inductor energy for a full swing, charge-based (exact energy balance)
    Ewrong = 2 * eoss                     # the energy-only estimate (two Eoss)
    say(f"{name}: Qoss(400 V) = Co(tr) V = {Qoss * 1e9:.1f} nC; energy needed Qoss V = {Eright * 1e6:.2f} uJ; "
        f"2 Eoss = {Ewrong * 1e6:.2f} uJ (Co(er) check: Co(er) V^2/2 = {coer * V * V / 2 * 1e6:.2f} uJ vs Eoss "
        f"{eoss * 1e6:.2f}); ratio {Eright / Ewrong:.1f}")
    for Lr in (25.3e-6,):
        Iok = math.sqrt(2 * Eright / Lr)
        Iwr = math.sqrt(2 * Ewrong / Lr)
        say(f"   L = {Lr * 1e6:.1f} uH (AN201709: 21 uH + 4.3 uH): ZVS needs I >= {Iok:.3f} A (x22 = {Iok * 22:.1f} A at the "
            f"output, {Iok * 22 / 67 * 100:.0f} % of 67 A); the 2 Eoss estimate says {Iwr:.3f} A ({Iwr * 22:.1f} A)")
        for Ip in (0.5, 1.0, 2.0, 3.0):
            say(f"   transition time at constant current {Ip} A: 2 Co(tr) V / I = {2 * cotr * V / Ip * 1e9:.1f} ns")

# ------------------------------------------------------------------ (E) the school lamp on its bench
say("\n== (E) the school lamp MN 3.5-0.26 (T_op 2500 K at 3.5 V): static I(U), over-voltage, AC flicker")
d, l, Rh = filament(3.5, 3.5 * 0.26, 2500.0)
m = RHO_M * math.pi * d * d / 4 * l
area = math.pi * d * l
k_geo = 4 * l / (math.pi * d * d)


def T_steady(U):
    lo, hi = T0 + 1e-6, 6000.0
    for _ in range(200):
        T = (lo + hi) / 2
        bal = U * U / (rho_w(T) * k_geo) - eps_w(T) * SB * area * (T ** 4 - T0 ** 4)
        lo, hi = (T, hi) if bal > 0 else (lo, T)
    return (lo + hi) / 2


lamv = np.linspace(380e-9, 780e-9, 2001)


def visible(T):
    return np.trapezoid(2 * K.h * K.c ** 2 / lamv ** 5 / np.expm1(K.h * K.c / (lamv * K.k * T)), lamv) * math.pi \
        * eps_w(T) * area


vis_rated = visible(T_steady(3.5))
say(f"{'U, V':>6} {'T, K':>8} {'I, A':>8} {'R, ohm':>8} {'P, W':>8} {'visible / rated':>16}")
for U in (0.05, 0.1, 0.25, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 6.0):
    T = T_steady(U)
    R = rho_w(min(T, 3600.0)) * k_geo
    say(f"{U:6.2f} {T:8.1f} {U / R:8.4f} {R:8.3f} {U * U / R:8.4f} {visible(T) / vis_rated:16.4g}")
lo, hi = 3.5, 20.0
for _ in range(100):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if T_steady(mid) < 3695.0 else (lo, mid)
say(f"the filament reaches tungsten's melting point 3695 K (Tolias) in the steady state at U = {lo:.2f} V "
    f"(the fits end at 3600 K and 3400 K: this is an extrapolation of c_p, not used by the steady state)")
for U in (9.0, 12.0):
    def rhs(t, y):
        T = y[0]
        return [(U * U / (rho_w(min(T, 3600.0)) * k_geo) - eps_w(T) * SB * area * (T ** 4 - T0 ** 4)) / (m * cp_w(min(T, 3400.0)))]

    def melt(t, y):
        return y[0] - 3695.0
    melt.terminal = True
    sol = solve_ivp(rhs, (0, 1.0), [T0], method="Radau", rtol=1e-9, atol=1e-6, events=melt)
    say(f"U = {U} V on the 3.5 V lamp: melting point reached after {sol.t_events[0][0] * 1e3:.2f} ms" if sol.t_events[0].size
        else f"U = {U} V: no melting within 1 s")

# AC flicker: 3.5 V RMS at 50 Hz
w = 2 * math.pi * 50.0


def rhs_ac(t, y):
    T = y[0]
    u = 3.5 * math.sqrt(2) * math.sin(w * t)
    return [(u * u / (rho_w(T) * k_geo) - eps_w(T) * SB * area * (T ** 4 - T0 ** 4)) / (m * cp_w(T))]


sol = solve_ivp(rhs_ac, (0, 1.0), [T_steady(3.5)], method="Radau", rtol=1e-10, atol=1e-8, dense_output=True)
ts = np.linspace(0.8, 1.0, 20001)
Ts = sol.sol(ts)[0]
vis = np.array([visible(T) for T in Ts[::20]])
say(f"AC 3.5 V RMS 50 Hz: T between {Ts.min():.1f} and {Ts.max():.1f} K (mean {Ts.mean():.1f}); visible light "
    f"between {vis.min() / vis_rated:.3f} and {vis.max() / vis_rated:.3f} of the DC 3.5 V value, modulation "
    f"(max-min)/(max+min) = {(vis.max() - vis.min()) / (vis.max() + vis.min()) * 100:.1f} % at 100 Hz")
