# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's kit: the printed data of real parts and what is assumed beside them (design
``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part B §3, where every source is listed with its hash). SI units.

Coordinates of the benches: x to the east, y to the (magnetic) north, z up."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.em import geomagnetic as geo
from lfphys.core.em import induction as ind
from lfphys.core.em import magnetic_field as mf
from lfphys.i18n import T
from lfphys.theories.models import iron_core as ic
from lfphys.theories.models import magnetic_needle as nd
from lfphys.theories.models import permanent_magnet as pm

G = 9.80665

# --- the Earth's field: WMM2025 at 150 m, the beginning of 2026 ---------------------------------------------------------
PLACES = {"moscow": {"label": T("Moscow"), "lat": 55.75, "lon": 37.62},
          "nicosia": {"label": T("Nicosia"), "lat": 35.17, "lon": 33.36}}
YEAR, HEIGHT = 2026.0, 150.0


@lru_cache(maxsize=None)
def earth(place: str) -> dict:
    p = PLACES[place]
    return geo.earth_field(p["lat"], p["lon"], HEIGHT, YEAR)


def horizontal(place: str) -> float:
    """The Earth's horizontal field (T): it points to the magnetic north, the +y of every bench."""
    return float(earth(place)["H"])


# --- the needles: PHYWE 06314-02 (50 mm), 06314-01 (100 mm), their magnetometer's scale 06355-00 «in steps of 2°.» -------
NEEDLES = {"50": 0.050, "100": 0.100}
#: the pivot's dry friction, assumed: it can hold the 50 mm needle 1.3° off the meridian in Moscow (0.2° a sharp one, 5° a
#: worn one); one torque at every place
PIVOT_DEG, PIVOT_BAND = 1.3, (0.2, 5.0)
SCALE_STEP = 2.0


def pivot(deg: float = PIVOT_DEG) -> nd.Pivot:
    return nd.Pivot.holding(math.radians(deg), horizontal("moscow"))


# --- currents: LD 516 235 (the straight conductor, the loops), 516 242 (the coil) -----------------------------------------
WIRE = {"length": 0.40, "diameter": 0.004, "I_max": 20.0}
LOOP = {"diameter": 0.080, "wire": 0.004, "I_max": 20.0}
COIL = {"turns": 30, "diameter": 0.080, "I_max": 10.0, "I_short": 20.0, "wire": 0.002}
CARD = (0.180, 0.120)


def stretched(length: float, current: float = 1.0, centre=(0.0, 0.0, 0.0), axis=(1.0, 0.0, 0.0), side=None) -> mf.Coil:
    """LD's stretchable coil pulled out to ``length`` (m): 30 round turns at equal steps, the first and the last half a step
    inside its ends."""
    n = COIL["turns"]
    places = (np.arange(n) - 0.5 * (n - 1)) * length / n
    return mf.Coil.of_turns(0.5 * COIL["diameter"], places, current, centre, axis, side=side, wire_radius=0.5 * COIL["wire"])


# --- the bar magnets: supermagnete EDU-7, 60 × 15 × 6 mm, 37 g ---------------------------------------------------------------
BAR = (0.006, 0.015, 0.060)  # thickness, width, length: the magnetisation along the last
BAR_MASS = {"alnico": 0.037, "ferrite": 0.0265, "ndfeb": 0.0405}  # AlNiCo printed; the others' from 4.9 and 7.5 g/cm³
MATERIALS = {"alnico": "alnico5_cast", "ferrite": "ferrite_y30", "ndfeb": "ndfeb_n42"}
MATERIAL_NAMES = {"alnico": T("AlNiCo"), "ferrite": T("ferrite"), "ndfeb": T("neodymium (NdFeB)")}
#: the bands of the materials (named grades of the engine)
SINTERED = "alnico5_sintered"
#: cells of a bar: the AlNiCo's own demagnetisation needs the finer division (three digits of a force: STATUS V60)
CELLS = {"alnico": (6, 12, 72), "ferrite": None, "ndfeb": None}


def bar(material: str, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0), side=(1.0, 0.0, 0.0), length: float = BAR[2],
        grade: str | None = None, cells="own") -> pm.BarMagnet:
    """A bar of the kit's section, ``length`` long (a cut piece is shorter), its north pole at the end toward ``axis``, its
    6 mm side along ``side``; not yet magnetised by itself (``pm.equilibrate``)."""
    size = (BAR[0], BAR[1], length)
    if cells == "own":
        cells = CELLS[material]
        if cells is not None and length != BAR[2]:
            cells = (cells[0], cells[1], max(8, 2 * round(0.5 * cells[2] * (length / BAR[2]) ** 0.5)))
    kw = {} if cells is None else {"cells": cells}
    return pm.BarMagnet(size, pm.MagnetMaterial.named(grade or MATERIALS[material]), centre, axis, side=side, **kw)


# --- the iron-core coils and the electromagnet: LD 562 11 with 562 13 / 14 / 15 ----------------------------------------------
COILS = {"562_13": {"turns": 250, "I_max": 5.0}, "562_14": {"turns": 500, "I_max": 2.5}, "562_15": {"turns": 1000, "I_max": 1.25}}
YOKE_MASS = 1.88  # kg, LD's yoke 4 × 4 × 15 cm by its size and iron's density (design §5.1)


def winding(coil: str, length: float | None = None) -> ind.Winding:
    """LD's coil as the engine's winding: wound square turns, 70 mm long (assumed: LD does not print it; 60–78 mm)."""
    length = ic.LD_WINDING["length"] if length is None else length
    d = ic.ld_winding(coil, length=length)
    return ind.Winding("wound", d["p"], d["t"], length, d["turns"])


# --- the magnet of Lab part 5: supermagnete's N42 cylinder ALB-D15x30mm (S31's), on the balance ---------------------------------
CYLINDER = {"radius": 0.0075, "length": 0.030, "Br": 1.30, "mass": 0.0398}
CENTRES = 0.060  # the coil's centre above the magnet's


def cylinder(Br: float | None = None) -> ind.Cylinder:
    return ind.Cylinder(CYLINDER["radius"], CYLINDER["length"], CYLINDER["Br"] if Br is None else Br)


#: the wooden block 100 mm high and the brass ballast that hold a magnet down on the balance (kg, together)
BLOCK_MASS, BALLAST_MASS = 0.250, 0.550
