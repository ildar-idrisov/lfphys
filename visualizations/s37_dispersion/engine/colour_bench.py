# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Colours and filters of S37 (design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.3; FRP grade 9's lab
«Опыты по восприятию цвета предметов при их наблюдении через цветовые фильтры»): a coloured paper in a light, seen
through a colour filter. The data are the engine's (``core.data_optics``): SCHOTT's filter glasses RG610 (red),
VG9 (green), BG25 (blue), GG495 (yellow) at ``FILTER_MM`` thick (τ = P_d τᵢ: the two faces' reflections included,
normal incidence), the ColorChecker's patches «white 9.5», «red», «green», «blue» (Liu et al., CC BY 4.0: spectral
reflectance factors 400–700 nm), the lamp (a black body at 2856 K) and sunlight (a black body at the Sun's 5772 K: its
spectrum's shape only, without the atmosphere's absorption). The colour seen is the CIE 1931 XYZ of the light that
reaches the eye, S(λ) ρ(λ) τ(λ), over 400–700 nm, the chart's range (``LAMS``; what the ends leave out is measured by
the world's check ``ends``): the eye's colour as the CIE 1931 standard observer, without chromatic adaptation (an eye
adapted to the lamp sees its white paper white; here it is shown as a camera set for daylight shows it). Y relative to
the white paper without a filter in the same light (= 100). No physics of its own: products of the data and the CIE
integrals of ``tools.colour``."""

from __future__ import annotations

import numpy as np

from lfphys.core import data as D
from lfphys.core import data_optics as DO
from lfphys.core.optics.radiation import planck_lambda
from lfphys.tools import colour

LAMS = np.arange(400.0, 700.0 + 0.5, 1.0)
FILTER_MM = 2.0
FILTERS = {"none": None, "red": "RG610", "green": "VG9", "blue": "BG25", "yellow": "GG495"}
PAPERS = {"white": "white 9.5", "red": "red", "green": "green", "blue": "blue"}
LIGHTS = {"lamp": 2856.0, "sun": D.SUN_TEFF_NOMINAL_K}


def illuminant(light: str, lam=LAMS) -> np.ndarray:
    T = LIGHTS[light]
    return planck_lambda(np.asarray(lam, float) * 1e-9, T) / planck_lambda(560e-9, T)


def filter_tau(filt: str, lam=LAMS) -> np.ndarray:
    name = FILTERS[filt]
    if name is None:
        return np.ones_like(np.asarray(lam, float))
    return np.asarray(DO.filter_transmittance(name, lam, FILTER_MM), float)


def paper_rho(paper: str, lam=LAMS) -> np.ndarray:
    return np.asarray(DO.chart_reflectance(PAPERS[paper], lam), float)


def xyz_of(spec, lam=LAMS) -> np.ndarray:
    return colour.spectrum_xyz(lam, spec)


def seen(light: str, paper: str, filt: str) -> dict:
    """The paper's colour through the filter: XYZ with Y = 100 for the white paper without a filter in that light;
    chromaticity (x, y); the spectra (``S``, ``rho``, ``tau``, the product ``E``, each on ``LAMS``)."""
    S, rho, tau = illuminant(light), paper_rho(paper), filter_tau(filt)
    ref = xyz_of(S * paper_rho("white"))[1]
    E = S * rho * tau
    XYZ = 100.0 * xyz_of(E) / ref
    xy = colour.chromaticity(XYZ)
    return {"XYZ": XYZ, "x": float(xy[0]), "y": float(xy[1]), "S": S, "rho": rho, "tau": tau, "E": E,
            "below_limit": bool(np.any(DO.filter_below_limit(FILTERS[filt], LAMS, FILTER_MM)))
            if FILTERS[filt] else False}


def filter_light(light: str, filt: str) -> dict:
    """The light through the filter alone (the filter held against the lamp): its luminous transmittance (%) and
    chromaticity."""
    S, tau = illuminant(light), filter_tau(filt)
    a, b = xyz_of(S), xyz_of(S * tau)
    xy = colour.chromaticity(b)
    return {"Yt": 100.0 * float(b[1] / a[1]), "x": float(xy[0]), "y": float(xy[1])}


def schott_A(filt: str, light_T: float = 2856.0) -> tuple:
    """The filter's chromaticity at ``FILTER_MM`` under a 2856 K black body over 380–780 nm (``tools.colour``'s CIE
    fit), and SCHOTT's printed values under illuminant A at that thickness (x, y): the check of the data and the
    colour integrals."""
    name = FILTERS[filt]
    lam = np.arange(380.0, 781.0, 1.0)
    S = planck_lambda(lam * 1e-9, light_T)
    tau = np.asarray(DO.filter_transmittance(name, lam, FILTER_MM), float)
    xy = colour.chromaticity(colour.spectrum_xyz(lam, S * tau))
    g = DO.filter_glass(name)
    j = list(g["colour_mm"]).index(FILTER_MM)
    return (float(xy[0]), float(xy[1])), (float(g["colour"]["A"]["x"][j]), float(g["colour"]["A"]["y"][j]))


def ends_share(light: str) -> float:
    """The share of the white paper's luminance that 380–400 and 700–780 nm would add, the paper's reflectance held
    at its values at 400 and 700 nm (the chart's data end there): what the range leaves out."""
    lam = np.arange(380.0, 781.0, 1.0)
    rho = np.interp(lam, LAMS, paper_rho("white"))
    S = planck_lambda(lam * 1e-9, LIGHTS[light])
    y = colour.cmf(lam, "y") * S * rho
    inside = (lam >= 400) & (lam <= 700)
    return float(y[~inside].sum() / y[inside].sum())
