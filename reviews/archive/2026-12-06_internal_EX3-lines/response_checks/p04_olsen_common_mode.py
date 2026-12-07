# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p04 (response to L5): Olsen's quantity, computed. Olsen (the «bigcircuit» slides) combines the two wires into one
equivalent wire of the geometric mean radius √(aD) driven by V/2, and takes its V/I as Landt & Miller's «approximately
resistive and in the vicinity of 400 Ohms». In the thin-wire solution that is (V/2)/(I₁ + I₂) with no load and no
internal resistance: the common mode's impedance 1/(2 y_c). Here in time, for a step of 1 V rising in 1.67 ns, for
1 mm wires 1 m apart (√(aD) = 31.6 mm), perfect and copper, and for the 9.9 mm grid wire of the design's §5.4 (perfect)."""
import sys

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import thin_wires as TW  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

t = np.array([0.5, 1.0, 2.0, 5.0, 15.0, 50.0, 300.0]) / B.C0
for a, rho, lab in ((1e-3, None, "1 mm, perfect"), (1e-3, B.copper_resistivity(), "1 mm, copper"),
                    (9.9e-3, None, "9.9 mm, perfect")):
    w = TW.ParallelWires(a, 1.0, resistivity=rho, gap=0.05)
    b = TW.TwoWireBench(w, TW.RampStep(1.0, 0.5 / B.C0), 0.0, 0.0)
    r = b.response(t)
    zc = 0.5 / (2.0 * r["I_common"])            # (V/2) / (I1 + I2), I1 + I2 = 2 I_common
    print(f"{lab:16s} " + "  ".join(f"t = {x * B.C0:5.1f} m/c: {z:7.1f} Ohm" for x, z in zip(t, zc)), flush=True)
