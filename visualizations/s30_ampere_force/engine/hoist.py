# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Bench D: PHYWE's 12 V motor lifts a set of slotted weights by 0.80 m (``dc_motor.hoist``), with what the sheet leaves
open: its digits' rounding and how much of its loss grows with the speed (``rounding_band`` over ``open_shares``)."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from lfphys.theories.approx import dc_motor as DM
from lfphys.theories.models.instruments_electric import LabSupply, Multimeter

from . import kit as K

SHEET = DM.MOTORS["phywe_09475_01"]["sheet"]
RADIUS, RADIUS_BAND = 0.007, (0.005, 0.009)
HEIGHT = 0.80
J, L = 1.0e-6, 3.0e-3
SUPPLY = "agilent_e3610a"
#: the slotted weights: total mass (g) → what hangs: the 10 g holder and its discs, from the bottom
DISCS = {20: (10,), 50: (10,) * 4, 100: (50,) + (10,) * 4, 150: (50, 50) + (10,) * 4, 200: (50, 50, 50) + (10,) * 4}
STOPWATCH = 0.2                            # s, a hand's error


@lru_cache(None)
def motor(warmer: float = 0.0) -> DM.MotorLine:
    m = DM.MotorLine.from_sheet(**{k: SHEET[k] for k in ("V", "n0_rpm", "I0", "n1_rpm", "I1", "torque", "power")})
    return m.warmer(warmer) if warmer else m


def supply_range(V: float) -> str:
    """The E3610A's range for this voltage: 8 V / 3 A or 15 V / 2 A."""
    return "8V" if V <= LabSupply(SUPPLY, "8V").V_max else "15V"


@lru_cache(None)
def lift(V: float, mass_g: int, warmer: float = 0.0) -> DM.HoistRun:
    return DM.hoist(motor(warmer), RADIUS, 1e-3 * mass_g, HEIGHT, V, J, L, g=K.G)


def steady_eta(m: DM.MotorLine, V: float, mass_g: float, radius: float = RADIUS):
    """The share of V·I that lifts the weight in steady motion (0: it does not move)."""
    M = 1e-3 * mass_g * K.G * radius
    s = m.steady(V, M)
    return 0.0 if s is None else M * s.omega / (V * s.I)


@lru_cache(None)
def open_motors(n: int = 7, shares: int = 9) -> list:
    """The motors that the printed sheet leaves open: every rounding of its digits at every loss share it admits."""
    lo, hi = DM.open_shares(SHEET, n=n)
    out = []
    for s in np.linspace(lo, hi, shares):
        try:
            out += DM.rounding_band(SHEET, loss=float(s), n=n)
        except ValueError:                                # at the largest share only a grid finer than n finds a set
            continue
    return out


@lru_cache(None)
def eta_band(V: float, mass_g: int) -> tuple:
    """(least, largest) steady efficiency of the motors the sheet leaves open, the drum's radius as assumed."""
    e = [steady_eta(m, V, mass_g) for m in open_motors()]
    return min(e), max(e)


@lru_cache(None)
def radius_band(V: float, mass_g: int) -> tuple:
    """The steady efficiency with a drum of 9 and of 5 mm (the photograph's band)."""
    return tuple(steady_eta(motor(), V, mass_g, r) for r in sorted(RADIUS_BAND, reverse=True))


def r_band() -> tuple:
    r = [m.R for m in open_motors()]
    return min(r), max(r)


def greatest_mass(V: float, warmer: float = 0.0) -> float:
    """The weight (g) the motor just holds at this voltage: it starts only a lighter one."""
    m = motor(warmer)
    return 1e3 * (m.k * V / m.R - m.dry) / (K.G * RADIUS)


def displays(run, V: float, r_out: float = 0.0):
    """What the two Fluke 87V show during the lift, four times a second: [(t, I text, U text, I, U)], each with the
    meter's own response, from the switch (t = 0, a display 0.25 s later)."""
    mm = Multimeter("fluke_87v")
    end = float(run.t[-1])
    t = np.unique(np.concatenate([np.linspace(0.0, end, 1200), run.t]))
    i = run.at(t)[0]
    u = V - r_out * i
    out = []
    step = 1.0 / mm.d["updates_per_s"]
    for k in range(1, int(end / step + 1e-9) + 1):
        a = mm.read_dc(t, i, at=k * step, quantity="A", terminal="A", y0=0.0)
        b = mm.read_dc(t, u, at=k * step, quantity="V", y0=0.0)
        out.append((k * step, a, b))
    return out


def lines(V: float, warmer: float = 0.0, n: int = 61) -> dict:
    """The motor's lines at this voltage against the hanging mass (g): the current, the speed of the weight, the
    efficiency, from nothing to what stops it."""
    m = motor(warmer)
    g = np.linspace(0.0, greatest_mass(V, warmer) * (1 - 1e-9), n)
    s = [m.steady(V, 1e-3 * x * K.G * RADIUS) for x in g]
    return {"m": g, "I": np.array([q.I for q in s]), "v": np.array([q.omega * RADIUS for q in s]),
            "eta": np.array([steady_eta(m, V, x) for x in g])}
