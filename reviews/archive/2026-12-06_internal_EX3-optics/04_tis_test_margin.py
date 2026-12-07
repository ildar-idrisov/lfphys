# SPDX-License-Identifier: CC0-1.0
"""Check 04: the margin of test_surface_scatter's rel=1e-14 comparisons. The reference 1 - math.exp(-x^2) loses
log10(1/x^2) digits by cancellation; the engine's -expm1(-x^2) does not. Exact values by the decimal module (60
digits); the reference's own relative error against the test's tolerance."""
import math
from decimal import Decimal, getcontext

import numpy as np

getcontext().prec = 60


def exact(x2):
    return 1 - (-Decimal(x2)).exp()


for s, lam, th in ((2.0, 550.0, 0.0), (10.0, 633.0, 0.5), (60.0, 500.0, 0.2)):
    x = 4 * math.pi * math.cos(th) * s / lam
    x2 = x * x
    ref = 1 - math.exp(-x2)
    eng = float(-np.expm1(-x2))
    ex = exact(x2)
    print(f"sigma {s:5.1f} lam {lam}: x^2 {x2:.3e}; reference rel. error {float((Decimal(ref) - ex) / ex):+.2e}, "
          f"engine rel. error {float((Decimal(eng) - ex) / ex):+.2e}, worst case of the reference "
          f"(half an ulp of exp near 1 over x^2) {2 ** -54 / x2:.1e}; test tolerance 1e-14")

# why the first case passes test_reflection_is_harveys_formula although the reference is 1.5e-14 off: pytest.approx
# with rel= only keeps its default abs=1e-12, and the larger of the two applies
import pytest  # noqa: E402

x = 4 * math.pi * 2.0 / 550.0
eng, ref = float(-np.expm1(-x * x)), 1 - math.exp(-x * x)
print(f"\nfirst case: |eng - ref| / ref = {abs(eng - ref) / ref:.2e}; approx(rel=1e-14) passes: "
      f"{eng == pytest.approx(ref, rel=1e-14)}; approx(rel=1e-14, abs=0) passes: "
      f"{eng == pytest.approx(ref, rel=1e-14, abs=0)}; effective tolerance max(1e-14*ref, 1e-12)/ref = "
      f"{max(1e-14 * ref, 1e-12) / ref:.1e}")
# the same effect elsewhere in the new tests: rel tolerances below 1e-12/|expected|
print("J1_ZERO (3.83): rel=1e-15 asked, effective", f"{max(1e-15 * 3.8317, 1e-12) / 3.8317:.1e}")
