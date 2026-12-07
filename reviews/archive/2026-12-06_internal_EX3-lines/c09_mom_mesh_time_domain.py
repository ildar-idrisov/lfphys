"""c09: the finite loop's lamp current in time (FiniteLoop.response, de Hoog M = 20 as the world) for n_per_length
8, 16 (r14), 32, 64 at 3.16 s ... 10^4 s, against the line theory (FiniteLoop.tem_laplace, the same inversion) and the
DC limit: does the mesh converge to the 1e-5 that the engine's LongCircuit docstring and r14's README state?"""
import math
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import thin_wires as TW  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

rho = B.copper_resistivity()
R = B.lamp_cold_resistance()
src = TW.RampStep(12.0, B.FIELD["rise"] / B.C0)
L = B.HALF_LIGHT_SECOND
ts = np.array([10 ** 0.5, 10 ** 1.5, 10 ** 2.5, 1e3, 10 ** 3.5, 1e4])
ref = None
loop0 = TW.FiniteLoop(L, 1.0, 1e-3, resistivity=rho, source=src, r_load=R)
tem = TW.invert(loop0.tem_laplace, ts)
dc = 12.0 / (R + 4 * rho / (math.pi * 1e-6) * L)
print("t [s]: " + "  ".join(f"{t:10.4g}" for t in ts))
print("line theory [uA]: " + "  ".join(f"{x*1e6:.7f}" for x in tem) + f"   (DC {dc*1e6:.7f})")
res = {}
for npl in (8, 16, 32, 64):
    t0 = time.time()
    loop = TW.FiniteLoop(L, 1.0, 1e-3, resistivity=rho, source=src, r_load=R, n_per_length=npl)
    r = loop.response(ts)
    res[npl] = r["I_load"]
    print(f"n/len {npl:2d} ({time.time()-t0:5.0f} s): I_load [uA] " + "  ".join(f"{x*1e6:.7f}" for x in r["I_load"]))
    print("            I_load / line theory - 1: " + "  ".join(f"{x:+.2e}" for x in r["I_load"] / tem - 1))
    sys.stdout.flush()
for a, b in ((8, 16), (16, 32), (32, 64)):
    print(f"change {a}->{b}: " + "  ".join(f"{x:+.2e}" for x in res[b] / res[a] - 1))
