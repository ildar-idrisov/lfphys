# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27), E37M: the exact supremum of P(Z >= c sqrt(M)) over local models with memory (Giustina et
al.'s concentrated CH-Eberhard process, eps = 0) for longer samples than e37m_martingale.py, to see whether it stays
below Hoeffding's exp(-2 c^2 / r^2) when M (the number of contributing trials + 1) is random. Dynamic programming
over (trial, number of +4 events, number of -4 events) with numpy arrays; argv[1] the report file."""
import itertools
import math
import sys

import numpy as np

out = open(sys.argv[1], "w")


def say(*a):
    print(*a, flush=True)
    print(*a, file=out, flush=True)


choices = set()
for Aa, Aa2, Bb, Bb2 in itertools.product((1, 0), repeat=4):
    s = 0.25 * (Aa and Bb)
    f = 0.25 * ((Aa and not Bb2) + ((not Aa2) and Bb) + (Aa2 and Bb2))
    choices.add((s, f))
choices = sorted(choices)
say("distinct (P(+4), P(-4)) per trial over the 16 strategies:", choices)

for N in (40, 80, 160, 320):
    u = np.arange(N + 1)[:, None]
    d = np.arange(N + 1)[None, :]
    Z = 4.0 * u - 4.0 * d
    Msq = np.sqrt(u + d + 1.0)
    row = []
    for c in (1.0, 2.0, 4.0, 6.0, 8.0, 10.0):
        V = (Z >= c * Msq - 1e-12).astype(float)
        V[(u + d) > N] = 0.0
        for i in range(N - 1, -1, -1):
            best = None
            for s, f in choices:
                cand = (1 - s - f) * V
                cand[:-1, :] += s * V[1:, :]
                cand[:, :-1] += f * V[:, 1:]
                best = cand if best is None else np.maximum(best, cand)
            V = best
        sup = V[0, 0]
        bound = math.exp(-2 * c * c / 64.0)
        row.append(f"c {c:4.1f}: sup {sup:.4e} / bound {bound:.4e} = {sup / bound:.4f}")
    say(f"trials {N}: " + "; ".join(row))
out.close()
