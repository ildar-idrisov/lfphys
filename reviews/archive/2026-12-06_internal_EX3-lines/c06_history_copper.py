"""c06: r14's main preset (copper 1 mm, 1 m apart, the 12 V 5 W lamp cold, 12 V, 1.67 ns rise) by the world's own
engine/bench.py History.compute(); the full result is saved (out/c06_history_copper.npz) for the other checks, and:
(a) the lamp's energy by the world's trapezoid in ln t against the exact integral of the same samples taken as the
    current's piecewise power law (and against the DC tail's closed form);
(b) the first samples (causality: nothing before the gap's light time);
(c) the table of README «What the runs give».
Heavy: about 10 min of one CPU, 1 GB."""
import json
import math
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from r14_long_circuit.engine import bench as B  # noqa: E402

t0 = time.time()
h = B.History(wires="copper", load="lamp", D=1.0, a=1e-3, V=12.0, rise=B.FIELD["rise"] / B.C0)
r = h.compute()
cpu = time.time() - t0
save = {k: np.asarray(v) for k, v in r.items() if isinstance(v, np.ndarray) and v.dtype != object}
# (root path fixed by the responder when the review was moved to archive/, 2026-12-06)
np.savez("/lf/reviews/archive/2026-12-06_internal_EX3-lines/out/c06_history_copper.npz", **save)
with open("/lf/reviews/archive/2026-12-06_internal_EX3-lines/out/c06_history_copper_extra.json", "w") as f:
    json.dump({k: r[k] for k in ("overlap", "euler", "talbot", "dc", "monitor_x", "R", "z0", "r_loop", "l_loop",
                                   "t_switch") if k in r}, f, indent=1, default=float)
print(f"wall time {cpu:.0f} s")
t, I, R = r["t"], r["I_load"], r["R"]
print("R (lamp cold) =", R, " dc =", r["dc"])

# (a) the energy
E_world = r["E_lamp"][-1]
# piecewise power law between samples: I^2 = A t^p on each interval, integrated exactly
p2 = I ** 2 * R
E_pl = 0.0
for k in range(t.size - 1):
    a, b = p2[k], p2[k + 1]
    t1, t2 = t[k], t[k + 1]
    if a > 0 and b > 0:
        q = math.log(b / a) / math.log(t2 / t1)
        E_pl += (b * t2 - a * t1) / (q + 1) if abs(q + 1) > 1e-12 else a * t1 * math.log(t2 / t1)
    else:
        E_pl += 0.5 * (a + b) * (t2 - t1)
E_trap_t = float(np.sum(0.5 * (p2[1:] + p2[:-1]) * np.diff(t)))
print(f"(a) E_lamp world (trapezoid in ln t): {E_world*1e6:.6f} uJ")
print(f"    E_lamp piecewise power law     : {E_pl*1e6:.6f} uJ  (world/pl - 1 = {E_world/E_pl-1:+.3e})")
print(f"    E_lamp trapezoid in t          : {E_trap_t*1e6:.6f} uJ")
dc = r["dc"]
h8 = math.log(10) / 8
print(f"    trapezoid-in-ln-t bias for a constant power at 8/decade: {(1 + 10**0.125)/2*h8/(10**0.125-1) - 1:+.4e}")
print(f"    DC tail 1e3..1e4 s exact: {dc**2*R*9e3*1e6:.6f} uJ")
# line theory energy the same two ways
It = r["I_tem"]
p2t = It ** 2 * R
Et_world = B._trapz_log(p2t, t)[-1]
Et_pl = 0.0
for k in range(t.size - 1):
    a, b = p2t[k], p2t[k + 1]
    t1, t2 = t[k], t[k + 1]
    q = math.log(b / a) / math.log(t2 / t1)
    Et_pl += (b * t2 - a * t1) / (q + 1) if abs(q + 1) > 1e-12 else a * t1 * math.log(t2 / t1)
print(f"    line theory: world rule {Et_world*1e6:.6f} uJ, power law {Et_pl*1e6:.6f} uJ, ratio-1 {Et_world/Et_pl-1:+.3e}")
fil = B.lamp_device()
print(f"    warming bound: world {(r['T_bound'][-1]-293.15)*1e3:.4f} mK, from the power-law energy "
      f"{(B.filament_temperature_from_heat(fil, E_pl)-293.15)*1e3:.4f} mK")

# (b) first samples
print("(b) first samples: t [ns], I_load [mA], I_tem [mA], I_common [mA]")
for k in range(8):
    print(f"    {t[k]*1e9:9.4f}  {I[k]*1e3:+.6e}  {It[k]*1e3:+.6e}  {r['I_common'][k]*1e3:+.6e}")

# (c) the README table
print("(c) README table")
for tt in (1e-8, 1e-7, 1.33e-5, 5.62e-5, 2.37e-3, 1.0, 100.0, 316.0, 1e4):
    k = int(np.argmin(np.abs(np.log(t / tt))))
    print(f"    t={t[k]:.4g} s  I={I[k]*1e3:.5g} mA  I_tem={It[k]*1e3:.5g} mA  ratio={I[k]/It[k]:.4f}  "
          f"I_c={r['I_common'][k]*1e3:.5g} mA  far_tw={r['I_far_tw'][k]*1e6:.4g} uA  far_tem={r['I_far_tem'][k]*1e6:.4g} uA")
k = int(np.nanargmax(I))
print(f"    largest lamp current {I[k]*1e3:.5g} mA at {t[k]:.4g} s; largest ratio {np.nanmax(I/It):.4f} at "
      f"{t[int(np.nanargmax(I/It))]:.4g} s")
print("overlap:", r.get("overlap"))
print("euler:", r.get("euler"))
print("talbot:", r.get("talbot"))
