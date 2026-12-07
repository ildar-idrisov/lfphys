"""The «zvs_energy» check's displayed text (viz.py _psfb_checks) recomputed: is ½·L·I² equal to the energy it states?
And the energy the inductor must give to swing the leading leg's node from 400 V to v_end (two CFD7 C_oss, one
charging and one discharging): E(v_end) = ∫_{v_end}^{400} (400 − v)·[C(v) + C(400 − v)] dv (= Q_oss(400)·400 at v_end = 0)."""
import math
import numpy as np
from lfphys.theories.models import circuit_devices as CD
m = CD.DEVICES["ipa60r280cfd7"]["make"](25.0)
L = CD.AN201709_MODULE["L_lk"] + CD.DEVICES["an201709_resonant_inductor"]["L"]
n = CD.AN201709_MODULE["n"]
Q, E = m.qoss(400.0), m.eoss(400.0)
qv = 2 * Q * 400.0; ee = 2 * 2 * E            # exactly as viz.py
I1, I2 = math.sqrt(qv / L), math.sqrt(ee / L)
print(f"L = {L*1e6:.3f} uH, Q_oss(400) = {Q*1e9:.2f} nC, E_oss(400) = {E*1e6:.3f} uJ")
print(f"displayed: '½·L·I² = 2·Q_oss(400 V)·400 V = {qv*1e6:.3g} µJ ... I = {I1:.3g} A' -> ½·L·I² actually = {0.5*L*I1**2*1e6:.3g} µJ")
print(f"displayed: 'from 2·E_oss (a linear C_oss) {ee*1e6:.3g} µJ: {I2:.3g} A' -> 2·E_oss = {2*E*1e6:.3g} µJ, ½·L·I² = {0.5*L*I2**2*1e6:.3g} µJ")
v = np.linspace(0, 400, 400001)
C = np.array([m.coss.C(x) for x in v]); Cr = C[::-1]
f = (400 - v) * (C + Cr)
for ve in (0.0, 4.0, 8.7, 15.0, 25.0):
    k = v >= ve
    Eneed = np.trapezoid(f[k], v[k])
    I = math.sqrt(2 * Eneed / L)
    print(f"swing 400 V -> {ve:5.1f} V: energy {Eneed*1e6:7.2f} uJ, primary current {I:.3f} A, output {I*n:.1f} A ({I*n/67*100:.0f} % of 67 A) [no i_m, no ripple]")
qb = m.coss.charge(25.0)
print(f"C_oss charge below 25 V: {qb*1e9:.1f} nC of {Q*1e9:.1f} nC ({qb/Q*100:.0f} %)")
# choke: ripple and the peak at full load with the bench's 3.09 uH and AN201709's 2.05 uH
sh = 3.697e-6; Ts = 5e-6
for Lc in (3.09e-6, 2.05e-6):
    dI = 12.0 * (Ts - sh) / Lc   # freewheel interval only (lower bound of the freewheel time)
    print(f"choke {Lc*1e6:.2f} uH: ripple >= {dI:.2f} A pp; i_choke,max/n = {(67 + dI/2)/n:.3f} A")
