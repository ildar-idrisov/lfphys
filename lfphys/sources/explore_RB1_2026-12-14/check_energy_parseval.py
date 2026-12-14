# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R03: a second route to the screen's pattern, the verification proposed for the engine's
extension E2. With psi(x, z, t) = int dE/(2 pi) psi_E(x, z) e^{-iEt} (hbar = 1), Parseval gives the time-integrated
flux through the screen exactly as an energy integral of stationary fluxes:

    int j_z(x, L, t) dt = int dE/(2 pi) Im(psi_E* d_z psi_E)(x, L),

and psi_E at z = L follows from the line's F_E = int psi(x, z_f, t) e^{iEt} dt by the exact free-space angular
spectrum. One run (the open plate, S1's geometry) records the flux at L directly and F_E on a fine energy grid
covering the packet's band; the two routes must agree up to what the line misses (the taper, the window) and the
quadrature in E.

Usage: python check_energy_parseval.py [--h 0.125] [--nE 161]
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kappa_convergence as KC  # noqa: E402
import kappa_tdse as K  # noqa: E402
from kappa_distance import propagate  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--h", type=float, default=1 / 8)
    ap.add_argument("--nE", type=int, default=161)
    ap.add_argument("--config", default="ABC")
    a = ap.parse_args()
    p = KC.params("S1", "h8")
    p["h"] = a.h
    Es = np.linspace(0.45, 1.65, a.nE)
    p["energies"] = list(Es)
    p["_t_end"] = 11.0
    r = K.run_one((p, a.config))
    x = r["x"]
    X_in, tp = p["X"] - p["abs_w"], 4.0
    ax = np.abs(x)
    win = np.where(ax < X_in - tp, 1.0, 0.5 * (1 + np.cos(math.pi * np.clip(ax - (X_in - tp), 0, tp) / tp)))
    win[ax > X_in] = 0.0
    J2 = np.zeros_like(x)
    for ie, E in enumerate(Es):
        k = K.K0 * math.sqrt(E)
        J2 += propagate(r["F"][ie] * win, x, k, r["zL"] - r["zf"])
    dE = (Es[1] - Es[0]) * K.E0
    J2 *= dE / (2 * math.pi)
    J1 = r["J"]
    m = ax <= 8.0
    pk = np.max(J1[m])
    print(f"config {a.config}, h = {a.h:g}, {a.nE} energies {Es[0]:g}..{Es[-1]:g} E0, screen L = {r['zL']:.3f}, "
          f"line z_f = {r['zf']:.3f}, end time {r['t']:.2f}")
    print(f"total flux through |x| <= 8: direct {np.sum(J1[m]) * (x[1] - x[0]):.6e}, via energies "
          f"{np.sum(J2[m]) * (x[1] - x[0]):.6e}")
    print(f"max |difference| on |x| <= 8 in units of the pattern's peak: {np.max(np.abs(J1 - J2)[m]) / pk:.2e}")
    for q in (0.0, 2.0, 4.4, 6.0, 8.0):
        i = int(np.argmin(np.abs(x - q)))
        print(f"  x = {x[i]:6.3f}: direct {J1[i] / pk:.6f}  via energies {J2[i] / pk:.6f}")


if __name__ == "__main__":
    main()
