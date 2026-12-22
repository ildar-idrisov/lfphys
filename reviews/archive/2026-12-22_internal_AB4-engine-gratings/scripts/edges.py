# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-GR (AB4-b, E-GR): edge cases of ``core.optics.gratings`` that its tests do not run.

  1  an order grazing exactly inside a finite homogeneous layer (beta = 0 there; the module says such an order "is then
     regular inside the structure"): the value at the grazing point against its neighbours 1e-7 away;
  2  an order grazing almost exactly in the exit medium (1e-9 above the refusal's 1e-10): finite, energy conserved;
  3  a window of orders that leaves out propagating orders (the default ``orders=20`` on a 10 um phase grating):
     sum R + sum T is still 1, so the energy balance cannot reveal the truncation; the estimate's verdict;
  4  ``estimate=True`` on a window of fewer than five orders;
  5  a negative real index (Re n < 0, Im n = 0) accepted as an exit medium and as a block;
  6  an absorbing exit medium: T of evanescent orders, prop_t, and sum T;
  7  the blaze's side in reflection and transmission of the triangular profile with apex 1 (the module calls it "the
     sawtooth with a vertical back facet (the blazed grating)");
  8  reciprocity with absorption (a lossy blazed profile; the module tests it only without);
  9  continuity through a Rayleigh anomaly (the refusal says the efficiencies are "not defined" there);
 10  ``estimate=True`` on Maystre & Popov's aluminium sinusoid in p light against the truncation error measured at
     N = 1001 (out/al_sinusoid_p.txt);
 11  a lossless grating on an absorbing (metal) substrate: 1 - sum R - sum T must vanish, since only the substrate absorbs
     and T counts its evanescent orders' flux (a mutant that drops those survives the module's tests: out/mutants.txt).
Output: out/edges.txt."""

import argparse
import math
import os

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "edges.txt"))
    a = ap.parse_args()
    from lfphys.core.optics import gratings as G
    from lfphys.core.optics import materials as Mt
    L = []

    def p(s):
        print(s, flush=True)
        L.append(s)

    # 1: order 1 grazes inside a homogeneous film n_f between the grating and the substrate: kx_1 = lam / d = n_f
    d, nf = 1.0, 1.3
    lay = G.lamellar(0.3, 0.5, 1.5, 1.0) + [G.Layer(0.4, nf)]
    p("1  order +1 grazing exactly inside a 0.4-thick film n = 1.3 (lambda = n d), normal incidence, substrate 2.0")
    for pol in "sp":
        vals = []
        for dl in (-1e-7, 0.0, 1e-7):
            lam = nf * d * (1 + dl)
            try:
                r = G.solve(lay, d, lam, 1.0, 2.0, 0.0, pol, 15)
                vals.append(f"dlam {dl:+.0e}: T0 {G.order(r, 0):.9f} T1 {G.order(r, 1):.9f} R0 {G.order(r, 0, 'R'):.9f} "
                            f"A {r['A']:+.1e}")
            except ValueError as e:
                vals.append(f"dlam {dl:+.0e}: refused ({e})")
        p(f"  {pol}: " + " | ".join(vals))
    # 2: near grazing in the exit medium
    p("2  order +2 grazing in the substrate n = 1.5 within 1e-9 (refusal at 1e-10)")
    for pol in "sp":
        for dl in (1e-9, -1e-9, 1e-12):
            lam = 1.5 * 2.0 / 2 * (1 + dl)  # kx_2 = 2 lam / d = 1.5 at d = 2
            try:
                r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 2.0, lam, 1.0, 1.5, 0.0, pol, 12)
                p(f"  {pol} dlam {dl:+.0e}: T2 {G.order(r, 2):.3e} R1 {G.order(r, 1, 'R'):.6f} A {r['A']:+.1e} "
                  f"finite {bool(np.all(np.isfinite(r['r'])) and np.all(np.isfinite(r['t'])))}")
            except ValueError as e:
                p(f"  {pol} dlam {dl:+.0e}: refused ({e})")
    # 3: a window too small
    p("3  a sinusoidal glass relief d = 10 um, lambda 0.6328 um (15 propagating orders each side in air), the default "
      "orders = 20 and smaller windows")
    lay = G.sinusoidal(0.72, 1.515, 1.0, 32)
    ref = G.solve(lay, 10.0, 0.6328, 1.0, 1.515, 0.0, "s", 60)
    for M in (3, 8, 20, 30):
        r = G.solve(lay, 10.0, 0.6328, 1.0, 1.515, 0.0, "s", M, estimate=True)
        npr = int(np.sum(ref["prop_t"] & (np.abs(ref["orders"]) > M)))
        dev = max(abs(G.order(r, m) - G.order(ref, m)) for m in range(-3, 4))
        p(f"  orders={M}: sum R + sum T - 1 = {r['sum_R'] + r['sum_T'] - 1:+.1e}; propagating transmitted orders outside "
          f"the window {npr}; max |T_m - T_m(M=60)| over |m| <= 3 {dev:.2e}; estimate {r['truncation']:.1e}")
    # 4: estimate on a small window
    r = G.solve(G.lamellar(0.6, 0.5, 1.5, 1.0), 1.0, 0.6, 1.0, 1.5, 0.2, "s", 1, estimate=True)
    p(f"4  orders = 1 (3 orders), estimate=True: truncation {r['truncation']} window {r['truncation_window']}")
    # 5: negative real index
    for what in ("exit", "block"):
        try:
            if what == "exit":
                r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 1.0, 0.6, 1.0, -1.5, 0.1, "s", 5)
            else:
                r = G.solve(G.lamellar(0.3, 0.5, -1.5, 1.0), 1.0, 0.6, 1.0, 1.5, 0.1, "s", 5)
            p(f"5  a negative real index as the {what}: accepted; sum T {r['sum_T']:.6f}, prop_t {r['prop_t'].tolist()}")
        except ValueError as e:
            p(f"5  a negative real index as the {what}: refused ({e})")
    # 6: absorbing exit
    ng = Mt.index("schott_n_bk7", 632.8)
    r = G.solve(G.lamellar(0.1, 0.5, Mt.index("al_rakic", 632.8), 1.0), 10 / 6, 0.6328, 1.0, ng, 0.0, "s", 30)
    ev = ~r["prop_t"]
    p(f"6  N-BK7 exit (n = {ng}): T summed over the non-propagating orders {np.sum(r['T'][ev]):.2e} "
      f"(largest {np.max(r['T'][ev]):.2e}); 600 lines/mm Al strips")
    # 7: blaze side
    lam, dd = 0.5, 2.013
    for nr, side in ((1.5, "T"), (4.2 + 21.5j, "R")):
        r = G.solve(G.triangular(0.3, 1.0, nr, 1.0, 40), dd, lam, 1.0, nr if side == "R" else 1.5, 0.0, "s", 30)
        vals = {m: G.order(r, m, side) for m in (-2, -1, 1, 2)}
        p(f"7  apex-1 profile, {side}, n_ridge {nr}: " + ", ".join(f"{side}{m:+d} {v:.4f}" for m, v in vals.items()))
    # 8: reciprocity with absorption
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
    # 9: continuity through a Rayleigh anomaly (order -2 grazes in air at lam = d (1 + sin th) / 2)
    d, th = 1.0, 0.2
    lam0 = d * (1 + math.sin(th)) / 2
    for pol in "sp":
        row = []
        for dl in (-1e-4, -1e-6, -1e-8, 1e-8, 1e-6, 1e-4):
            r = G.solve(G.lamellar(0.4, 0.5, 1.5, 1.0), d, lam0 * (1 + dl), 1.0, 1.5, th, pol, 15)
            row.append(f"{dl:+.0e}: R0 {G.order(r, 0, 'R'):.7f} R-2 {G.order(r, -2, 'R'):.2e} T0 {G.order(r, 0):.7f}")
        p(f"9  order -2 grazing in air, {pol}: " + " | ".join(row))
    # 10: estimate on the aluminium sinusoid, p
    nal = 4.2 + 21.5j
    for M in (60, 300):
        r = G.solve(G.sinusoidal(0.1, nal, 1.0, 40), 0.4, 0.3, 1.0, nal, 10 * math.pi / 180, "p", M, estimate=True)
        p(f"10 Al sinusoid p, 40 slices, N={2*M+1}: rho_-1 {G.order(r, -1, 'R'):.5f}, sum {r['sum_R']:.5f}; estimate "
          f"{r['truncation']:.1e} (the same slicing at N=1001: 0.43162 / 0.94774, out/al_sinusoid_p.txt)")
    # 11: lossless grating on a metal substrate
    for pol in "sp":
        r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 0.7, 0.6328, 1.0, Mt.index("al_rakic", 632.8), 0.2, pol, 30)
        ev = ~r["prop_t"]
        p(f"11 lossless glass ridges on aluminium, {pol}: 1 - sum R - sum T = {r['A']:+.1e}; T of the evanescent orders "
          f"{np.sum(r['T'][ev]):.4f} of sum T {r['sum_T']:.4f}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
