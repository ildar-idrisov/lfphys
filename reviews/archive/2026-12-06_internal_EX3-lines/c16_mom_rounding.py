"""c16: the finite loop's sensitivity to rounding (the ulp-level differences a different BLAS/LAPACK/SIMD path makes,
e.g. CI's AVX-512 runner): the MoM matrix Z(s) of r14's loop (n_per_length 16) perturbed entry-wise by random
relative 1e-15, solved again; the change of the lamp's current, at the |s| of the latest windows (t up to 1e4 s:
|s| from about 6e-4) and below."""
import math
import sys
import numpy as np
sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import thin_wires as TW  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

rho = B.copper_resistivity()
R = B.lamp_cold_resistance()
loop = TW.FiniteLoop(B.HALF_LIGHT_SECOND, 1.0, 1e-3, resistivity=rho, source=TW.RampStep(12.0, 0.5 / B.C0),
                     r_load=R, n_per_length=16)
rng = np.random.default_rng(4)
for s in (1e-1, 1e-2, 1e-3, 6e-4 + 3e-3j, 1e-4, 1e-5):
    w, ib, it = loop.mesh(loop.cap_for(abs(s), abs(s)))
    zi = complex(loop.z_int(np.array([s]))[0])
    Z = w.matrix(s, zi)
    rid = {int(n): c for c, n in enumerate(w.rows)}
    Z[rid[ib], rid[ib]] += 0.0
    Z[rid[it], rid[it]] += R
    rhs = np.zeros(len(w.rows), complex)
    rhs[rid[ib]] = 1.0
    I0 = np.linalg.solve(Z, rhs)[rid[it]]
    ch = []
    for _ in range(5):
        P = Z * (1 + 1e-15 * (rng.standard_normal(Z.shape) + 1j * rng.standard_normal(Z.shape)))
        ch.append(abs(np.linalg.solve(P, rhs)[rid[it]] / I0 - 1))
    print(f"s = {s!s:>14}: cond {np.linalg.cond(Z):.2e}, lamp current's largest relative change {max(ch):.2e}")
