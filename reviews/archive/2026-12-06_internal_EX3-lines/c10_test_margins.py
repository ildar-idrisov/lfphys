"""c10: the margins of the tightest numeric assertions of tests/test_tline.py (the design table is asserted to
5.000001e-7 mA, exactly half a unit of its sixth decimal; the 1 ms value to 1e-7 mA): how far each computed value is
from failing. A margin of a few 1e-9 mA would be at the mercy of a different libm/SIMD path (CI runs on AVX-512; this
host has none). Also: the same values with every complex sample of the Talbot sum perturbed by 1e-15 relative."""
import math
import sys

import numpy as np

sys.path.insert(0, "/lf/lfphys/tests")
from lfphys.theories.approx import tline as TL  # noqa: E402
import test_tline as TT  # noqa: E402

ln = TT._copper_light_second()
ts = np.array(sorted(TT.DESIGN_TABLE))
i = TL.step_response(ts, [ln, ln], TT.R_COLD, V=12.0)["current"] * 1e3
print(" t [s]      computed [mA]     table       |diff| [mA]   margin to 5.000001e-7")
for t, x in zip(ts, i):
    d = abs(x - TT.DESIGN_TABLE[t])
    print(f" {t:8.0e}  {x:.10f}   {TT.DESIGN_TABLE[t]:.6f}   {d:.3e}     {5.000001e-7 - d:+.3e}")
i1 = TL.step_response([1e-3], [ln, ln], TT.R_COLD, V=12.0)["current"][0] * 1e3
print(f" 1 ms: {i1:.10f} against 2.2522708, |diff| {abs(i1-2.2522708):.3e}, margin to 1e-7 {1e-7-abs(i1-2.2522708):+.3e}")

# the sensitivity of the Talbot sum to rounding of its samples
rng = np.random.default_rng(2)
F, _ = TL._loop_F(12.0, TT.R_COLD, [ln, ln], 0.0, "short")
worst = np.zeros(ts.size)
for _ in range(10):
    def Fp(s):
        v = F(s)
        return v * (1 + 1e-15 * (rng.standard_normal(v.shape) + 1j * rng.standard_normal(v.shape)))
    ip = TL.talbot(Fp, ts) * 1e3
    worst = np.maximum(worst, np.abs(ip - i))
print(" largest change of the table's values [mA] with the samples perturbed by 1e-15: "
      + ", ".join(f"{w:.1e}" for w in worst))
