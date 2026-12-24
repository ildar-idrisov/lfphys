# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Dry friction coefficients of the school bench's surfaces (AB4 design §4.1 «Data», §4.3; step E-RIG, processed after
review R-RIG): wood on wood and wood on felt, as the sources print them, with the band of the values read.

Every number is transcribed from a downloaded text (sha256 prefix in the comment; the quotations and the licences in
``lfphys/sources/rigid_2026-12-23.md`` §1). Friction coefficients are not constants of a material: they spread with the
surfaces' finish, moisture, the grain's direction and wear. This module holds only read values: each pair's nominal
(mu_s, mu_k) is one source's declared measurement, and its band is the spread of every value read for that pair. What
no source gives (a band for a pair measured once) is a bench's assumption and lives with the bench's other assumptions
(``theories.models.instruments_mechanical.ASSUMED_FRICTION``), not here.

* **The nominal pairs: one measurement of both surfaces.** The Physics Hypertextbook (G. Elert), table «Coefficients of
  friction for selected interfaces», the rows «0.29 | 0.22 | wood - felt» and «0.28 | 0.17 | wood - wood», each cell
  titled «average value measured by spx-02, October 2003» (the page's HTML, sha256 28ebc1522f2788af…): the only source
  found that measured wood on wood and wood on felt on one bench, so the only one that orders the two surfaces (felt
  the rougher: mu_s 0.29 > 0.28, mu_k 0.22 > 0.17). It prints no method, no number of trials, no spread and no kind of
  wood or felt: a declared value of one bench, weak (``lfphys/sources/rigid_2026-12-23.md`` §1).
* **Wood on wood, the band of read values.** The Smithsonian Physical Tables (5th revised ed., 1910; public domain),
  Table 106 «FRICTION», «quoted from Rankine's "Applied Mechanics." It was compiled by Rankine from the results of
  General Morin and other authorities»: «Wood on wood, dry . . . .25–.50» (one coefficient f, static and kinetic not
  told apart), «" " " soapy . . .20»; the Engineering ToolBox, oak on oak «0.62 | 0.48» (parallel grain) and «0.54 |
  0.32» (cross grain), «Clean Wood | Clean and Dry | 0.25 - 0.5» (static); HyperPhysics (Nave), a teacher's report:
  «Typical results for the woods I have used are 0.4 for the static coefficient and 0.3 for the kinetic coefficient.»;
  and the class's 0.28 / 0.17 above. The band: mu_s 0.25–0.62, mu_k 0.17–0.48 (the nominal class values lie at its low
  end). FIPI's exam kits (2015, 2026) set their wooden block on the guide at «0,2» (a kit's value, a varnished guide).
* **Wood on felt.** No handbook found prints it (Kaye & Laby's friction page could not be obtained; the CRC and
  Machinery's handbooks are not open); the class's 0.29 / 0.22 is the only value read, so its band of read values is
  that single point. PASCO's friction block ME-9807 is the school block with felt: «The wooden Friction Block has felt
  on two sides» (it prints no coefficient).
"""

from __future__ import annotations

from lfphys.codes import coded
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "data",
    "title": T("Dry friction of wood on wood and on felt (with sources)"),
    "statement": T("Coulomb friction coefficients of the school bench's surfaces as their sources print them: the "
                   "nominal pairs from the one measurement found of both surfaces on one bench (wood on felt "
                   "0.29/0.22, wood on wood 0.28/0.17; a class's averages in The Physics Hypertextbook); the band of "
                   "every value read for wood on wood (0.25–0.62 static, 0.17–0.48 kinetic: Rankine after Morin in the "
                   "Smithsonian Physical Tables 1910, oak on oak 0.62/0.48 and 0.54/0.32, a classroom's 0.4/0.3); "
                   "FIPI's kit values."),
    "validity": T("declared values of particular benches with their sources: the coefficients spread with the finish, "
                  "moisture, grain and wear, so a bench's surfaces may lie anywhere in the band of read values or "
                  "beyond it; the nominal pairs and the order of wood and felt rest on one class measurement without "
                  "a stated method or spread; wood on felt was read once, so its band of read values is a single "
                  "point (a world states its own band)"),
    "basis": ["G. Elert, The Physics Hypertextbook, Friction (2026), the table's rows «wood – felt» and «wood – wood» "
              "(«average value measured by spx-02, October 2003»)",
              "Smithsonian Physical Tables, 5th revised ed. (F. E. Fowle, Smithsonian Miscellaneous Collections 58, "
              "1910), Table 106 «Friction» (after Rankine, Applied Mechanics, and Morin)",
              "The Engineering ToolBox, Friction and Friction Coefficients for some Common Materials (2026)",
              "C. R. Nave, HyperPhysics, Friction (Georgia State University, 2026)",
              T("FIPI, OGE in physics: methodological recommendations 2015 and materials 2026 (the kits' friction "
                "coefficients)")],
    "conflicts": [],
}

#: pair: (mu_s, mu_k) nominal (one source's measurement), the bands (lo, hi) of every value read, and what was read
FRICTION = {
    "wood_wood": {"mu_s": 0.28, "mu_k": 0.17, "mu_s_band": (0.25, 0.62), "mu_k_band": (0.17, 0.48),
                  # nominal: Physics Hypertextbook (28ebc1522f2788af…): «0.28 | 0.17 | wood - wood», «average value
                  # measured by spx-02, October 2003»; the band: Smithsonian 1910 Table 106 (sha256 857d5569df13dbd4…,
                  # page image p. 124 read): .25–.50, one f; Engineering ToolBox (bf94898bf379d452…): oak 0.62 / 0.48
                  # and 0.54 / 0.32, clean wood 0.25 - 0.5; HyperPhysics (607fb7ca554ff70f…): 0.4 / 0.3; Elert
                  # 0.28 / 0.17
                  "morin": (0.25, 0.50), "soapy": 0.20, "measurements": 1},
    "wood_felt": {"mu_s": 0.29, "mu_k": 0.22, "mu_s_band": (0.29, 0.29), "mu_k_band": (0.22, 0.22),
                  # Physics Hypertextbook (28ebc1522f2788af…): «0.29 | 0.22 | wood - felt», «average value measured by
                  # spx-02, October 2003»: the only value read (a band of read values of one point)
                  "measurements": 1},
}
#: FIPI's exam kits: the wooden block on the guide «A» and on the strip «B» (2026, sha256 3fd53d5827125435…; the 2015
#: recommendations: the block's coefficient on the guide «приблизительно 0,2»), one coefficient each (the kit's value)
FIPI_KIT = {"guide_a": 0.2, "strip_b": 0.6}

_WHICH = ("nominal", "low", "high")


def pair(name: str, which: str = "nominal"):
    """(mu_s, mu_k) of a pair of surfaces (``FRICTION``'s keys): ``which`` "nominal", "low" or "high" (the ends of the
    band of read values). An unknown pair or ``which`` is refused (``rigid.bad_input``)."""
    if name not in FRICTION or which not in _WHICH:
        raise coded(ValueError(T("unknown friction pair {name} or band end {which} (pairs: {pairs}; ends: {ends})",
                                 name=str(name), which=str(which), pairs=sorted(FRICTION), ends=list(_WHICH))),
                    "rigid.bad_input")
    d = FRICTION[name]
    if which == "nominal":
        return d["mu_s"], d["mu_k"]
    i = 0 if which == "low" else 1
    return d["mu_s_band"][i], d["mu_k_band"][i]
