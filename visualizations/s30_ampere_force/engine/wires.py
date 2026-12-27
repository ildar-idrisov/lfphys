# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Bench F: LD's two parallel wires of 0.30 m, the upper one on a stand, the lower one on a force sensor
(``magnetic_field.force_parallel``; the Earth's field by ``force_on_current``).

The wires lie along y, the upper one at z = r; the section is seen along +y (x to the right, z up). A positive current goes
into the screen."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models.instruments_electric import LabSupply

from . import beam
from . import kit as K

L, D = K.WIRES["L"], K.WIRES["d"]
SENSOR = {"range": 10e-3, "digit": 1e-5}
SUPPLY = "ld_726890"


def force(i1: float, i2: float, r: float) -> float:
    """The attraction (N) of the two wires r (m) apart, their centres; negative: they push each other away."""
    return float(mf.force_parallel(i1, i2, L, L, r, diameter=D))


def infinite(i1: float, i2: float, r: float) -> float:
    """µ₀ I₁ I₂ L/(2π r): what a stretch of the same length feels between endless wires."""
    return K.MU0 * i1 * i2 * L / (2 * math.pi * r)


def earth(i: float) -> float:
    """The upward force (N) of the Earth's horizontal field on the lower wire, laid along magnetic east–west, a positive current
    going east: F = I L × B_H."""
    H, _ = beam.earth()
    w = mf.Filament([(0.0, -L / 2, 0.0), (0.0, L / 2, 0.0)], i)
    # y (into the screen) is the magnetic east, so north is −x: x to the right, y ahead, z up
    return float(mf.force_on_current(w, mf.Uniform((-H, 0.0, 0.0))).F[2])


def sensor(f: float) -> dict:
    """The force sensor 524 060 on its 10 mN range: one step 0.01 mN."""
    d = SENSOR["digit"]
    n = math.floor(abs(f) / d + 0.5)
    return {"shown": math.copysign(n * d, f) if n else 0.0, "over": abs(f) > SENSOR["range"]}


def supply_error(i: float) -> float:
    """What the supply's own display leaves open of a current (A)."""
    return float(LabSupply(SUPPLY).display(i, "A")["error"])


def section_field(i1: float, i2: float, r: float):
    """The field in the section through the middle of both wires."""
    def wire(z, i):
        return mf.Filament([(0.0, -L / 2, z), (0.0, L / 2, z)], i, radius=D / 2)
    return mf.Field([wire(r, i1), wire(0.0, i2)])


def flux(i1: float, i2: float, r: float, x, z):
    """The flux function of the section (µ₀/2π = 1): the wires' vector potential Σ I arsinh(L/2ρ), constant along a field line,
    since B has no part along the wires; held at its rim value inside a wire."""
    out = 0.0
    for i, z0 in ((i1, r), (i2, 0.0)):
        rho = np.maximum(np.hypot(x, np.asarray(z, float) - z0), D / 2)
        out = out + i * np.arcsinh(L / (2 * rho))
    return out


@lru_cache(None)
def _lines(opposite: bool, r: float, view: float, n: int) -> list:
    """Field lines [(x, z) in m, …] of two equal currents at evenly spaced values of the flux function, each line once."""
    i2 = -1.0 if opposite else 1.0
    f = section_field(1.0, i2, r)
    rim = 1.03 * D / 2
    segs = [np.linspace(-view, -rim, 1501), np.linspace(rim, r - rim, 1501), np.linspace(r + rim, r + view, 1501)]
    psi = [flux(1.0, i2, r, 0.0, z) for z in segs]
    lo, hi = min(p.min() for p in psi), max(p.max() for p in psi)
    step, out = (hi - lo) / n, []
    for v in lo + (np.arange(n) + 0.5) * step:
        seeds = [float(z[k] + (v - p[k]) / (p[k + 1] - p[k]) * (z[k + 1] - z[k])) for z, p in zip(segs, psi)
                 for k in np.nonzero((p[:-1] - v) * (p[1:] - v) < 0)[0]]
        while seeds:
            X = mf.field_line(f, [(0.0, 0.0, seeds.pop(0))], 12 * view, both=True, tol=1e-5)[0].X[:, [0, 2]]
            k = np.nonzero(X[:-1, 0] * X[1:, 0] <= 0)[0]           # the places where this line crosses the axis
            cross = X[k, 1]
            seeds = [z for z in seeds if not len(cross) or np.min(np.abs(cross - z)) > 1e-4]
            out.append(X)
    return out


def section_lines(i1: float, i2: float, r: float, view: float, n: int = 10) -> list:
    """The field lines in the section through the middle of both wires (equal currents: the pattern does not depend on their size,
    only on whether they are opposite)."""
    return _lines(i1 * i2 < 0, float(r), float(view), n)
