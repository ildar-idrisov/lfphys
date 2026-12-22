# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: every line kept in ``lfphys.core.data_optics.LAMP_LINES`` (wavelengths from NIST's Handbook, SRD
108; each resolved component) against the observed air wavelengths of NIST's Atomic Spectra Database (SRD 78; the
tab-delimited outputs of the queries, kept outside the repository): the difference to the nearest ASD observed line
and whether it is within 1.5 pm. Only the differences are written (the response to review R-AB4b-DATA, S2: the ASD's
own wavelengths are SRD and are not reproduced); the He-Ne laser's line against the ASD's neon lines likewise.

Usage: python -P lines_vs_asd.py <nist dir>   (lfphys importable)
"""
import argparse
import os
import sys

FILES = {"Hg": "asd_HgI.tsv", "Na": "asd_NaI.tsv", "He": "asd_HeI.tsv", "H": "asd_HI.tsv"}
TOL_PM = 1.5


def asd(path):
    out = []
    for i, line in enumerate(open(path)):
        p = [v.strip('"') for v in line.rstrip("\n").split("\t")]
        if i == 0 or not p[0]:
            continue
        try:
            out.append(float(p[0].rstrip("+?*")))
        except ValueError:
            pass
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("nist")
    a = ap.parse_args(argv)
    from lfphys.core import data_optics as D
    worst, n, n_ok = 0.0, 0, 0

    def one(label, lam, obs, main=True):
        nonlocal worst, n, n_ok
        d = lam - min(obs, key=lambda v: abs(v - lam))
        ok = abs(d) * 1000 <= TOL_PM + 1e-9
        if main:
            n, n_ok = n + 1, n_ok + ok
            worst = max(worst, abs(d))
        state = ("ok" if ok else "OVER") if main else "(another component of a resolved structure)"
        print(f"{label:28s} diff to the nearest ASD observed line {d * 1000:+7.2f} pm  {state}")

    for el, f in FILES.items():
        obs = asd(os.path.join(a.nist, f))
        for ln in D.lamp_lines(el, 350.0, 800.0):
            for c in ln["components"]:
                one(f"{el:2s} {ln['text']:>10s} {c:10.5f} nm", c, obs, main=c == ln["lambda_nm"])
    one("He-Ne (Ne I) " + D.LASERS["he_ne"]["lambda_text"], D.LASERS["he_ne"]["lambda_nm"],
        asd(os.path.join(a.nist, "asd_NeI.tsv")))
    print(f"lines (their main components): {n_ok} of {n} within {TOL_PM} pm, largest difference {worst * 1000:.2f} pm; "
          f"the other components of He's and H's resolved structures against the ASD's observed lines, which list "
          f"some structures blended, differ by up to their spread")

if __name__ == "__main__":
    sys.exit(main())
