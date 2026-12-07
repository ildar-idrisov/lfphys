# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U6: one point's transitions through the world's own code (Simulation._window) after a short steady state (two
periods: the code path and the windows' energies, not the steady state's numbers), at a load and a list of dead times:
the switching MOSFET's ledger and Tellegen per window, e_on, with the samples every WINDOW_DT/SUBSAMPLE.
Usage: python u6_window.py <load> <subsample> <dead ns>..."""
import sys, time
import numpy as np
from u45_power_electronics.engine import psfb as F
import u45_power_electronics.viz as V
F.SS_MAX = F.FAST_MAX = 2
F.SUBSAMPLE = int(sys.argv[2])
load = float(sys.argv[1]) / 100
deads = [float(x) * 1e-9 for x in sys.argv[3:]]
sim = V.Simulation.__new__(V.Simulation)
sim.params = {**V.SCHEMA.defaults(), "experiment": "psfb", "load": load, "bridge": "cfd7_lr"} if hasattr(V.SCHEMA, "defaults") else {"experiment": "psfb", "load": load, "bridge": "cfd7_lr"}
V.DEADS_NS[:] = [d * 1e9 for d in deads]
t_ = time.time()
sim._init_psfb()
print(f"load {load} subsample {F.SUBSAMPLE}: {time.time()-t_:.0f} s")
for d in deads:
    for leg in F.LEGS:
        w = sim._window(leg, d)
        print(f"  {leg:9s} {d*1e9:4.0f} ns: e_on {w['e_on']*1e6:8.4f} uJ  e_diss {w['e_diss']*1e6:8.4f}  ledger {w['ledger']*1e6:+8.4f} uJ "
              f"({abs(w['ledger'])/max(abs(w['e_diss']), 5e-8):.3g})  tellegen {w['tellegen']:.3g} excess {w.get('tellegen_excess')}  "
              f"v_th {w['v_th']:.2f} V  reltol {w['reltol']:g}", flush=True)
