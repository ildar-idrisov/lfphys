# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The Earth's main magnetic field at a place and a date: the World Magnetic Model WMM2025 (AB3 design S29 §4.2, S30's
M7; step E-MAG-A). Angles in degrees, lengths in m, fields in T.

    e = earth_field(55.75, 37.62, height=150.0, year=2027.0)      # Moscow: H 16.65 µT, Z 50.45 µT, D 12.2° east
    lab_vector(e, x_azimuth=90.0)                                 # the same as a vector of a bench whose x looks east

**The model** (NOAA's National Centers for Environmental Information and the British Geological Survey, for the U.S. NGA
and the U.K. DGC; released on 17 December 2024): a potential V = a Σ_{n=1}^{12} (a/r)^{n+1} Σ_m (g_nm cos mλ + h_nm sin
mλ) P_n^m(cos θ), B = −∇V, a = 6371.2 km, P_n^m Schmidt semi-normalised, the coefficients linear in time from 2025.0. A
place is given by its geodetic latitude and its height above the ellipsoid WGS 84 (within about 100 m of the height
above the sea, which is 5·10⁻⁵ of B). ``data/WMM2025.COF``: the model's own file, unchanged; a U.S. Government work in
the public domain. The module names the file by its sha256 (``COF_SHA256``) and refuses any other: a new set of coefficients is
a change of this module, which every recording's key, checkpoint and citation of the code reads (they read ``*.py``).

**What it leaves out** (NOAA's page «Accuracy, Limitations, and Error Model»): «The effects of the Earth's crust and
upper mantle, ionosphere, and magnetosphere are not represented in the WMM»; its error model gives one standard
deviation between a measurement and the model at the surface: ``SIGMA`` (H 133 nT, 0.8 % of H in Moscow). A building's
iron, which is a great deal more, is no part of any such model.

Checks: the twelve test values that the model's authors print (0.05 nT, their last digit's half), IGRF-14 as an
independent set of coefficients. Record: lfphys/sources/magnetic_field_2026-12-26.md."""

from __future__ import annotations

import functools
import hashlib
import math
from pathlib import Path

import numpy as np

from ...codes import coded
from ...i18n import T

__all__ = ["earth_field", "lab_vector", "EPOCH", "SIGMA", "COF_SHA256"]

ABOUT = {
    "layer": "core", "kind": "data",
    "title": T("The Earth's main magnetic field (World Magnetic Model WMM2025)"),
    "statement": T("The Earth's magnetic field at a latitude, a longitude, a height and a date from the coefficients "
                   "of the World Magnetic Model WMM2025: components to the north, to the east and down, the horizontal "
                   "and total strength, the inclination and the declination."),
    "validity": T("2025.0 to 2030.0, from 1 km below the ellipsoid WGS 84 to 850 km above it; the core's field only: "
                  "rocks, buildings, magnetic storms are left out; one standard deviation between a measurement and "
                  "the model is 0.13 µT in H and 0.14 µT in F"),
    "basis": ["NOAA NCEI and British Geological Survey, World Magnetic Model WMM2025 (2024), coefficients WMM.COF, "
              "test values, the page «Accuracy, Limitations, and Error Model»; public domain",
              "NIST DLMF §14.10 (the recurrence relations of the Legendre functions)"],
    "conflicts": [],
}

#: ``data/WMM2025.COF`` as published (its line ends as \n)
COF_SHA256 = "06791cd95faba7bdf4a709808f2715a53fe689b29c23b9886bc2196fa9b3eb13"
EPOCH = (2025.0, 2030.0)                                  # the years for which the model was made
SIGMA = {"X": 137e-9, "Y": 89e-9, "Z": 141e-9, "H": 133e-9, "F": 138e-9, "I": 0.20}      # T; I in degrees

_A_REF = 6371200.0                                        # m, the geomagnetic reference radius
_A_ELL, _F_ELL = 6378137.0, 1 / 298.257223563             # WGS 84
_HEIGHTS = (-1e3, 850e3)                                  # m: what the model's own calculator accepts


@functools.lru_cache(maxsize=1)
def _coefficients():
    """(epoch, g, h, ġ, ḣ), the last four (13, 13) by degree and order, nT and nT a year."""
    data = (Path(__file__).parent / "data" / "WMM2025.COF").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != COF_SHA256:
        raise coded(RuntimeError(T("the Earth's field: the file of coefficients is not the one this module was written "
                                   "for (its sha256 differs)")), "geomagnetic.changed_file")
    lines = data.decode("ascii").splitlines()
    c = np.zeros((4, 13, 13))
    for line in lines[1:]:
        p = line.split()
        if len(p) == 6:
            c[:, int(p[0]), int(p[1])] = [float(v) for v in p[2:]]
    c.setflags(write=False)
    return float(lines[0].split()[0]), c


def _harmonics(ct, st, nmax):
    """Schmidt semi-normalised P_n^m(cos θ) as Q = P/sin θ for m ≥ 1 (Q = P for m = 0) and dP/dθ, both (n, m, …): the
    recurrences run on P/sin θ, so that nothing is divided at the poles."""
    shape = (nmax + 1, nmax + 1) + np.shape(ct)
    Q, D = np.zeros(shape), np.zeros(shape)
    Q[0, 0] = 1.0
    for n in range(1, nmax + 1):
        for m in range(n + 1):
            if n == m:
                k = 1.0 if n == 1 else math.sqrt((2 * n - 1) / (2 * n))
                prev = Q[n - 1, n - 1] * (st if n > 1 else 1.0)   # P_{n−1}^{n−1}
                Q[n, n] = k * prev
                D[n, n] = k * (st * D[n - 1, n - 1] + ct * prev)
            else:
                a = (2 * n - 1) / math.sqrt(n * n - m * m)
                b = math.sqrt(((n - 1) ** 2 - m * m) / (n * n - m * m)) if m < n - 1 else 0.0
                Q[n, m] = a * ct * Q[n - 1, m] - (b * Q[n - 2, m] if b else 0.0)
                P = Q[n - 1, m] * (st if m else 1.0)
                D[n, m] = a * (ct * D[n - 1, m] - st * P) - (b * D[n - 2, m] if b else 0.0)
    return Q, D


def _numbers(v):
    try:
        return np.asarray(v, float)
    except (TypeError, ValueError):
        return np.asarray(math.nan)                       # outside every range


def _checked(name, v, lo, hi):
    v = _numbers(v)
    if not np.all((v >= lo) & (v <= hi)):
        raise coded(ValueError(T("the Earth's field: {name} must lie between {lo:.6g} and {hi:.6g}", name=name, lo=lo,
                                 hi=hi)), "geomagnetic.bad_input")
    return v


def earth_field(lat, lon, height=0.0, year=2025.0) -> dict:
    """The Earth's main field at the geodetic latitude ``lat`` (−90 … 90°, north > 0) and longitude ``lon`` (−180 …
    360°, east > 0), ``height`` m above the ellipsoid, at the date ``year`` (a decimal year): a dictionary with

    X (north), Y (east), Z (down), H = √(X² + Y²), F = |B| in T; the inclination I (° below the horizon) and the
    declination D (° east of north). Numbers for one place, arrays for arrays (all four arguments broadcast). At a pole
    «north» is the direction of the meridian ``lon``.

    Refuses a date outside 2025.0 … 2030.0 (``geomagnetic.outside_epoch``) and a latitude, longitude or height out of
    range (``geomagnetic.bad_input``)."""
    lat = _checked(T("the latitude"), lat, -90.0, 90.0)
    lon = _checked(T("the longitude"), lon, -180.0, 360.0)
    height = _checked(T("the height in metres"), height, *_HEIGHTS)
    year = _numbers(year)
    if not np.all((year >= EPOCH[0]) & (year <= EPOCH[1])):
        worst = year[~((year >= EPOCH[0]) & (year <= EPOCH[1]))].flat[0]
        raise coded(ValueError(T("the Earth's field: the model WMM2025 holds from {lo:.1f} to {hi:.1f}, not in "
                                 "{year:.6g}", lo=EPOCH[0], hi=EPOCH[1], year=float(worst))),
                    "geomagnetic.outside_epoch")
    lat, lon, height, year = np.broadcast_arrays(lat, lon, height, year)
    epoch, (g, h, gd, hd) = _coefficients()
    phi, lam, dt = np.radians(lat), np.radians(lon), year - epoch
    # the place in geocentric coordinates
    e2 = _F_ELL * (2 - _F_ELL)
    s, c = np.sin(phi), np.cos(phi)
    N = _A_ELL / np.sqrt(1 - e2 * s * s)
    p, z = (N + height) * c, (N * (1 - e2) + height) * s
    r = np.hypot(p, z)
    ct, st = z / r, p / r                                 # cos, sin of the colatitude
    nmax = g.shape[0] - 1
    Q, D = _harmonics(ct, st, nmax)
    north = east = down = 0.0
    for n in range(1, nmax + 1):
        f = (_A_REF / r) ** (n + 2)
        for m in range(n + 1):
            G, H = g[n, m] + dt * gd[n, m], h[n, m] + dt * hd[n, m]
            cm, sm = np.cos(m * lam), np.sin(m * lam)
            v = G * cm + H * sm
            north = north + f * v * D[n, m]               # −B_θ
            east = east + f * m * (G * sm - H * cm) * Q[n, m]
            down = down - f * (n + 1) * v * Q[n, m] * (st if m else 1.0)
    # to the geodetic vertical: ψ − φ, the angle between the two verticals (ψ the geocentric latitude)
    sd, cd = ct * c - st * s, st * c + ct * s
    X, Y, Z = 1e-9 * (north * cd - down * sd), 1e-9 * east, 1e-9 * (north * sd + down * cd)
    H = np.hypot(X, Y)
    out = {"X": X, "Y": Y, "Z": Z, "H": H, "F": np.hypot(H, Z), "I": np.degrees(np.arctan2(Z, H)),
           "D": np.degrees(np.arctan2(Y, X))}
    return {k: float(v) if np.ndim(v) == 0 else v for k, v in out.items()}


def lab_vector(field: dict, x_azimuth: float = 90.0) -> np.ndarray:
    """``earth_field``'s result as B (…, 3) T in a laboratory with z upwards and x towards the azimuth ``x_azimuth``
    (degrees from the true north through the east; 90: x east, y north). For ``magnetic_field.Uniform``."""
    a = np.radians(_checked(T("the azimuth"), x_azimuth, -360.0, 360.0))
    X, Y, Z = (_numbers(field.get(k) if isinstance(field, dict) else None) for k in "XYZ")
    if not all(np.all(np.isfinite(v)) for v in (X, Y, Z)):
        raise coded(ValueError(T("the Earth's field: a bench's vector needs the components X, Y and Z of "
                                 "earth_field")), "geomagnetic.bad_input")
    return np.stack(np.broadcast_arrays(X * np.cos(a) + Y * np.sin(a), X * np.sin(a) - Y * np.cos(a), -Z), -1)
