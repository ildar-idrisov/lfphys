# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""P-E1 probe: test_bohm_driven's equivariance scenario (a flux ramped 0 -> 1 quantum while the packet passes the post):
KS distances, mean x, sub-steps and time, for the engine on PYTHONPATH (before / after the knot clipping)."""
import argparse
import math
import time

import numpy as np

argparse.ArgumentParser(description=__doc__).parse_args()
from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402
from lfphys.theories.interpretations import bohm  # noqa: E402

E0, K0 = 2 * math.pi**2, 2 * math.pi
g = S.Grid((160, 160), 0.2)
X, Y = g.mesh()
V = 4 * E0 * 0.5 * (1 + np.tanh((1.0 - np.sqrt(X**2 + Y**2)) / 0.2))
A1 = S.flux_tube(2 * math.pi, (0.0, 0.0), 0.25)
c, s = (0.0, -6.0), (1.0, 1.0)
T = 1.6
npair = int(round(T / (2 * 0.1 / E0)))
dt = T / (2 * npair)
N = 1200
half = np.random.default_rng(11).normal(c, s, (N // 2, 2))
X0 = np.concatenate([half, half * np.array([-1.0, 1.0])])
D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.ramp(0.5, 0.6, 0.0, 1.0))])
op = S.SplitOperator(D, dt, force_cpu=True, why="probe")
psi = g.gaussian(c, (0.0, K0), s)
Xd = X0.copy()
tb, nsub = 0.0, 0
for _ in range(npair):
    t0 = op.t
    a = psi
    b = op.step(a, 1)
    cc = op.step(b, 1)
    t1 = time.time()
    Xd, ns = bohm.advance_ensemble(g, (a, b, cc), Xd, 2 * dt, D, t0=t0)
    tb += time.time() - t1
    nsub += int(ns.sum())
    psi = cc
rho = g.density(psi)
ks = []
for axis in (0, 1):
    marg = rho.sum(axis=1 - axis)
    F = np.cumsum(marg) / marg.sum()
    emp = np.searchsorted(np.sort(Xd[:, axis]), g.axes[axis] + 0.5 * g.d[axis], side="right") / N
    ks.append(float(np.max(np.abs(emp - F))))
print(f"KS {ks[0]:.4f} {ks[1]:.4f} (limit {1.95 / math.sqrt(N):.4f}); <x> ensemble {Xd[:, 0].mean():.4f}, wave "
      f"{g.mean_x(psi)[0]:.4f}; guidance {tb:.1f} s, sub-steps {nsub}, intervals {npair}")
