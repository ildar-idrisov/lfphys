# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30's kit: the parts of its six benches and what is known of them (AB3 design
``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part C §3, step W30). Orchestration only (``RULES.md`` §1): the fields,
forces, orbits, motors and instruments are the engine's.

**Printed data** (read 2026-12-25; the downloaded texts are kept outside the repository, their sha256 prefixes here):

* A, the wire on the balance: Philip Harris, “Magnetic flux density” (e207124fed5547af): «Place a stack of 2 magnadur
  magnets at the top of both inner sides of the metal cradle», 6.0 to 1.0 A, «Rotate the magnadur magnets by 90º to
  obtain more data with different wire length, L.», «The value obtained for B is typically around 5 × 10 -2 Tesla»,
  «Clamp the thick copper wire at each end», «Bare Copper Wire Reel - 0.38mm Diameter - 28swg»; Breckland Scientific: Magnadur 40 × 25 × 6 mm
  (6d4bd1392a46fa5c), the yoke 5 × 5 × 5 cm (b0595965852bfb6b); the balance KERN EMB 600-2
  (``instruments_mechanical``); LD's conductor loops 516 34 as the kind of loop turned in the field;
* B, the swing: 3B Scientific 1002661 (27b141dd879a3f23): m = 6.23 g, «s = 200 mm», 100 mm wide, 6 A at most, the
  currents at which it stands 15, 30, 45 mm out in the middle of the magnet for pole pieces 50 and 20 mm wide at a gap
  of 10 mm (``SHEET_3B``); its magnet 1002660 (699fbbf524bfa749): NdFeB cylinders Ø 20 × 10 mm, the remanence «around 1000 -
  1300 mT»;
* C, the model motor: Institute of Physics, episode 415 (a09c5f862ff65fb1): «Magnadur magnet (2)», «26 swg PVC-covered
  copper wire», «If it does not start on its own, give the armature a gentle flick.»; Hope Education HE1000996
  (0c439328db2dc14f): «Each armature measures 44mm x 30mm x 12mm», «Moulded design with winding grooves»;
* D, the lifting motor: PHYWE 09475-01 (``dc_motor.MOTORS``; item page 6e4f36b08dea4d8c: «voltage range: 6...24 V») in
  the experiment P9501400 (03412f3d9ae8eed0): «In these experiments only a voltage of 4...6 V is applied to the motor»,
  the pulley «about 80 cm above the table top», the holder 10 g with 4 × 10 g and 50 g;
* E, the beam: 3B 1000904 (a57e676b8e89b404): anode 200 to 300 V, the path Ø 20 to 120 mm, marks every 20 mm, the bulb
  Ø 160 mm; the coils 1000906 (d5b614831463d2db): 124 turns, Ø 311 / 287 mm, spacing 150 mm, wire 1.5 mm, 5 A at most;
* F, two wires: LD 516 33 «Conductor loop 2: Length: 300 mm», «Wire diameter: 1 mm», «Current: max. 10 A»; the experiment
  P3.3.3.4 (5fabc795bcd036aa): 0 to 20 A «only briefly», when they touch «the wire centers now have the distance r =
  2 mm»; the stand 516 31 (0.2 mm), the sensor 524 060 (range ±10 mN, 0.1 % of it).

**Chosen or assumed** (said on the screens and in the drawer where they matter):

* the Magnadur's remanence 0.20 T is *chosen* (band 0.14–0.40 T: Philip Harris's typical 50 mT read as slope over the magnets'
  length asks for 0.12–0.15 T, AQA's photograph for 0.20–0.23, anisotropic magnets would have 0.37–0.40): every force of
  A and torque of C is proportional to it;
* the yoke's inner width 50 mm, its wall 3 mm, µ_r 1000, the magnets' recoil permeability 1; the wire 1.63 mm (16 swg), 20 cm
  between the clamps; the loops' leads twisted together above the magnets;
* 3B's pole pieces 10 mm thick, its bolts Ø 20 mm, arms and base 15 × 40 mm, 95 mm from the gap to the base (scaled off the
  sheet's drawing);
  its remanence ``kit.BR_3B`` is *fitted* to the sheet's own force at 50 mm poles on the stored table;
* the armature's ten turns in five layers over ±5 mm, 27 × 41 mm; the commutator's dead arc ±15°; friction 0.1–0.4 mN·m;
* the drum's radius 7 mm (photograph; 5–9 mm), the rotor's inertia and inductance; the motor's resistance is the sheet's
  own two points (7.64 Ω);
* the electron gun 60 mm below the coils' centre; the winding 23.3 mm wide;
* F's wires Ø 2 mm at 20 A (the experiment's side of LD's contradiction)."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.em import induction as ind
from lfphys.core.em import magnetic_field as mf
from lfphys.core.mechanics.earth_frame import normal_gravity

MU0 = ind.MU0
LAT, LON, HEIGHT, YEAR = 55.75, 37.6, 150.0, 2027.0        # Moscow, as S29
G = float(normal_gravity(LAT))                              # m/s²

# --- A and C: the Westminster yoke and its magnets ----------------------------------------------------------------------
YOKE = {"inner": 0.050, "wall": 0.003, "height": 0.050, "depth": 0.050}
MU_R = 1000.0
MAGNADUR = {"a": 0.040, "b": 0.025, "thick": 0.006}
BR = 0.20
BR_BAND = (0.14, 0.40)
#: id: (magnets a side, their length along the wire)
YOKES = {"2x40": (2, 0.040), "2x25": (2, 0.025), "1x40": (1, 0.040), "1x25": (1, 0.025)}
RHO_STEEL, RHO_FERRITE = 7850.0, 4900.0
WIRE = {"d": 1.63e-3, "half": 0.10}
THIN = {"d": 0.376e-3, "half": 0.10}
BALANCE = "kern_emb_600_2"

# --- B: 3B's swing and magnet -------------------------------------------------------------------------------------------
MAGNET_3B = {"gap": 0.010, "pole": (0.050, 0.020), "pole_thick": 0.010, "ndfeb_d": 0.020, "ndfeb_l": 0.010,
             "inner": 0.120, "iron": 0.015, "wide": 0.040, "base": 0.095}
POLES = (0.050, 0.020)
SWING = {"m": 6.23e-3, "s": 0.200, "width": 0.100, "I_max": 6.0}
#: the sheet's table: pole width (mm) → (deflection c in mm, current in A) with the wire in the middle of the magnet
SHEET_3B = {50: ((15, 0.57), (30, 1.20), (45, 1.87)), 20: ((15, 1.16), (30, 2.36), (45, 3.57))}
BR_3B_BAND = (1.0, 1.3)

# --- F: two wires --------------------------------------------------------------------------------------------------------
WIRES = {"L": 0.300, "d": 2.0e-3, "I_max": 20.0}


def yoke_mass(yid: str) -> float:
    """The mass (kg) of the yoke with its magnets, from their dimensions."""
    n, _ = YOKES[yid]
    y, m = YOKE, MAGNADUR
    v = y["depth"] * y["wall"] * (y["inner"] + 2 * y["wall"] + 2 * (y["height"] - y["wall"]))
    return v * RHO_STEEL + 2 * n * m["a"] * m["b"] * m["thick"] * RHO_FERRITE


@lru_cache(None)
def tables() -> dict:
    from .table_data import TABLES
    return TABLES


def field_map(d: dict):
    """A table's field: a cubic spline of each component (it is not free of divergence: r.m.s. up to 1.6 % of the gradient over a
    box, below 0.5 % where the conductors are)."""
    from .tables import SYM, unpack
    return mf.FieldMap(d["axes"], unpack(d["table"]), SYM, method="cubic")


@lru_cache(None)
def yoke_map(yid: str, part: str):
    """The solved field of the yoke ``yid`` in the box ``part`` ("wire", "loop" or "coil")."""
    return field_map(tables()["yokes"][yid][part])


def yoke_lines(yid: str) -> list:
    return tables()["yokes"][yid]["lines"]


# --- bench B ------------------------------------------------------------------------------------------------------------

@lru_cache(None)
def swing_force(pole_mm: int):
    """The stored table's ``swing_spline``."""
    return swing_spline(tables(), pole_mm)


def swing_spline(t: dict, pole_mm: int):
    """f(φ): the force per ampere (N/A, at B_r = 1 T) that drives the swing's wire along its arc, φ > 0 out of the yoke,
    for a current that goes away from the viewer (−y) and a field up (+x). Strand forces are counted by their moment over s:
    at 50 mm poles they add 2 % (the strands hang in the poles' fringe field, B_y odd in y, their currents opposite)."""
    from scipy.interpolate import CubicSpline

    from .tables import unpack
    d = t["swing"][str(pole_mm)]
    phi = np.array(t["swing_phi"])
    bx, bz, st = (unpack(d[k]) for k in ("x", "z", "strand"))
    return CubicSpline(phi, bx * np.cos(phi) - bz * np.sin(phi) - 2 * st)


def sheet_slope(pole_mm: int) -> float:
    """The slope of the sheet's force against its current (N/A), through the origin: F = m g tan φ, sin φ = c/s."""
    c, i = np.array(SHEET_3B[pole_mm], float).T
    r = 1e-3 * c / SWING["s"]
    F = SWING["m"] * G * r / np.sqrt(1 - r * r)
    return float(np.sum(F * i) / np.sum(i * i))


@lru_cache(None)
def br_3b() -> float:
    """The remanence that gives the sheet's own slope at the 50 mm pole pieces (T)."""
    return sheet_slope(50) / float(swing_force(50)(0.0))
