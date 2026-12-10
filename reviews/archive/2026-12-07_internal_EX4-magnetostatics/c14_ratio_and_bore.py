# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c14: two small recomputations for L3 and L5.

(1) The loaded ratio U2/U1 of 562 13 -> 562 13 at 50 Hz with the module's leakage (L_sigma 15.79 / 15.78 mH, notes
    §4.5), the printed 0.6 ohm per coil, an ideal source at the primary's terminals and a linear magnetising
    inductance of 0.5, 0.677 and 1.0 H (the notes take the secant at N I = 250 A), loads 100, 10, 1 ohm: the T-network
    solved by hand here (phasors), against the notes' 0.941 / 0.648 / 0.097 and the design's no-leakage 0.893 / 0.455.
(2) The former's half-side p from 562 15's «9.5 ohm approx.» moved by +-5 % and +-10 % (``coil_section``, wound
    shape, 7 cm, fill 0.6), and the clearance it leaves round the 4 cm leg.
"""
import cmath
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import LD_COILS  # noqa: E402

w = 2 * math.pi * 50
print("== (1) U2/U1, 562 13 -> 562 13, 50 Hz")
for Lm in (0.5, 0.677, 1.0):
    row = []
    for RL in (100.0, 10.0, 1.0):
        Z1 = 0.6 + 1j * w * 0.01579
        Z2 = 0.6 + 1j * w * 0.01578 + RL
        Zm = 1j * w * Lm
        Zp = Zm * Z2 / (Zm + Z2)
        row.append(abs(Zp / (Z1 + Zp) * RL / Z2))
    print("L_m %.3f H: U2/U1 = %.3f / %.3f / %.3f at 100 / 10 / 1 ohm" % (Lm, *row))
print("X_sigma per side at 50 Hz: %.2f ohm" % (w * 0.01579))

print("\n== (2) the bore from 562 15's resistance")
c = LD_COILS["562_15"]
for f in (0.90, 0.95, 1.0, 1.05, 1.10):
    sec = ms.coil_section(c["turns"], c["wire"], 0.07, 0.6, shape="wound", R=c["R"] * f)
    print("R %.3f ohm: p %.4f cm, clearance round the leg %.2f mm" % (c["R"] * f, sec["p"] * 100,
                                                                     (sec["p"] - 0.02) * 1e3))
