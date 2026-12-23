# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Independent check of S37's colours and filters (review 2026-12-23, AB4-S37): the CIE 1931 2° colour-matching
functions as the CIE tabulates them (``CIE_xyz_1931_2deg.csv``, 1 nm, CIE's datasets page; not the engine's
Wyman-Sloan-Shirley fit), Planck's law written here, and the engine's DATA only (``core.data_optics``: the ColorChecker
patches, SCHOTT's filter transmittances at 2 mm and SCHOTT's printed chromaticities). Prints the white paper's
chromaticity in both lights, the brightness table, the filters' luminous transmittance, and each filter's
chromaticity under a 2856 K black body against SCHOTT's printed illuminant-A values; beside each the world's value
by ``tools.colour`` (the engine's fit) for comparison.

Usage: python3 indep_colour.py --cmf CIE_xyz_1931_2deg.csv [--out FILE]   (in the lfphys-viz image, PYTHONPATH as the
repository's tests)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np


def planck(lam_nm, T):
    h, c, k = 6.62607015e-34, 299792458.0, 1.380649e-23
    l = np.asarray(lam_nm, float) * 1e-9
    return 1.0 / (l ** 5 * (np.exp(h * c / (l * k * T)) - 1.0))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cmf", required=True, help="the CIE's CIE_xyz_1931_2deg.csv")
    ap.add_argument("--out", help="write the report here as well")
    a = ap.parse_args(argv)
    from lfphys.core import data_optics as DO  # noqa: PLC0415 (data only)
    from lfphys.tools import colour  # noqa: PLC0415 (the engine's fit, for the comparison column)
    t = np.loadtxt(a.cmf, delimiter=",")
    cie = {int(r[0]): r[1:] for r in t}

    def cmf(lam):
        return np.array([cie[int(round(x))] for x in lam])

    def xyz(lam, spec, fit=False):
        if fit:
            return colour.spectrum_xyz(lam, spec)
        return (cmf(lam) * np.asarray(spec)[:, None]).sum(axis=0)

    lam = np.arange(400.0, 701.0, 1.0)
    papers = {"white": "white 9.5", "red": "red", "green": "green", "blue": "blue"}
    filters = {"none": None, "red": "RG610", "green": "VG9", "blue": "BG25", "yellow": "GG495"}
    lights = {"lamp": 2856.0, "sun": 5772.0}
    o = []
    for L, T in lights.items():
        S = planck(lam, T)
        rho_w = np.asarray(DO.chart_reflectance(papers["white"], lam), float)
        for fit in (False, True):
            ref = xyz(lam, S * rho_w, fit)
            tag = "engine fit" if fit else "CIE table "
            o.append(f"== {L} ({T:g} K), {tag}: white paper x {ref[0] / ref.sum():.4f} y {ref[1] / ref.sum():.4f}")
            for p, pn in papers.items():
                row = []
                for f, fn in filters.items():
                    tau = np.ones_like(lam) if fn is None else np.asarray(DO.filter_transmittance(fn, lam, 2.0), float)
                    rho = np.asarray(DO.chart_reflectance(pn, lam), float)
                    v = xyz(lam, S * rho * tau, fit)
                    row.append(f"{100 * v[1] / ref[1]:6.2f}")
                o.append(f"   {p:6s} " + " ".join(row))
            for f, fn in filters.items():
                if fn is None:
                    continue
                tau = np.asarray(DO.filter_transmittance(fn, lam, 2.0), float)
                o.append(f"   filter {f}: passes {100 * xyz(lam, S * tau, fit)[1] / xyz(lam, S, fit)[1]:.2f} % of the "
                         f"light's luminance")
    o.append("== the filters at 2 mm under a 2856 K black body, 380-780 nm, against SCHOTT's printed illuminant-A values")
    lam2 = np.arange(380.0, 781.0, 1.0)
    S = planck(lam2, 2856.0)
    for f, fn in filters.items():
        if fn is None:
            continue
        tau = np.asarray(DO.filter_transmittance(fn, lam2, 2.0), float)
        g = DO.filter_glass(fn)
        j = list(g["colour_mm"]).index(2.0)
        xs, ys = float(g["colour"]["A"]["x"][j]), float(g["colour"]["A"]["y"][j])
        for fit in (False, True):
            v = xyz(lam2, S * tau, fit)
            x, y = v[0] / v.sum(), v[1] / v.sum()
            o.append(f"   {fn:6s} {'fit  ' if fit else 'table'} x {x:.4f} y {y:.4f}  SCHOTT {xs} {ys}  dx {x - xs:+.4f} "
                     f"dy {y - ys:+.4f}")
    text = "\n".join(o)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
