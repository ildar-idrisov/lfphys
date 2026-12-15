# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-E1, check B1's diagnosis: the trajectory error of ``checks_bohm_switch.py`` (a sudden switch inside a
guidance interval) against the integrator's tolerances (rtol, atol, max_sub) and against a split of the interval at the
switch (the wave's snapshots then at t0, t_s, ...: two calls of ``advance_ensemble``, each over a piece without the
jump). Usage (Docker, snapshot at /lf): python checks_bohm_switch_diag.py"""
import argparse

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
dt = 0.005
h = 2 * dt
npair = int(round(T / h))


def run(frac, split=False, **kw):
    ts = (npair // 2 + frac) * h
    D = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(Ux, S.switch(ts, 0.0, a))])
    op = S.SplitOperator(D, dt, force_cpu=True, why="review")
    psi, X = psi0.copy(), X0.copy()
    for _ in range(npair):
        t0 = op.t
        if split and t0 < ts < t0 + h:
            # two pieces [t0, ts] and [ts, t0 + h], each with its own three snapshots (side operators of that length)
            for ta, tb in ((t0, ts), (ts, t0 + h)):
                hh = tb - ta
                side = S.SplitOperator(D, 0.5 * hh, force_cpu=True, why="review", t0=ta)
                A_ = psi
                B_ = side.step(A_, 1)
                C_ = side.step(B_, 1)
                X, _ = bohm.advance_ensemble(g, (A_, B_, C_), X, hh, D, t0=ta, **kw)
                psi = C_
            op.t = t0 + h
            continue
        A_ = psi
        B_ = op.step(A_, 1)
        C_ = op.step(B_, 1)
        X, _ = bohm.advance_ensemble(g, (A_, B_, C_), X, h, D, t0=t0, **kw)
        psi = C_
    ref = free.copy()
    ref[:, 0] -= a * (T - ts)
    e = np.linalg.norm(X - ref, axis=1)
    return e.max(), e.mean(), float(np.mean(X[:, 0] - ref[:, 0]))


print(f"dt = {dt}, guidance interval h = {h}")
for frac in (0.0, 0.37):
    for label, kw in (("defaults (rtol 1e-5, atol 1e-6 step, max_sub 4096)", {}),
                      ("rtol 1e-8, atol 1e-10", {"rtol": 1e-8, "atol": 1e-10}),
                      ("rtol 1e-8, atol 1e-10, max_sub 65536", {"rtol": 1e-8, "atol": 1e-10, "max_sub": 65536})):
        mx, mn, bias = run(frac, **kw)
        print(f"  switch at {frac:.2f} of an interval, {label:52s}: max {mx:.3e}, mean {mn:.3e}, mean x-bias {bias:+.3e}")
mx, mn, bias = run(0.37, split=True)
print(f"  switch at 0.37, the interval split at the switch (defaults)              : max {mx:.3e}, mean {mn:.3e}, "
      f"mean x-bias {bias:+.3e}")
