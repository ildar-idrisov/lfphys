# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-D4 (review R-E4a C3): the measured numbers behind ``lfphys/tests/test_circuit_parts.py`` and the module's
docstrings: the MKS 4 networks of both individuals (their series resistance, branches, fit residuals, the total tan δ
against the printed values, the capacitance's dispersion, the absorption by WIMA's method), the AC solver and a
transient against the closed forms, the PR02's closed forms against a fixed-point iteration and the voltages at which
its circuit element leaves the sheet.

Run (the repository's lfphys on the path): ``python ed4_measure.py > ed4_measure.txt``.
"""
import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.models import circuit_parts as P  # noqa: E402

for losses in ("sheet", "typical"):
    print(f"== MKS 4, losses={losses!r}: C, R_s, branches (of them absorption), fit residual of the dielectric, "
          "total tan δ / printed at the sheet's frequencies, C'(50 Hz)/C − 1, C'(f_hi)/C − 1 (f_hi), absorption by WIMA's method")
    for C in sorted(P.MKS4_PARTS):
        m = P.MKS4Capacitor(C, losses=losses)
        pts = P.MKS4["tan_delta"][m.cls]
        d = m.describe()["dispersion"]
        print(f"  {C * 1e6:6.3g} µF R_s {m.R_s:.4f} Ω n {m.dC.size:2d} ({m.n_absorption}) res {m.fit_residual:.1e} "
              + " ".join(f"{f:.0e}:{m.tan_delta_total(f)[0] / td:.4f}" for f, td in pts)
              + f"  {100 * d['C(50 Hz)/C(1 kHz) - 1']:+.3f} %  {100 * d['C(f_hi)/C(1 kHz) - 1']:+.3f} % "
              f"({m.f_data[1]:.0e} Hz)  DA {100 * m.absorption():.4f} %")
worst = 0.0
for C, esl in ((0.1e-6, False), (1e-6, True), (10e-6, False), (2.2e-6, True)):
    m = P.MKS4Capacitor(C, deviation=0.37)
    for rs in (False, True):
        c = K.Circuit()
        c.add(K.ISource("I", "0", "a", 0.0, ac=1.0), *m.elements("C1", "a", "0", esl=esl, rs=rs))
        f = np.logspace(0, 5.5, 23)
        worst = max(worst, float(np.max(np.abs(c.ac(f)["v"]["a"] / m.impedance(f, esl=esl, rs=rs) - 1))))
print("\nAC solver against the closed-form Z (1 Hz–316 kHz, 4 parts, with and without R_s): largest relative "
      f"{worst:.2e}")
m = P.MKS4Capacitor(1e-6)
Rs, V = 1e3, 5.0
c = K.Circuit()
c.add(K.VSource("V", "in", "0", K.Step(0.0, 0.0, V)), K.Resistor("Rs", "in", "a", Rs), *m.elements("C1", "a", "0"))
ts = np.linspace(0.5e-3, 8e-3, 16)
out = c.transient(8e-3, t_points=ts, reltol=1e-10, vabstol=1e-12).run()
Rk = m.tau / m.dC


def rhs(t, u):
    um, uk = u[0], u[1:]
    ib = (um - uk) / Rk
    return np.concatenate([[((V - um) / Rs - um / m.r_ins - ib.sum()) / m.C_inf], ib / m.dC])


ref = solve_ivp(rhs, (0, 8e-3), np.zeros(1 + m.dC.size), method="Radau", t_eval=ts, rtol=1e-12, atol=1e-15)
print(f"5 V step through 1 kΩ, 1 µF: TR-BDF2 (reltol 1e-10) against Radau: largest |Δv| "
      f"{np.max(np.abs(out['v']['a'] - ref.y[0])):.2e} V; v(1 ms) {out['v']['a'][1]:.6f} V (ideal 1 µF "
      f"{V * (1 - math.exp(-1)):.6f})")

print("\n== PR02 10 Ω ±5 % (u = −0.4, α = −250 ppm/K, 30 °C): closed form against 200 fixed-point steps")
r = P.PR02Resistor(10.0, 0.05, deviation=-0.4, tcr=-250e-6)
for U in (0.5, 2.0, 4.0):
    st = r.steady(U=U, T_amb=30.0)
    R = r.R20
    for _ in range(200):
        R = r.R20 * (1 + r.tcr * (30.0 + 75 * U * U / R - 20))
    print(f"  U {U} V: closed {st['R']:.15g} Ω, fixed point {R:.15g} Ω, film {st['T_film']:.2f} °C")
print("drift band of 10 Ω ±1 % at 1 W (relative):", [v / 10 for v in P.PR02Resistor(10.0, 0.01).drift_band(1.0)])
print("\n== the self-heated element (10 Ω, 20 °C): the voltages where a run leaves the sheet (R = a + c·P closed form)")
for tcr in (250e-6, 0.0, -250e-6):
    el = P.PR02Resistor(10.0, 0.05, tcr=tcr).self_heated("R", "a", "0")
    a, c_ = el._a, el._c

    def U_at(Pw):
        return math.sqrt(Pw * (a + c_ * Pw))

    print(f"  α {tcr * 1e6:+.0f} ppm/K: over_U {el._U_max:.4f} V, over_P (2 W) {U_at(2.0):.4f} V, hot spot 220 °C "
          f"{U_at(200 / 75):.4f} V, film 250 °C (refused) {U_at(230 / 75):.4f} V, runaway {el.v_runaway():.4f} V")
