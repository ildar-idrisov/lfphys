# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-GR (AB4-b, E-GR): is the [weakens] "a metal relief sliced into layers does not converge in p light" the
staircase, a bug, or the truncation? Maystre & Popov's aluminium sinusoid (ch. 4, Table 4.4: d 400 nm, h 100 nm, 10 deg,
300 nm, n 4.2 + 21.5i; rho_-1 TM 0.4320, the sum 0.9518) by ``core.optics.gratings`` over a grid of slices and orders
far beyond the builder's N <= 121, with the 1/N extrapolation of the two largest N for each slicing. (The engine's
staircase equals an independent ETM solver to 1e-12 at N <= 301: out/indep_rcwa.txt, case B.)
Output: out/al_sinusoid_p.txt."""

import argparse
import os
import time

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--slices", type=int, nargs="+", default=[10, 20, 40, 80])
    ap.add_argument("--M", type=int, nargs="+", default=[100, 200, 300, 400, 500], help="window -M..M")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out",
                                                  "al_sinusoid_p.txt"))
    a = ap.parse_args()
    from lfphys.core.optics import gratings as G
    nal = 4.2 + 21.5j
    L = ["slices  N  rho_-1  sum_rho  seconds  (published TM 0.4320 0.9518)"]
    print(L[0], flush=True)
    for sl in a.slices:
        lay = G.sinusoidal(0.1, nal, 1.0, sl)
        got = []
        for M in a.M:
            t0 = time.time()
            r = G.solve(lay, 0.4, 0.3, 1.0, nal, 10 * np.pi / 180, "p", M)
            got.append((2 * M + 1, G.order(r, -1, "R"), r["sum_R"]))
            L.append(f"{sl:4d} {2*M+1:5d} {got[-1][1]:.5f} {got[-1][2]:.5f} {time.time()-t0:7.1f}")
            print(L[-1], flush=True)
        (n1, a1, s1), (n2, a2, s2) = got[-2], got[-1]
        ex = lambda v1, v2: (v2 * n2 - v1 * n1) / (n2 - n1)  # v = v_inf + c / N
        L.append(f"{sl:4d}   1/N extrapolation from N = {n1}, {n2}: rho_-1 {ex(a1, a2):.5f}, sum {ex(s1, s2):.5f}")
        print(L[-1], flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
