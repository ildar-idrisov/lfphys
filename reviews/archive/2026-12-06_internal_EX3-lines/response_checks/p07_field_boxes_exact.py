# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p07 (response to W1): the review's boxes (c12: round the lamp, half-widths 3 and 7 cells; c13b: free space between
the wires, touching neither) in r14's field run, now with the exact Poynting sum (``add_flux(..., exact=True)``) and
the grid's discrete energy (``box_energy``): at each time, E_in(t) = E_lamp(t) + U_box(t), E_in = −dt Σ flux out,
E_lamp = dt Σ v·i (for the boxes round the lamp). The review measured (E_in − E_lamp − U)/E_in = 0.64 and (E_in − U)/U
= +0.18 at 16 m/c with the face-centred monitor."""
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.core.em import fdtd_lumped as Lm  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

run = B.FieldRun(a=1e-3, R_ohm=B.lamp_cold_resistance())
sim = run.sim
coord = [np.asarray(sim.coords("ey")[0]), np.asarray(sim.coords("ex")[1]), np.asarray(sim.coords("ex")[2])]
boxes = {}
n_l = Lm.node_of(sim, (run.XC, run.Y0, run.ZT))
for hw in (3, 7):
    lo_i, hi_i = (n_l[0] - hw + 1, n_l[1] - hw, n_l[2] - hw), (n_l[0] + hw, n_l[1] + hw, n_l[2] + hw)
    boxes[f"lamp {hw}"] = (lo_i, hi_i, True)
n_f = Lm.node_of(sim, (run.XC, run.Y0, run.ZB + 0.5))
boxes["free"] = ((n_f[0] - 3, n_f[1] - 3, n_f[2] - 3), (n_f[0] + 4, n_f[1] + 3, n_f[2] + 3), False)
for k, (lo_i, hi_i, lamp) in boxes.items():
    reg = (tuple(float(coord[u][lo_i[u]]) for u in range(3)), tuple(float(coord[u][hi_i[u]]) for u in range(3)))
    boxes[k] = (reg, sim.add_flux(reg, exact=True), lamp)
t0 = time.time()
print(" t [m/c]  box       E_in            E_lamp          U_box           residual / E_in")
for tm in (2.0, 4.0, 8.0, 12.0, 16.0):
    run.advance_to(tm)
    El = float(sim.dt * np.sum(sim.lumped(run.lamp)["p"]))
    for k, (reg, mid, lamp) in boxes.items():
        Ein = float(-sim.dt * np.sum(sim.flux(mid)["power"]))
        U = sim.box_energy(reg)
        e = El if lamp else 0.0
        print(f" {sim.t:6.3f}   {k:7s}  {Ein:+.6e}   {e:+.6e}   {U:+.6e}   {(Ein - e - U) / Ein:+.3e}", flush=True)
print(f"({time.time() - t0:.0f} s)")
