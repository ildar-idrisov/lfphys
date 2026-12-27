# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The kit of S35's benches (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` §S35.3): the media, the lights,
the half-cylinders with their scales, the colours, and the packing of the traced rays for the view. No physics of its
own: the indices are the engine's (``core.data``, ``core.optics.rays``), the lamp a black body
(``core.optics.radiation``), the colours CIE 1931 (``tools.colour``).

* **The media**, relative to the air (taken as n = 1): acrylic (PMMA) of Beadie et al. 2015, without absorption (the
  source gives none: every transmission through it is an upper bound); water at 20 °C (IAPWS R9-97) over the air's
  1.000273; crown glass: SCHOTT N-BK7 stands in for the school blocks' unnamed glass.
* **The lights.** ``lamp``: a ray box's slit of 2 mm, a black body at 2856 K, its directions spread evenly within
  ±0.5° (a filament of 1.3 mm in the focal plane of a 75 mm lens: assumed), the slit at the scale's edge. ``laser``: a
  parallel beam 1 mm wide (assumed) at 635 nm. ``slit``: a parallel light 2 mm wide at 635 nm (the exam kit's).
* **The blocks** (``BLOCKS``): the demonstration half-cylinder (acrylic, R 45 mm), the crown glass one (R 50 mm), the
  water cell (R 30 mm with walls of 2 mm of acrylic: assumed) on the disc whose scale has a radius of 125 mm; the exam
  kit's half-cylinder (acrylic, R 25 mm) on a printed scale of 60 mm (assumed).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from lfphys.core import data
from lfphys.core.optics import imaging as I
from lfphys.core.optics import rays as R
from lfphys.core.optics.radiation import planck_lambda
from lfphys.i18n import T
from lfphys.tools import colour

LASER = 635.0  # nm
SODIUM = 589.0  # nm: the yellow line of the index tables (Lab part 2)
LAMP_T = 2856.0  # K
LAMS = np.arange(440.0, 681.0, 30.0)  # the lamp's nine wavelengths (nm)
SHOWN = (0, 4, 8)  # of these, the three whose rays are drawn: 440, 560, 680 nm
N_AIR = 1.000273  # air at 20 °C and 101 325 Pa: the water's data are against a vacuum
WATER_C = 20.0


@dataclass(frozen=True, repr=False)
class Water(R.Medium):
    """Liquid water at 20 °C against the air (``core.data.water_index``, IAPWS R9-97); transparent over a school
    bench's centimetres (its absorption, 0.3 m⁻¹ at 635 nm, is left out: stated)."""

    name: str = "water, 20 C"

    def n(self, lam_nm):
        return float(data.water_index(float(lam_nm), WATER_C)) / N_AIR

    def dn(self, lam_nm):
        return self.n(lam_nm + 0.5) - self.n(lam_nm - 0.5)


ACRYLIC, WATER, CROWN = R.Material("pmma_beadie2015"), Water(), R.Material("schott_n_bk7")
MEDIA = {"acrylic": ACRYLIC, "crown": CROWN, "water": WATER}
MEDIA_NAMES = {"acrylic": T("acrylic"), "crown": T("crown glass"), "water": T("water")}
DATA_IDS = {"acrylic": "pmma_beadie2015", "crown": "schott_n_bk7", "water": "water"}


@dataclass(frozen=True)
class Block:
    """A half-cylinder on its scale: its medium, its radius and its scale's (mm), the walls of a cell (0: solid), and
    whether its disc turns in front of a fixed light (the demonstration disc) or the light goes round it."""

    medium: str
    radius: float
    rho: float
    wall: float = 0.0
    turns: bool = True
    height: float = 20.0

    def n(self, lam: float) -> float:
        return float(MEDIA[self.medium].n(lam))

    def critical(self, lam: float) -> float:
        """The critical angle against the air (degrees)."""
        return math.degrees(math.asin(1.0 / self.n(lam)))

    def surfaces(self) -> list:
        """The block with the middle of its flat face at the origin, the round side towards z > 0."""
        if self.wall:
            return R.half_cylinder_cell(R.Pose(), self.radius, self.height, self.wall, MEDIA[self.medium], ACRYLIC)
        return R.half_cylinder(R.Pose(), self.radius, self.height, MEDIA[self.medium])


BLOCKS = {
    "acrylic": Block("acrylic", 45.0, 125.0),
    "crown": Block("crown", 50.0, 125.0),
    "water": Block("water", 30.0, 125.0, wall=2.0),
    "exam": Block("acrylic", 25.0, 60.0, turns=False),
}
BLOCK_NAMES = {"acrylic": T("acrylic, radius 45 mm"), "crown": T("crown glass, radius 50 mm"),
               "water": T("water in a cell, radius 30 mm"), "exam": T("acrylic, radius 25 mm")}


@dataclass(frozen=True)
class Light:
    """A light on the bench: its width (mm), the half-spread of its directions (degrees), its places across the width and
    directions, its wavelengths, and which of these are drawn."""

    width: float
    spread: float
    places: int
    directions: int
    lams: tuple
    shown: tuple

    def weights(self) -> np.ndarray:
        """The light's power per wavelength, sum 1."""
        return lamp_weights(self.lams) if len(self.lams) > 1 else np.ones(1)

    def seen(self) -> np.ndarray:
        """Its luminous weight per wavelength (the power times the eye's sensitivity), sum 1."""
        if len(self.lams) == 1:
            return np.ones(1)
        w = self.weights() * colour.cmf(np.asarray(self.lams), "y")
        return w / w.sum()

    @property
    def lam(self) -> float:
        """The wavelength its index of refraction is quoted at: the laser's, or 587.6 nm for the white lamp."""
        return float(self.lams[0]) if len(self.lams) == 1 else 587.6


LIGHTS = {
    "lamp": Light(2.0, 0.5, 20, 5, tuple(float(x) for x in LAMS), SHOWN),
    "laser": Light(1.0, 0.0, 20, 1, (LASER,), (0,)),
    "slit": Light(2.0, 0.0, 20, 1, (LASER,), (0,)),
}
LIGHT_NAMES = {"lamp": T("a ray box's light, 2 mm"), "laser": T("a laser beam, 1 mm"),
               "slit": T("a red light, 2 mm")}


# --- the lamp and the colours ----------------------------------------------------------------------------------------
def lamp_weights(lams=LAMS) -> np.ndarray:
    """The lamp's power per wavelength sample (Planck's law at 2856 K times the band each sample stands for), sum 1."""
    lams = np.asarray(lams, float)
    w = planck_lambda(lams * 1e-9, LAMP_T) * I.band_weights(lams)
    return w / w.sum()


def _rgb(power, lams) -> np.ndarray:
    """Linear sRGB of a spectrum given as a power per wavelength (any scale; components outside sRGB cut to 0)."""
    lams = np.asarray(lams, float)
    xyz = np.stack([colour.cmf(lams, c) for c in "xyz"], axis=-1)
    return np.clip(np.asarray(power, float) @ (xyz @ colour.XYZ_TO_SRGB.T), 0.0, None)


def line_rgb(lam: float) -> list[float]:
    """The colour of one wavelength on the screen: linear sRGB, its largest channel 1."""
    c = _rgb([1.0], [lam])
    return [float(v) for v in c / c.max()]


def rgb_relative(power, lams=LAMS) -> list[float]:
    """The colour (linear sRGB, the largest channel 1) of a light whose share of the lamp's per wavelength is ``power``,
    against the lamp's own (the eye takes the lamp's light for white: a display choice)."""
    w = lamp_weights(lams)
    c = _rgb(np.asarray(power, float) * w, lams) / _rgb(w, lams)
    m = float(c.max())
    return [float(v / m) for v in c] if m > 0 else [0.0, 0.0, 0.0]


def shown_rgb(light: Light) -> list[list[float]]:
    """The colours the drawn rays carry: one wavelength's own; the lamp's three drawn rays (440, 560, 680 nm) stand for
    a third of its nine wavelengths each, their colours chosen so that the three on top of one another are white."""
    if len(light.lams) == 1:
        return [line_rgb(light.lams[0])]
    w, thirds = lamp_weights(light.lams), np.array_split(np.arange(len(light.lams)), len(light.shown))
    c = np.array([_rgb(w[k], np.asarray(light.lams)[k]) for k in thirds])
    return [[float(v) for v in row] for row in c / c.sum(axis=0)]


# --- packing the drawn rays ------------------------------------------------------------------------------------------
FAINTEST = 2e-3  # a ray of a smaller share of its launched ray's light is not drawn
UNIT = 0.005  # mm: the drawn coordinates' step on the disc (int16: ±163 mm)


def share_code(p) -> np.ndarray:
    """A drawn ray's share of the light as a byte: 0 … 255 for 10⁻³ … 1 on a logarithmic scale (the view's opacity)."""
    p = np.asarray(p, float)
    with np.errstate(divide="ignore"):
        return np.clip(np.rint(255.0 * (1.0 + np.log10(p) / 3.0)), 0, 255).astype(np.uint8)


def births(r) -> np.ndarray:
    """For every segment of a trace, a number for the way it came (the surfaces met and what happened at each): two rays
    of one light with the same number took the same way, so the light between them is one beam."""
    names: dict = {}
    out = np.zeros(len(r.parent), np.int64)
    for k in range(len(r.parent)):  # a parent stands before its children
        p = int(r.parent[k])
        key = (-1, 0, 0) if p < 0 else (int(out[p]), int(r.surface[p]), int(r.born[k]))
        out[k] = names.setdefault(key, len(names))
    return out


class Drawn:
    """The drawn segments of a point: for every position, wavelength, ray and way a straight piece from (x, z) to
    (x, z), its light and its way; packed into small integers (``pack``)."""

    def __init__(self, unit: float = UNIT):
        self.unit, self.rows, self.extra, self.ways, self.kinds = float(unit), [], [], {}, {}

    def add(self, r, where, ray, lam: int, end, *, axes=(0, 2), faint: float = FAINTEST, skip=(), kind=None):
        """The segments of the trace ``r``: ``where``, ``ray`` (per launched ray: its position's index, its number in the
        light), ``lam`` the drawn wavelength's index, ``end(P, D)`` the ends of segments that leave the scene; ``skip``:
        segments not to draw; ``kind``: per segment a small number that says what its light is (the same for a whole
        way: the way decides it)."""
        keep = np.setdiff1d(np.flatnonzero(r.power0 > faint), skip)
        way = births(r)
        esc = ~np.isfinite(r.length[keep])
        P0, P1 = r.P0[keep], r.P1[keep].copy()
        if esc.any():
            P1[esc] = end(P0[esc], r.D[keep][esc])
        o = r.origin[keep]
        for j, k in enumerate(keep):
            w = self.ways.setdefault((lam, int(way[k])), len(self.ways))
            if kind is not None and self.kinds.setdefault(w, int(kind[k])) != int(kind[k]):
                raise ValueError("two kinds of light on one way")
            self.rows.append((int(where[o[j]]), lam, int(ray[o[j]]), w, *(P0[j][list(axes)]), *(P1[j][list(axes)]),
                              float(r.power0[k]), int(r.medium[k]), float(r.gpl0[k]), bool(esc[j])))

    def leaving(self, ray: int, least: float = 5e-3) -> np.ndarray:
        """Where the ray number ``ray`` leaves the drawing: (position, u, v, its share of the light in %), above the
        share ``least``."""
        a = [(x[0], x[6], x[7], 100.0 * x[8]) for x in self.rows if x[2] == ray and x[11] and x[8] >= least]
        return np.array(sorted(a), np.float32).reshape(-1, 4)

    def pack(self, n: int, paths: bool = False) -> dict:
        """The blobs of ``n`` positions: ``first`` (n + 1: where each position's segments begin), ``xz`` (4 per segment,
        in ``unit`` mm), ``lam``, ``ray``, ``way``, ``share`` (``share_code``); with ``paths`` also ``gp`` (the group
        path at the start, mm) and ``med`` (the medium's number); ``kinds`` (per way its ``kind``) where ``add`` was told."""
        rows = sorted(self.rows, key=lambda x: (x[0], x[1], x[3], x[2]))
        first = np.searchsorted([x[0] for x in rows], np.arange(n + 1)).astype(np.int32)
        a = np.array([x[4:8] for x in rows], float).reshape(-1, 4)
        if np.abs(a).max(initial=0.0) > 32767 * self.unit:
            raise ValueError("a drawn ray runs out of the drawing's range")
        way = np.array([x[3] for x in rows], np.int64)
        if len(self.ways) > 65535:
            raise ValueError("too many ways of the light to draw")
        out = {"first": first, "xz": np.rint(a / self.unit).astype(np.int16),
               "lam": np.array([x[1] for x in rows], np.uint8), "ray": np.array([x[2] for x in rows], np.uint8),
               "way": way.astype(np.uint16), "share": share_code([x[8] for x in rows])}
        if self.kinds:
            out["kinds"] = np.array([self.kinds.get(w, 0) for w in range(len(self.ways))], np.uint8)
        if paths:
            out["gp"] = np.array([x[10] for x in rows], np.float32)
            out["med"] = np.array([x[9] for x in rows], np.uint8)
        return out


def to_circle(rho: float):
    """Where rays that leave the scene are ended for a drawing: on the circle of radius ``rho`` about the origin (a ray
    that begins outside it: 5 mm on)."""
    def end(P, D):
        b = np.einsum("ij,ij->i", P, D)
        q = b * b - np.einsum("ij,ij->i", P, P) + rho * rho
        s = np.where(q > 0, -b + np.sqrt(np.maximum(q, 0.0)), 5.0)
        return P + np.where(s > 0, s, 5.0)[:, None] * D
    return end
