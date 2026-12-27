# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""LD's stretchable coil 516 242 and the Hall probe on its axis (Explore «Coil», Lab work part 4: the combi sensor 524 0381,
its element along or across the stem by a switch, with the accuracy of the axial 524 0382 of the design). The coil's middle is the
origin, x its axis; a positive current gives a field along +x."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import instruments_magnetic as im

from . import kit
from . import lines as LN

LENGTHS = (0.10, 0.15, 0.20, 0.30, 0.40)
#: the probe's places along the axis from the coil's middle (m)
PLACES = tuple(round(0.005 * k, 3) for k in range(61))
#: the picture's window (half sizes, m)
WINDOW = (0.32, 0.09)
#: how the probe is held in Lab work part 4: (element, tilt in degrees, whether it was zeroed)
HELD = {"good": ("axial", 0.0, True), "tilt10": ("axial", 10.0, True), "tilt30": ("axial", 30.0, True),
        "raw": ("axial", 0.0, False), "tangential": ("tangential", 0.0, True)}
PROBE_RANGE = 0.010


def on_axis(length: float, I: float, x) -> np.ndarray:
    """B along the axis (T) at the places x (m)."""
    x = np.atleast_1d(np.asarray(x, float))
    P = np.zeros((len(x), 3))
    P[:, 0] = x
    return kit.stretched(length, I).B(P)[:, 0]


def loops(length: float, I: float, x) -> np.ndarray:
    """The same by the closed form of a circular turn's axis, summed over the 30 turns."""
    n, a = kit.COIL["turns"], 0.5 * kit.COIL["diameter"]
    s = (np.arange(n) - 0.5 * (n - 1)) * length / n
    z = np.atleast_1d(np.asarray(x, float))[:, None] - s
    return np.sum(0.5 * mf.MU0 * I * a * a / (a * a + z * z) ** 1.5, axis=1)


def long_coil(length: float, I: float) -> float:
    """µ₀NI/L (T): a coil much longer than it is wide."""
    return mf.MU0 * kit.COIL["turns"] * I / length


def diagonal(length: float, I: float) -> float:
    """µ₀NI/√(L² + D²) (T): the middle of a coil of any length whose turns are an even sheet."""
    return mf.MU0 * kit.COIL["turns"] * I / float(np.hypot(length, kit.COIL["diameter"]))


@lru_cache(maxsize=None)
def picture(length: float) -> dict:
    """The field lines of the coil at 1 A in a plane through its axis: equal flux between neighbouring surfaces of revolution,
    13 lines through its middle disc."""
    coil = kit.stretched(length, 1.0)
    a = 0.5 * kit.COIL["diameter"]
    X, _ = mf.flux_seeds(coil, (0.0, 0.0, 0.0), (0.0, 0.92 * a, 0.0), 7, about=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)))
    out = []
    for ln in mf.field_line(coil, X, 1.6, both=True, tol=1e-7):
        P = ln.X[:, :2]
        for piece in LN.cut(P, WINDOW):
            out.append(piece)
            if abs(ln.X[0, 1]) + abs(ln.X[-1, 1]) > 1e-9:  # its image on the other side of the axis
                out.append(piece * (1.0, -1.0))
    return LN.pack(out)


def probe(held: str) -> im.HallProbe:
    element, tilt, zeroed = HELD[held]
    p = im.HallProbe("ld_5240381", range=PROBE_RANGE, element=element, tilt=tilt)
    if zeroed:
        p.compensate(stem=(1.0, 0.0, 0.0), normal=(0.0, 0.0, 1.0))
    return p


def read(held: str, length: float, I: float, x: float):
    """The probe's reading (mT) at the place x on the axis, its stem along the axis, the coil's current I."""
    return probe(held).read(kit.stretched(length, I).B if I else np.zeros(3), (x, 0.0, 0.0), (1.0, 0.0, 0.0),
                            (0.0, 0.0, 1.0))
