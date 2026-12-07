# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p02 (response to E3, E4): the finite loop in time at 1000 s, 3162 s and 10^4 s with the loop-charge split, against
the line theory (de Hoog's inversion of FiniteLoop.tem_laplace, which agrees with Talbot's to 1e-10 there), for the
mesh parameters given on the command line: n_per_length, ratio (the mesh's growth from the gaps and the corners), d0
(the gaps' element); with "perturb" the matrices are perturbed by a random relative 1e-15 (the rounding floor); with
"late" at 1e5 and 1e6 s instead (the loop at rest: the line theory is the DC limit there)."""
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import thin_wires as TW  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

npl, ratio, d0 = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
perturb = len(sys.argv) > 4 and sys.argv[4] == "perturb"
late = "late" in sys.argv[4:]
rho, R = B.copper_resistivity(), B.lamp_cold_resistance()
src = TW.RampStep(12.0, B.FIELD["rise"] / B.C0)
loop = TW.FiniteLoop(B.HALF_LIGHT_SECOND, 1.0, 1e-3, resistivity=rho, source=src, r_load=R, n_per_length=npl,
                     ratio=ratio, d0=d0)
if perturb:
    rng = np.random.default_rng(7)
    orig = TW.WireMoM.matrix_parts

    def noisy(self, s, z_int=0.0):
        za, zq = orig(self, s, z_int)
        f = lambda z: z * (1 + 1e-15 * (rng.standard_normal(z.shape) + 1j * rng.standard_normal(z.shape)))  # noqa
        return f(za), f(zq)
    TW.WireMoM.matrix_parts = noisy
t = np.array([1e5, 1e6]) if late else np.array([1e3, 10 ** 3.5, 1e4])
t0 = time.time()
r = loop.response(t)
tem = TW.invert(loop.tem_laplace, t)
print(f"n_per_length {npl:g}, ratio {ratio:g}, d0 {d0:g}{', perturbed 1e-15' if perturb else ''} "
      f"({time.time() - t0:.0f} s)")
for k in range(t.size):
    print(f"  t = {t[k]:8.1f} s: I_load {r['I_load'][k] * 1e6:.10f} uA, line theory {tem[k] * 1e6:.10f} uA, "
          f"difference {r['I_load'][k] / tem[k] - 1:+.3e}")
