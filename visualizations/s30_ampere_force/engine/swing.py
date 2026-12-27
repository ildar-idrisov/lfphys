# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Bench B: 3B's conductor swing in its magnet, in time. A point mass on massless strands, as the maker's sheet treats it:
m s² φ″ = I s f(φ) − m g s sin φ − 2 β m s² φ′, f(φ) the solved force per ampere along the arc (``kit.swing_force``); β is assumed."""

from __future__ import annotations

import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from . import kit as K

BETA = 1.2                                 # 1/s, assumed: the swing settles in about two seconds
RISE = 0.05                                # s: the current's rise after the switch (assumed)


def per_ampere(phi, pole: int = 50):
    """The force (N/A) along the arc at the fitted remanence."""
    return K.br_3b() * K.swing_force(pole)(phi)


def rest(current: float, pole: int = 50) -> float:
    """The angle (rad) at which the swing rests: I f(φ) = m g sin φ, the first from the middle on the force's side."""
    if current == 0:
        return 0.0
    s = 1.0 if current > 0 else -1.0
    f = lambda p: abs(current) * s * float(per_ampere(s * p, pole)) * s - K.SWING["m"] * K.G * math.sin(p)  # noqa: E731
    p = np.linspace(1e-4, 0.309, 1200)
    v = np.array([f(x) for x in p])
    k = int(np.argmax(v < 0))
    return s * brentq(f, p[k - 1], p[k])


def period() -> float:
    """The period (s) of small free swings, 2π√(s/g), the damping aside."""
    return 2 * math.pi * math.sqrt(K.SWING["s"] / K.G)


def run(steps, t_end: float, pole: int = 50):
    """The swing under ``steps`` [(time s, current A), …]: a dense solution (φ, φ′) and the current's function."""
    m, s = K.SWING["m"], K.SWING["s"]
    ts = np.array([a for a, _ in steps])

    def current(t):
        k = int(np.searchsorted(ts, t, side="right")) - 1
        if k < 0:
            return 0.0
        before = steps[k - 1][1] if k else 0.0
        return before + (steps[k][1] - before) * min(1.0, (t - ts[k]) / RISE)

    def rhs(t, y):
        return [y[1], current(t) * float(per_ampere(y[0], pole)) / (m * s) - K.G / s * math.sin(y[0]) - 2 * BETA * y[1]]

    sol = solve_ivp(rhs, (0.0, t_end), [0.0, 0.0], method="DOP853", rtol=1e-9, atol=1e-10, max_step=0.01, dense_output=True)
    return sol.sol, current
