# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 design (2026-12-07), S46: the numbers of the oscillating-circuit and transformer benches.

(A) Free oscillations of LD's coil 562 15 (1000 turns, «DC resistance: 9.5 Ω approx.», «Inductance without iron
    core: 0.036 H») with the engine's WIMA MKS 2 1 µF film capacitor, charged to 5 V and switched onto the coil, the
    scope's 10X probe (10 MΩ ∥ 17 pF) across the capacitor: the engine's transient (theories.approx.circuits) against
    the closed form of the damped series RLC.
(B) Forced oscillations: the same coil and capacitor in series, driven by the AFG1022 (50 Ω output) or by an ideal
    source, with and without a 10 Ω resistor: the engine's AC analysis; the resonance of the current and of the
    capacitor's voltage, the half-power bandwidth and Q, against the closed forms.
(C) The coil on LD's U-core 562 11 with yoke (cross-section 4 cm × 4 cm; the mean magnetic path from the sheet's
    15 cm × 13 cm, 0.48 m, or from the shop page's 17 cm height, 0.56 m: the two LD sources disagree): the amplitude
    permeability from the sheet's initial magnetisation curve (digitised by ex4_core_loop.py), the inductance and the
    LC period at each amplitude, the hysteresis loss of the major loop against the energy stored (estimates: a model
    of minor loops is the engine step's).
(D) The demountable transformer on the school's AC supply (Block VC 10/1/9, the engine's T-network): the core's flux
    and magnetising current for each primary coil, and the secondary voltage on loads by phasors with the windings'
    resistances and the magnetising inductance at the amplitude reached, no leakage flux (its size needs the
    magnetostatic step; an estimate of the upper bound of the ratio only).

Usage (Docker, PYTHONPATH with the engine, as the design says): python -W ignore ex4_s46.py <path to LD 56211e.pdf>
"""
import io
import math
import os
import sys
import contextlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex4_core_loop as LOOP  # noqa: E402

from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.models import circuit_devices as CD  # noqa: E402
from lfphys.theories.models import instruments_electric as M  # noqa: E402

MU0 = 4e-7 * math.pi
COILS = {"562 18": (50, 0.08, 0.1e-3), "562 13": (250, 0.6, 2.2e-3), "562 14": (500, 2.5, 9e-3),
         "562 15": (1000, 9.5, 36e-3)}   # turns, DC resistance (approx.), inductance without core (LD's pages)
A_CORE = 0.04 * 0.04
L_PATH = {"sheet 13 cm": 2 * ((0.15 - 0.04) + 0.13), "shop 17 cm": 2 * ((0.15 - 0.04) + 0.17)}
V_CORE = {"sheet 13 cm": (0.15 * 0.13 * 0.04 - 0.07 * 0.09 * 0.04) + 0.15 * 0.04 * 0.04,
          "shop 17 cm": (0.15 * 0.17 * 0.04 - 0.07 * 0.13 * 0.04) + 0.15 * 0.04 * 0.04}


def part_a():
    print("(A) free oscillations, air coil 562 15 + WIMA MKS 2 1 µF, 5 V, 10X probe")
    N, R, L = COILS["562 15"]
    cap = CD.film("MKS2C041001F00")
    C = cap["C"]
    c = K.Circuit()
    c.add(K.VSource("V1", "s", "0", K.DC(5.0)),
          K.Switch("S1", "s", "c", r_on=1e-3, r_off=math.inf, closed=True, schedule=[(0.0, False)]),
          K.Capacitor("C1", "c", "0", C, r_leak=cap["r_leak"]),
          K.Switch("S2", "c", "l", r_on=1e-3, r_off=1e12, closed=False, schedule=[(0.0, True)]),
          K.Inductor("L1", "l", "0", L, dcr=R),
          K.Resistor("Rp", "c", "0", 10e6), K.Capacitor("Cp", "c", "0", 17e-12))
    ts = np.linspace(0.0, 0.04, 40001)[1:]
    tr = c.transient(0.04, t0=-1e-4, t_points=ts, reltol=1e-9, vabstol=1e-12, iabstol=1e-14)
    out = tr.run()
    t, v = out["t"], out["v"]["c"]
    m = t > 0
    t, v = t[m], v[m]
    # closed form (the probe and the leakage included as a parallel conductance across C)
    G = 1 / 10e6 + 1 / cap["r_leak"]
    Ct = C + 17e-12
    # characteristic equation of the parallel G-C with the series R-L: s² + (R/L + G/Ct) s + (1 + R G)/(L Ct) = 0
    a1, a0 = R / L + G / Ct, (1 + R * G) / (L * Ct)
    alpha = a1 / 2
    wd = math.sqrt(a0 - alpha ** 2)
    w0 = math.sqrt(1 / (L * C))
    # zero crossings of v (downward and upward) → the period
    zc = t[1:][np.sign(v[1:]) != np.sign(v[:-1])]
    T_meas = 2 * float(np.mean(np.diff(zc[:20])))
    # exact solution with v(0) = V0·C/(C+Cp) ≈ 5 V, i_L(0) = 0
    V0 = 5.0 * C / Ct + 0.0
    s1, s2 = complex(-alpha, wd), complex(-alpha, -wd)
    # v(t) = A e^{s1 t} + B e^{s2 t}, v(0) = V0, Ct v'(0) = −G V0 − i_L(0) = −G V0
    dv0 = -G * V0 / Ct
    Bc = (dv0 - s1 * V0) / (s2 - s1)
    Ac = V0 - Bc
    vx = np.real(Ac * np.exp(s1 * t) + Bc * np.exp(s2 * t))
    print(f"  C = {C * 1e6:.3f} µF (r_leak {cap['r_leak']:.3g} Ω); f0 = 1/(2π√LC) = {w0 / (2 * math.pi):.2f} Hz; "
          f"damped f_d = {wd / (2 * math.pi):.2f} Hz; Q = ω0 L/R = {w0 * L / R:.2f}; envelope τ = 1/α = {1e3 / alpha:.3f} ms")
    print(f"  engine: period from the zero crossings {T_meas * 1e3:.5f} ms (closed form {2e3 * math.pi / wd:.5f} ms); "
          f"max |v − closed form| over 40 ms = {np.max(np.abs(v - vx)):.2e} V; steps {len(out['h'])}; "
          f"Tellegen {np.max(np.abs(out['tellegen'])):.1e}")
    for n_per in (1, 5, 10, 20):
        k = np.argmin(np.abs(t - n_per * 2 * math.pi / wd))
        print(f"  after {n_per:2d} periods the peak envelope is {V0 * math.exp(-alpha * n_per * 2 * math.pi / wd):.4f} V "
              f"(engine v there {v[k]:+.4f} V)")
    print(f"  the probe's 10 MΩ shortens τ by {100 * (1 - (R / L) / a1):.4f} %")
    return R, L, C


def part_b(R, L, C):
    print("(B) forced: coil 562 15 + 1 µF in series, the current and U_C against f (engine AC analysis)")
    f = np.logspace(math.log10(200), math.log10(3000), 20001)
    for name, r_out, r_add in (("ideal source", 0.0, 0.0), ("AFG1022 50 Ω", 50.0, 0.0), ("AFG1022 + 10 Ω", 50.0, 10.0)):
        c = K.Circuit()
        c.add(K.VSource("G", "g", "0", K.DC(0.0), r_out=r_out, ac=1.0),
              K.Resistor("Ra", "g", "a", r_add if r_add else 1e-9),
              K.Inductor("L1", "a", "b", L, dcr=R), K.Capacitor("C1", "b", "0", C))
        res = c.ac(f)
        I = np.abs(res["i"]["L1"]) if "L1" in res["i"] else np.abs(res["x"][:, c.unknowns().index("L1.i")])
        I = np.asarray(I).reshape(-1)
        Uc = np.abs(res["v"]["b"])
        k = int(np.argmax(I))
        half = I >= I[k] / math.sqrt(2)
        fl, fh = f[half][0], f[half][-1]
        Rt = R + r_out + r_add
        w0 = 1 / math.sqrt(L * C)
        print(f"  {name}: current peak at {f[k]:.2f} Hz (f0 {w0 / 2 / math.pi:.2f}), I_max {I[k] * 1e3:.3f} mA per V "
              f"(1/R_total {1e3 / Rt:.3f}); half-power band {fl:.1f}–{fh:.1f} Hz, Q = f0/Δf = {f[k] / (fh - fl):.3f} "
              f"(closed form ω0L/R_total {w0 * L / Rt:.3f}); U_C peaks at {f[int(np.argmax(Uc))]:.2f} Hz, "
              f"{Uc.max():.3f} V per V")


def part_c(loop):
    print("(C) the coil on the U-core with yoke: the amplitude permeability from the sheet's initial curve")
    Bi, Hi = loop["initial"]
    o = np.argsort(Bi)
    Bi, Hi = Bi[o], Hi[o]
    Bd, Hd = loop["descending"]
    Ba, Ha = loop["ascending"]
    lo, hi = max(Bd.min(), Ba.min()), min(Bd.max(), Ba.max())
    Bg = np.linspace(lo, hi, 4001)
    area = float(np.trapezoid(np.interp(Bg, Ba, Ha) - np.interp(Bg, Bd, Hd), Bg))
    for key, lp in L_PATH.items():
        Vc = V_CORE[key]
        print(f"  mean path {lp:.2f} m ({key}); core volume {Vc * 1e6:.0f} cm³; major loop {area:.0f} J/m³ per cycle → "
              f"{area * Vc:.3f} J per cycle at B̂ ≈ {hi:.2f} T")
        for coil in ("562 14", "562 15"):
            N, R, L0 = COILS[coil]
            for Bh in (0.05, 0.1, 0.2, 0.35, 0.5, 0.7, 0.9):
                Hh = float(np.interp(Bh, Bi, Hi))
                mu = Bh / (MU0 * Hh)
                L = MU0 * mu * N * N * A_CORE / lp
                Ih = Hh * lp / N
                row = f"    {coil} ({N} turns): B̂ {Bh:.2f} T: Ĥ {Hh:6.1f} A/m, μa {mu:5.0f}, L {L:7.3f} H, Î {Ih * 1e3:7.1f} mA"
                for Cx in (1e-6, 10e-6):
                    row += f"; with {Cx * 1e6:.0f} µF T = {2 * math.pi * math.sqrt(L * Cx) * 1e3:7.2f} ms"
                print(row)
        # stored energy at the major loop's tip, against its hysteresis energy per cycle
        Bt = min(hi, Bi.max())
        Wst = float(np.trapezoid(np.interp(np.linspace(0, Bt, 2001), Bi, Hi), np.linspace(0, Bt, 2001))) * Vc
        print(f"    at B̂ = {Bt:.2f} T: energy in the core ∫H dB = {Wst:.3f} J; loss per cycle {area * Vc:.3f} J; "
              f"Q_core ≈ 2π W/ΔW = {2 * math.pi * Wst / (area * Vc):.2f} (copper adds; minor loops need the model)")


def part_d(loop):
    print("(D) demountable transformer on the Block VC 10/1/9 (T-network), 50 Hz: flux, magnetising current, U2")
    Bi, Hi = loop["initial"]
    o = np.argsort(Bi)
    Bi, Hi = Bi[o], Hi[o]
    t = M.transformer_t_equivalent("block_vc_10_1_9", 50.0)
    w = 2 * math.pi * 50.0
    E = t["E_rms"]
    Zs1 = complex(t["R_half"], w * t["L_half"])
    lp = L_PATH["sheet 13 cm"]
    for prim in ("562 18", "562 13", "562 14", "562 15"):
        N1, R1, _ = COILS[prim]
        # iterate the magnetising inductance with the amplitude reached
        Bh = 0.1
        for _ in range(60):
            Hh = float(np.interp(Bh, Bi, Hi, right=np.nan))
            if not np.isfinite(Hh):
                break
            Lm = MU0 * (Bh / (MU0 * Hh)) * N1 * N1 * A_CORE / lp
            Zm = complex(0, w * Lm)
            # supply: E behind Zs1, then R_fe to ground at the midpoint, then Zs1 again; then R1 and Lm
            Zload = R1 + Zm
            Zr = (Zs1 + Zload) * t["R_fe"] / (Zs1 + Zload + t["R_fe"])
            Vm = E * Zr / (Zs1 + Zr)
            I1 = Vm / (Zs1 + Zload)
            Vcoil = I1 * Zm
            Bn = abs(Vcoil) * math.sqrt(2) / (w * N1 * A_CORE)
            if abs(Bn - Bh) < 1e-7:
                break
            Bh = 0.5 * (Bh + Bn)
        if not np.isfinite(Hh) or Bh > Bi.max():
            print(f"  primary {prim} ({N1} turns): the core would pass the drawn curve's end ({Bi.max():.2f} T): "
                  f"saturation, beyond the sheet's data")
            continue
        print(f"  primary {prim} ({N1} turns): B̂ {Bh:.3f} T, Ĥ {Hh:.1f} A/m, L_m {Lm:.3f} H, I1 (no load) "
              f"{abs(I1) * 1e3:.1f} mA rms ({abs(I1) / 1.11 * 100:.0f} % of the supply's rated 1.11 A), coil voltage "
              f"{abs(Vcoil):.3f} V rms")
    # under load, primary 562 13 (250) and secondaries 562 13 / 562 18, no leakage
    N1, R1, _ = COILS["562 13"]
    for sec in ("562 13", "562 18", "562 15"):
        N2, R2, _ = COILS[sec]
        n = N2 / N1
        for RL in (1e9, 100.0, 10.0, 1.0):
            Bh = 0.1
            for _ in range(80):
                Hh = float(np.interp(Bh, Bi, Hi))
                Lm = MU0 * (Bh / (MU0 * Hh)) * N1 * N1 * A_CORE / lp
                Zm = complex(0, w * Lm)
                Z2p = (R2 + RL) / n ** 2          # the secondary referred to the primary
                Zpar = Zm * Z2p / (Zm + Z2p)
                Zload = R1 + Zpar
                Zr = (Zs1 + Zload) * t["R_fe"] / (Zs1 + Zload + t["R_fe"])
                Vm = E * Zr / (Zs1 + Zr)
                I1 = Vm / (Zs1 + Zload)
                Ve = I1 * Zpar                     # the EMF per primary turn × N1
                Bn = abs(Ve) * math.sqrt(2) / (w * N1 * A_CORE)
                if abs(Bn - Bh) < 1e-8:
                    break
                Bh = 0.5 * (Bh + Bn)
            V1 = abs(Vm - I1 * Zs1)               # at the primary's terminals
            U2 = abs(Ve) * n * RL / (R2 + RL)
            print(f"  250 : {N2} ({sec}), load {RL if RL < 1e8 else math.inf:g} Ω: U1 {V1:.3f} V, U2 {U2:.4f} V, "
                  f"U2/U1 {U2 / V1:.4f} against N2/N1 {n:.4f} ({100 * (U2 / V1 / n - 1):+.1f} %), I1 {abs(I1):.3f} A, "
                  f"B̂ {Bh:.3f} T")


def main(pdf):
    with contextlib.redirect_stdout(io.StringIO()):
        LOOP.main(pdf)
    loop = LOOP.LAST
    R, L, C = part_a()
    part_b(R, L, C)
    part_c(loop)
    part_d(loop)


if __name__ == "__main__":
    main(sys.argv[1])
