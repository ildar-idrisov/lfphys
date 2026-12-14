# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): the largest difference of two runs' screen patterns (r01_tdab.py JSON), in
units of the pattern's peak, on the common window near the axis (and on the whole screen when both runs kept it):
the gauge check on the double slit (the same switch with and without a single-valued time-dependent gauge term) and
the grid/step comparisons (patterns of different grids compared by linear interpolation onto the coarser grid's x).

Usage (Docker): python -I r01_compare.py a.json b.json [c.json d.json ...]   (pairs)
"""
import argparse
import json

import numpy as np


def cmp(a, b):
    A, B = json.load(open(a)), json.load(open(b))
    out = []
    for kx, kp in (("x", "P_near"), ("x_all", "P_all")):
        if kx not in A or kx not in B:
            continue
        xa, pa, xb, pb = (np.array(A[kx]), np.array(A[kp]), np.array(B[kx]), np.array(B[kp]))
        lo, hi = max(xa.min(), xb.min()), min(xa.max(), xb.max())
        if len(xa) <= len(xb):
            m = (xa >= lo) & (xa <= hi)
            d = np.max(np.abs(pa[m] - np.interp(xa[m], xb, pb))) / pa[m].max()
        else:
            m = (xb >= lo) & (xb <= hi)
            d = np.max(np.abs(pb[m] - np.interp(xb[m], xa, pa))) / pb[m].max()
        out.append(f"{kp}: {d:.3e}")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    a = p.parse_args()
    for f1, f2 in zip(a.files[0::2], a.files[1::2]):
        print(f"{f1} vs {f2}: " + "; ".join(cmp(f1, f2)))


if __name__ == "__main__":
    main()
