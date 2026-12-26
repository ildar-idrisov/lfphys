# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design prototypes, common part: the closed-form field of a uniformly magnetised cuboid (two charged faces), the
fields of iron yokes with permanent magnets by ``lfphys.core.em.magnetostatics`` (a magnet = a current sheet of zero
thickness, a ``Winding`` with thickness 0), B at points by trilinear interpolation, line integrals along wires.
Imported by the other scripts; ``--help`` and a self-check when run."""
from __future__ import annotations

import argparse
import math
import time

import numpy as np
from scipy import constants as sc
from scipy.interpolate import RegularGridInterpolator

from lfphys.core.em import magnetostatics as MS

MU0 = sc.mu_0


def cuboid_B(p, half, Br, centre=(0.0, 0.0, 0.0)):
    """B (T) at points p (…, 3) outside a cuboid of half-sizes ``half`` magnetised along +x with µ0 M = Br: the field of
    its two faces' magnetic charges in closed form (corner sums of arctangents and logarithms)."""
    p = np.asarray(p, float) - np.asarray(centre, float)
    a, b, c = half
    out = np.zeros(p.shape)
    for sx, sg in ((a, 1.0), (-a, -1.0)):
        X = p[..., 0] - sx
        for sy, gy in ((b, 1.0), (-b, -1.0)):
            for sz, gz in ((c, 1.0), (-c, -1.0)):
                Y, Z = p[..., 1] - sy, p[..., 2] - sz
                R = np.sqrt(X * X + Y * Y + Z * Z)
                g = sg * gy * gz * Br / (4 * math.pi)
                with np.errstate(divide="ignore", invalid="ignore"):
                    out[..., 0] += g * np.arctan(Y * Z / (X * R))
                    out[..., 1] += -g * np.log(R + Z)
                    out[..., 2] += -g * np.log(R + Y)
    return out


class Yoke:
    """The U yoke (inner width W, wall t, outer height H from the bottom's underside, depth D along the wire y) with a
    stack of n slab magnets (sizes along x: d each; along y: my; along z: mz) at the top of both inner walls, all
    magnetised along +x; ``mu_rec``: their recoil permeability. Origin: mid-gap, mid-depth, the magnets' mid-height. Quarter model: x = 0 a plane phi = 0
    (B normal to it), y = 0 a plane b.n = 0."""

    def __init__(self, W=0.050, t=0.003, H=0.050, D=0.050, d=0.006, n=2, my=0.040, mz=0.025, Br=0.20, mu_r=1000.0,
                 h=0.0015, growth=1.3, box=0.35, iron=True, top=0.0, steel=None, mu_rec=1.0):
        self.W, self.t, self.n, self.d, self.my, self.mz, self.Br = W, t, n, d, my, mz, Br
        self.gap = W - 2 * n * d
        zt = mz / 2 + top                     # the walls' top edge above the magnets' centre
        zb = zt - H                           # the bottom's underside
        X, Y, Z = (sorted(set(np.round(v, 7))) for v in (     # equal planes (a magnet as long as the yoke) once
            [0.0, self.gap / 2, W / 2, W / 2 + t], [0.0, my / 2, D / 2], [zb, zb + t, -mz / 2, 0.0, mz / 2, zt]))
        # x and y start at a symmetry plane: the engine's axis() wants lo < points, so build it on a mirrored set
        gx = MS.axis([-v for v in X[1:]] + X, h, -box, box, growth)
        gy = MS.axis([-v for v in Y[1:]] + Y, h, -box, box, growth)
        gz = MS.axis(Z, h, zb - box, zt + box, growth)
        gx, gy = gx[gx >= -1e-12], gy[gy >= -1e-12]
        gx[0] = gy[0] = 0.0
        self.grid = MS.Grid(gx, gy, gz)
        steel = steel or MS.Linear(mu_r)
        reg = [] if not iron else [(MS.Box(W / 2, W / 2 + t, -1, D / 2, zb, zt), steel),
                                   (MS.Box(-1, W / 2 + t, -1, D / 2, zb, zb + t), steel)]
        if n and mu_rec != 1.0:               # the magnets' recoil permeability: a body of mu_rec under the sheet Br/(mu0 mu_rec)
            reg.append((MS.Box(self.gap / 2, W / 2, -1, my / 2, -mz / 2, mz / 2), MS.Linear(mu_rec)))
        self.src = []
        if n:
            self.src = [MS.Winding(axis=0, centre=(0.0, 0.0), span=(self.gap / 2, W / 2), bore=(my / 2, mz / 2),
                                   thickness=0.0, turns=1.0)]
        self.prob = MS.Magnetostatics(self.grid, iron=reg, sources=self.src, boundary={"y-": "neumann"}, symmetry=4.0)
        t0 = time.time()
        self.sol = self.prob.solve([Br / (MU0 * mu_rec) * (n * d)])
        self.wall = time.time() - t0
        self._interp()

    def _interp(self):
        g = self.grid
        B = self.sol.cell_B()
        # mirror: Bx even in x and y; By odd in x? At x -> -x (phi odd): Bx even, By and Bz odd; at y -> -y (phi
        # even): Bx, Bz even, By odd. Extend by one mirrored cell layer for the interpolation across the planes.
        xc = np.concatenate([[-g.xc[0]], g.xc])
        yc = np.concatenate([[-g.yc[0]], g.yc])
        Bx = np.concatenate([B[:1] * np.array([1, -1, -1]), B], axis=0)
        Bx = np.concatenate([Bx[:, :1] * np.array([1, -1, 1]), Bx], axis=1)
        self._f = RegularGridInterpolator((xc, yc, g.zc), Bx, bounds_error=False, fill_value=0.0)

    def B(self, p):
        p = np.asarray(p, float)
        q = p.copy()
        q[..., 0], q[..., 1] = np.abs(p[..., 0]), np.abs(p[..., 1])
        b = self._f(q)
        sx, sy = np.where(p[..., 0] < 0, -1.0, 1.0), np.where(p[..., 1] < 0, -1.0, 1.0)
        b[..., 1] *= sx * sy
        b[..., 2] *= sx
        return b


def gl_line(a, b, n=400):
    """Points, weights on [a, b] (composite Gauss-Legendre, 8 per panel)."""
    x, w = np.polynomial.legendre.leggauss(8)
    e = np.linspace(a, b, max(1, n // 8) + 1)
    m, r = 0.5 * (e[1:] + e[:-1]), 0.5 * np.diff(e)
    return (m[:, None] + r[:, None] * x).ravel(), (r[:, None] * w).ravel()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--h", type=float, default=0.002)
    a = ap.parse_args()
    # check: the FIT without iron against the closed form of two cuboid stacks
    for h in (0.003, a.h, a.h / 2 if a.h > 0.0015 else a.h):
        y = Yoke(iron=False, h=h, n=1)
        c = y.W / 2 - y.n * y.d / 2
        half = (y.n * y.d / 2, y.my / 2, y.mz / 2)
        P = np.array([[0, 0, 0], [0, 0.01, 0], [0, 0.02, 0], [0, 0.03, 0], [0.008, 0.01, 0.006], [0, 0.0, 0.02]], float)
        ref = cuboid_B(P, half, y.Br, (c, 0, 0)) + cuboid_B(P, half, y.Br, (-c, 0, 0))
        num = y.B(P)
        print(f"h {h*1e3:.2f} mm nodes {y.grid.n_nodes} solve {y.wall:.1f} s; Bx(closed) mT", np.round(ref[:, 0] * 1e3, 3),
              "Bx(FIT)", np.round(num[:, 0] * 1e3, 3))
