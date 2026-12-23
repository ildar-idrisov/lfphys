# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review AB4-S37 (2026-12-23): the numbers of the README that the world's own code gives without a build —
the slit's distance before the lens (S2), the vertical magnification, the incidence of the minimum, the goniometer's
0.05° in n (N3), the violet's own minimum beyond the green's (N4), N-SF66's g and h lines over the table (E1), the
diffraction kernel's width and the line-spread table against the 1-D MTF of a round pupil (S4), the sodium doublet's
widest resolving slit at D2:D1 = 2:1 and 1:1 (S3), the luminous share at the minimum weighted by the light (S5).

Run in the lfphys-viz image with the repository's PYTHONPATH (CPU): python3 s37_numbers.py --out numbers.json
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np

from s37_dispersion.engine import prism_bench as PB
from s37_dispersion.engine import worlds as W


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip-slow", action="store_true", help="skip the sodium band and the luminous shares")
    a = ap.parse_args(argv)
    out = {}
    for g in PB.GLASSES:
        b = PB.build({"glass": g, "slit_mm": 0.5})
        nd = b["n_d"]
        dmin = PB.min_deviation_closed(nd)
        dn = math.cos(math.radians((PB.PRISM_A + dmin) / 2)) / (2 * math.sin(math.radians(PB.PRISM_A / 2))) * math.radians(0.05)
        row = {"i_min": b["i_min"], "slit_before_lens": b["z_lens"] - b["z_slit"], "m_v": PB.image_height(b),
               "dn_per_0.05deg": dn}
        n405, n546 = float(PB.glass_n(g, 404.6563)), float(PB.glass_n(g, 546.0735))
        if n405 * 0.5 < 1:
            row["violet_min_beyond_green"] = PB.min_dev_incidence(n405) - PB.min_dev_incidence(n546)
        out[g] = row
    # E1: N-SF66's h and g lines over the table's angles
    fates = {}
    for inc in W.INCIDENCES:
        b = PB.build({"glass": "schott_n_sf66", "incidence": inc})
        fates[inc] = {k: PB.chief(b, W.LINES[k])["fate"] for k in ("405", "436")}
        if fates[inc]["436"] == "missed":
            c = PB.chief(b, W.LINES["436"])
            fates[inc]["436_dev"] = None if c["dev"] is None else c["dev"]
    out["sf66_fates"] = fates
    # S4: the kernel
    v, L, inside = PB._lsf_table()
    half = v[np.argmin(np.abs(L - L[0] / 2))]
    out["lsf"] = {"inside_v120": inside, "fwhm_v": 2 * half}
    mtf = {}
    for f in (0.05, 0.1, 0.2, 0.3):
        num = 2 * float(np.trapezoid(L * np.cos(2 * math.pi * f * v), v)) / inside
        s = math.pi * f
        mtf[f] = {"lsf_ft": num, "chiasm": (2 / math.pi) * (math.acos(s) - s * math.sqrt(1 - s * s))}
    out["lsf"]["mtf"] = mtf
    for g in ("schott_n_bk7", "schott_n_sf11"):
        b = PB.build({"glass": g, "slit_mm": 0.1})
        na, tc = PB._cone(b, 578.0)
        out[g]["na_578"] = na
        out[g]["lsf_fwhm_mm"] = 2 * half * 578e-6 / (2 * math.pi * na * tc)
    if not a.skip_slow:
        band = {}
        for ratio in (2.0, 1.0):
            PB.NA_D2_D1 = ratio
            for g in ("schott_n_sf11", "schott_n_sf66"):
                rows = []
                for w in W.SLITS:
                    b = PB.build({"glass": g, "slit_mm": w, "light": "na"})
                    sp = PB.spectrum(b, "na", m_v=PB.image_height(PB.build({"glass": g})))
                    sim = W.PrismWorld.__new__(W.PrismWorld)
                    sim.light = "na"
                    sep, dip = sim._pair(sp)
                    rows.append((w, sep, dip))
                band[f"{g} {ratio:g}:1"] = rows
        PB.NA_D2_D1 = 2.0
        out["na_band"] = band
        lum = {}
        for g in PB.GLASSES:
            b = PB.build({"glass": g, "slit_mm": 0.5})
            for light in ("lamp", "hg"):
                sp = PB.spectrum(b, light)
                lum[f"{g} {light}"] = W.PrismWorld._luminous_share(sp)
        out["light_at_min"] = lum
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=float)
    print(json.dumps({k: out[k] for k in PB.GLASSES}, indent=1, default=float))


if __name__ == "__main__":
    main()
