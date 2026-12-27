# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Bench A: a wire (or a short loop) between the magnets of a yoke that stands on a balance.

The map's frame (``tables``): the field in the middle points along +x, the wire lies along y, z is up. The screen's
section is seen along +y (x to the right, z up), so a current along +y goes into the screen. The force on the wire is
``force_on_current`` in the solved field; the force on the magnets is its opposite (Newton's third law), and the balance
under them reads it: the wire pushed up, the magnets pushed down, the reading positive."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core import data_alloys as DA
from lfphys.core.data import COPPER_IACS
from lfphys.core.em import magnetic_field as mf
from lfphys.theories.approx import clamped_wire
from lfphys.theories.models.instruments_mechanical import TopPanBalance
from lfphys.theories.models.resistance_wire import ResistanceWire

from . import kit as K

#: the loops of LD's kind: the length of the lower side, m; the leads come down twisted together, so what they add is no
#: vertical force (a current along z feels none) and, up and down side by side, nearly no sideways one
LOOPS = {"20": 0.020, "10": 0.010}


def field(yid: str, part: str = "wire"):
    return K.yoke_map(yid, part)


def _straight(L, z=0.0, alpha=math.pi / 2):
    a = 0.5 * L * np.array([math.cos(alpha), math.sin(alpha), 0.0])
    return [(-a[0], -a[1], z), (a[0], a[1], z)]


def down(path, f) -> float:
    """The downward force per ampere (N/A) of the field ``f`` on a straight wire along ``path``."""
    return -float(mf.force_on_current(mf.Filament(path, 1.0), f).F[2])


def wire_path(z_mm: float = 0.0):
    """The 20 cm of wire between its clamps, ``z_mm`` above the magnets' middle."""
    return _straight(2 * K.WIRE["half"], 1e-3 * z_mm)


def loop_path(side: str, angle: float):
    """The loop's lower side, its current at ``angle`` (degrees) to the field."""
    return _straight(LOOPS[side], 0.0, math.radians(angle))


@lru_cache(None)
def per_ampere(yid: str, z_mm: float = 0.0) -> float:
    """∫B_x dy (T·m) over the 20 cm of wire between its clamps, ``z_mm`` above the magnets' middle."""
    return down(wire_path(z_mm), field(yid))


@lru_cache(None)
def middle(yid: str, z_mm: float = 0.0) -> float:
    """B (T) at the wire's middle."""
    return float(field(yid).B([[0.0, 0.0, 1e-3 * z_mm]])[0, 0])


def profile(yid: str, z_mm: float = 0.0, n: int = 81):
    """(y, B_x) along the wire, m and T: closer nodes near the magnets' ends."""
    s = np.linspace(-1.0, 1.0, n)
    y = K.WIRE["half"] * (0.55 * s + 0.45 * s ** 3)
    return y, field(yid).B(np.stack([0 * y, y, 0 * y + 1e-3 * z_mm], -1))[:, 0]


def force(yid: str, current: float, z_mm: float = 0.0) -> float:
    """The vertical force (N, up) on the straight wire; ``current`` > 0 along +y (into the screen)."""
    return -current * per_ampere(yid, z_mm)


@lru_cache(None)
def loop_per_ampere(yid: str, side: str, angle: float) -> float:
    """The downward force per ampere (N/A) on the loop's lower side when its current makes ``angle`` (degrees) with the
    field."""
    return down(loop_path(side, angle), field(yid, "loop"))


# --- the thin wire: it warms, lengthens and bows out of the magnets' middle ------------------------------------------------

@lru_cache(None)
def thin(yid: str, current: float) -> dict:
    """The 28 swg wire of ``THIN`` clamped without slack at the room's temperature: its mean rise (K), its bow (x, w in m, w
    up), the force on it (N, up) and per length at the nodes. ``current`` > 0 into the screen."""
    d, L = K.THIN["d"], 2 * K.THIN["half"]
    area = math.pi * d * d / 4
    weight = COPPER_IACS["density"] * area * K.G
    rise = ResistanceWire("copper", d, L).steady(I=abs(current))["T"] - 293.15 if current else 0.0
    f = field(yid)

    def load(x, w):
        P = np.stack([0 * x, x, w], -1).reshape(-1, 3)
        return -current * f.B(P)[:, 0].reshape(np.shape(x)) - weight

    b = clamped_wire.bow(d, L, load, DA.CU_ETP["expansion"] * rise, E=DA.CU_ETP["E_soft"])
    pts = np.stack([0 * b.x, b.x, b.w], -1)
    F = float(mf.force_on_current(mf.Filament(pts.tolist(), current), f).F[2]) if current else 0.0
    return {"rise": rise, "x": b.x, "w": b.w, "F": F, "N": b.N}


# --- the balance ------------------------------------------------------------------------------------------------------------

def balance(yid: str, force_up: float, drift: float = 0.0):
    """The balance's display (``Reading``) with the yoke on its pan, tared without a current: the magnets are pushed down
    by the force that pushes the wire up. ``drift``: how far (g) its zero has moved since."""
    b = TopPanBalance(K.BALANCE, g=K.G)
    m = K.yoke_mass(yid)
    b.tare(m)
    return b.read(m + 1e-3 * drift, force_up)
