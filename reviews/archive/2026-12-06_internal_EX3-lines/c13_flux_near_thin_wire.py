"""c13: where c12's Poynting balance fails. (a) the tests' matched two-wire line (tests/test_fdtd_lumped.py line():
dx = 0.1, D = 1 m, a ramp of 0.5 m/c into a line running into the absorbing layer): the engine's flux monitor on the
whole cross-section x = 1.5 m (both wires cross it) against V*I there (the line's voltage path and Ampere's loop), on
the TEM plateau 4 < t < 6.4 m/c, for the one-cell wire (radius None, no modified nodes) and thin wires a = 1 mm and
5 mm; (b) a closed box in free space between r14's wires (touching neither): E_in against the box's field energy."""
import sys

import numpy as np

sys.path.insert(0, "/lf/lfphys/tests")
sys.path.insert(0, "/lf/visualizations")
import test_fdtd_lumped as TF  # noqa: E402

print("(a) power through the cross-section against V*I, TEM plateau")
for radius in (None, 0.001, 0.005, 0.03):
    sim, v, i1, _ = TF.line(0.1, radius, length=2.5)
    ny, nz = 3.0, 4.0
    pl = sim.add_flux(((1.5, 0.0, 0.0), (1.5, ny, nz)), direction=+1)
    sim.advance_to(6.5)
    V, I = sim.voltage(v), sim.current(i1)
    P = sim.flux(pl)
    sel = (P["t"] > 4.0) & (P["t"] < 6.4)
    sv, si = (V["t"] > 4.0) & (V["t"] < 6.4), (I["t"] > 4.0) & (I["t"] < 6.4)
    vi = abs(V["V"][sv].mean() * I["I"][si].mean())
    print(f"   radius {radius}: flux {np.mean(P['power'][sel]):+.6e}, |V*I| {vi:.6e}, flux / VI - 1 = "
          f"{np.mean(P['power'][sel])/vi - 1:+.3e}")

print("\n(b) a closed box in free space between r14's wires")
from r14_long_circuit.engine import bench as B  # noqa: E402
from lfphys.core.em import fdtd_lumped as Lm  # noqa: E402
run = B.FieldRun(a=1e-3, R_ohm=B.lamp_cold_resistance())
sim = run.sim
n = Lm.node_of(sim, (run.XC, run.Y0, run.ZB + 0.5))
coord = [np.asarray(sim.coords("ey")[0]), np.asarray(sim.coords("ex")[1]), np.asarray(sim.coords("ex")[2])]
lo_i, hi_i = (n[0] - 3, n[1] - 3, n[2] - 3), (n[0] + 4, n[1] + 3, n[2] + 3)
lo = tuple(float(coord[u][lo_i[u]]) for u in range(3))
hi = tuple(float(coord[u][hi_i[u]]) for u in range(3))
mid = sim.add_flux((lo, hi))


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


for tm in (2.0, 4.0, 8.0, 16.0):
    run.advance_to(tm)
    fb = sim.flux(mid)
    Ein = float(np.trapezoid(-np.asarray(fb["power"]), np.asarray(fb["t"])))
    U = u_box(lo, hi)
    print(f"   t = {sim.t:6.3f} m/c: E_in {Ein:+.6e}, U_box {U:+.6e}, (E_in - U)/U = {(Ein - U)/U:+.3e}")
