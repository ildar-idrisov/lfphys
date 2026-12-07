# SPDX-License-Identifier: CC0-1.0
"""Check 09: what the new tests' tight pytest.approx(rel=...) tolerances enforce. pytest.approx with only rel= keeps
its default abs=1e-12 and accepts the larger of the two, so for an expected value |x| < 1e-12 / rel the relative
tolerance written is not the one applied. Here: the Seidel sums of test_rays.test_seidel_sums_against_exact_rays
(rel=1e-8, «measured to 5e-10») and of test_petzval_of_a_thin_lens (rel=1e-13), recomputed with the tests' set-ups,
and the tolerance pytest actually applies to each."""
import importlib.util
import math
import sys

sys.path.insert(0, "/lf/lfphys/tests")
spec = importlib.util.spec_from_file_location("trays", "/lf/lfphys/tests/test_rays.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
from lfphys.core.optics import rays as R  # noqa: E402
from lfphys.theories.approx import ray_optics as RO  # noqa: E402

s = R.System([R.Surface(-20.0, math.inf, 6.0, stop=True), T.LENSES["biconvex N-BK7"]])
for case in ("finite", "infinite"):
    if case == "finite":
        sd, got = T._seidel_from_rays(s, T.LD, -296.0, 30.0, 0.0, 0)
    else:
        sd, got = T._seidel_from_rays(s, T.LD, -math.inf, 0.0, math.radians(5), 0)
    for i, key in enumerate(("S1", "S2", "S3", "S4", "S5")):
        x = sd["S"][i]
        eff = max(1e-8 * abs(x), 1e-12) / abs(x)
        print(f"{case:8s} {key}: Seidel {x:+.6e}, from rays {got[key]:+.6e}, |diff|/|S| {abs(got[key] - x) / abs(x):.1e}; "
              f"tolerance written 1e-8, applied {eff:.1e}")
s2 = R.System([R.Surface(-10.0, math.inf, 5.0, stop=True), T.LENSES["biconvex N-BK7"]])
sd = RO.seidel(s2, T.LD, -300.0, h_obj=10.0, stop=0)
x = sd["S"][3]
print(f"petzval S_IV {x:.6e}: tolerance written 1e-13, applied {max(1e-13 * abs(x), 1e-12) / abs(x):.1e}")
