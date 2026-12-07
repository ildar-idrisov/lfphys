"""c12: Poynting's theorem on a box round r14's lamp in the field run (follows c08, where the box's inflow was 6-30 x
the lamp's power): integrated in time,  E_in(t) = E_lamp(t) + U_box(t),  E_in the energy that entered through the
closed box's faces (the engine's closed flux monitor), E_lamp the lamp's own integral of v*i, U_box the field energy
on the grid's nodes inside the box (1/2 eps E^2 + 1/2 mu H^2 dV with the thin wire's modified eps and mu; nodes on a
face counted half). Two boxes (half-widths 2.5 and 6.5 cells about the lamp's edge, faces on node planes)."""
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.core.em import fdtd_lumped as Lm  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

R = B.lamp_cold_resistance()
run = B.FieldRun(a=1e-3, R_ohm=R)
sim, dx = run.sim, run.dx
xg = run.XC + dx / 2
n_lamp = Lm.node_of(sim, (run.XC, run.Y0, run.ZT))       # the lamp's edge from this node along +x
coord = [np.asarray(sim.coords("ey")[0]), np.asarray(sim.coords("ex")[1]), np.asarray(sim.coords("ex")[2])]
boxes = {}
for hw in (3, 7):
    lo_i = (n_lamp[0] - hw + 1, n_lamp[1] - hw, n_lamp[2] - hw)
    hi_i = (n_lamp[0] + hw, n_lamp[1] + hw, n_lamp[2] + hw)
    lo = tuple(float(coord[u][lo_i[u]]) for u in range(3))
    hi = tuple(float(coord[u][hi_i[u]]) for u in range(3))
    boxes[hw] = {"lo": lo, "hi": hi, "mid": sim.add_flux((lo, hi))}
print("lamp node", n_lamp, "boxes", {k: (v["lo"], v["hi"]) for k, v in boxes.items()})


def u_box(lo, hi):
    U = 0.0
    for c in sim.comps:
        cs = [np.asarray(x) for x in sim.coords(c)]
        w = []
        for u in range(3):
            x = cs[u]
            wu = np.where((x > lo[u] + 1e-9) & (x < hi[u] - 1e-9), 1.0, 0.0)
            wu = np.where(np.abs(x - lo[u]) <= 1e-9, 0.5, wu)
            wu = np.where(np.abs(x - hi[u]) <= 1e-9, 0.5, wu)
            w.append(wu)
        W = w[0][:, None, None] * w[1][None, :, None] * w[2][None, None, :]
        m = sim._mats[c][0]
        m = np.broadcast_to(m, sim.shape) if np.ndim(m) else np.full(sim.shape, float(m))
        f = np.asarray(sim.field(c))
        U += 0.5 * float(np.sum(W * m * f * f)) * sim.dV
    return U


t0 = time.time()
print("\n t [m/c]  box   E_in            E_lamp          U_box           (E_in - E_lamp - U_box) / E_in")
for tm in (2.0, 4.0, 8.0, 12.0, 16.0):
    run.advance_to(tm)
    lp = sim.lumped(run.lamp)
    tl, pl = np.asarray(lp["t"]), np.asarray(lp["p"])
    El = float(np.trapezoid(pl, tl)) if tl.size > 1 else 0.0
    for hw, b in boxes.items():
        fb = sim.flux(b["mid"])
        tf, pin = np.asarray(fb["t"]), -np.asarray(fb["power"])
        Ein = float(np.trapezoid(pin, tf)) if tf.size > 1 else 0.0
        U = u_box(b["lo"], b["hi"])
        print(f" {sim.t:6.3f}   {hw:2d}   {Ein:+.6e}   {El:+.6e}   {U:+.6e}   {(Ein - El - U)/Ein:+.3e}")
    sys.stdout.flush()
print(f"({time.time()-t0:.0f} s)")
