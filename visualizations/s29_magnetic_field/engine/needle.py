# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The compass needle near a straight wire (Watch «Oersted's needle», Explore «Wire and needle», Lab work part 1): LD's 40 cm wire
with its leads (Biot and Savart's law, piece by piece), the Earth's horizontal field, the needle's torque and swing on its pivot
(``theories.models.magnetic_needle``).

The needle's middle is the origin; x to the east, y to the north, z up. The needle's angle φ is counted from north towards the
east, as a compass counts (clockwise seen from above)."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import magnetic_needle as nd

from . import kit

#: how the wire lies: over the needle along the meridian, under it, across it (2° off: no wire is laid exactly), and over it with
#: its return lead 1 cm beside the wire or straight under the needle
WAYS = ("over", "under", "across", "beside", "lead_under")
OFF_DEG = 2.0
#: where the leads go: 0.5 m to the side of the wire's right hand; a lead under the needle 55 mm below it
ASIDE, BESIDE, UNDER = 0.5, 0.010, 0.055
DURATION = 130.0


def path(way: str, d: float) -> list:
    """The wire's corners (m) in the direction of a positive current: to the north, for ``across`` to the east (2° towards the
    south); the first two are the wire itself."""
    turn = math.radians(90.0 + OFF_DEG) if way == "across" else 0.0
    e = np.array([math.sin(turn), math.cos(turn), 0.0])
    right = np.array([math.cos(turn), -math.sin(turn), 0.0])
    h = -d if way == "under" else d
    a, b = (np.array([0.0, 0.0, h]) + s * 0.5 * kit.WIRE["length"] * e for s in (-1.0, 1.0))
    back = {"beside": BESIDE * right, "lead_under": np.array([0.0, 0.0, -UNDER - h])}.get(way, ASIDE * right)
    return [a, b, b + back, a + back]


def wire(way: str, I: float, d: float) -> mf.Filament:
    return mf.Filament(path(way, d), I, closed=True, radius=0.5 * kit.WIRE["diameter"])


def field(way: str, I: float, d: float, place: str) -> mf.Field:
    parts = [mf.Uniform((0.0, kit.horizontal(place), 0.0))]
    if I:
        parts.append(wire(way, I, d))
    return mf.Field(parts)


def at_centre(way: str, I: float, d: float) -> np.ndarray:
    """The wire's field (T) at the needle's middle, its leads included."""
    return wire(way, I, d).B(np.zeros(3)) if I else np.zeros(3)


def endless(I: float, d: float) -> float:
    """µ₀I/2πd (T): the field of an endless straight wire."""
    return mf.MU0 * abs(I) / (2 * math.pi * d)


def deg(x):
    return math.degrees(x)


def wrapped(x: float) -> float:
    """An angle (rad) in (−π, π]."""
    y = math.remainder(x, 2 * math.pi)
    return math.pi if y == -math.pi else y


@lru_cache(maxsize=4096)
def still(way: str, I: float, d: float, place: str, needle: str, start: float = 0.0) -> dict:
    """Where the needle can rest and where it goes when tapped (rad), from the angle ``start``; ``stable``: the middle of
    each equilibrium that a tap leaves standing; ``bands``: [lo, hi, stable] of every place where the pivot can hold it."""
    nl, f = nd.Needle(kit.NEEDLES[needle]), field(way, I, d, place)
    tau = nd.torque(nl, f)
    bands = [(r.lo, r.hi, r.stable) for r in nd.rests(nl, tau, kit.pivot())]
    eq = [e.angle for e in nd.deflections(nl, tau) if e.stable]
    return {"bands": bands, "stable": eq, "tapped": nd.tapped(nl, tau, start)}


def swung(way: str, I: float, d: float, place: str, needle: str, start: float = 0.0, duration: float = DURATION) -> nd.Swing:
    """The needle's motion after the current is switched on with the needle at rest at ``start`` (rad)."""
    return nd.swing(nd.Needle(kit.NEEDLES[needle]), field(way, I, d, place), start, kit.pivot(), duration=duration)


def band_at(bands, phi: float):
    """The band (lo, hi) that holds the angle ``phi``, moved by whole turns to it; None if none does."""
    for lo, hi, _ in bands:
        k = round((phi - 0.5 * (lo + hi)) / (2 * math.pi))
        lo_, hi_ = lo + 2 * math.pi * k, hi + 2 * math.pi * k
        if lo_ - 1e-9 <= phi <= hi_ + 1e-9:
            return lo_, hi_
    return None


def tangent_rule(phi: float, place: str) -> float:
    """The field across the meridian (T) that the tangent rule reads from a deflection: H tan φ."""
    return kit.horizontal(place) * math.tan(phi)


# --- Oersted's needle, in time (Watch) -------------------------------------------------------------------------------------
#: the stages of the run: (how the wire lies, the current, seconds). The needle always starts from where it rested.
STAGES = (("over", 0.0, 2.0), ("over", 3.0, 32.0), ("over", -3.0, 54.0), ("over", 0.0, 26.0), ("under", 0.0, 2.0),
          ("under", 3.0, 32.0), ("under", 0.0, 26.0), ("across", 0.0, 2.0), ("across", 3.0, 8.0))
STAGE_D, STAGE_NEEDLE = 0.030, "50"


@lru_cache(maxsize=2)
def story(place: str = "moscow") -> list[dict]:
    """The stages one after another, each needle let go where the one before left it: {way, I, t0, t1, swing}."""
    out, t, phi = [], 0.0, 0.0
    for way, I, dt in STAGES:
        s = swung(way, I, STAGE_D, place, STAGE_NEEDLE, phi, dt)
        if s.rest is None:
            raise ValueError(f"the stage {way} {I:g} A ends before the needle rests")
        out.append({"way": way, "I": I, "t0": t, "t1": t + dt, "swing": s})
        t, phi = t + dt, s.rest
    return out
