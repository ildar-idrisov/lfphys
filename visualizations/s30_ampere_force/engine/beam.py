# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Bench E: 3B's fine beam tube in its pair of coils, the Earth's field of Moscow added. The electron's path is
``core.em.charge_orbit.trace`` (the relativistic Lorentz force) in the field of the two wound coils (``Coil``); inside the bulb that
field is taken from its zonal series (``near``).

Frame: z the coils' axis, x along the beam as it leaves the gun, y up; the gun (0, −60 mm, 0), the bulb a sphere of 160 mm about the
coils' centre. The page shows x to the right and y up, so +z comes out of the page towards the viewer. The coils' axis stands
along the magnetic meridian, +z to the magnetic north or to the south; the beam leaves to the east or the west."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy import constants as sc

from lfphys.core.em import charge_orbit as CO
from lfphys.core.em import geomagnetic, magnetic_field as mf
from lfphys.core.em import induction as ind

from . import kit as K

Q, M = -sc.e, sc.m_e
EM = sc.e / sc.m_e
COILS = {"turns": 124, "r_in": 0.1435, "r_out": 0.1555, "width": 0.0233, "spacing": 0.150, "I_max": 5.0}
GUN_Y = -0.060
BULB = 0.080
MARKS = (0.020, 0.040, 0.060, 0.080, 0.100, 0.120)        # m above the gun
#: the makers' constants, T/A: k = (4/5)^1.5 µ0 N/R with the R each sheet uses
K_TUBE = 0.8 ** 1.5 * K.MU0 * 124 / 0.1475
K_COILS = 0.8 ** 1.5 * K.MU0 * 124 / 0.150
#: arrangement → (the sign of each coil's current, whether +z points to the magnetic north)
SETS = {"north": ((1, 1), True), "south": ((1, 1), False), "reversed": ((-1, -1), True), "opposed": ((1, -1), True)}


@lru_cache(None)
def earth() -> tuple:
    """(horizontal, downward) parts of the Earth's field in Moscow, T."""
    B = geomagnetic.earth_field(K.LAT, K.LON, K.HEIGHT, K.YEAR)
    return float(B["H"]), float(B["Z"])


def earth_vector(north: bool) -> tuple:
    """The Earth's field in the bench's frame, the coils' axis on the magnetic meridian."""
    H, Z = earth()
    return (0.0, -Z, H if north else -H)


@lru_cache(None)
def pair(signs=(1, 1)):
    """The field of the two coils at 1 A as a series about their centre."""
    c = COILS
    w = ind.Winding("circle", c["r_in"], c["r_out"] - c["r_in"], c["width"], c["turns"])
    f = mf.Field([mf.Coil(w, float(s), (0.0, 0.0, z)) for s, z in zip(signs, (-c["spacing"] / 2, c["spacing"] / 2))])
    return mf.near(f, (0.0, 0.0, 0.0), 0.095)


def constant() -> float:
    """B/I in the middle of the coils (T/A)."""
    return float(pair().B(np.zeros(3))[2])


def field(current: float, arrangement: str):
    signs, north = SETS[arrangement]
    n = pair(signs)
    return mf.Near(n.centre, n.axis, n.radius, (current * n.coefficients).tolist(), earth_vector(north))


def speed(U: float) -> float:
    """The electrons' speed (m/s) after the voltage U."""
    u = CO.kinetic_start(Q, M, U, (1.0, 0.0, 0.0))
    return float(np.linalg.norm(u) / CO.gamma(u))


#: the place of the path at which the velocity and the force are given: this share of its points, of a circle and of an open path
PLACE = {True: 0.2, False: 0.42}


@lru_cache(None)
def path(U: float, current: float, arrangement: str, rtol: float = 1e-9, positive: bool = False) -> dict:
    """The beam: its points (m), whether it closes past the gun, meets the glass or leaves the plane, its diameter (the first return to
    the gun's vertical above it), its speed along it and the time of a turn; at one place of it (``PLACE``) the velocity (m/s) and the
    force q v × B (N). ``positive``: a charge +e of the electron's mass and speed in the electron's place."""
    r0 = np.array([0.0, GUN_Y, 0.0])
    u0 = CO.kinetic_start(Q, M, U, (1.0, 0.0, 0.0))
    f = field(current, arrangement)
    v = speed(U)
    glass = CO.Sphere((0.0, 0.0, 0.0), BULB, terminal=True, name="glass")
    above = CO.Plane((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), direction=-1, name="above")
    back = CO.Plane((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), direction=1, name="back", terminal=True)
    B = float(np.linalg.norm(f.B(np.zeros(3))))
    T = 2 * math.pi * M * float(CO.gamma(u0)) / (sc.e * B)
    q = -Q if positive else Q
    o = CO.trace(q, M, r0, u0, f.B, t_end=min(1.2 * T, 0.7 / v), events=[glass, above, back], rtol=rtol)
    up, home, hit = o.named("above"), o.named("back"), o.named("glass")
    end = home[-1].t if home and not hit else float(o.t[-1])
    t = np.linspace(0.0, end, 121)
    r, u = o.at(t)
    w = np.linalg.norm(u, axis=-1)
    closed = bool(home) and not hit
    k = round(PLACE[closed] * len(t))
    vel = u[k] / float(CO.gamma(u[k]))
    return {"at": r[k], "vel": vel, "F": q * np.cross(vel, f.B(r[k])), "r": r, "t": t, "v": v, "hit": hit[0].r if hit else None, "closed": closed,
            "diameter": float(up[0].r[1] - GUN_Y) if up else None, "turn": home[-1].t if home and not hit else None,
            "drift": float(np.max(np.abs(w / w[0] - 1.0))), "B": B}


def crossing(U: float, mark: float, arrangement: str = "north") -> float:
    """The coil current (A) at which the beam passes the mark ``mark`` (m) above the gun."""
    from scipy.optimize import brentq
    guess = math.sqrt(2 * U / EM) / (constant() * mark / 2)
    f = lambda i: path_diameter(U, i, arrangement) - mark  # noqa: E731
    return float(brentq(f, 0.9 * guess, 1.12 * guess, xtol=1e-6))


def path_diameter(U: float, current: float, arrangement: str) -> float:
    d = path(U, float(current), arrangement)["diameter"]
    return 2 * BULB if d is None else d
