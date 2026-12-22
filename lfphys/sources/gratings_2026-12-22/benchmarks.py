# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.optics.gratings against published benchmarks (Popov (ed.), Gratings: Theory and Numeric Applications, 2nd ed.,
2014: Maystre & Popov ch. 4, Tables 4.4 and 4.6; Demesy et al. ch. 5, Table 5.1 after Granet 1999), its convergence
in the orders and the slices, and the scalar limit (theories.approx.thin_gratings). Output: benchmarks.txt beside
this script (about 8 min on two cores). (1)'s s line and (3b) were added by the processing of review R-GR (S2, S1)."""

import argparse
import math
import os

import numpy as np

from lfphys.core.optics import gratings as G, materials as Mt
from lfphys.theories.approx import thin_gratings as S

DEG = math.pi / 180


def rods(slices):
    out = []
    for k in range(slices):
        y = -0.2 + 0.4 * (k + 0.5) / slices
        a = 0.3 * math.sqrt(1 - (2 * y / 0.4) ** 2) / 0.8
        out.append(G.Layer(0.4 / slices, 1.0, ((0.5 - a, 0.5 + a, 1.4),)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmarks.txt"))
    a = ap.parse_args()
    L = []

    def p(s):
        print(s, flush=True)
        L.append(s)

    p("(1) Granet's lamellar grating (Demesy et al., Table 5.1): d = h = lambda = 1 um, fill 1/2, 30 deg, "
      "eps = -44.9757 + 2.9524i; published 0.8484781 (column TM: R0 in p light) and 0.7342789 (column TE: R-1 in s "
      "light)")
    n = np.sqrt(-44.9757 + 2.9524j)
    lay = G.lamellar(1.0, 0.5, n, 1.0)
    for rule in ("inverse", "laurent"):
        vals = []
        for M in (10, 20, 40, 80, 120, 250):
            if rule == "laurent" and M > 120:
                continue
            vals.append(f"N={2*M+1}: {G.order(G.solve(lay, 1, 1, 1, n, 30 * DEG, 'p', M, tm_rule=rule), 0, 'R'):.6f}")
        p(f"  p, {rule} rule: " + ", ".join(vals))
    vals = []
    for M in (10, 20, 40, 80, 120, 200, 300, 400):
        r = G.solve(lay, 1, 1, 1, n, 30 * DEG, 's', M)
        vals.append(f"N={2*M+1}: {G.order(r, 0, 'R'):.6f} / {G.order(r, -1, 'R'):.7f}")
    p("  s, R0 / R-1 (Littrow: order -1 goes back along the incident beam): " + ", ".join(vals))
    p("(2) dielectric elliptic rods (Maystre & Popov, Table 4.6): n 1.4, w 600 nm, h 400 nm, d 800 nm, 20 deg, "
      "600 nm; published tau0 TE 0.2070, TM 0.8187 (precision 0.0004)")
    for pol in "sp":
        p(f"  {pol}: " + ", ".join(f"slices {sl} N={2*M+1}: {G.order(G.solve(rods(sl), 0.8, 0.6, 1, 1, 20 * DEG, pol, M), 0):.5f}"
                                  for sl in (40, 160, 640) for M in (30, 60)))
    p("(3) aluminium sinusoid (Maystre & Popov, Table 4.4): d 400 nm, h 100 nm, 10 deg, 300 nm, n 4.2+21.5i; "
      "published rho_-1 TE 0.5204 TM 0.4320, sum TE 0.9655 TM 0.9518")
    nal = 4.2 + 21.5j
    for pol in "sp":
        out = []
        for sl in (40, 80, 160, 320):
            for M in (40, 60):
                r = G.solve(G.sinusoidal(0.1, nal, 1.0, sl), 0.4, 0.3, 1, nal, 10 * DEG, pol, M)
                out.append(f"slices {sl} N={2*M+1}: {G.order(r, -1, 'R'):.5f} / {r['sum_R']:.5f}")
        p(f"  {pol}: " + ", ".join(out))
    p("(3b) the same in p light at larger N (the staircase converges slowly in N, the more slowly the more slices): "
      "rho_-1 / sum")
    for sl in (10, 20, 40):
        out = []
        for M in (60, 200, 500):
            r = G.solve(G.sinusoidal(0.1, nal, 1.0, sl), 0.4, 0.3, 1, nal, 10 * DEG, "p", M)
            out.append(f"N={2*M+1}: {G.order(r, -1, 'R'):.5f} / {r['sum_R']:.5f}")
        p(f"  p, slices {sl}: " + ", ".join(out))
    p("(4) truncation of a dielectric lamellar grating (d 1, lambda 0.6, depth 0.6, n 1.5, 0.2 rad): the largest "
      "|change| of an efficiency against N = 601")
    lay = G.lamellar(0.6, 0.5, 1.5, 1.0)
    for pol in "sp":
        ref = G.solve(lay, 1.0, 0.6, 1.0, 1.5, 0.2, pol, 300)
        out = []
        for M in (5, 10, 20, 40, 80):
            r = G.solve(lay, 1.0, 0.6, 1.0, 1.5, 0.2, pol, M)
            out.append(f"N={2*M+1}: {max(abs(G.order(r, m, k) - G.order(ref, m, k)) for m in range(-3, 4) for k in 'RT'):.1e}")
        p(f"  {pol}: " + ", ".join(out))
    p("(5) slicing a dielectric sinusoid (depth 0.6, n 1.5, d 1, lambda 0.6, 0.2 rad, N = 61): T_1")
    for pol in "sp":
        p(f"  {pol}: " + ", ".join(f"{sl}: {G.order(G.solve(G.sinusoidal(0.6, 1.5, 1.0, sl), 1, 0.6, 1, 1.5, 0.2, pol, 30), 1):.7f}"
                                  for sl in (5, 10, 20, 40, 80)))
    p("(6) the scalar limit: a sinusoidal glass relief (n 1.5, phase amplitude 2.405, 40 slices, light from air): "
      "max |T_m / sum T - J_m(2.405)^2|; aluminium strips (al_rakic, 100 nm, q = 1/2, 632.8 nm): T_1 against 0.10132")
    nal = Mt.index("al_rakic", 632.8)
    for D in (5.05, 10.05, 20.05, 40.05):
        h = 2.405 / (math.pi * 0.5)
        row = []
        for pol in "sp":
            r = G.solve(G.sinusoidal(h, 1.5, 1.0, 40), D, 1.0, 1.0, 1.5, 0.0, pol, int(2 * D) + 10)
            row.append(f"{pol} {np.max(np.abs(r['T'] / r['sum_T'] - S.sinusoidal_phase(r['orders'], 2.405))):.2e} "
                       f"(T0/sumT {G.order(r, 0) / r['sum_T']:.1e})")
        for pol in "sp":
            r = G.solve(G.lamellar(0.1, 0.5, nal, 1.0, shift=0.5), D, 0.6328, 1.0, 1.0, 0.0, pol, int(2 * D) + 10)
            row.append(f"strips {pol} T1 {G.order(r, 1):.5f} T0 {G.order(r, 0):.5f}")
        p(f"  d/lambda {D}: " + "; ".join(row))
    with open(a.out, "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
