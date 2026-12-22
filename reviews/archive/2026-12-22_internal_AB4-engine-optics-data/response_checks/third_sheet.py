# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-DATA (S5): a third sheet at 45° between two crossed ones, T = s³ − d²√(k₁k₂) (s = (k₁ +
k₂)/2, d = (k₁ − k₂)/2; unpolarised light, three identical sheets), with the real sheet's k₁, k₂ at 632.8 nm (the
module) against the design's estimate (0.76, 0.0012): the two terms, and the change split into k₁'s and k₂'s parts
(each changed alone, from either end).

Usage: python third_sheet.py
"""
import argparse
import math

from lfphys.core import data_optics as D


def T(k1, k2):
    s, d = (k1 + k2) / 2, (k1 - k2) / 2
    return s ** 3, d * d * math.sqrt(k1 * k2), s ** 3 - d * d * math.sqrt(k1 * k2)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    real = D.polariser_principal("knight_hn38r", 632.8)
    design = (0.76, 0.0012)
    for name, (k1, k2) in (("real sheet", real), ("design", design), ("design k1, real k2", (design[0], real[1])),
                           ("real k1, design k2", (real[0], design[1]))):
        s3, t2, t = T(k1, k2)
        print(f"{name:20s} k1 {k1:.4f} k2 {k2:.3e}: s^3 {100 * s3:.3f} %, d^2 sqrt(k1 k2) {100 * t2:.3f} %, "
              f"T {100 * t:.3f} %  (k2 term {100 * t2 / t:.1f} % of T)")
    tr, td = T(*real)[2], T(*design)[2]
    print(f"change design -> real: {100 * (tr - td):+.3f} points")
    print(f"  k2 alone (from the design): {100 * (T(design[0], real[1])[2] - td):+.3f}; "
          f"k1 alone (from the design): {100 * (T(real[0], design[1])[2] - td):+.3f}")
    print(f"  k2 alone (from the real sheet back): {100 * (tr - T(real[0], design[1])[2]):+.3f}; "
          f"k1 alone (from the real sheet back): {100 * (tr - T(design[0], real[1])[2]):+.3f}")


if __name__ == "__main__":
    main()
