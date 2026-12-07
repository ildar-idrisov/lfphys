# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U1: how fast the fast states (the secondary's ringing) settle. After the bench's steady state (slow states), run
N more periods at the same shift, each from the last one's end, and print per period the change of the state over the
period (the fast states' periodicity) and the primary current at the four turn-offs.
Usage: python u1_decay.py <load> <periods> [reltol of every period, default the bench's]."""
import importlib, sys, time
import numpy as np
F = importlib.import_module("u45_power_electronics.engine.psfb")
if len(sys.argv) > 3:
    F.RELTOL = float(sys.argv[3])
load, N = float(sys.argv[1]), int(sys.argv[2])
s = F.Setup(load, 200e-9, "cfd7", True)
t_ = time.time()
ss = F.steady_state(s)
sh = ss["shift"]; T = F.PERIOD
x = ss["transient"].x.copy()
print(f"steady state: shift {sh*1e6:.4f} us, {ss['iterations']} periods, {time.time()-t_:.0f} s", flush=True)
names = None
for k in range(N):
    b, tr, ch = F._period(s, sh, x, [T / 2, sh % T, (sh + T / 2) % T])
    t = np.asarray(ch["t"]); ip = np.asarray(ch["i"]["TX"])[:, 0]
    at = lambda tt: float(ip[int(np.argmin(np.abs(t - tt)))])
    x1 = tr.x.copy()
    c = b.c
    fast = {"i_p": float(np.asarray(ch["i"]["TX"])[-1, 0]), "v_s1": float(np.asarray(ch["v"]["s1"])[-1]),
            "v_s2": float(np.asarray(ch["v"]["s2"])[-1])}
    dx = np.abs(x1 - x)
    j = int(np.argmax(dx / (np.abs(x1) + 1e-3)))
    print(f"period {k+1}: i_p(0) {x[c.node('TX.i1')] if 'TX.i1' in c.names else float('nan'):+.4f} -> {fast['i_p']:+.4f} A; "
          f"turn-offs A {at(T/2):+.3f} B {fast['i_p']:+.3f} D {at(sh%T):+.3f} C {at((sh+T/2)%T):+.3f}; "
          f"v_s1(T) {fast['v_s1']:+.3f} v_s2(T) {fast['v_s2']:+.3f}; largest relative change {dx[j]/(abs(x1[j])+1e-3):.3g} "
          f"in {c.names[j] if hasattr(c, 'names') else j}; {time.time()-t_:.0f} s", flush=True)
    x = x1
