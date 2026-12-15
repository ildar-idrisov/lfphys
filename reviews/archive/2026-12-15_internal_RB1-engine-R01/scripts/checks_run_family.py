# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-E1, check F1: ``run_family.common_end`` with members that do not start at t = 0.

The design's rule (RB1 §4 C4) is «1.1 x the slowest member's time to norm < tol»: a duration from the start. The module
takes t_end = factor x (the largest absolute time t_tol). The same family run from t0 = 0, from t0 = 40 and from
t0 = -3 (the same physics: a static Hamiltonian, so only the clock differs) gives different margins.
Usage (Docker, snapshot at /lf): python checks_run_family.py"""
import argparse
import math

import numpy as np

argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()

from lfphys.core.quantum import run_family as RF  # noqa: E402
from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402

G = S.Grid((96, 96), 0.25)
W = sum(S.absorbing_layer(G, a, s, 3.0, 5.0) for a in (0, 1) for s in ("low", "high"))


def member(t0, k0, name):
    op = S.SplitOperator(S.Hamiltonian(G, W=W), 0.01, track_absorbed=True, force_cpu=True, why="review", t0=t0)
    return RF.WaveRun(op, G.gaussian((0.0, -4.0), (0.0, k0), (1.2, 1.2)), name=name)


for t0 in (0.0, 40.0, -3.0):
    res = RF.common_end([member(t0, 3.0, "fast"), member(t0, 2.2, "slow")], tol=1e-4, t_max=t0 + 50.0, chunk=7)
    slow = max(r["t_tol"] for r in res["runs"])
    print(f"t0 = {t0:+6.1f}: slowest t_tol = {slow:8.3f} (duration {slow - t0:6.3f}), t_end = {res['t_end']:8.3f}, "
          f"margin after the slowest = {res['t_end'] - slow:+7.3f} (design: 0.1 x {slow - t0:.3f} = "
          f"{0.1 * (slow - t0):.3f}); leftovers " + ", ".join(f"{r['name']} {r['leftover']:.2e}" for r in res["runs"]))
