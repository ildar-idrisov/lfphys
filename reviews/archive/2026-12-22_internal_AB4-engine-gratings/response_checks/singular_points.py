# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-GR: the processed ``core.optics.gratings`` at its singular points and its window of orders.

  S3  Rayleigh anomalies (order -2 grazing in air, light from air or from glass; the old refusal's case): the limit
      returned, its spread between the two sides, the energy defect, and the distance to the neighbours 1e-12 ... 1e-6
      away in wavelength on either side (the square-root cusp);
  S4  an order grazing exactly inside a homogeneous film (review edges 1) and inside a lamellar layer's block medium:
      the result against the mean of its neighbours 1e-9 away;
  S5  the 10 um glass sinusoid of review edges 3: the windows refused, the default window, its propagating orders;
      LD 469 98's default window;
  S6  lossless glass ridges on aluminium (review edges 11): 1 - sum R - sum T and the metal's share;
  N7  the sawtooth's blaze side in transmission (glass) and reflection (aluminium).
Output: response_checks/out/singular_points.txt (run from the repository root with lfphys on the path)."""

import argparse
import math
import os

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "out",
                                                  "singular_points.txt"))
    a = ap.parse_args()
    from lfphys.core.optics import gratings as G
    from lfphys.core.optics import materials as Mt
    L = []

    def p(s):
        print(s, flush=True)
        L.append(s)

    eff = lambda r: np.concatenate([r["R"], r["T"]])  # noqa: E731
    # S3
    th = 0.2
    lam = (1 + math.sin(th)) / 2
    for where in ("incidence", "exit"):
        lay = G.lamellar(0.3, 0.5, 1.5, 1.0)
        nin, nout, t = (1.0, 1.5, th) if where == "incidence" else (1.5, 1.0, math.asin(math.sin(th) / 1.5))
        if where == "exit":
            lay = G.flipped(lay)
        for pol in "sp":
            run = lambda dl: G.solve(lay, 1.0, lam * (1 + dl), nin, nout, t, pol, 15)  # noqa: E731
            x = run(0.0)
            devs = []
            for dl in (1e-12, 1e-10, 1e-8, 1e-6):
                devs.append(max(np.max(np.abs(eff(run(s * dl)) - eff(x))) for s in (-1, 1)))
            side = "R" if where == "incidence" else "T"
            g = run(-1e-10)
            p(f"S3 order -2 grazing in the {where} medium, {pol}: rayleigh {x['rayleigh']}, spread "
              f"{x['anomaly_spread']:.2e}, A {x['A']:+.1e}; {side}0 {G.order(x, 0, side):.9f}; the grazing order at "
              f"-1e-10 {G.order(g, -2, side):.2e}; max |neighbour - limit| at 1e-12/1e-10/1e-8/1e-6: "
              + " / ".join(f"{d:.1e}" for d in devs))
    for pol in "sp":
        y = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 1.0, 0.5, 1.0, 1.5, 0.0, pol, 5)
        p(f"S3 the old refusal's case (d = 2 lambda, normal), {pol}: rayleigh {sorted(y['rayleigh'])}, spread "
          f"{y['anomaly_spread']:.2e}, A {y['A']:+.1e}, R0 {G.order(y, 0, 'R'):.7f}, T0 {G.order(y, 0):.7f}")
    # S4
    for name, lay, lam0, nsub in (("a homogeneous film n = 1.3 under the grating",
                                   G.lamellar(0.3, 0.5, 1.5, 1.0) + [G.Layer(0.4, 1.3)], 1.3, 2.0),
                                  ("a lamellar(fill = 1) layer n = 1.3 (homogeneous) over a block layer",
                                   G.lamellar(0.4, 1.0, 1.3, 1.0) + G.lamellar(0.3, 0.5, 1.5, 1.0), 1.3, 2.0)):
        for pol in "sp":
            run = lambda dl: G.solve(lay, 1.0, lam0 * (1 + dl), 1.0, nsub, 0.0, pol, 15)  # noqa: E731
            x, lo_, hi_ = run(0.0), run(-1e-9), run(1e-9)
            p(f"S4 order +1 grazing inside {name}, {pol}: |exact - mean(+-1e-9)| "
              f"{np.max(np.abs(eff(x) - 0.5 * (eff(lo_) + eff(hi_)))):.1e}, neighbours apart "
              f"{np.max(np.abs(eff(lo_) - eff(hi_))):.1e}, A {x['A']:+.1e}, T0 {G.order(x, 0):.9f}")
    # S5
    lay = G.sinusoidal(0.6, 1.5, 1.0, 8)
    for o in (3, 8, 20, (-30, 20)):
        try:
            G.solve(lay, 10.0, 0.6328, 1.0, 1.5, 0.0, "s", o)
            p(f"S5 orders={o}: accepted")
        except ValueError as e:
            p(f"S5 orders={o}: refused ({e})")
    r = G.solve(lay, 10.0, 0.6328, 1.0, 1.5, 0.0, "s", estimate=True)
    ref = G.solve(lay, 10.0, 0.6328, 1.0, 1.5, 0.0, "s", 80)
    dev = max(abs(G.order(r, m, k) - G.order(ref, m, k)) for m in range(-23, 24) for k in "RT")
    p(f"S5 default: window {r['window']}, propagating R {int(r['prop_r'].sum())} T {int(r['prop_t'].sum())}, "
      f"estimate {r['truncation']:.1e}, max |eta - eta(M=80)| {dev:.1e}")
    ng = Mt.index("schott_n_bk7", 632.8)
    r = G.solve([G.Layer(0.1, 1.0)], 125.0, 0.6328, 1.0, ng, 0.0, "s")
    p(f"S5 LD 469 98 (125 um, N-BK7 exit): default window {r['window']}, propagating T {int(r['prop_t'].sum())}")
    # S6
    for pol in "sp":
        r = G.solve(G.lamellar(0.3, 0.5, 1.5, 1.0), 0.7, 0.6328, 1.0, Mt.index("al_rakic", 632.8), 0.2, pol, 30)
        p(f"S6 lossless ridges on aluminium, {pol}: A {r['A']:+.1e}, sum T (all evanescent: "
          f"{not r['prop_t'].any()}) {r['sum_T']:.4f}")
    # N7
    r = G.solve(G.triangular(2.0, 1.0, 1.5, 1.0, 60), 20.13, 1.0, 1.0, 1.5, 0.0, "s")
    p(f"N7 glass sawtooth 2 pi, d = 20.13 lambda: brightest T order {int(r['orders'][np.argmax(r['T'])]):+d}, "
      f"T+1 {G.order(r, 1):.4f}, T-1 {G.order(r, -1):.4f}, sum T {r['sum_T']:.4f}, window {r['window']}")
    nal = 4.2 + 21.5j
    r = G.solve(G.triangular(0.3, 1.0, nal, 1.0, 40), 2.013, 0.5, 1.0, nal, 0.0, "s", 30)
    p(f"N7 aluminium sawtooth, d = 4.026 lambda: brightest R order {int(r['orders'][np.argmax(r['R'])]):+d}, "
      f"R-1 {G.order(r, -1, 'R'):.4f}, R+1 {G.order(r, 1, 'R'):.4f}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
