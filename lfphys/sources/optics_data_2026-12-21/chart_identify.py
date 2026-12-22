# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: identify the 24 colours of the classic ColorChecker among the 140 patches of the ColorChecker SG
measured by Liu et al. (Zenodo 10.5281/zenodo.5730472, CC BY 4.0; numbered 1-140 without a layout): each SG patch of
the block rows 2-5, columns E-J (numbers 14 (r - 1) + c, row-major) against BabelColor's average spectra of 30
classic charts (CC_Avg30_spectrum_CGATS.txt, read here for the identification only; its numbers are not copied
anywhere), RMS over 400-700 nm, and the nearest classic spectrum for every SG patch of the block.

Usage: python -I chart_identify.py <sg140.tsv> <CC_Avg30_spectrum_CGATS.txt>
"""
import argparse
import sys

import numpy as np

# BabelColor's SAMPLE_ID order is column-wise over the classic chart (A1 dark skin, A2 orange, A3 blue, A4 white, ...)
CLASSIC = [["dark skin", "light skin", "blue sky", "foliage", "blue flower", "bluish green"],
           ["orange", "purplish blue", "moderate red", "purple", "yellow green", "orange yellow"],
           ["blue", "green", "red", "yellow", "magenta", "cyan"],
           ["white 9.5", "neutral 8", "neutral 6.5", "neutral 5", "neutral 3.5", "black 2"]]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sg")
    ap.add_argument("cc")
    a = ap.parse_args(argv)
    rows = [line.rstrip("\n").split("\t") for line in open(a.sg)]
    sg = {int(float(r[0])): np.array([float(v) for v in r[1:32]]) for r in rows[1:141]}
    cc = {}
    for line in open(a.cc):
        p = line.split("\t")
        if len(p) > 30 and p[0].isdigit():
            k = int(p[0]) - 1  # column-wise: A1 A2 A3 A4 B1 ...
            col, row = divmod(k, 4)
            cc[CLASSIC[row][col]] = np.array([float(v) for v in p[2:38]])[2:33]  # 400-700 nm of 380-730
    worst = 0.0
    for r in range(4):
        for c in range(6):
            num = 14 * (r + 1) + 5 + c  # SG row r+2, column E+c: 14 (row - 1) + column index (E = 5)
            name = CLASSIC[r][c]
            d = {k: float(np.sqrt(np.mean((sg[num] - v) ** 2))) for k, v in cc.items()}
            best = min(d, key=d.get)
            worst = max(worst, d[name])
            print(f"SG {num:3d}  {name:14s} RMS {d[name]:.4f}  nearest {best:14s} {d[best]:.4f}"
                  f"{'' if best == name else '  <-- differs'}")
    print(f"largest RMS of a patch from its classic colour: {worst:.4f}")


if __name__ == "__main__":
    sys.exit(main())
