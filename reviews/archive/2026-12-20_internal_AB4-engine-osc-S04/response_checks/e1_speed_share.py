# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to R-AB4a E-1: the numbers of the «wood» caption: the speed lost over the first turn, steel and wood, 0.5 m, r = 0.20 m;
the energy share. Usage: python caption_numbers.py"""
import sys, math
if "--help" in sys.argv: print(__doc__); sys.exit(0)
import numpy as np
from s04_circular_motion.engine import bench as B
for kind in ("steel", "wood"):
    sp = B.Spiral(kind, 0.5, 0.2, first_s=3 * 1.36)
    t1 = sp.lap(1)
    v0 = float(np.linalg.norm(sp.state(0.0)["v"])); v1 = float(np.linalg.norm(sp.state(t1)["v"]))
    st0, st1 = sp.state(0.0), sp.state(t1)
    E0 = sp.E0; E1 = float(st1["E_k"] + st1["E_p"])
    Ek0 = float(st0["E_k"])
    lost = -float(st1["W"][0] + st1["W"][1])
    print(kind, "m", sp.p.bob.mass, "v0", v0, "v1", v1, "dv %", 100 * (v1 / v0 - 1), "lost mJ", 1e3 * lost,
          "of Ek0 mJ", 1e3 * Ek0, "%", 100 * lost / Ek0)
