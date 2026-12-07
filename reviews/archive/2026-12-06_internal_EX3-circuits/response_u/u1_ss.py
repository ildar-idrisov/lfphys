# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U1: the bench's steady state on the current code (the clamps; every state's periodicity, FAST_TOL), logged per
period, with the four turn-off currents and the off rectifier's peak.
Usage: python u1_ss.py <load> [reltol] [bridge] [hmax s]."""
import sys, time
import numpy as np
from u45_power_electronics.engine import psfb as F
load = float(sys.argv[1])
if len(sys.argv) > 2:
    F.RELTOL = float(sys.argv[2])
dev, lr = {"cfd7_lr": ("cfd7", True), "p7_lr": ("p7", True), "cfd7_none": ("cfd7", False)}[sys.argv[3] if len(sys.argv) > 3 else "cfd7_lr"]
if len(sys.argv) > 4:
    F.HMAX = float(sys.argv[4])
s = F.Setup(load, 200e-9, dev, lr)
t_ = time.time()
T = F.PERIOD
def tps(sh):
    g = list(np.round(np.arange(1, 1501) * 1e-9, 15))
    return g + [round(T / 2 + x, 15) for x in g] + [sh % T, (sh + T / 2) % T, T / 2]
ss = F.steady_state(s, t_points=tps, log=lambda m: print(f"{time.time()-t_:6.0f} s  {m}", flush=True))
ch = ss["chunk"]; t = np.asarray(ch["t"]); ip = np.asarray(ch["i"]["TX"])[:, 0]; sh = ss["shift"]
at = lambda tt: float(ip[int(np.argmin(np.abs(t - tt)))])
print(f"load {load} reltol {F.RELTOL} hmax {F.HMAX}: slow {ss['converged']} fast {ss.get('fast_converged')} full residual "
      f"{ss['fast_residual']:.3g} after {ss['iterations']} periods, {time.time()-t_:.0f} s; shift {sh*1e6:.4f} us")
print(f"turn-offs: A {at(T/2):+.4f} B {float(ip[-1]):+.4f} D {at(sh % T):+.4f} C {at((sh + T/2) % T):+.4f} A")
print(f"SR peaks {np.max(ch['v']['s1']):.2f} {np.max(ch['v']['s2']):.2f} V; tellegen {ss['transient'].tellegen:.3g}")
