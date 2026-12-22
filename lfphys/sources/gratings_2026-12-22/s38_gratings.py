# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S38's gratings (design AB4 §3.4): the rigorous efficiencies (core.optics.gratings) against the scalar thin-element
values (theories.approx.thin_gratings) for LD 469 98 (80 lines/cm) and 100, 300, 600 lines/mm at 632.8 and 650 nm.

Model profiles (no maker prints them; stated assumptions): an amplitude grating = aluminium lines 100 nm thick
(Rakić's data, al_rakic) over half the period on N-BK7; phase gratings in N-BK7 (the stand-in for a replica resin or a
photoresist): a sinusoidal relief of the depth that maximises the scalar first order at 632.8 nm (phase amplitude
1.841 rad) and a lamellar relief (half the period) of a half-wave step (pi) at 632.8 nm, the same reliefs at 650 nm.
Light from air at normal incidence onto the relief; the transmitted orders are those in the glass (the back face's
refraction and Fresnel loss are not part of the grating): orders 0-3 are listed where they propagate in the glass,
with their angles there, and an order with |m lambda / d| >= 1 is marked as trapped behind a parallel back face (it
cannot leave into air; review R-GR N4); each row also gives sum T in the glass.
Output: s38_gratings.txt beside this script (run in Docker: python sources/gratings_2026-12-22/s38_gratings.py)."""

import argparse
import math
import os

import numpy as np

from lfphys.core.optics import gratings as G, materials as Mt
from lfphys.theories.approx import thin_gratings as S


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "s38_gratings.txt"))
    a = ap.parse_args()
    lines = []

    def p(*x):
        s = " ".join(str(v) for v in x)
        print(s, flush=True)
        lines.append(s)

    for lam_nm in (632.8, 650.0):
        lam = lam_nm / 1000.0  # um
        ng = Mt.index("schott_n_bk7", lam_nm)
        nal = Mt.index("al_rakic", lam_nm)
        p(f"== {lam_nm} nm: n(N-BK7) {ng.real:.5f}, n(Al) {nal.real:.4f}+{nal.imag:.4f}i")
        n0 = Mt.index("schott_n_bk7", 632.8).real  # the reliefs are designed for 632.8 nm, the same at 650 nm
        h_sin = 1.841 * 0.6328 / (math.pi * (n0 - 1))
        h_lam = 0.6328 / (2 * (n0 - 1))
        phi_sin = math.pi * (ng.real - 1) * h_sin / lam  # the thin element's phase amplitude at this wavelength
        phi_lam = 2 * math.pi * (ng.real - 1) * h_lam / lam
        for name, d in (("LD 469 98 (80/cm)", 125.0), ("100/mm", 10.0), ("300/mm", 10.0 / 3), ("600/mm", 10.0 / 6)):
            M = int(math.ceil(1.6 * ng.real * d / lam)) + 15
            if d > 50:
                cases = [("amplitude Al", G.lamellar(0.1, 0.5, nal, 1.0, shift=0.25), S.binary_amplitude(
                    np.arange(-3, 4), 0.5))]
            else:
                cases = [("amplitude Al", G.lamellar(0.1, 0.5, nal, 1.0, shift=0.25),
                          S.binary_amplitude(np.arange(-3, 4), 0.5)),
                         (f"sinusoidal phase h={h_sin*1000:.0f} nm", G.sinusoidal(h_sin, ng, 1.0, 32),
                          S.sinusoidal_phase(np.arange(-3, 4), phi_sin)),
                         (f"lamellar phase h={h_lam*1000:.0f} nm", G.lamellar(h_lam, 0.5, ng, 1.0, shift=0.25),
                          S.binary_phase(np.arange(-3, 4), 0.5, phi_lam))]
            for cname, layers, scal in cases:
                row = {}
                Mc = max(M, 80) if cname.startswith("amplitude") else M  # a metal's lamellar edges need more orders
                for pol in "sp":
                    r = G.solve(layers, d, lam, 1.0, ng, 0.0, pol, Mc, estimate=True)
                    row[pol] = r
                ms = [m for m in range(0, 4) if abs(m * lam / d) < ng.real]
                txt = []
                for m in ms:
                    es, ep = G.order(row["s"], m), G.order(row["p"], m)
                    trap = "  (trapped behind a parallel back face)" if abs(m * lam / d) >= 1 else ""
                    txt.append(f"T{m}: s {es:.4f} p {ep:.4f} mean {(es+ep)/2:.4f} scalar {scal[m+3]:.4f}{trap}")
                m_ang = [math.degrees(math.asin(m * lam / d / ng.real)) for m in ms]
                p(f"  {name} d={d:.4g} um {cname}: lam/d {lam/d:.4f}; angles in the glass {', '.join(f'{x:.3f}' for x in m_ang)} deg; "
                  f"sum R s {row['s']['sum_R']:.4f} p {row['p']['sum_R']:.4f}; sum T s {row['s']['sum_T']:.4f} p {row['p']['sum_T']:.4f}; "
                  f"A s {row['s']['A']:.4f} p {row['p']['A']:.4f}; "
                  f"truncation est. {max(row['s']['truncation'], row['p']['truncation']):.1e} (M={Mc})")
                for t in txt:
                    p("     " + t)
    with open(a.out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
