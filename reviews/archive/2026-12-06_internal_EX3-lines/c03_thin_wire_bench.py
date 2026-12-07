"""c03: the infinite thin wires (thin_wires.TwoWireBench), r14's main preset (copper, a = 1 mm, D = 1 m, the cold
12 V 5 W lamp 1.8745 Ohm, 12 V, the 1.67 ns rise, 5 cm gaps):
(1) causality: the lamp's current before the gap's light time (D - 2a)/c = 3.329 ns, by de Hoog M = 20, 26, 32;
(2) the inversion's sensitivity to rounding: the transform's samples perturbed by random relative 1e-15 (ulp level,
    as a different libm/SIMD path would) and inverted again;
(3) the gap's width (0.02, 0.05, 0.1 m: a modelling choice, stated) and the source's rise (0.5 ns against 1.67 ns)
    in the shown ratio lamp / line theory;
(4) the zeta quadrature, per_decade 4 (default), 8, 16."""
import math
import sys

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import thin_wires as TW  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

rho = B.copper_resistivity()
R = B.lamp_cold_resistance()
rise = B.FIELD["rise"] / B.C0
print(f"R_cold = {R:.6f} Ohm, rise = {rise:.6e} s, (D-2a)/c = {(1.0-2e-3)/TW.C0*1e9:.4f} ns, D/c = {1/TW.C0*1e9:.4f} ns")


def bench(gap=0.05, rise=rise, per_decade=4):
    w = TW.ParallelWires(1e-3, 1.0, resistivity=rho, gap=gap, per_decade=per_decade)
    return TW.TwoWireBench(w, TW.RampStep(12.0, rise), 0.0, R)


b = bench()
print("\n(1) causality: I_load [mA] by de Hoog M = 20 / 26 / 32 (the line theory's value at 10 ns ~7.23 mA)")
ts = np.array([0.5, 1.0, 2.0, 3.0, 3.2, 3.3, 3.4, 3.5, 3.67, 4.0, 5.0, 10.0]) * 1e-9
res = {M: b.response(ts, M=M)["I_load"] * 1e3 for M in (20, 26, 32)}
for k, t in enumerate(ts):
    print(f"   t = {t*1e9:6.3f} ns   " + "   ".join(f"{res[M][k]:+.4e}" for M in (20, 26, 32)))

print("\n(2) ulp perturbation of the transform's samples (relative 1e-15, 5 draws): spread of I_load / I_load")
rng = np.random.default_rng(1)
for t in (1e-8, 1e-7, 1e-5, 1e-2, 0.9):
    p, T_, g = TW.dehoog_nodes(t, 20, 1e-10)
    fp = np.array([b.laplace(x)[1] for x in p])
    base = TW.dehoog(fp, [t], T_, g, 20)[0]
    vals = []
    for _ in range(5):
        pert = fp * (1 + 1e-15 * (rng.standard_normal(fp.size) + 1j * rng.standard_normal(fp.size)))
        vals.append(TW.dehoog(pert, [t], T_, g, 20)[0])
    vals = np.array(vals)
    print(f"   t = {t:.3g} s: I = {-base*1e3:.10g} mA, max relative change {np.max(np.abs(vals/base-1)):.2e}")

print("\n(3) the gap's width and the rise: ratio I_load / I_tem")
ts = np.array([1e-8, 1e-7, 1e-6, 1e-3, 0.1])
rows = {}
for lab, kw in (("gap 0.05, rise 1.67 ns (r14)", {}), ("gap 0.02", {"gap": 0.02}), ("gap 0.10", {"gap": 0.10}),
                ("rise 0.5 ns", {"rise": 0.5e-9}), ("gap 0.02, rise 0.5 ns", {"gap": 0.02, "rise": 0.5e-9})):
    r = bench(**kw).response(ts)
    rows[lab] = r["I_load"] / r["I_tem"]
    print(f"   {lab:28s} " + "  ".join(f"{x:.5f}" for x in rows[lab]) + "   I_load(10 ns) = "
          f"{r['I_load'][0]*1e3:.4f} mA")
print("   (times: " + ", ".join(f"{t:g}" for t in ts) + " s)")

print("\n(4) the zeta quadrature: I_load relative to per_decade 16")
r16 = bench(per_decade=16).response(ts)["I_load"]
for pdq in (4, 8):
    r = bench(per_decade=pdq).response(ts)["I_load"]
    print(f"   per_decade {pdq:2d}: " + "  ".join(f"{x:+.2e}" for x in r / r16 - 1))
