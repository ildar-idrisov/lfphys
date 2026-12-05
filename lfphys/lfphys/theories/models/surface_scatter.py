# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The light scattered by the micro-roughness of a polished surface, as a share of the specular light (EX3, design
``sources/explore_EX3_lenses_2026-11-29_design.md`` §3.5 (ii), §4.1): the total integrated scatter (TIS) of a
smooth, Gaussian randomly rough surface in reflection and in transmission.

**Reflection** (Harvey, Schröder, Choi & Duparré, «Total integrated scatter from surfaces with arbitrary roughness,
correlation widths, and incident angles», Opt. Eng. 51(1), 013402 (2012), CREOL publication 5412, eqs. (5) and
(6), read in the text):

    TIS = 1 - exp[-(4 pi cos(theta_i) sigma_rel / lam)^2]  ~  (4 pi cos(theta_i) sigma_rel / lam)^2,

sigma_rel the «relevant» rms roughness: the part of the surface's power spectral density in the band of spatial
frequencies that scatter into propagating directions (the paper's point: the TIS is ambiguous without that band).

**Transmission.** The specular (coherent) share of the light that a Gaussian randomly rough interface between media
of indices n_0 (incidence) and n_1 transmits is exp(-sigma^2 Lambda^2), with the perpendicular momentum transfer
Lambda = alpha_1(k) - alpha_0(k), alpha_m = (2 pi / lam) n_m cos(theta_m) (Simonsen, Larsen, Andreassen,
Ommundsen & Nord-Varhaug, «Haze of surface random systems: An approximate analytic approach», Phys. Rev. A 79,
063813 (2009), arXiv:0904.3753, eqs. (7), (19c), (20), and the coherent approximation (18a) of the haze; in
reflection the same eqs. give Lambda = 2 alpha_0 and Harvey's (4 pi cos theta_i sigma / lam)^2). So

    TIS_t = 1 - exp{-[2 pi sigma (n_1 cos(theta_t) - n_0 cos(theta_i)) / lam]^2}  ~  [2 pi (n - 1) sigma / lam]^2

at normal incidence from air (the design derived it from the phase screen 2 pi (n - 1) h / lam; the published
phase-perturbation result is the same; the tests check the reduction). Both are phase-perturbation (or Kirchhoff)
results for sigma << lam: the share scattered out of the specular beam, not its angular distribution (which needs
the power spectral density), and with the band of sigma as Harvey et al. stress.

For an uncoated N-BK7 lens surface with sigma = 2 nm at 550 nm, TIS_t = 1.4e-4 per surface (the design's value): a
stated, illustrative number — the school lens's sigma and its band are not known.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Scatter from the micro-roughness of polished surfaces (total integrated scatter)"),
    "statement": T("The share of the light that a smooth, randomly rough surface scatters out of the specular "
                   "beam: in reflection 1 − exp[−(4π cos θ σ/λ)²] (Harvey et al.), in transmission "
                   "1 − exp(−[2πσ(n₁ cos θ_t − n₀ cos θ_i)/λ]²) (Simonsen et al.), ≈ [2π(n − 1)σ/λ]² at normal "
                   "incidence."),
    "validity": T("σ ≪ λ, Gaussian height statistics; σ is the roughness in the band of spatial frequencies that "
                  "scatter into propagating directions; the total scattered share only (its angular distribution "
                  "needs the surface's power spectral density); a lens's σ is an assumption where it is not "
                  "measured"),
    "basis": ["Harvey, Schröder, Choi & Duparré, Opt. Eng. 51(1), 013402 (2012), eqs. (5), (6)",
              "Simonsen, Larsen, Andreassen, Ommundsen & Nord-Varhaug, Phys. Rev. A 79, 063813 (2009), "
              "arXiv:0904.3753, eqs. (7), (18a), (19c), (20)"],
    "conflicts": [T("rigorous scattering by rough surfaces (beyond the smooth-surface limit) and the surface's real "
                    "power spectral density: the share depends on the band of σ, and for σ near λ the formulas "
                    "fail")],
}


def tis_reflect(sigma_nm, lam_nm, theta_rad=0.0):
    """The total integrated scatter in reflection: 1 - exp[-(4 pi cos(theta) sigma / lam)^2] (Harvey et al. eq. (5))."""
    x = 4.0 * math.pi * np.cos(theta_rad) * np.asarray(sigma_nm, float) / np.asarray(lam_nm, float)
    return -np.expm1(-x * x)


def tis_transmit(sigma_nm, n, lam_nm, theta_rad=0.0, n0: float = 1.0):
    """The total integrated scatter in transmission from the medium n0 into n at the incidence theta:
    1 - exp{-[2 pi sigma (n cos(theta_t) - n0 cos(theta)) / lam]^2} (Simonsen et al.; module docstring)."""
    n = np.asarray(n, float)
    s = n0 * np.sin(theta_rad) / n
    if np.any(np.abs(s) >= 1):
        raise ValueError("no transmitted wave (total internal reflection)")
    ct = np.sqrt(1.0 - s * s)
    x = 2.0 * math.pi * np.asarray(sigma_nm, float) * (n * ct - n0 * np.cos(theta_rad)) / np.asarray(lam_nm, float)
    return -np.expm1(-x * x)
