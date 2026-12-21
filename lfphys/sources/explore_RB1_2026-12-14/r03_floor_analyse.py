# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step F3: compare saved runs of ``r03_floor_bench.py`` (runs/<name>.npz, .json): per run kappa_near(0),
kappa_far(theta = 0, E0), max |kappa_far| over |theta| <= 30 deg at E0, and against a reference run the differences
of kappa_far(theta, E) -- at (0, E0), and the largest over |theta| <= 30 deg and E in [Elo, Ehi] -- with the far
field's options (the line, the taper, the outgoing part) as given. A spread that changes with a numerical choice is
part of the far field's floor; the table names which choice moves it.

Usage: python r03_floor_analyse.py --ref fw_h16 fw_h8 fw_h10 ... [--line 0] [--taper 4] [--outgoing] [--E 0.9 1.1]
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import r03_floor_bench as B  # noqa: E402


def curves(name, line, taper, outgoing, thetas, outdir):
    z, meta = B.load(name, outdir)
    k = B.kappa_far(z, meta, line, None, thetas, taper, outgoing)
    return z, meta, k


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--ref", default=None, help="the reference run (default: the first)")
    ap.add_argument("--line", type=int, default=0)
    ap.add_argument("--taper", type=float, default=None)
    ap.add_argument("--outgoing", action="store_true")
    ap.add_argument("--E", type=float, nargs=2, default=[0.9, 1.1])
    ap.add_argument("--outdir", default="runs")
    a = ap.parse_args()
    th = np.arange(-30.0, 30.5, 1.0)
    j0 = int(np.argmin(np.abs(th)))
    ref = a.ref or a.runs[0]
    zr, mr, kr = curves(ref, a.line, a.taper, a.outgoing, th, a.outdir)
    Es = zr["energies"]
    iE0 = int(np.argmin(np.abs(Es - 1.0)))
    band = (Es >= a.E[0] - 1e-9) & (Es <= a.E[1] + 1e-9)
    print(f"reference {ref}; line {a.line} (z_f = {float(zr['zf'][a.line]):.3f}), taper "
          f"{'run default' if a.taper is None else a.taper}, outgoing part {a.outgoing}; energies {Es[0]:g}..{Es[-1]:g}"
          f" ({Es.size}); band for the max {a.E[0]:g}..{a.E[1]:g} E0; angles |theta| <= 30 deg")
    print(f"{'run':14s} {'grid':>11s} {'z ends':>17s} {'kn(0)':>12s} {'kf(0,E0)':>12s} {'max|kf| E0':>11s} "
          f"{'d kf(0,E0)':>11s} {'max|d kf|':>10s} {'at E, th':>12s}")
    for name in [ref] + [r for r in a.runs if r != ref]:
        z, meta, k = (zr, mr, kr) if name == ref else curves(name, a.line, a.taper, a.outgoing, th, a.outdir)
        if not np.allclose(z["energies"], Es):
            print(f"{name}: another energy grid, skipped")
            continue
        kn = B.kappa_near(z, meta, [0.0])[0]
        d = k - kr
        db = np.abs(d[band])
        ie, it = np.unravel_index(int(np.argmax(db)), db.shape)
        Eb = Es[band][ie]
        print(f"{name:14s} {str(tuple(meta['shape'])):>11s} {meta['z0']:8.3f}{meta['z1']:8.3f}  {kn: .5e} "
              f"{k[iE0, j0]: .5e} {np.max(np.abs(k[iE0])):11.4e} {d[iE0, j0]: .3e} {db.max():10.3e} "
              f"{Eb:6.3f},{th[it]:4.0f}")


if __name__ == "__main__":
    main()
