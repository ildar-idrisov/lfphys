# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The scalar thin-element approximation of a grating: the textbook efficiencies that ``lfphys.core.optics.gratings``
solves in full.

The grating is replaced by a transmission function t(u) = a(u) exp(i phi(u)) on a plane (u = x / d, a fraction of the
period) that multiplies the incident field (the Kirchhoff boundary condition, as ``kirchhoff`` and
``beams_thin_masks``); order m receives the Fourier coefficient c_m = int_0^1 t(u) exp(-2 pi i m u) du and its
efficiency is eta_m = |c_m|^2, the power relative to the incident power with no reflection, no obliquity factor and
no polarisation. The closed forms (derived from the Fourier series; the design of AB4, `ab4_optics.txt` (G),
computed the same):

* a binary amplitude grating (open fraction q, the rest opaque): eta_m = q^2 sinc^2(m q), sinc(x) = sin(pi x) / (pi x)
  (eta_1 = 0.1013 at q = 1/2, the even orders missing);
* a binary (lamellar) phase grating (fraction q with the phase step phi): eta_0 = 1 - 2 q (1 - q)(1 - cos phi),
  eta_m = 4 q^2 sin^2(phi / 2) sinc^2(m q);
* a sinusoidal phase grating of phase amplitude phi (the phase phi cos 2 pi u): eta_m = J_m(phi)^2 (eta_0 = 0 at the
  first zero of J_0, phi = 2.405);
* a sawtooth (blazed) phase grating with the phase rising by phi over a period: eta_m = sinc^2(m - phi / 2 pi).

The phase of a relief of depth h between media n_ridge and n_cover is phi = 2 pi (n_ridge - n_cover) h / lambda
(peak to valley; a sinusoid's amplitude is half of it). The rigorous efficiencies approach these as d / lambda grows
with the relief's depth / d small (tests: ``tests/test_gratings.py``); at 600 lines/mm and 632.8 nm (lambda / d = 0.38)
they differ from them by tenths of their values (``sources/gratings_2026-12-22.md``).
"""

from __future__ import annotations

import math

import numpy as np
from scipy import special

from lfphys.i18n import T

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("Scalar efficiencies of thin gratings"),
    "statement": T("A grating as a thin mask that multiplies the incident field: the efficiency of each order is the "
                   "squared Fourier coefficient of the mask, in closed form for binary amplitude and phase gratings "
                   "(q² sinc²(mq)), sinusoidal phase gratings (J_m(φ)²) and sawtooth (blazed) gratings "
                   "(sinc²(m − φ/2π)); the phase of a relief from its depth and the two indices."),
    "validity": T("a period much longer than the wavelength and a relief much shallower than the period, small angles "
                  "of diffraction; no reflection, no polarisation, no obliquity factor"),
    "basis": [T("the Fourier series of the mask (derived here; the closed forms checked against its numerical "
                "transform)")],
    "conflicts": [T("lfphys.core.optics.gratings solves Maxwell's equations for the same profiles: the scalar values "
                    "fail when the period is a few wavelengths (at 600 lines/mm and 632.8 nm by tenths of their "
                    "values), for deep reliefs and for metals, and they cannot tell s from p light")],
}


def _m(m):
    return np.asarray(m, float)


def binary_amplitude(m, q: float):
    """q^2 sinc^2(m q): a binary amplitude grating of open fraction q."""
    if not 0 <= q <= 1:
        raise ValueError(T("the open fraction lies in [0, 1]"))
    return q * q * np.sinc(_m(m) * q) ** 2


def binary_phase(m, q: float, phi: float):
    """A lamellar phase grating: the fraction q of the period with the phase step phi."""
    if not 0 <= q <= 1:
        raise ValueError(T("the open fraction lies in [0, 1]"))
    m = _m(m)
    other = 4 * q * q * math.sin(phi / 2) ** 2 * np.sinc(m * q) ** 2
    return np.where(m == 0, 1 - 2 * q * (1 - q) * (1 - math.cos(phi)), other)


def sinusoidal_phase(m, phi: float):
    """J_m(phi)^2: a sinusoidal phase grating of phase amplitude phi."""
    return special.jv(_m(m), phi) ** 2


def sawtooth_phase(m, phi: float):
    """sinc^2(m - phi / 2 pi): a sawtooth phase grating whose phase rises by phi over a period."""
    return np.sinc(_m(m) - phi / (2 * math.pi)) ** 2


def relief_phase(depth: float, n_ridge: float, n_cover: float, wavelength: float) -> float:
    """phi = 2 pi (n_ridge - n_cover) depth / lambda: the thin element's peak-to-valley phase of a relief."""
    return 2 * math.pi * (n_ridge - n_cover) * depth / wavelength


def efficiencies(transmission, m, samples: int = 4096):
    """|c_m|^2 of any mask ``transmission(u)`` (u a fraction of the period; vectorised, complex) by the midpoint rule
    on ``samples`` points (exact for the band-limited part; a jump costs O(1 / samples))."""
    u = (np.arange(samples) + 0.5) / samples
    t = np.asarray(transmission(u), complex)
    m = np.asarray(m, int)
    c = np.exp(-2j * math.pi * np.outer(m, u)) @ t / samples
    return np.abs(c) ** 2
