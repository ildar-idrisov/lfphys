# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The straight iron bar 4 x 4 x 15 cm in coil 562 14 (S29, AB3 design): how far B before its end depends on the 3-D
grid (the parts' spacing h; the spacing at the bar's edges), against the coil alone, whose field before the end has a
second method: square turns summed by Biot and Savart's law."""
import argparse
import math

import numpy as np

from emag import Path
from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic


def field(h, edge, core, I, w):
    p, t = w["p"], w["t"]
    ref = [] if edge is None else [((.02, .02), edge)]
    rey = [] if edge is None else [((.075, .075), edge), ((-.075, -.075), edge)]
    gx = ms.axis([-p - t, -p, -.02, 0, .02, p, p + t], h, -.6, .6, refine=ref)
    gx = gx[gx >= -1e-12]
    gy = ms.axis([-.075, -.035, 0, .035, .075], h, -.7, .7, refine=rey)
    m = ic.ld_material()
    win = ms.Winding(1, (0, 0), (-.035, .035), (p, p), t, 500, shape="wound")
    pr = ms.Magnetostatics(ms.Grid(gx, gy, gx), iron=[(ms.Box(-.02, .02, -.075, .075, -.02, .02), ms.LangevinCurve(m.kappa, m.a, m.Js))] if core else [],
                           sources=[win], boundary={"x-": "neumann", "z-": "neumann"}, symmetry=4.0)
    s = pr.solve([I])
    B = s.cell_B()[0, :, 0, 1]
    return [1e3 * np.interp(.075 + d, s.grid.yc, B) for d in (.01, .02, .05)], s


def turns(w, I, nl=10, na=35):
    """The coil as nl x na square turns carrying 500 I altogether (the wound corners squared)."""
    out = np.zeros(3)
    P = np.stack([np.zeros(3), .075 + np.array([.01, .02, .05]), np.zeros(3)], -1)
    for i in range(nl):
        a = w["p"] + (i + .5) / nl * w["t"]
        for j in range(na):
            y = -.035 + (j + .5) / na * .07
            c = Path([[a, y, a], [a, y, -a], [-a, y, -a], [-a, y, a]], 500 * I / nl / na, closed=True)
            out += np.abs(c.B(P)[:, 1])
    return 1e3 * out


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    w = ic.ld_winding("562_14", "left")
    a = turns(w, 1.0)
    print("B (mT) at 10, 20, 50 mm before the bar's end, 1 A")
    print("  coil alone, 350 square turns by Biot and Savart: " + "  ".join(f"{b:.4f}" for b in a))
    for core in (False, True):
        for h, e in ((5e-3, None), (5e-3, 2.5e-3), (5e-3, 1.25e-3), (3.3e-3, 1.25e-3)):
            b, s = field(h, e, core, 1.0, w)
            print(f"  {'iron bar' if core else 'air     '} h {1e3 * h:.1f} mm, bar's edges {'-' if e is None else format(1e3 * e, '.2f')}: " + "  ".join(f"{x:.4f}" for x in b)
                  + f"   over the turns' field {b[0] / a[0]:.3f}  {b[1] / a[1]:.3f}  {b[2] / a[2]:.3f}   ({s.grid.n_nodes} nodes, {s.cpu:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
