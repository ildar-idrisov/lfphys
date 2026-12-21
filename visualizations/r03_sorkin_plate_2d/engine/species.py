# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Real species (RB1 design §3.8 item 8): each experiment's plate in its own wavelengths, and the literature's thin-slit
numbers *as literature* — the world computes no real-species κ (a real plate is out of reach: ≥ 4 CPU-years per κ for
Bach et al.'s electrons; κ is not a power law in a/λ over the computed range, design §3.3 A).

The plates (a, d, w in λ) are D-R03's table (``lfphys/sources/explore_RB1_2026-12-14/species_floor.py``, sources there,
each value's status in its label); the thin-slit estimate is Sinha, Vijay & Sinha's bound |κ| ≲ 0.03 λ^{3/2} /
(d^{1/2} a) (Sci. Rep. 5, 10304 (2015); Eq. (16) as numbered in arXiv:1412.2198, where it was read; derived «in the
regime kw ≫ 1, d ≫ w», w their slit width, our a; «In all examples we have numerically verified that this is a strict
upper bound»; for thin slits in the Fraunhofer regime), a closed form evaluated here; the quoted values are the
papers'. Its regime is not this world's: «Slit width» compares at k a = 2π a/λ_E = 2.6–14 (review R-W3, W3-10)."""

from __future__ import annotations

import math

from lfphys.i18n import T

THIN_COEFF = 0.03  # Sinha, Vijay & Sinha 2015, Eq. (16) of arXiv:1412.2198


def thin_slit(a_lam: float, d_lam: float) -> float:
    """Sinha, Vijay & Sinha's thin-slit bound 0.03 λ^{3/2} / (d^{1/2} a), lengths in λ."""
    return THIN_COEFF / (math.sqrt(d_lam) * a_lam)


#: (id, label, a/λ, d/λ, w/λ or None, literature: [(text, value or None)]) — D-R03's table (species_floor.txt)
SPECIES = [
    ("bach", T("electrons 600 eV, Bach et al. 2013 (a = 62 nm, d = 272 nm, w = 100 nm)"), 1.24e3, 5.44e3, 2.0e3,
     [(T("Sawant et al. 2014 (Fig. 3b): a thin-slit path-integral κ of about 10⁻⁸ for this geometry"), 1e-8),
      (T("de Brito et al. 2021 quote it as about 10⁻⁹"), 1e-9)]),
    ("he", T("metastable helium, Barnea, Cheshnovsky & Even 2018 (an experimental bound, the plate's λ not found)"),
     None, None, None,
     [(T("measured |κ| ≤ 2.9×10⁻⁵ (the tightest matter-wave bound; abstract only)"), 2.9e-5)]),
    ("neutron", T("neutrons 1.845 nm, Zeilinger et al. 1988 (a wire as a stand-in for w)"), 1.2e4, 6.85e4, 5.64e4, []),
    ("c60", T("C₆₀ 4.6 pm, Nairz, Arndt & Zeilinger 2003"), 1.2e4, 2.17e4, 4.35e4, []),
    ("pch2", T("phthalocyanine 3.5 pm, Cotter et al. 2017"), 2.29e4, 2.86e4, 7.14e3, []),
    ("photon", T("photons 810 nm, Sinha et al. 2010 (thickness not stated)"), 37.0, 123.0, None,
     [(T("De Raedt, Michielsen & Hess 2012: an exact-wave-equation κ(θ = 0) = 4×10⁻⁵ for an idealised device"),
       4e-5)]),
]


def table() -> list[dict]:
    """The species' rows: their plates' ratios and the thin-slit bound at their real size (literature's formula)."""
    out = []
    for sid, label, a, d, w, lit in SPECIES:
        row = {"id": sid, "label": label, "a": a, "d": d, "w": w,
               "d_a": None if a is None else d / a, "w_a": None if (a is None or w is None) else w / a,
               "thin": None if a is None else thin_slit(a, d),
               "lit": [{"text": t, "value": v} for t, v in lit]}
        out.append(row)
    return out
