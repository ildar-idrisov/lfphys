# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-S4b P2 and P4, processing: the air ring's dominant pole (S46's ``bench.ring_pole``, no transient run) for the coil
562 15 with each capacitor of Lab part 2, with and without the MKS 4's series resistance R_s: the period against
Thomson's with the marked C, split into the loop resistance's closed form 1/√(1 − R²C/(4L)) − 1 and the rest (the
film's C(f), the probes); the line through the origin over C_ALL; the free ring's caption numbers (1 µF, 5 V)."""
import argparse
import math

ap = argparse.ArgumentParser(description=__doc__)
ap.parse_args()

import numpy as np  # noqa: E402

from s46_oscillating_circuit import viz as VZ  # noqa: E402
from s46_oscillating_circuit.engine import bench as B, kit  # noqa: E402

coil = kit.COILS["562_15"]
L, Rc, rl = coil["L_air"], coil["R"], kit.lead()
print(f"coil 562 15: L {L} H, R {Rc} Ω; lead {rl:.6f} Ω; R_s in the world's circuits: {kit.CAP_RS}")
print("  C µF   R_s Ω    R²C/4L      R factor    T_pole/T_Th−1   rest (film C(f), probes)   [R_s left out: T_pole/T_Th−1]")
xs, ys, ys0 = [], [], []
for c in VZ.C_ALL:
    _el, cap = kit.capacitor("C1", c * 1e-6, "c", "0")
    R = Rc + 3 * rl + cap.R_s                         # the coil, three leads (no resistor: W1 as R1), R_s
    x = R * R * c * 1e-6 / (4 * L)
    fr = 1 / math.sqrt(1 - x) - 1
    Tth = 2 * math.pi * math.sqrt(L * c * 1e-6)
    s = B.ring_pole("562_15", "none", cap, 0.0, with_rs=True)
    s0 = B.ring_pole("562_15", "none", cap, 0.0, with_rs=False)
    d, d0 = 2 * math.pi / s.imag / Tth - 1, 2 * math.pi / s0.imag / Tth - 1
    xs.append(math.sqrt(c)); ys.append(2 * math.pi / s.imag * 1e3); ys0.append(2 * math.pi / s0.imag * 1e3)
    print(f"  {c:5g}  {cap.R_s:.4f}  {x:.3e}  {fr:+.3e}  {d:+.3e}       {d - fr:+.3e}                  [{d0:+.3e}]")
xs, ys, ys0 = map(np.array, (xs, ys, ys0))
k = float(np.sum(xs * ys) / np.sum(xs * xs))
k0 = float(np.sum(xs * ys0) / np.sum(xs * xs))
ref = 2 * math.pi * math.sqrt(L * 1e-6) * 1e3
print(f"line through 0 over C_ALL (unweighted, the poles): {k:.5f} ms/√µF (R_s left out: {k0:.5f}) against "
      f"2π√L {ref:.5f} ({k / ref - 1:+.3%})")

_el, cap = kit.capacitor("C1", 1e-6, "c", "0")
for rs in (False, True):
    s = B.ring_pole("562_15", "none", cap, 0.0, with_rs=rs)
    a, wd = -s.real, s.imag
    T = 2 * math.pi / wd
    Q = abs(s) / (2 * a)
    print(f"free ring 1 µF, 5 V, R_s {'in' if rs else 'out'}: f {1 / T:.3f} Hz, Q {Q:.4f}, τ {1e3 / a:.4f} ms, "
          f"after 1 / 10 periods {5 * math.exp(-a * T):.4f} / {5 * math.exp(-10 * a * T):.4f} V")
