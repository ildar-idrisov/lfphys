# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C01 (review R-S4c): S46's «Power line» recomputed by a route independent of the world's and the engine's code.
Nothing here imports the world or the engine; the parts' data are typed in from the values the engine's modules quote
from their sources (each named below), so that a transcription in the world would show.

Data typed in:
  the supply Block VC 10/1/9 (``instruments_electric.INSTRUMENTS``, its data sheet): V_N 9 V, S_N 10 VA, η 0.74,
    P₀ 1.60 W, u_k 0.24 → V₂₀ behind R_k + jX_k by the rated point (derived here again);
  a lead: 0.5 m of 0.5 mm² IACS copper (ρ 1/58 µΩ m); the scope's two ground leads 0.1 Ω in series, across the back lead
    (``bench.R_GROUND``); the 10X probes 10 MΩ ∥ 17 pF;
  LD's coils (``iron_core.LD_COILS``): 562 13 250 turns 0.6 Ω, 562 15 1000 turns 9.5 Ω; the U-core A_e 16 cm², l_e
    0.48 m, laminations 0.5 mm, 30 µΩ cm; the 3-D leakage of the pair 562 13 → 562 15 with the yoke
    (``ms_table_data.TABLE["on:562_13:562_15"]``): L_σ 15.6823 mH (250 turns), 251.897 mH (1000 turns);
  the core's amplitude permeability μ_a at the branch's flux: the only number taken from the engine's material
    (the world's header: 1779/1734 at 0 Ω, 1781/1723 at 47 Ω; the fitted loop's range 1490 … 2465 as the sensitivity);
  tungsten (``core.data``): White–Minges ρ(T), the expansion λ(T), the White–Minges c_p(T), Cezairliyan and McClure's
    ε_h = 0.2627 + 2.770·10⁻⁵ T (measured 2300–3400 K), density 19 250 kg/m³; the lamp sized from 12 V 5 W at 2700 K.

(a) the 16 points by phasors with the quasi-static lamp U²/R(T) = P_rad(T) (bisection), against the atlas's values
    (read from c02's /out/c02_line_points.json when present): direct (a nodal solve with the ground leads), through
    the transformers in three steps (ideal; with R and L_σ; with each core's magnetising branch, μ_a as above and
    the classical eddy loss as a shunt; hysteresis left out: its size from the run's own loss breakdown);
(b) the energy ledger per transformed point: the supply's power against the line, the four low-side leads, the
    copper, the eddy loss and the lamps;
(c) the filament's 100 Hz ripple on the direct line: my own time-domain model (the supply's R_k, L_k, the line, the
    lamp's thermal ODE with c_p(T)), its periodic steady state by a secant on T(0); the rms lamp voltage against the
    quasi-static closed form (what ``LINE_CF_TOL`` must cover), the ripple ±ΔT, and the filament's true small-signal
    thermal time with the series parts against the bench's estimate (held at its voltage);
(d) the leakage's weight: the lamp's voltage at 0 and 47 Ω with L_σ scaled 0.4 … 1.0 (where the transformers stop
    losing at 0 Ω); an order-of-magnitude hand estimate of L_σ for two coils on separate legs of the U-core;
(e) the lamp model at low voltage: the points again with a low-temperature emittance (0.099 at 1000 K, Verret and
    Ramanathan as quoted by review R-EX3's RESPONSE E6, linear to Cezairliyan's value at 2300 K);
(f) LD's own version of this demonstration (VP3.4.5.8 «Overhead line model»: the same coils and cores, a 47 Ω resistor
    in each lead, a 2.5 V 0.1 A lamp, 8 V; the 125-turn tap at 6 V) by the same phasors.

Run: SCRATCH=… ./drun.sh c01 python /lf/reviews/2026-12-12_internal_EX4-S46-line/c01_line_physics.py
"""
import argparse
import json
import math
import os

import numpy as np
from scipy.integrate import solve_ivp

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--points", default="/out/c02_line_points.json", help="c02's points (the atlas's readouts), optional")
ap.add_argument("--no-ripple", action="store_true", help="skip (c), the time-domain runs")
a = ap.parse_args()

SIGMA = 5.670374419e-8
MU0 = 4e-7 * math.pi
F = 50.0
W = 2 * math.pi * F
TA = 293.15

# --- the supply: V20 behind R_k + jX_k from the data sheet ----------------------------------------------------------
VN, SN, ETA, P0, UK = 9.0, 10.0, 0.74, 1.60, 0.24
IN = SN / VN
RK = (SN / ETA - SN - P0) / IN ** 2
V20 = math.sqrt((VN ** 2 + 2 * VN * IN * RK) / (1 - UK ** 2))
XK = math.sqrt((UK * V20 / IN) ** 2 - RK ** 2)
ZS = complex(RK, XK)
R_LEAD = 1.0 / 58.0 * 1e-6 * 0.5 / 0.5e-6
R_GND = 0.1
Y_PROBE = 1 / 10e6 + 1j * W * 17e-12

# --- the kit -----------------------------------------------------------------------------------------------------------
N1, N2, R1, R2 = 250, 1000, 0.6, 9.5
LS1, LS2 = 15.6823104012631e-3, 251.8971064263348e-3
AE, LE, D_LAM, RHO_LAM = 16e-4, 0.48, 0.5e-3, 30e-8
VE = AE * LE
C_LINE = 2.879e-12          # the world's (checked by hand in its own test; at 50 Hz 9·10⁻¹⁰ S)

# --- tungsten -----------------------------------------------------------------------------------------------------------
RHO_C = (-0.9680, 1.9274e-2, 7.8260e-6, -1.8517e-9, 2.0790e-13)
LEN_C = (4.64942e-6, 2.99884e-11, 1.95525e-13)
CP_WM = (21.868372, 8.068661e-3, -3.756196e-6, 1.075862e-9, 1.406637e4)
DENS = 19250.0


def rho_room(T):
    r = sum(c * T ** k for k, c in enumerate(RHO_C)) * 1e-8
    x = T - TA
    lam = 1 + x * (LEN_C[0] + x * (LEN_C[1] + x * LEN_C[2]))
    return r / lam


def eps_cez(T):
    return 0.2627 + 2.770e-5 * T


def eps_low(T):
    """0.099 at ≤ 1000 K, linear to Cezairliyan's value at 2300 K, Cezairliyan above (an illustrative low-T law)."""
    if T >= 2300:
        return eps_cez(T)
    if T <= 1000:
        return 0.099
    return 0.099 + (eps_cez(2300) - 0.099) * (T - 1000) / 1300


def cp(T):
    a_, b_, c_, d_, e_ = CP_WM
    return (a_ + T * (b_ + T * (c_ + T * d_)) + e_ / T ** 2) / 183.84e-3


class Lamp:
    def __init__(self, V=12.0, P=5.0, Top=2700.0, eps=eps_cez):
        self.eps = eps
        R = V * V / P
        dl = P / (eps_cez(Top) * SIGMA * math.pi * (Top ** 4 - TA ** 4))     # sized with the measured law at T_op
        l_d2 = R * math.pi / (4 * rho_room(Top))
        self.d = (dl / l_d2) ** (1 / 3)
        self.l = dl / self.d
        self.kg = 4 * self.l / (math.pi * self.d ** 2)
        self.A = math.pi * self.d * self.l
        self.m = DENS * math.pi * self.d ** 2 / 4 * self.l

    def R(self, T):
        return rho_room(T) * self.kg

    def Prad(self, T):
        return self.eps(T) * SIGMA * self.A * (T ** 4 - TA ** 4)


def balance(lamp, U_of_R):
    """The quasi-static filament: U(R(T))²/R(T) = P_rad(T), bisection on T."""
    lo, hi = TA + 1.0, 3690.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        R = lamp.R(mid)
        lo, hi = (mid, hi) if abs(U_of_R(R)) ** 2 / R > lamp.Prad(mid) else (lo, mid)
    return 0.5 * (lo + hi)


def direct(lamp, Rl, n):
    """Nodal: source E=V20 behind Z_S between sa and sb; CH1 probe across; out lead + rheostat sa→la; lamps, CH2,
    C_line across la–lb; back lead lb→sb with the ground leads (R_GND in all) in parallel. Returns (U, I_line, T)."""
    z_back = 1 / (1 / R_LEAD + 1 / R_GND)
    z_out = R_LEAD + Rl

    def sol(R):
        yl = n / R + Y_PROBE + 1j * W * C_LINE
        # a single loop with the CH1 probe across the supply's terminals: Thevenin at sa–sb
        zth = 1 / (1 / ZS + Y_PROBE)
        eth = V20 * (1 / ZS) / (1 / ZS + Y_PROBE)
        I = eth / (zth + z_out + z_back + 1 / yl)
        return I / yl, I

    T = balance(lamp, lambda R: sol(R)[0])
    U, I = sol(lamp.R(T))
    return abs(U), abs(I), T


def core_shunt(Vm, mu):
    """A magnetising branch at 250 turns: jωL_m ∥ R_eddy (the classical eddy loss at the branch's own flux)."""
    Lm = MU0 * mu * N1 ** 2 * AE / LE
    Bh = math.sqrt(2) * abs(Vm) / (W * N1 * AE)
    Pe = math.pi ** 2 * D_LAM ** 2 * F ** 2 * Bh ** 2 * VE / (6 * RHO_LAM)
    y = 1 / (1j * W * Lm) + (Pe / abs(Vm) ** 2 if abs(Vm) > 0 else 0.0)
    return y, Bh, Pe


def xfmr(lamp, Rl, n, model, mu=(1780.0, 1730.0), leak=1.0, src=None, ratio=(N1, N2), lead=R_LEAD, Rcoil=None):
    """Through the transformers, referred to the low side. Returns a dict (U, I_line, T, powers)."""
    e0, zs = (V20, ZS) if src is None else src
    zth = 1 / (1 / zs + Y_PROBE)
    eth = e0 * (1 / zs) / (1 / zs + Y_PROBE)
    na, nb = ratio
    k2 = (na / nb) ** 2
    r1, r2 = (R1, R2) if Rcoil is None else Rcoil
    if model == "ideal":
        z1 = z2 = 0.0
    else:
        z1 = r1 + 1j * W * LS1 * leak * (na / N1) ** 2        # L_σ scales as N² for a tap
        z2 = (r2 + 1j * W * LS2 * leak) * k2
    z_hi = (2 * lead + Rl) * k2
    yc = 1j * W * C_LINE / k2
    zw = 2 * lead
    st = {"Ym": [0j, 0j], "Vm": [eth, eth]}

    def sol(R):
        zl = 1 / (n / R + Y_PROBE)
        ym = st["Ym"]
        # T2's low side: leakage, W5/W6, lamps; T2's branch; T2's high leakage; C_line; line; T1's high leakage;
        # T1's branch; T1's low leakage; W1/W2; the supply
        y2 = 1 / (z1 + zw + zl) + ym[1]
        y3 = 1 / (1 / y2 + z2) + yc
        y4 = 1 / (1 / y3 + z_hi + z2) + ym[0]
        I0 = eth / (zth + zw + z1 + 1 / y4)
        V4 = I0 / y4
        Ihi = V4 / (1 / y3 + z_hi + z2)
        V3 = Ihi / y3
        It2 = V3 / (1 / y2 + z2)
        V2 = It2 / y2
        Il = V2 / (z1 + zw + zl)
        st.update(Vm=[V4, V2], I0=I0, Ihi=Ihi, Il=Il, It2=It2, V3=V3, U=Il * zl)
        return Il * zl

    for _ in range(60 if model == "magnetising" else 1):
        T = balance(lamp, sol)
        sol(lamp.R(T))
        if model == "magnetising":
            new = [core_shunt(st["Vm"][k], mu[k])[0] for k in range(2)]
            if max(abs(new[k] - st["Ym"][k]) for k in range(2)) < 1e-14:
                break
            st["Ym"] = new
    T = balance(lamp, sol)
    U = sol(lamp.R(T))
    Ihi_real = abs(st["Ihi"]) * (na / nb)
    out = {"U": abs(U), "T": T, "I_line": Ihi_real, "P_lamps": abs(U) ** 2 / lamp.R(T) * n,
           "P_line": Ihi_real ** 2 * (Rl + 2 * lead),
           "P_leads_low": (abs(st["I0"]) ** 2 + abs(st["Il"]) ** 2) * 2 * lead}
    if model != "ideal":
        I1a, I2a = abs(st["I0"]), abs(st["Ihi"]) * (na / nb)          # T1's windings
        I1b, I2b = abs(st["Il"]), abs(st["Ihi"]) * (na / nb)          # T2's
        out["P_cu"] = r1 * (I1a ** 2 + I1b ** 2) + r2 * (I2a ** 2 + I2b ** 2)
        out["P_cu_T"] = (r1 * I1a ** 2 + r2 * I2a ** 2, r1 * I1b ** 2 + r2 * I2b ** 2)
    if model == "magnetising":
        cb = [core_shunt(st["Vm"][k], mu[k]) for k in range(2)]
        out["B"] = [c[1] for c in cb]
        out["P_eddy"] = sum(c[2] for c in cb)
    out["P_supply"] = (st["I0"].conjugate() * (eth - st["I0"] * zth)).real
    return out


lamp = Lamp()
print(f"the lamp: d {lamp.d * 1e6:.3f} µm, l {lamp.l * 1e3:.3f} mm, m {lamp.m * 1e9:.2f} µg, R_cold {lamp.R(TA):.4f} Ω; "
      f"the supply V20 {V20:.4f} V behind {RK:.4f} + j{XK:.4f} Ω; a lead {R_LEAD:.5f} Ω; "
      f"ωL_σ {W * LS1:.3f} Ω (250 turns), {W * LS2:.2f} Ω (1000 turns) = {W * LS2 / 16:.3f} Ω referred")

atlas = {}
MU_ATLAS = {}
if os.path.exists(a.points):
    raw = json.load(open(a.points, encoding="utf-8"))["s46_oscillating_circuit"]
    for p in raw:
        g = p["params"]
        atlas[(g["tr"], float(g["rl"]), int(g["lp"]))] = p.get("meas", {})
        mg = p.get("closed", {}).get("magnetising")
        if mg and int(g["lp"]) == 1:
            MU_ATLAS[float(g["rl"])] = (mg["mu1"], mg["mu2"])

MU = {0.0: (1778.6, 1734.4), 10.0: (1779.0, 1732.0), 47.0: (1780.7, 1723.3), 100.0: (1782.0, 1712.0)}
MU.update(MU_ATLAS)       # the world's header's μ_a (one lamp) where c02's file is there
print("μ_a used (T1, T2):", {k: tuple(round(x, 1) for x in v) for k, v in MU.items()})
print("\n(a) the 16 points (U lamp V; my route — the atlas; rel)")
mine = {}
for n in (1, 2):
    for Rl in (0.0, 10.0, 47.0, 100.0):
        U, I, T = direct(lamp, Rl, n)
        mine[("direct", Rl, n)] = U
        at = atlas.get(("direct", Rl, n), {})
        ua = at.get("U_lamp")
        print(f"  direct {Rl:5g} Ω {n}: U {U:.5f} (T {T:.1f} K, I {I:.5f} A)"
              + (f" — atlas {ua:.5f}, rel {U / ua - 1:+.2e}; I_line atlas {at['I_line']:.5f}" if ua else ""))
    for Rl in (0.0, 10.0, 47.0, 100.0):
        r = {m: xfmr(lamp, Rl, n, m, mu=MU[Rl]) for m in ("ideal", "series", "magnetising")}
        mine[("xfmr", Rl, n)] = r["magnetising"]["U"]
        at = atlas.get(("xfmr", Rl, n), {})
        ua = at.get("U_lamp")
        rm = r["magnetising"]
        print(f"  xfmr   {Rl:5g} Ω {n}: ideal {r['ideal']['U']:.4f}, series {r['series']['U']:.4f}, magnetising "
              f"{rm['U']:.4f} (T {rm['T']:.1f} K, B̂ {rm['B'][0]:.4f}/{rm['B'][1]:.4f} T)"
              + (f" — atlas {ua:.4f}, rel {rm['U'] / ua - 1:+.2e}" if ua else ""))
        if ua:
            led = rm["P_line"] + rm["P_leads_low"] + rm["P_cu"] + rm["P_eddy"] + rm["P_lamps"]
            core = at["P_xfmr"] - rm["P_cu"]
            print(f"      (b) mine: P_supply {rm['P_supply']:.4f} = line {rm['P_line']:.4f} + leads {rm['P_leads_low']:.4f}"
                  f" + copper {rm['P_cu']:.4f} + eddy {rm['P_eddy']:.4f} + lamps {rm['P_lamps']:.4f} "
                  f"(sum {led:.4f}); atlas: P_supply {at['P_supply']:.4f}, P_line {at['P_line']:.4f}, P_xfmr "
                  f"{at['P_xfmr']:.4f} (minus my copper: {core:.4f} W of core loss, my eddy {rm['P_eddy']:.4f}), "
                  f"P_lamps {at['P_lamps']:.4f}; atlas rest P_supply − line − xfmr − lamps "
                  f"{at['P_supply'] - at['P_line'] - at['P_xfmr'] - at['P_lamps']:.4f} (my leads {rm['P_leads_low']:.4f})")
for Rl in (0.0, 47.0):
    s = [xfmr(lamp, Rl, 1, "magnetising", mu=(m, m))["U"] for m in (1490.0, 1780.0, 2465.0)]
    print(f"  μ_a sensitivity, xfmr {Rl:g} Ω 1 lamp: μ 1490 {s[0]:.4f}, 1780 {s[1]:.4f}, 2465 {s[2]:.4f} V")
    noe = xfmr(lamp, Rl, 1, "magnetising", mu=MU[Rl])
    print(f"  (the eddy shunt's share at {Rl:g} Ω: with it {noe['U']:.4f} V; eddy {noe['P_eddy'] * 1e3:.3f} mW)")

# --- (c) the filament's ripple on the direct line --------------------------------------------------------------------
if not a.no_ripple:
    print("\n(c) the direct line in time: my own lamp ODE (c_p(T)), the supply's R_k and L_k, the line; periodic steady "
          "state by a secant on T(0)")
    LK = XK / W
    for n in (1, 2):
        for Rl in (0.0, 10.0, 47.0, 100.0):
            zb = 1 / (1 / R_LEAD + 1 / R_GND)
            Rser = RK + R_LEAD + Rl + zb
            T_qs = direct(lamp, Rl, n)[2]
            U_qs = direct(lamp, Rl, n)[0]

            def rhs(t, y):
                i, T = y
                R = lamp.R(T)
                v = i * R / n
                di = (V20 * math.sqrt(2) * math.sin(W * t) - Rser * i - v) / LK
                dT = (v * v / R - lamp.Prad(T)) / (lamp.m * cp(T))
                return [di, dT]

            def period(T0, i0=None):
                # the current's own transient (L/R < 1 ms) settled over 5 periods with T held, then one free period
                if i0 is None:
                    R = lamp.R(T0)
                    z = complex(Rser + R / n, W * LK)
                    I = V20 * math.sqrt(2) / z * -1j        # sin → phasor −j
                    i0 = I.real                             # at t = 0
                s = solve_ivp(rhs, (0, 1 / F), [i0, T0], method="Radau", rtol=1e-11, atol=[1e-12, 1e-9],
                              dense_output=True)
                return s

            T0, i0 = T_qs, None
            hist = []
            for it in range(40):
                s = period(T0, i0)
                i_end, T_end = s.y[0, -1], s.y[1, -1]
                d = T_end - T0
                hist.append((T0, d))
                if abs(d) < 1e-9 * T0 and it > 3:
                    break
                if len(hist) >= 2 and hist[-1][1] != hist[-2][1]:
                    (Ta_, da), (Tb, db) = hist[-2], hist[-1]
                    T0 = Tb - db * (Tb - Ta_) / (db - da)
                else:
                    T0 = T_end
                i0 = i_end
            tt = np.linspace(0, 1 / F, 4001)
            yy = s.sol(tt)
            v = yy[0] * lamp.R(yy[1]) / n
            Urms = math.sqrt(np.trapezoid(v * v, tt) * F)
            dT = (yy[1].max() - yy[1].min()) / 2
            # the true small-signal thermal time with the series parts (the lamp fed through R_ser + jωL_k at its
            # steady state) and the bench's estimate (held at its voltage)
            T = T_qs
            R = lamp.R(T)
            h = 1e-3 * T
            dR = (lamp.R(T + h) - lamp.R(T - h)) / (2 * h)
            dP = (lamp.Prad(T + h) - lamp.Prad(T - h)) / (2 * h)
            zt = complex(Rser, W * LK)
            Pin = lambda Rx: abs(V20 / (zt + Rx / n)) ** 2 * Rx / n / n          # noqa: E731  (one lamp's power)
            dPin = (Pin(lamp.R(T + h)) - Pin(lamp.R(T - h))) / (2 * h)
            tau_true = lamp.m * cp(T) / (dP - dPin)
            tau_bench = lamp.m * cp(T) / (dP + U_qs ** 2 * dR / R ** 2)
            ua = atlas.get(("direct", Rl, n), {}).get("U_lamp")
            print(f"  {Rl:5g} Ω {n}: U_rms {Urms:.6f} V, quasi-static {U_qs:.6f} V: rel {Urms / U_qs - 1:+.2e}"
                  + (f" (the atlas's run/closed form {ua / U_qs - 1:+.2e})" if ua else "")
                  + f"; ripple ±{dT:.2f} K at {T_qs:.0f} K; τ with the series parts {tau_true * 1e3:.2f} ms, "
                    f"held at its voltage {tau_bench * 1e3:.2f} ms (×{tau_true / tau_bench:.2f}); {it + 1} secant periods")

# --- (d) the leakage's weight -------------------------------------------------------------------------------------------
print("\n(d) the lamp's voltage with L_σ scaled (one lamp; the direct line beside)")
for Rl in (0.0, 10.0, 47.0):
    row = [xfmr(lamp, Rl, 1, "magnetising", mu=MU[Rl], leak=s)["U"] for s in (0.3, 0.4, 0.5, 0.6, 0.75, 1.0)]
    print(f"  {Rl:4g} Ω: scale 0.3 {row[0]:.3f}, 0.4 {row[1]:.3f}, 0.5 {row[2]:.3f}, 0.6 {row[3]:.3f}, 0.75 {row[4]:.3f}, "
          f"1.0 {row[5]:.3f} V; direct {mine[('direct', Rl, 1)]:.3f} V")
for Rl in (0.0, 10.0):
    u0 = xfmr(lamp, Rl, 1, "magnetising", mu=MU[Rl], leak=0.0)["U"]
    if u0 < mine[("direct", Rl, 1)]:
        print(f"  {Rl:g} Ω, one lamp: the transformers lose even with no leakage at all ({u0:.3f} V against "
              f"{mine[('direct', Rl, 1)]:.3f} V: the windings' resistance and the magnetising current)")
        continue
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if xfmr(lamp, Rl, 1, "magnetising", mu=MU[Rl], leak=mid)["U"] > mine[("direct", Rl, 1)]:
            lo = mid
        else:
            hi = mid
    print(f"  {Rl:g} Ω, one lamp: the transformers equal the direct line at L_σ × {0.5 * (lo + hi):.3f}")
# a hand estimate: two coils on separate legs, the core's window 7 cm × 9 cm (the casing fits the 9 cm window; the
# core 15 cm wide, 4 cm legs), each winding 7 cm long on a former of half-side 2.291 cm (kit.LD_WINDING), thickness from
# turns × wire / fill 0.6; leakage energy: in the window H = NI/h_w over the gap + a third of each winding; each coil's
# other three sides face air: a strip pair's permeance (1/π)·ln(1 + 2w/h) per metre with w the iron beside the gap
# (4–8 cm) and h the winding's 7 cm, plus a third of the winding's thickness over its length
hw, hc = 0.09, 0.07
t1 = N1 * math.pi * 0.75e-3 ** 2 / 0.6 / hc
t2 = N2 * math.pi * 0.35e-3 ** 2 / 0.6 / hc
g = 0.07 - (0.00291 + t1) - (0.00291 + t2)
side = 2 * (0.02291 + 0.5 * (t1 + t2) / 2)
for wiron, depth in ((0.04, side), (0.08, side * 1.3)):
    pw = depth * (g + (t1 + t2) / 3) / hw
    po = sum(3 * side * ((1 / math.pi) * math.log(1 + 2 * wiron / hc) + t / (3 * hc)) for t in (t1, t2))
    L = MU0 * N1 ** 2 * (pw + po)
    print(f"  hand estimate (iron beside the gap {wiron * 100:g} cm, window depth {depth * 100:.1f} cm): "
          f"L_σ1 + L_σ2' = {L * 1e3:.1f} mH at 250 turns, against the 3-D table's {(LS1 + LS2 / 16) * 1e3:.1f} mH "
          f"(window {MU0 * N1 ** 2 * pw * 1e3:.1f} mH, the outer sides {MU0 * N1 ** 2 * po * 1e3:.1f} mH)")

# --- (e) the low-temperature emittance --------------------------------------------------------------------------------
print("\n(e) the 16 points with the low-temperature emittance (0.099 at 1000 K, linear to 2300 K)")
lamp_low = Lamp(eps=eps_low)
for n in (1, 2):
    for Rl in (0.0, 10.0, 47.0, 100.0):
        Ud, _I, Td = direct(lamp_low, Rl, n)
        x = xfmr(lamp_low, Rl, n, "magnetising", mu=MU[Rl])
        print(f"  {Rl:5g} Ω {n}: direct {Ud:.4f} V ({Ud / mine[('direct', Rl, n)] - 1:+.1%}, T {Td:.0f} K), "
              f"xfmr {x['U']:.4f} V ({x['U'] / mine[('xfmr', Rl, n)] - 1:+.1%}, T {x['T']:.0f} K)")

# --- (f) LD's own version --------------------------------------------------------------------------------------------
print("\n(f) LD's «Overhead line model» (VP3.4.5.8): 2 × 47 Ω in the line, lamp 2.5 V 0.1 A (sized at an assumed "
      "2500 K), the supply 521 488 taken as 0.5 Ω resistive (no data read), 1 m leads assumed as 2 × 0.5 m here")
small = Lamp(2.5, 0.25, 2500.0)
for E, ratio, label in ((8.0, (250, 1000), "250 : 1000 at 8 V"), (6.0, (125, 1000), "125 : 1000 at 6 V")):
    src = (E, complex(0.5, 0.0))
    xs = xfmr(small, 94.0, 1, "magnetising", mu=(1700.0, 1700.0), src=src, ratio=ratio,
              Rcoil=(0.6 * ratio[0] / 250, 9.5))
    xs0 = xfmr(small, 0.0, 1, "magnetising", mu=(1700.0, 1700.0), src=src, ratio=ratio, Rcoil=(0.6 * ratio[0] / 250, 9.5))
    # direct: the lamp on the 94 Ω line
    zb = 2 * R_LEAD

    def ud(R, E=E):
        return E * R / abs(complex(0.5 + zb + 94.0 + R, 0.0))
    Td = balance(small, ud)
    Udir = ud(small.R(Td))
    print(f"  {label}: direct {Udir:.3f} V (T {Td:.0f} K); through the transformers {xs['U']:.3f} V (T {xs['T']:.0f} K, "
          f"{xs['U'] / 2.5:.2f} × rated); with no line {xs0['U']:.3f} V")
xs = xfmr(lamp, 94.0, 1, "magnetising", mu=(1780.0, 1720.0))
print(f"  the world's 12 V 5 W lamp on LD's 94 Ω line: through the transformers {xs['U']:.3f} V, direct "
      f"{direct(lamp, 94.0, 1)[0]:.3f} V")
