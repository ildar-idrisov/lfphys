# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-IND: run times of the tables and of a generator transient (one process, 2 CPUs allowed)."""
import argparse, math, time
import numpy as np
argparse.ArgumentParser(description=__doc__).parse_args()
from lfphys.core.em import induction as ind
from lfphys.theories.models.iron_core import ld_winding, LD_COILS
from lfphys.theories.approx import circuits as C
from lfphys.theories.approx.circuits_elements import Resistor
from lfphys.theories.approx.induction_circuit import MagnetCoil
mag = ind.Cylinder(0.0075, 0.030, 1.30)
w = ld_winding("562_15"); W = ind.Winding("wound", w["p"], w["t"], 0.07, w["turns"])
t0 = time.time(); tab = ind.axial_table(mag, W, np.linspace(-0.25, 0.25, 501), check_every=25); t1 = time.time()
print(f"axial_table 1 mm, 501 nodes, wound: {t1-t0:.1f} s; errors {tab.error}")
for n in (32, 64):
    t0 = time.time(); rt = ind.rotation_table(mag, W, 0.0668, n=n); t1 = time.time()
    print(f"rotation_table n={n} at 66.8 mm: {t1-t0:.1f} s; errors {rt.error}")
t0 = time.time(); K = ind.wall_drag(ind.Cylinder(0.006, 0.012, 1.30), 0.0065, 0.0075, 46e6, z_lo=-0.02, z_hi=1.0); print(f"wall_drag finite tube one position: {time.time()-t0:.2f} s, K {K:.4e}")
f = 20.0; om = 2 * math.pi * f
for load in (10.0, 1e-6):
    ckt = C.Circuit(); el = MagnetCoil("g", "a", "0", rt, L=LD_COILS["562_15"]["L_air"], R=LD_COILS["562_15"]["R"], motion=lambda t: (om * t, om), breaks=())
    ckt.add(el, Resistor("load", "a", "0", load))
    t0 = time.time(); tr = ckt.transient(8 / f, start="dc", reltol=1e-7, t_points=np.linspace(0, 8 / f, 801)); out = tr.run()
    i = out["x"][:, ckt.node("g.i")]
    print(f"generator 562 15 at 20 rev/s, load {load} ohm, 8 periods: {time.time()-t0:.1f} s; last-period current amplitude {np.max(np.abs(i[-100:]))*1e3:.2f} mA; ledger {tr.energy()['relative']:.1e}")
