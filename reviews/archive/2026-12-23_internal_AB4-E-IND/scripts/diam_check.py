# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-IND: convergence and far-field check of the diametric charge model (indep.py)."""
import argparse, math, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
argparse.ArgumentParser(description=__doc__).parse_args()
import indep as I
from lfphys.theories.models.iron_core import ld_winding
w = ld_winding("562_15"); p, t, N = w["p"], w["t"], w["turns"]
nodes = I.winding_nodes(p, t, 0.07, nt=12, nz=48)
a, h, Br = 0.0075, 0.030, 1.30
for zc in (0.0525, 0.2, 0.5):
    Pd, Qd = I.charges_diametric(a, h, Br, (0, 0, zc), (1, 0, 0), (0, 0, 1))
    Pd2, Qd2 = I.charges_diametric(a, h, Br, (0, 0, zc), (1, 0, 0), (0, 0, 1), ns=96, nphi=256)
    Pa, Qa = I.charges_axial(a, h, Br, (0, 0, zc), (0, 0, 1))
    d1, d2, ax = (I.psi_charges(P, Q, nodes, N) for P, Q in ((Pd, Qd), (Pd2, Qd2), (Pa, Qa)))
    print(f"zc {zc}: diam {d1:.10e} (x2 nodes {d2:.10e}, rel {d2/d1-1:+.1e}); axial {ax:.10e}; ratio {d1/ax:.5f}")
