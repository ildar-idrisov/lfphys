# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-E1, check B1: Bohm guidance (``bohm.advance_ensemble`` with a ``DrivenHamiltonian``) when a SUDDEN switch
falls inside a guidance interval (the world's main case: a flux switched at an arbitrary time while the particles fly).

Closed form (as step E's test): a uniform A = a s(t) e_x on a free Gaussian; psi is the free packet moved by -(q/m) I(t),
I = int a s dt, so every Bohm trajectory is the free one moved by -(q/m) I(T). With s a switch at t_s: I(T) =
a (T - t_s). The split operator is exact here (the knot splits its step; the density matches the closed form to
round-off), so what remains is the guidance: the wave between the interval's three snapshots is interpolated
quadratically in time (it has a kink at t_s) and the Runge-Kutta stages straddle the velocity's jump.

Printed: the largest trajectory error for t_s on an interval boundary and at fractions inside an interval, for dt
halved twice, and the sub-steps taken. Usage (Docker, snapshot at /lf): python checks_bohm_switch.py"""
import argparse
import math

import numpy as np

argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()

from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402
from lfphys.theories.interpretations import bohm  # noqa: E402

g = S.Grid((192, 192), 0.15)
c, k, s = (-3.0, 0.5), (4.0, -1.0), (0.9, 1.1)
psi0 = g.gaussian(c, k, s)
Ux = S.VectorPotential(lambda i, *Z: np.full(np.broadcast(*Z).shape, 1.0 if i == 0 else 0.0))
a, T = 1.5, 1.0
X0 = np.random.default_rng(3).normal(c, s, (200, 2))
free = bohm.gaussian_trajectory(X0, T, c, k, s)

print(f"{'dt':>7s} {'t_s position':>26s} {'max err':>10s} {'mean err':>10s} {'sub-steps (max, total)':>24s}")
for dt in (0.01, 0.005, 0.0025):
    h = 2 * dt
    npair = int(round(T / h))
    for frac, label in ((0.0, "on an interval boundary"),
                        (0.37, "inside, 0.37 of it"), (0.5, "on the middle snapshot")):
        ts = (npair // 2 + frac) * h
        D = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(Ux, S.switch(ts, 0.0, a))])
        op = S.SplitOperator(D, dt, force_cpu=True, why="review")
        psi, X = psi0.copy(), X0.copy()
        nmax, ntot = 0, 0
        for _ in range(npair):
            t0 = op.t
            A_ = psi
            B_ = op.step(A_, 1)
            C_ = op.step(B_, 1)
            X, ns = bohm.advance_ensemble(g, (A_, B_, C_), X, h, D, t0=t0)
            nmax, ntot = max(nmax, int(ns.max())), ntot + int(ns.sum())
            psi = C_
        ref = free.copy()
        ref[:, 0] -= a * (T - ts)
        e = np.linalg.norm(X - ref, axis=1)
        print(f"{dt:7.4f} {label:>26s} {e.max():10.3e} {e.mean():10.3e} {nmax:>12d} {ntot:>11d}")
    # the wave itself: density against the closed form (switch inside a step)
    ts = (npair // 2 + 0.37) * h
    D = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(Ux, S.switch(ts, 0.0, a))])
    op = S.SplitOperator(D, dt, force_cpu=True, why="review")
    out = op.step(psi0.copy(), 2 * npair)
    refw = g.free_gaussian(T, (c[0] - a * (T - ts), c[1]), k, s)
    rho = np.abs(out) ** 2
    print(f"        the wave (switch at 0.74 of a split step): max |rho - rho_exact| / max rho = "
          f"{np.max(np.abs(rho - np.abs(refw) ** 2)) / rho.max():.2e}, steps split {op.recomputed['split']}")
