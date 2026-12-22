# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-GR: the review's ``scripts/edges.py`` cases on the processed engine, where that script cannot
run them unchanged (its case 3 now stops at the refusal of a window that leaves out propagating orders, S5, which ends
the script). Same numbering; cases 1, 3 and 11 in more detail in ``singular_points.py``.

  2  an order grazing almost exactly in the exit medium (1e-9 and 1e-12 from grazing): finite, energy conserved;
  3  the review's 10 um sinusoid with orders = 3, 8, 20, 30 (refused or not) and the default window;
  4  ``estimate=True`` on fewer than five orders (a grating where only order 0 propagates);
  5  a negative real index as the exit and as a block (refused);
  6  an absorbing N-BK7 exit: T of the non-propagating orders;
  7  the blaze's side; 8 reciprocity with absorption (unchanged code: identical numbers expected);
  9  continuity through a Rayleigh anomaly, now with the anomaly itself;
 10  ``estimate=True`` on the aluminium sinusoid in p light (40 slices, N = 121 and 601).
Output: response_checks/out/edges_after.txt."""

import argparse
import math
import os

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "edges_after.txt"))
    a = ap.parse_args()
    from lfphys.core.optics import gratings as G
    from lfphys.core.optics import materials as Mt
    L = []

    def p(s):
        print(s, flush=True)
        L.append(s)

    for pol in "sp":
        for dl in (1e-9, -1e-9, 1e-12, 0.0):
            lam = 1.5 * 2.0 / 2 * (1 + dl)
            r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 2.0, lam, 1.0, 1.5, 0.0, pol, 12)
            p(f"2  {pol} dlam {dl:+.0e}: T2 {G.order(r, 2):.3e} R1 {G.order(r, 1, 'R'):.6f} A {r['A']:+.1e} "
              f"rayleigh {r['rayleigh']}")
    lay = G.sinusoidal(0.72, 1.515, 1.0, 32)
    ref = G.solve(lay, 10.0, 0.6328, 1.0, 1.515, 0.0, "s", 60)
    for M in (3, 8, 20, 30, None):
        try:
            r = G.solve(lay, 10.0, 0.6328, 1.0, 1.515, 0.0, "s", M, estimate=True)
            dev = max(abs(G.order(r, m) - G.order(ref, m)) for m in range(-3, 4))
            p(f"3  orders={M}: window {r['window']}; sum - 1 {r['sum_R'] + r['sum_T'] - 1:+.1e}; max |T_m - "
              f"T_m(M=60)| over |m| <= 3 {dev:.2e}; estimate {r['truncation']:.1e}")
        except ValueError as e:
            p(f"3  orders={M}: refused ({e})")
    r = G.solve(G.lamellar(0.6, 0.5, 1.5, 1.0), 0.3, 0.6, 1.0, 1.5, 0.2, "s", 1, estimate=True)
    p(f"4  d = 0.3, lambda = 0.6 (only order 0 propagates), orders = 1, estimate=True: truncation {r['truncation']} "
      f"window {r['truncation_window']}")
    for what in ("exit", "block"):
        try:
            if what == "exit":
                G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 1.0, 0.6, 1.0, -1.5, 0.1, "s", 5)
            else:
                G.solve(G.lamellar(0.3, 0.5, -1.5, 1.0), 1.0, 0.6, 1.0, 1.5, 0.1, "s", 5)
            p(f"5  a negative real index as the {what}: accepted")
        except ValueError as e:
            p(f"5  a negative real index as the {what}: refused ({e})")
    ng = Mt.index("schott_n_bk7", 632.8)
    r = G.solve(G.lamellar(0.1, 0.5, Mt.index("al_rakic", 632.8), 1.0), 10 / 6, 0.6328, 1.0, ng, 0.0, "s", 30)
    ev = ~r["prop_t"]
    p(f"6  N-BK7 exit: T summed over the non-propagating orders {np.sum(r['T'][ev]):.2e} (largest "
      f"{np.max(r['T'][ev]):.2e})")
    for nr, side in ((1.5, "T"), (4.2 + 21.5j, "R")):
        r = G.solve(G.triangular(0.3, 1.0, nr, 1.0, 40), 2.013, 0.5, 1.0, nr if side == "R" else 1.5, 0.0, "s", 30)
        p(f"7  apex-1 profile, {side}, n_ridge {nr}: " + ", ".join(f"{side}{m:+d} {G.order(r, m, side):.4f}"
                                                                 for m in (-2, -1, 1, 2)))
    lay = G.triangular(0.5, 1.0, 1.5 + 0.2j, 1.0, 10) + [G.Layer(0.1, 2.0 + 0.5j)]
    d, lam, nin, nout, M, th = 1.0, 0.45, 1.0, 1.5, 18, 0.3
    for pol in "sp":
        A_ = G.solve(lay, d, lam, nin, nout, th, pol, M)
        devs = []
        for m in (-2, -1, 1):
            kxm = nin * math.sin(th) + m * lam / d
            if abs(kxm) < nin:
                b = G.solve(lay, d, lam, nin, nout, math.asin(-kxm / nin), pol, (m - M, m + M))
                devs.append(abs(G.order(A_, m, "R") - G.order(b, m, "R")))
            if abs(kxm) < nout:
                b = G.solve(G.flipped(lay), d, lam, nout, nin, math.asin(-kxm / nout), pol, (m - M, m + M))
                devs.append(abs(G.order(A_, m, "T") - G.order(b, m, "T")))
        p(f"8  lossy blazed + lossy film, {pol}: absorbed {A_['A']:.4f}; reciprocity max |diff| {max(devs):.1e} over "
          f"{len(devs)} pairs")
    d, th = 1.0, 0.2
    lam0 = d * (1 + math.sin(th)) / 2
    for pol in "sp":
        row = []
        for dl in (-1e-4, -1e-6, -1e-8, 0.0, 1e-8, 1e-6, 1e-4):
            r = G.solve(G.lamellar(0.4, 0.5, 1.5, 1.0), d, lam0 * (1 + dl), 1.0, 1.5, th, pol, 15)
            row.append(f"{dl:+.0e}: R0 {G.order(r, 0, 'R'):.7f} R-2 {G.order(r, -2, 'R'):.2e} T0 {G.order(r, 0):.7f}")
        p(f"9  order -2 grazing in air, {pol}: " + " | ".join(row))
    nal = 4.2 + 21.5j
    for M in (60, 300):
        r = G.solve(G.sinusoidal(0.1, nal, 1.0, 40), 0.4, 0.3, 1.0, nal, 10 * math.pi / 180, "p", M, estimate=True)
        p(f"10 Al sinusoid p, 40 slices, N={2*M+1}: rho_-1 {G.order(r, -1, 'R'):.5f}, sum {r['sum_R']:.5f}; estimate "
          f"{r['truncation']:.1e}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
