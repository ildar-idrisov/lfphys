# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-E1, check V1: a break of a V term (a rectangular pulse of a potential bump, with absorbers and their
record, scalar and spinor) inside steps against static operators of the parts' lengths composed — the analogue of step
E's bit-for-bit knot test for A, which the tests do not have for V. Usage (Docker, snapshot at /lf): python checks_v_break.py"""
import argparse
import math

import numpy as np

argparse.ArgumentParser(description=__doc__).parse_args()

from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402

E0 = 2 * math.pi**2
g = S.Grid((96, 96), 0.2)
X, Y = g.mesh()
bump = np.broadcast_to(E0 * np.exp(-((X - 1.0) ** 2 + (Y + 0.5) ** 2)), g.shape)
W = S.absorbing_layer(g, 1, "high", 3.0, 20.0)
psi0 = g.gaussian((0.0, -4.0), (0.0, 2 * math.pi), (1.0, 1.0))
dt = 0.05 / E0
t1, t2 = (10 + 0.3) * dt, (25 + 0.8) * dt          # the pulse's ends at 0.3 of step 11 and 0.8 of step 26
for spinor in (False, True):
    b3 = None
    p0 = psi0
    if spinor:
        b3 = np.zeros((3,) + g.shape)
        b3[2] = 0.2 * np.exp(-(X**2 + Y**2))
        p0 = np.stack([psi0, 0.6 * psi0]) / math.sqrt(1.36)
    D = S.DrivenHamiltonian(S.Hamiltonian(g, W=W, b=b3), V_terms=[(bump, S.pulse(t1, t2 - t1, 1.0))])
    op = S.SplitOperator(D, dt, track_absorbed=True, force_cpu=True)
    a = op.step(p0.copy(), 40)
    H0 = S.Hamiltonian(g, W=W, b=b3)
    H1 = S.Hamiltonian(g, V=bump, W=W, b=b3)
    acc = None
    pieces = [(H0, dt, 10), (H0, t1 - 10 * dt, 1), (H1, 11 * dt - t1, 1), (H1, dt, 14), (H1, t2 - 25 * dt, 1),
              (H0, 26 * dt - t2, 1), (H0, dt, 14)]
    b = p0.copy()
    for H, h, n in pieces:
        o = S.SplitOperator(H, h, track_absorbed=True, force_cpu=True)
        b = o.step(b, n)
        acc = o.acc if acc is None else acc + o.acc
    print(f"{'spinor' if spinor else 'scalar'}: wave bit-identical {np.array_equal(a, b)} "
          f"(max |diff| {np.max(np.abs(a - b)):.1e}); absorbed record max |diff| {np.max(np.abs(op.acc - acc)):.1e}; "
          f"steps split {op.recomputed['split']}; norm + absorbed - 1 = {op.norm(a) + op.absorbed().sum() - 1:.1e}")
