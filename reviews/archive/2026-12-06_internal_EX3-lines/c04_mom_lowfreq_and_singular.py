"""c04: the finite loop by the method of moments (thin_wires.FiniteLoop / WireMoM).
(1) the low-frequency end: at real s from 1e-3 down to 1e-9 s^-1 the loop's lamp current s*I(s) against the line
    theory's (FiniteLoop.tem_laplace) and the DC limit V/(R + R_loop); the scalar potential's term grows as 1/s
    (the EFIE's low-frequency breakdown: a loop current is in its null space), so a rounding floor would show as a
    difference growing as s falls; the Z matrix's condition number is printed;
(2) the singular (static) part: parallel_static (the exact overlap-density integration) against mpmath's double
    integral of the same weights for a self pair (d = a), an adjacent pair and the facing segment of the other wire."""
import math
import sys

import mpmath as mp
import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import thin_wires as TW  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

rho = B.copper_resistivity()
R = B.lamp_cold_resistance()
src = TW.RampStep(12.0, B.FIELD["rise"] / B.C0)
L = B.HALF_LIGHT_SECOND
r_loop = 4 * rho / (math.pi * 1e-6) * L
dc = 12.0 / (R + r_loop)
print(f"DC current {dc*1e6:.6f} uA, loop resistance {r_loop:.6e} Ohm")
print("\n(1) s [1/s]   n/len   N_nodes   s*I_mom [uA]      s*I_tem [uA]      mom/tem - 1     tem/dc - 1      cond(Z)")
for npl in (8, 16, 32):
    loop = TW.FiniteLoop(L, 1.0, 1e-3, resistivity=rho, source=src, r_load=R, n_per_length=npl)
    for s in (1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9):
        row = loop.laplace_many(np.array([s]))[0]
        w, ib, it = loop.mesh(loop.cap_for(s, s))
        zi = complex(loop.z_int(np.array([s]))[0])
        Z = w.matrix(s, zi)
        cond = np.linalg.cond(Z)
        il = -row[1] * s
        tem = loop.tem_laplace(s) * s
        print(f"   {s:7.0e}   {npl:3d}   {len(w.P):5d}   {il.real*1e6:+.10f}   {tem.real*1e6:+.10f}   "
              f"{(il/tem-1).real:+.3e}   {(tem/dc-1).real:+.3e}   {cond:.2e}")
    sys.stdout.flush()

print("\n(2) parallel_static against mpmath (the four weight pairs; relative difference)")
mp.mp.dps = 30


def brute(A1, A2, B1, B2, d):
    out = np.zeros((2, 2))
    for al in range(2):
        for be in range(2):
            def f(u, up):
                x = A1 + u * (A2 - A1)
                xp = B1 + up * (B2 - B1)
                fa = (1 - u) if al == 0 else u
                fb = (1 - up) if be == 0 else up
                return fa * fb / mp.sqrt((x - xp) ** 2 + d * d)
            # split at the near-singular line x = x'
            val = mp.quad(lambda u: mp.quad(lambda up: f(u, up), [0, (A1 + u * (A2 - A1) - B1) / (B2 - B1)
                                                                    if 0 < (A1 + u * (A2 - A1) - B1) / (B2 - B1) < 1
                                                                    else 0.5, 1]), [0, 0.5, 1])
            out[al, be] = float(val) * abs(A2 - A1) * abs(B2 - B1)
    return out


a = 1e-3
for lab, args in (("self, dl = 0.05 m, d = a", (0.0, 0.05, 0.0, 0.05, a)),
                  ("adjacent, 0.05 m then 0.06 m, d = a", (0.0, 0.05, 0.05, 0.11, a)),
                  ("self, dl = 0.008 m (8a), d = a", (0.0, 0.008, 0.0, 0.008, a)),
                  ("facing segment of the other wire, d = 1 m", (0.0, 0.05, 0.0, 0.05, math.hypot(1.0, a))),
                  ("reversed direction, adjacent", (0.0, 0.05, 0.11, 0.05, a))):
    ex = TW.parallel_static(*args)
    br = brute(*args)
    print(f"   {lab:40s} max rel diff {np.max(np.abs(ex / br - 1)):.2e}   (values {ex.ravel()})")
