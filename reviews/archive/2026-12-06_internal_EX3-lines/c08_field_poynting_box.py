"""c08: r14's field run (engine/bench.py FieldRun: 1 mm lossless thin wires 1 m apart at dx = 5 cm, a hard 1 V source,
the cold lamp 1.8745 Ohm) with the energy bookkeeping the world does not do: six open flux planes forming a box of
5 x 5 x 6 cells round the lamp's edge (each plane's power counted inwards), against the lamp's own v*i:
Poynting's theorem says  sum of the inflows = p_lamp + dU_box/dt.  Printed per face, so that «through where» is a
number: the faces facing the gap (z-) and the source's side, against the faces the wire passes through (x- and x+).
Also the lamp's first sample above 1e-3 of its 53 ns value (the Watch caption's start) and the grid's causality
(the lamp's voltage before the gap's light time). Units: the grid's, EMF 1 V (powers in V^2/eta0)."""
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from r14_long_circuit.engine import bench as B  # noqa: E402

R = B.lamp_cold_resistance()
t0 = time.time()
run = B.FieldRun(a=1e-3, R_ohm=R)
sim, dx = run.sim, run.dx
xc, y0, zt = run.XC, run.Y0, run.ZT
lo = (xc - 2.5 * dx, y0 - 2.5 * dx, zt - 2.5 * dx)
hi = (xc + 3.5 * dx, y0 + 2.5 * dx, zt + 2.5 * dx)
faces = {}
for ax, name in ((0, "x"), (1, "y"), (2, "z")):
    for side, val in (("-", lo[ax]), ("+", hi[ax])):
        a = list(lo)
        b = list(hi)
        a[ax] = b[ax] = val
        # inwards: +1 on the low face (along +axis), -1 on the high face
        faces[name + side] = sim.add_flux((tuple(a), tuple(b)), direction=+1 if side == "-" else -1)
box = sim.add_flux((lo, hi))          # the closed box, outward
run.advance_to(16.0)
print(f"grid run {time.time()-t0:.0f} s, steps {sim.steps}, dt {sim.dt:.5f} m/c")
lp = sim.lumped(run.lamp)
tl, pl = np.asarray(lp["t"]), np.asarray(lp["p"])
fl = {k: sim.flux(m) for k, m in faces.items()}
fb = sim.flux(box)
tf = np.asarray(fb["t"])
pin = -np.asarray(fb["power"])
plamp = np.interp(tf, tl, pl)
print("\n t [ns]   p_lamp        inflow(box)   inflow by face: x-          x+          y-          y+          z- (gap)    z+")
for tn in (3.4, 3.67, 4.0, 5.0, 7.0, 10.0, 20.0, 35.0, 53.0):
    tm = tn * 1e-9 * B.C0
    k = int(np.argmin(np.abs(tf - tm)))
    row = "  ".join(f"{np.interp(tm, np.asarray(fl[f]['t']), np.asarray(fl[f]['power'])):+.4e}"
                    for f in ("x-", "x+", "y-", "y+", "z-", "z+"))
    print(f" {tn:6.2f}   {plamp[k]:+.4e}   {pin[k]:+.4e}   {row}")
# cumulative: energy in through the box against the lamp's energy
Ein = np.concatenate([[0.0], np.cumsum(0.5 * (pin[1:] + pin[:-1]) * np.diff(tf))])
El = np.concatenate([[0.0], np.cumsum(0.5 * (plamp[1:] + plamp[:-1]) * np.diff(tf))])
for tn in (10.0, 20.0, 35.0, 53.0):
    k = int(np.argmin(np.abs(tf - tn * 1e-9 * B.C0)))
    print(f" to {tn:5.1f} ns: energy in through the box {Ein[k]:.6e}, the lamp's {El[k]:.6e}, "
          f"difference / lamp {(Ein[k]-El[k])/El[k]:+.3e} (the box's stored field energy and the time sampling)")
# the face sums at the end, as fractions of the box inflow
k = -1
tot = pin[k]
print(" shares of the inflow at the end: " + ", ".join(
    f"{f} {np.asarray(fl[f]['power'])[-1]/tot:+.3f}" for f in ("x-", "x+", "y-", "y+", "z-", "z+")))
# causality and the start
v = np.abs(np.asarray(lp["v"]))
vend = v[-1]
first = tl[np.nonzero(v > 1e-3 * vend)[0][0]]
pre = tl < (1.0 - 2e-3) - 0.0
print(f"\n lamp |v| > 1e-3 of its end value first at t = {first/B.C0*1e9:.4f} ns ({first:.4f} m/c)")
for tm in (0.6, 0.8, 0.9, 0.95, 0.975, 1.0, 1.05, 1.1):
    k = int(np.argmin(np.abs(tl - tm)))
    print(f"   t = {tl[k]:.4f} m/c ({tl[k]/B.C0*1e9:.3f} ns): |v_lamp| / end value = {v[k]/vend:.3e}")
