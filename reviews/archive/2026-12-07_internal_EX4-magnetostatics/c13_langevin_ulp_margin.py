# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c13: the margin of test_langevin_against_mpmath (tolerance 4e-15 relative) against a different libm.

Above x = 0.5 the module evaluates L = coth x - 1/x, G = x - ln 2 - ln x + log1p(-e^{-2x}) in closed form; both
cancel near x = 0.5 (L = 0.164 from 2.164 - 2; G = 0.041 from terms of size 0.5-0.7), so the result's relative
error is the libm's error amplified ~13x (L) and ~30x (G). NumPy's exp/log differ between CPU paths (AVX2,
AVX-512 SIMD loops, the C library): here each exp/log/log1p result is moved by +-1 and +-2 ulp (np.nextafter) in
every sign combination, and the worst relative error against mpmath (40 digits) is reported for x in [0.5, 1.5].
"""
import itertools
import os
import sys

import mpmath
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

refs.cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402


def ulp_move(v, k):
    for _ in range(abs(k)):
        v = np.nextafter(v, np.inf if k > 0 else -np.inf)
    return v


xs = np.linspace(0.5, 1.5, 201)
with mpmath.workdps(40):
    Le = np.array([float(mpmath.coth(mpmath.mpf(x)) - 1 / mpmath.mpf(x)) for x in xs])
    Ge = np.array([float(mpmath.log(mpmath.sinh(mpmath.mpf(x)) / mpmath.mpf(x))) for x in xs])
L, _, G, _ = ms._langevin(xs)
print("module as is (this CPU): max rel err L %.2e, G %.2e (test tolerance 4e-15)" % (
    np.max(np.abs(L / Le - 1)), np.max(np.abs(G / Ge - 1))))
for k in (1, 2):
    worstL = worstG = 0.0
    for se, sl, s1 in itertools.product((-k, 0, k), repeat=3):
        e = ulp_move(np.exp(-2.0 * xs), se)
        coth = (1.0 + e) / (1.0 - e)
        Lp = coth - 1.0 / xs
        Gp = xs - np.log(2.0) - ulp_move(np.log(xs), sl) + ulp_move(np.log1p(-e), s1)
        worstL = max(worstL, np.max(np.abs(Lp / Le - 1)))
        worstG = max(worstG, np.max(np.abs(Gp / Ge - 1)))
    print("libm results moved by up to %d ulp: worst rel err L %.2e, G %.2e" % (k, worstL, worstG))
