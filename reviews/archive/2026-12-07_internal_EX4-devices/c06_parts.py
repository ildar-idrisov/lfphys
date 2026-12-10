# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C06 (review R-E4a): the parts of theories.models.circuit_parts.

(a) WIMA MKS 4 as a Debye network: tan δ against the sheet's maxima and the fitted target; Kramers–Kronig computed
    independently (C'(f) − C∞ = (2/π) ∫ C''(f') f' /(f'² − f²) df' … here in its subtracted form between two
    frequencies, from C''(f) alone, by quadrature in ln f) against the network's C'(f); the capacitance's dispersion
    over 5 Hz … 100 kHz that the fitted losses imply;
(b) the same capacitor in the circuit: dielectric absorption (charged 1 min to 10 V, shorted 5 s through 1 Ω, opened:
    the voltage that returns after 60 s, in % of the charging voltage);
(c) the PR02 self-heated resistor: the closed form against fixed-point iteration; its circuit element at voltages
    where the film would pass its limits, and with a negative TCR past the thermal runaway;
(d) the rheostat at its ends (x = 0, 1) in a DC solve.
Run: ./drun.sh c06 python /lf/reviews/2026-12-07_internal_EX4-devices/c06_parts.py
"""
import argparse
import math

import numpy as np
from scipy.integrate import quad

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.models import circuit_parts as P  # noqa: E402

print("== (a) MKS 4 Debye networks")
for Cn in (0.1e-6, 1.0e-6, 10e-6):
    cap = P.MKS4Capacitor(Cn)
    f = np.array([5.0, 50.0, 1e3, 1e4, 1e5])
    td = cap.tan_delta(f)
    tgt = cap.tan_delta_target(f)
    print(f"{Cn * 1e6:5.2f} µF: branches {cap.dC.size}, fit residual {cap.fit_residual:.2e}; tan δ at 5 Hz…100 kHz "
          + ", ".join(f"{a:.4f}({b:.4f})" for a, b in zip(td, tgt)) + "  (model(target))")
    Cp = cap.capacitance(f)
    print(f"        C'(f)/C'(1 kHz): " + ", ".join(f"{x:.4f}" for x in Cp / cap.capacitance(1e3)[0])
          + f";  C∞/C(1 kHz) {cap.C_inf / cap.C:.4f}")

    # Kramers–Kronig, subtracted: C'(f1) − C'(f2) = (2/π) ∫_0^∞ C''(x) [x/(x² − f1²) − x/(x² − f2²)] dx (principal
    # value); with u = ln x and the network's C'' only (no use of its C'): evaluated by quad with 'cauchy' weights
    def cpp(x):
        return float(cap._cprime(x)[1][0])

    def pv(fk):
        """PV ∫_0^∞ C''(x) x / (x² − fk²) dx: regular pieces by quad (in ln x), [fk/10, 10 fk] with Cauchy weights."""
        reg = lambda u: cpp(math.exp(u)) * math.exp(2 * u) / (math.exp(2 * u) - fk * fk)
        tot = quad(reg, math.log(1e-6), math.log(fk / 10), limit=400)[0]
        tot += quad(reg, math.log(fk * 10), math.log(1e13), limit=400)[0]
        tot += quad(lambda x: cpp(x) * x / (x + fk), fk / 10, fk * 10, weight="cauchy", wvar=fk, limit=400)[0]
        return tot

    def kk_diff(f1, f2):
        return 2 / math.pi * (pv(f1) - pv(f2))

    for f1, f2 in ((50.0, 1e3), (1e3, 1e5)):
        net = float(cap.capacitance(f1)[0] - cap.capacitance(f2)[0])
        kk = kk_diff(f1, f2)
        print(f"        C'({f1:g}) − C'({f2:g}): network {net / cap.C * 100:.4f} % of C, Kramers–Kronig from C'' "
              f"{kk / cap.C * 100:.4f} %")

print("\n== (b) dielectric absorption of the 1 µF part in the circuit")
cap = P.MKS4Capacitor(1.0e-6)
c = K.Circuit()
c.add(K.VSource("V", "s", "0", K.DC(10.0)),
      K.Switch("S1", "s", "a", r_on=1.0, r_off=math.inf, schedule=[(60.0, False)], closed=True),
      K.Switch("S2", "a", "0", r_on=1.0, r_off=math.inf, schedule=[(60.0, True), (65.0, False)], closed=False),
      *cap.elements("C", "a", "0"))
tr = K.Transient(c, 125.0, start="zero", reltol=1e-8)
out = tr.run()
t, v = out["t"], out["v"]["a"]
print(f"v(60 s) {np.interp(60.0, t, v):.4f} V, v(65 s) {np.interp(65.0, t, v):.2e} V, recovered v(125 s) "
      f"{v[-1]:.4f} V = {v[-1] / 10 * 100:.3f} % of 10 V (the leakage 1/(R_ins C) = {1 / (cap.r_ins * cap.C):.2e} /s)")

print("\n== (c) PR02 self-heating")
r = P.PR02Resistor(10.0, 0.05, tcr=250e-6)
for U in (1.0, 4.0, 4.47, 6.0):
    try:
        s = r.steady(U=U)
    except ValueError as e:
        print(f"U {U:5.2f} V: steady() refuses: {e}")
        continue
    R = 10.0
    for _ in range(200):
        R = r.R20 * (1 + r.tcr * (20.0 + r.R_th * U * U / R - 20.0))
    print(f"U {U:5.2f} V: closed form R {s['R']:.9f} Ω vs fixed point {R:.9f}; film {s['T_film']:.1f} °C; flags "
          f"over_P {s['over_P']} over_hot_spot {s['over_hot_spot']}")
for tcr in (250e-6, -250e-6):
    r = P.PR02Resistor(10.0, 0.05, tcr=tcr)
    el = r.self_heated("R", "a", "0")
    for U in (4.0, 6.0, 11.0, 12.0, 20.0):
        c = K.Circuit()
        c.add(K.VSource("V", "a", "0", K.DC(U)), el)
        try:
            op = c.dc()
            i = abs(float(op["i"]["V"][0] if np.ndim(op["i"]["V"]) else op["i"]["V"]))
            R = U / i
            T_f = 20.0 + r.R_th * U * i
            try:
                st = r.steady(U=U)
                st_txt = f"steady(): R {st['R']:.4f}"
            except Exception as e:     # noqa: BLE001
                st_txt = f"steady() refuses: {type(e).__name__}"
            print(f"tcr {tcr * 1e6:+.0f} ppm/K, U {U:5.1f} V: element R {R:.4f} Ω, P {U * i:.2f} W (rated 2 W), film "
                  f"{T_f:.0f} °C (max 250); {st_txt}")
        except Exception as e:     # noqa: BLE001
            print(f"tcr {tcr * 1e6:+.0f} ppm/K, U {U:5.1f} V: DC refused: {e}")

print("\n== (d) rheostat at its ends")
for x in (0.0, 1.0, 0.25):
    c = K.Circuit()
    rh = P.Rheostat("RH", "a", "w", "0", x=x)
    c.add(K.VSource("V", "a", "0", K.DC(10.0)), rh, K.Resistor("RL", "w", "0", 50.0))
    op = c.dc()
    print(f"x {x}: v_w {op['v']['w']:.6f} V (closed form {10 * (50 * (1 - x) * 100 / (50 + (1 - x) * 100)) / (x * 100 + 50 * (1 - x) * 100 / (50 + (1 - x) * 100)) if x < 1 else 0.0:.6f})")
