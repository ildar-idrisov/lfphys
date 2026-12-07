# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p01 (response to E3): the finite loop's lamp current s*I(s) at real s from 10 to 1e-12 1/s, solved by the new
loop-charge split (WireMoM.solve) and by the old direct solve of the whole Z, against the line theory
(FiniteLoop.tem_laplace) and the DC limit; and each solve's sensitivity to a random relative 1e-15 perturbation of the
matrix entries (as c16 of the review: the ulp-level differences of another BLAS, libm or SIMD path)."""
import math
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import thin_wires as TW  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

rho, R = B.copper_resistivity(), B.lamp_cold_resistance()
src = TW.RampStep(12.0, B.FIELD["rise"] / B.C0)
L = B.HALF_LIGHT_SECOND
dc = 12.0 / (R + 4 * rho / (math.pi * 1e-6) * L)
print(f"DC current {dc * 1e6:.9f} uA")
rng = np.random.default_rng(4)
print(" n   s [1/s]   N    new/tem - 1     old/tem - 1     tem/dc - 1     new: 1e-15 pert.   old: 1e-15 pert.")
for npl in (8, 16):
    loop = TW.FiniteLoop(L, 1.0, 1e-3, resistivity=rho, source=src, r_load=R, n_per_length=npl)
    for s in (10.0, 1.0, 1e-1, 1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9, 1e-12):
        t0 = time.time()
        w, ib, it = loop.mesh(loop.cap_for(abs(s), abs(s)))
        zi = complex(loop.z_int(np.array([s]))[0])
        V = complex(src.laplace(s))
        rid = {int(n): c for c, n in enumerate(w.rows)}
        za, zq = w.matrix_parts(s, zi)
        za[rid[it], rid[it]] += R
        rhs = np.zeros(len(w.rows), complex)
        rhs[rid[ib]] = V
        new = w._solve_loop_charge(za, zq, rhs)[rid[it]]
        old = np.linalg.solve(za + zq, rhs)[rid[it]]
        tem = loop.tem_laplace(s)
        pn, po = [], []
        for _ in range(3):
            pa = za * (1 + 1e-15 * (rng.standard_normal(za.shape) + 1j * rng.standard_normal(za.shape)))
            pq = zq * (1 + 1e-15 * (rng.standard_normal(zq.shape) + 1j * rng.standard_normal(zq.shape)))
            pn.append(abs(w._solve_loop_charge(pa, pq, rhs)[rid[it]] / new - 1))
            po.append(abs(np.linalg.solve(pa + pq, rhs)[rid[it]] / old - 1))
        print(f"{npl:3d}  {s:7.0e}  {len(w.P):5d}  {(new / tem - 1).real:+.6e}  {(old / tem - 1).real:+.6e}  "
              f"{(s * tem / dc - 1).real:+.4e}  {max(pn):.1e}  {max(po):.1e}   ({time.time() - t0:.1f} s)", flush=True)
