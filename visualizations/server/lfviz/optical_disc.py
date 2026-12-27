# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The optical disc's scale, shared by the worlds with a disc (S34's mirrors, S35's half-cylinders; design
``lfphys/sources/explore_AB3_2026-12-25_design.md`` §S35.8 question 4): where a ray's line crosses the graduated rim.
The reading of an instrument, no optics: the rays are the engine's.

The disc is the plane x, z about its centre (0, 0); its normal (the scale's 0°) is the z axis: at ``side`` −1 the half
z < 0 is read (0° on −z), at +1 the half z > 0; angles + towards +x. A ray that misses the centre crosses the rim at an
angle that is not its direction's: that difference is what the scale shows, not an error of this function.
"""

from __future__ import annotations

import math

import numpy as np


def rim_angle(Q, u, rho: float, side: float = -1.0) -> float:
    """Where the line Q + s u (the farther crossing, s > 0 for Q inside the rim) crosses the rim of radius ``rho``: its
    angle (degrees) from the normal on the half ``side`` of the disc, + towards +x. ``Q`` and ``u`` (a unit vector) are
    3-vectors in the disc's plane (y = 0). A line that misses the rim gives the rim's direction of its closest
    point."""
    Q, u = np.asarray(Q, float), np.asarray(u, float)
    b = float(np.dot(Q, u))
    c = float(np.dot(Q, Q)) - rho * rho
    s = -b + math.sqrt(max(b * b - c, 0.0))
    X = Q + s * u
    return math.degrees(math.atan2(X[0], side * X[2]))


def rim_angles(P, D, rho: float, side: float = -1.0) -> np.ndarray:
    """``rim_angle`` of many rays at once: points ``P`` and unit vectors ``D`` (N, 3) in the disc's plane."""
    P, D = np.asarray(P, float).reshape(-1, 3), np.asarray(D, float).reshape(-1, 3)
    b = np.einsum("ij,ij->i", P, D)
    c = np.einsum("ij,ij->i", P, P) - rho * rho
    X = P + (-b + np.sqrt(np.maximum(b * b - c, 0.0)))[:, None] * D
    return np.degrees(np.arctan2(X[:, 0], side * X[:, 2]))
