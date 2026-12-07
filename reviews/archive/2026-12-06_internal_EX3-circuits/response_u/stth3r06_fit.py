# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U1: the clamp diodes D2, D3 of AN201709 (STTH3R06U, ST DS3697 Rev 4, October 2021): the SPICE parameters fitted to
the sheet's Figure 2 (forward voltage at Tj = 25 °C, maximum values: the only 25 °C curve drawn) and Figure 11
(junction capacitance against reverse voltage, typical, 25 °C, 1 MHz), both digitised from the vector drawing
(u45's engine/parts.py holds the tables); the transit time from Figure 6's Q_rr at I_F = I_F(AV) = 3 A, 10 A/µs,
V_R = 400 V, Tj = 125 °C (81.4 nC) × Figure 8's 25 °C ratio (0.462). Bounds: IS at most the printed reverse leakage at V_RRM
and 25 °C (3 µA: SPICE's reverse current is −IS), VJ at least 0.3 V (a junction's built-in potential; the drawn
curve starts at 1 V)."""
import numpy as np
from scipy.optimize import least_squares
from lfphys.theories.models import circuit_devices as CD
from u45_power_electronics.engine import parts as P

V, I = np.array(P.STTH3R06_VF25).T
sel = I <= 10.5          # the bench's clamp currents are a few amperes: the fit over 0.1–10 A (Figure 2 beyond is listed)
V, I = V[sel], I[sel]
def fw(p):
    IS, N, RS = np.exp(p[0]), p[1], p[2]
    d = CD.Diode(CD.DiodeModel(IS=IS, N=N, RS=RS, TNOM=298.15), 298.15)
    return np.array([d.forward_voltage(i) for i in I]) - V
r = least_squares(fw, [np.log(1e-9), 2.0, 0.03], bounds=([np.log(1e-20), 0.5, 0.0], [np.log(P.STTH3R06['IR_25']), 10.0, 1.0]))
IS, N, RS = float(np.exp(r.x[0])), float(r.x[1]), float(r.x[2])
print(f"forward: IS {IS:.5g} A, N {N:.5f}, RS {RS:.5g} ohm; largest misfit {np.abs(fw(r.x)).max()*1e3:.1f} mV over {I.min():.2f}..{I.max():.1f} A")
d = CD.Diode(CD.DiodeModel(IS=IS, N=N, RS=RS, TNOM=298.15), 298.15)
for i in (0.12, 1.0, 3.0, 10.0, 50.0):
    print(f"  V_F({i} A) {d.forward_voltage(i):.4f} V; drawn {np.interp(i, np.array(P.STTH3R06_VF25)[:, 1], np.array(P.STTH3R06_VF25)[:, 0]):.4f}")
print(f"  V_F at 3 A {d.forward_voltage(3.0):.4f} V (printed max 1.7 V at 25 C)")
Vr, C = np.array(P.STTH3R06_CJ).T
def cj(p):
    CJO, VJ, M = np.exp(p[0]), np.exp(p[1]), p[2]
    return np.log(CJO / (1 + Vr / VJ) ** M) - np.log(C * 1e-12)
r2 = least_squares(cj, [np.log(80e-12), np.log(0.7), 0.4], bounds=([np.log(1e-13), np.log(0.3), 0.05], [np.log(1e-9), np.log(5.0), 0.95]))
CJO, VJ, M = float(np.exp(r2.x[0])), float(np.exp(r2.x[1])), float(r2.x[2])
print(f"junction: CJO {CJO*1e12:.4g} pF, VJ {VJ:.4g} V, M {M:.4f}; largest misfit {np.abs(np.expm1(cj(r2.x))).max()*100:.1f} % over 1..600 V")
for v in (1, 10, 100, 400, 600):
    print(f"  C_j({v} V) {CJO/(1+v/VJ)**M*1e12:.2f} pF; drawn {np.interp(v, Vr, C):.2f}")
qrr = P.STTH3R06["Qrr_125"] * P.STTH3R06["Qrr_ratio_25"]
tt = CD.tt_from_qrr(CD.DiodeModel(IS=IS, N=N, RS=RS, TNOM=298.15), qrr, P.STTH3R06["Qrr_IF"], P.STTH3R06["Qrr_didt"])
print(f"recovery: Q_rr(25 C) {qrr*1e9:.2f} nC at 3 A, 10 A/us: TT {tt*1e9:.3f} ns")
