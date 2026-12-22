# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-GR (AB4-b, E-GR): Granet's lamellar grating (Demesy et al., ch. 5, Table 5.1: d = h = lambda = 1 um, fill
1/2, 30 deg, eps = -44.9757 + 2.9524i; published "R0" 0.7342789 in the column headed TE, 0.8484781 headed TM) by
``core.optics.gratings``: every reflected order and the absorbed fraction in s and p light at up to 801 orders, and the
same grating at -30 deg. At 30 deg and d = lambda the mounting is Littrow's (k_x of order -1 = -k_x of order 0).
Output: out/granet_orders.txt."""

import argparse
import math
import os

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out",
                                                  "granet_orders.txt"))
    a = ap.parse_args()
    from lfphys.core.optics import gratings as G
    n = np.sqrt(-44.9757 + 2.9524j)
    L = [f"n = {n:.6f}"]
    for pol in "sp":
        for M in (120, 200, 300, 400):
            for th in (30.0, -30.0):
                r = G.solve(G.lamellar(1.0, 0.5, n, 1.0), 1.0, 1.0, 1.0, n, math.radians(th), pol, M)
                L.append(f"{pol} N={2*M+1:4d} theta {th:+.0f}: R0 {G.order(r, 0, 'R'):.7f}  R-1 {G.order(r, -1, 'R'):.7f}"
                         f"  R+1 {G.order(r, 1, 'R'):.7f}  absorbed {r['A'] + r['sum_T']:.7f}")
                print(L[-1], flush=True)
    L.append("published (Demesy et al. Table 5.1, after Granet 1999): 0.7342789 (column TE), 0.8484781 (column TM)")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
