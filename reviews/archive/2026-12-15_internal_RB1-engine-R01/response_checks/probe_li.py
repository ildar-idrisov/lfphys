# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""P-E1 probe: the line integral's tail error for slow sinusoids (E1-7) and the emission time (E1-1, E1-2)."""
import argparse
import math
import time

import numpy as np

argparse.ArgumentParser(description=__doc__).parse_args()
from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402
from lfphys.theories.approx import ab_line_integral as LI  # noqa: E402

d, v, tp = 8.0, 2 * math.pi, 3.9
a_ = 0.5 * d / v
print("E1-7: max |F - exp(-omega d/2v) sin(omega t_p + phase)| over 8 phases")
for wTh in (3.0, 1.0, 0.3, 1e-1, 3e-2, 1e-2, 1e-3, 1e-4, 1e-5, 1e-7):
    om = wTh / a_
    worst, t1 = 0.0, time.time()
    for ph in np.linspace(0, 2 * math.pi, 9)[:-1]:
        F = LI.shift_straight(S.sinusoid(1.0, om, ph), tp, d, v)
        worst = max(worst, abs(F - math.exp(-om * a_) * math.sin(om * tp + ph)))
    print(f"  omega d/2v = {wTh:7.0e}: {worst:.3e}  ({(time.time() - t1) / 8 * 1e3:.1f} ms per call)")
print("bench paths, sinusoid vs before (pattern of 40 bins), timing:")
P = LI.bench_paths(d, 30.0)
t = np.linspace(6, 12, 40)
for om in (2.0, 1e-4):
    t1 = time.time()
    out = LI.pattern(S.sinusoid(0.3, om, 0.7), t, np.ones_like(t), P, v, 0.3)
    print(f"  omega {om}: {time.time() - t1:.2f} s, F_mix {out['F_mix']:.9f}")
print("E1-1/E1-2: emission at 0, detection 9")
for ts in (-1.2, -1e-9, 0.0, 1e-9, 2.0):
    for on in (True, False):
        p = S.switch(ts, 0.0, 0.25) if on else S.switch(ts, 0.25, 0.0)
        r = {n: LI.reading(n, p, 0.0, 9.0, 0.25) for n in LI.READINGS}
        li = LI.shift(p, P, 9.0, v, 0.25, t_emit=0.0)
        li0 = LI.shift(p, P, 9.0, v, 0.25)
        print(f"  t_s {ts:+.1e} {'on ' if on else 'off'}: " + ", ".join(f"{n} {r[n]:.4f}" for n in r)
              + f"; LI(t_emit=0) {li:.15f}, LI(no emission) {li0:.15f}")
w, L = 2.0, 30.0
leg = math.hypot(0.5 * d, L)
print("L5 points (review): F with t_emit = 0")
for sz in (2.5, 5.0, 10.0):
    z_src = -(4.5 * sz + 0.5 * w + 1.0)
    tpp = -z_src / v
    for k in (-4.0, -2.0, -1.0):
        ts = tpp + k * d / v
        p = S.switch(ts, 0.0, 0.25)
        F = LI.shift(p, P, tpp + leg / v, v, 0.25, t_emit=0.0)
        F0 = LI.shift(p, P, tpp + leg / v, v, 0.25)
        print(f"  sz {sz}, k {k:+.0f}: t_s {ts:+.3f}: F {F:.15f} (without t_emit {F0:.15f}, diff {F - F0:+.1e})")
