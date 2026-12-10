# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-W: the fit of ISOTAN's curve 1 used by lfphys.core.data_alloys. Digitises both graphs of the data sheet's
page 4 (ew_isotan_digitise.py), takes Graph 1's points every 10 °C from −40 to +120 °C and Graph 2's above +120 °C, and
fits ΔR/R20 (%) = Σ c_k u^k, u = (t − 20 °C)/100 K, k = 1…n without a constant; prints the residuals per degree.

The degree-5 coefficients are core.data_alloys.ISOTAN_CURVE_COEF; output ew_isotan_fit.txt. The input: Isabellenhütte, ISOTAN data sheet (issue 04-October-2022), https://www.isabellenhuette.com/hubfs/Files/Data-sheets/LE/Resistor/ISOTAN.pdf, sha256 cd514615eb9817b8… (checked; the sheet is Isabellenhütte's and is not in the repository).
Usage (Docker or any Python with numpy; the PDF outside the repository): python -I ew_isotan_fit.py <ISOTAN.pdf>"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ew_isotan_digitise import main as digitise  # noqa: E402


def points(pdf):
    r = digitise(pdf)
    T1, d1, *_ = r["graph1"]
    T2, d2, *_ = r["graph2"]
    s1, s2 = np.argsort(T1), np.argsort(T2)
    g1 = np.array([(t, np.interp(t, T1[s1], d1[s1])) for t in range(-40, 121, 10)])
    g2 = np.array([(t, np.interp(t, T2[s2], d2[s2])) for t in range(130, 301, 10)])
    return np.round(np.vstack([g1, g2]), 4)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf")
    a = ap.parse_args()
    P = points(a.pdf)
    u = (P[:, 0] - 20) / 100
    for n in (3, 4, 5, 6):
        A = np.vstack([u ** k for k in range(1, n + 1)]).T
        c, *_ = np.linalg.lstsq(A, P[:, 1], rcond=None)
        r = P[:, 1] - A @ c
        f = lambda t: sum(c[k - 1] * ((t - 20) / 100) ** k for k in range(1, n + 1))  # noqa: E731
        print(f"degree {n}: c = {[float(f'{x:.6g}') for x in c]}; residual r.m.s. {np.sqrt(np.mean(r ** 2)):.4f} %, "
              f"max {np.max(np.abs(r)):.4f} % at {P[np.argmax(np.abs(r)), 0]:g} °C; mean TCR +20…+60 °C "
              f"{(f(60) - f(20)) / 40 * 1e4:.2f} ppm/K")
