"""E09: Diode._scalar (math.exp, math.pow) against the array path junction_current/_charge (numpy) on a 20 000-point
sweep: the largest difference in units of the last place. STATUS V55 (ai) says «bit-identical (a 20 000-point sweep to
0 ulp)», «each with a test»; this prints what this host gives and which numpy SIMD extensions it dispatches (an
AVX-512 runner can differ: numpy's exp/log/power have SIMD kernels whose rounding is not libm's).
Run: drun.sh e9 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e09_scalar_vs_array.py
"""
import numpy as np

from lfphys.theories.models import circuit_devices as CD

try:
    from numpy._core._multiarray_umath import __cpu_features__ as F
except ImportError:  # older numpy
    from numpy.core._multiarray_umath import __cpu_features__ as F
print("numpy", np.__version__, "AVX512F", F.get("AVX512F"), "AVX512_SKX", F.get("AVX512_SKX"), "AVX2", F.get("AVX2"))
d = CD.Diode(CD.D1N4007)
v = np.linspace(-1200.0, 4.0, 20000)
worst = {}
for k, vk in enumerate(v):
    i, g, q, c = d._scalar(float(vk))
    ia, ga = (float(a) for a in d.junction_current(vk))
    qa, ca = (float(a) for a in d._charge(vk))
    for nm, s, a in (("I", i, ia), ("g", g, ga), ("Q", q, qa), ("C", c, ca)):
        u = abs(s - a) / np.spacing(abs(a)) if a != 0 else (0.0 if s == 0 else np.inf)
        if u > worst.get(nm, (0, None))[0]:
            worst[nm] = (u, vk)
print({k: (float(u), float(x)) for k, (u, x) in worst.items()} or "all equal to the bit")
