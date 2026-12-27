# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The electromagnet and the coil over the magnet (Explore «Electromagnet», Watch «The electromagnet lets go», Lab work part 5;
design Part B §4.3, §5.1): LD's U-core with its yoke (``theories.models.iron_core.GappedCore``: the iron's state at every gap), the
coil 562 14 alone and with a straight iron bar in it (``table_data``, 3-D, made once by ``tables.py``), and the three coils over a
magnet on a balance."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator

from lfphys.core.em import induction as ind
from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import iron_core as ic
from lfphys.theories.models import permanent_magnet as pm

from . import kit
from .table_data import TABLES

TURNS, I_MAX = 500, 2.5
GAPS = (0.0, 0.1, 0.5, 1.0, 2.0, 5.0)  # mm: contact, a sheet of paper, cards
#: how far the current goes backwards in Explore (A): past the place where the iron's own field is gone
BACK = 0.4
YOKE_WEIGHT = kit.YOKE_MASS * kit.G


def way() -> tuple:
    """(positions, currents (A)): the current's way 0 → 2.5 A → 0 → −0.4 A; a position is the amperes walked so far."""
    up = [*np.arange(0, 10) * 0.05, *np.arange(5, 26) * 0.1]
    down = [*np.arange(25, 5, -1)[1:] * 0.1, *np.arange(10, -1, -1) * 0.05]
    back = [*-np.arange(1, 13) * 0.01, *-np.arange(3, 9) * 0.05]
    I = [round(float(v), 3) for v in (*up, *down, *back)]
    s = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(I)))])
    return [round(float(v), 3) for v in s], I


@lru_cache(maxsize=None)
def pulls(gap_mm: float) -> list:
    """[(B (T), pull (N), its band (N, N), whether the iron's curve is extrapolated there)] along ``way``."""
    core = ic.GappedCore(gap=1e-3 * gap_mm)
    out = []
    for I in way()[1]:
        core.advance(TURNS * I)
        out.append((core.B, core.pull(), core.pull_band() if I or core.B else (0.0, 0.0), core.extrapolated))
    return out


@lru_cache(maxsize=None)
def lets_go(gap_mm: float) -> tuple:
    """(the current (A) at which LD's yoke falls when the current is taken back from 2.5 A, its band)."""
    core = ic.GappedCore(gap=1e-3 * gap_mm)
    core.advance(TURNS * I_MAX)
    w = YOKE_WEIGHT
    lo, hi = core.release_band(w)
    return core.release(w) / TURNS, (lo / TURNS, hi / TURNS)


#: the current (A) at the end of LD's drawn loop of its core
LOOP_END = 0.94


@lru_cache(maxsize=None)
def after_loop() -> float:
    """The pull (N) at contact that the fitted iron keeps with the current off after ``LOOP_END``."""
    core = ic.GappedCore()
    core.advance(TURNS * LOOP_END)
    core.advance(0.0)
    return core.pull()


def drawn_loop() -> float:
    """The same by LD's drawn loop itself: B where its falling branch crosses H = 0, B²A/µ₀."""
    B, H = np.array(ic.LD_LOOP["descending"]).T
    i = np.argsort(H)
    b = float(np.interp(0.0, H[i], B[i]))
    return b * b * ic.LD_U_CORE.Ae / ic.MU0


# --- the coil by itself and with the straight bar -------------------------------------------------------------------------------------
#: the bar's end from the coil's middle (m), and how far in front of it B is taken
BAR_END, FRONT = 0.075, 0.010


@lru_cache(maxsize=None)
def _coil_per_ampere() -> float:
    """B (T) of coil 562 14 alone at that place, at 1 A (closed form)."""
    return float(mf.Coil(kit.winding("562_14"), 1.0).B((0.0, 0.0, BAR_END + FRONT))[2])


@lru_cache(maxsize=None)
def _iron_per_ampere():
    """What the iron bar adds to it per ampere, against the current, through the computed currents: the 3-D solver's field with the
    bar less its own field without it on the same grid."""
    bar, air = (np.array(TABLES["in_coil"][k])[:, 0] for k in ("bar", "air"))
    I = np.array(TABLES["rising"])
    return PchipInterpolator(I[1:], (bar[1:] - air[1:]) / I[1:])


def before_end(iron: bool, I: float) -> float:
    """B (T) on the axis 10 mm in front of the end of the iron bar in coil 562 14 (or at the same place without the bar)."""
    more = float(_iron_per_ampere()(max(abs(I), TABLES["rising"][1]))) if iron and I else 0.0
    return (_coil_per_ampere() + more) * I


# --- a coil over a magnet ---------------------------------------------------------------------------------------------------------------
#: (the magnet, the distance of the centres (m), whether it is fastened, the iron bar's end before the magnet's pole (mm) or None)
SETUPS = {"n42": ("n42", 0.060, True, None), "lower": ("n42", 0.059, True, None), "higher": ("n42", 0.070, True, None),
          "loose": ("n42", 0.060, False, None), "alnico": ("alnico", 0.060, True, None),
          "iron30": ("n42", 0.060, True, 30), "iron20": ("n42", 0.060, True, 20), "iron10": ("n42", 0.060, True, 10)}
STEPS = 5  # currents on either side of 0


def currents(coil: str) -> list:
    m = kit.COILS[coil]["I_max"]
    return [round(m * k / STEPS, 6) + 0.0 for k in range(-STEPS, STEPS + 1)]


def per_ampere(coil: str, distance: float = kit.CENTRES, length: float | None = None) -> float:
    """The pull of the coil on the N42 cylinder under it (N/A), > 0: towards the coil; F = I dΨ/dz."""
    return -float(ind.dlinkage_dz(kit.cylinder(), kit.winding(coil, length), distance))


class _Coil(mf.Source):
    """Coil 562 14 at I amperes. Its field at 1 A is kept for the places it was asked for: the bar's cells and pole faces are the same
    at every current, and the wound coil's field is what takes the time."""
    _unit = mf.Coil(kit.winding("562_14"), 1.0)
    _kept: dict = {}

    def __init__(self, I: float):
        self.I = float(I)

    def _eval(self, Q):
        key = np.asarray(Q, float).tobytes()
        if key not in self._kept:
            self._kept[key] = self._unit._eval(Q)
        B, bad = self._kept[key]
        return self.I * B, bad

    def _inside(self, Q):
        return self._unit._inside(Q)

    def _skin(self, Q):
        return self._unit._skin(Q)


@lru_cache(maxsize=None)
def _alnico(NI: tuple, north_up: bool) -> list:
    """[(pull (N), moment over a fresh bar's when it is taken away)] of the AlNiCo bar under coil 562 14 as the ampere-turns go
    through ``NI`` one after another (the other coils' windings differ from it by less than half a per cent)."""
    bar, = pm.equilibrate(kit.bar("alnico", centre=(0, 0, -kit.CENTRES), axis=(0, 0, 1.0 if north_up else -1.0)))
    one, out = float(np.linalg.norm(bar.moment)), []
    for f in NI:
        field = _Coil(f / TURNS) if f else 0.0
        bar, = pm.equilibrate(bar, field)
        F = float(pm.pull(bar, field)[2]) if f else 0.0
        rest, = pm.equilibrate(bar)
        out.append((F, float(np.linalg.norm(rest.moment)) / one))
    return out


def _iron(end: int, NI) -> tuple:
    """(pull (N), half the difference of its two readings) at the ampere-turns ``NI``, the magnet's north pole up."""
    row = next(r for r in TABLES["over_magnet"] if round(1e3 * r["end"]) == end)
    x = TURNS * np.array(TABLES["currents"])
    q, s = np.array(row["charges"]), np.array(row["stress"])
    return np.interp(NI, x, 0.5 * (q + s)), np.interp(NI, x, 0.5 * np.abs(q - s))


def on_magnet(setup: str, coil: str, north_up: bool) -> dict:
    """The pull on the magnet (N, > 0 up, towards the coil) at ``currents(coil)``, its band, and what an AlNiCo bar keeps."""
    magnet, z, _, end = SETUPS[setup]
    I = np.array(currents(coil))
    NI = kit.COILS[coil]["turns"] * I
    sign = 1.0 if north_up else -1.0
    if magnet == "alnico":
        rows = _alnico(tuple(float(v) for v in NI), north_up)
        return {"F": [F for F, _ in rows], "band": [0.0] * len(I), "left": [m for _, m in rows]}
    if end is None:
        return {"F": list(sign * per_ampere(coil, z) * I), "band": [0.0] * len(I), "left": None}
    F, band = _iron(end, sign * NI)
    return {"F": list(F), "band": list(band), "left": None}
