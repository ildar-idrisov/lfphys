# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c01: the discretisation's algebra, checked independently on a small U-core problem (LD's curve, two coils).

(a) the linear material matrix of the corner octants against the textbook FIT diagonal (dual-face area x mean mu / l,
    the four cells around an edge, written here from scratch);
(b) the gauge property claimed against the reduced-potential method: t -> t + G g (g random, zero on the Dirichlet
    faces) leaves h and Psi unchanged;
(c) the nonlinear tangent against central differences of the flux b(h) at a random h (the octants' Hessian);
(d) the energy W computed directly as sum (V/8)(B.H - w') over the octants (the module computes W = Psi.I - W');
(e) the discrete Ampere law: the circulation of h round every primal face equals the current through it computed
    from the winding's geometry by sampling 20 000 turns (midpoint rule in the offset) as polygons, a crossing count
    independent of the module's level-set formula.
"""
import os
import sys

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refs import cli  # noqa: E402

cli(__doc__)
from lfphys.core.em import magnetostatics as ms  # noqa: E402
from lfphys.theories.models.iron_core import ld_field_problem, ld_winding  # noqa: E402

rng = np.random.default_rng(1)
p = ld_field_problem([ld_winding("562_14"), ld_winding("562_15", leg="right")], h=0.01, ext=0.3)
g = p.grid
print("grid", g.shape, "nodes", g.n_nodes)

# (a) linear FIT diagonal, from scratch, for a linear material everywhere
q = ms.Magnetostatics(g, iron=[(ms.Box(-1, 1, -1, 1, -1, 1), ms.Linear(7.0))], sources=p.sources,
                      boundary=p.boundary, symmetry=2)
mu = ms.MU0 * 7.0
K = []
dx, dy, dz = g.dx, g.dy, g.dz


def dual(lu, nu):
    """dual lengths at the nodes along an axis: half the neighbouring cells."""
    d = np.zeros(nu)
    d[:-1] += lu / 2
    d[1:] += lu / 2
    return d


Dx, Dy, Dz = dual(dx, g.shape[0]), dual(dy, g.shape[1]), dual(dz, g.shape[2])
Kx = mu * (Dy[None, :, None] * Dz[None, None, :]) / dx[:, None, None]
Ky = mu * (Dx[:, None, None] * Dz[None, None, :]) / dy[None, :, None]
Kz = mu * (Dx[:, None, None] * Dy[None, :, None]) / dz[None, None, :]
Kref = np.concatenate([np.broadcast_to(Kx, g.ex_shape).ravel(), np.broadcast_to(Ky, g.ey_shape).ravel(),
                       np.broadcast_to(Kz, g.ez_shape).ravel()])
print("(a) octant K_lin vs FIT diagonal: max rel diff %.2e" % np.max(np.abs(q.K_lin / Kref - 1)))

# (b) gauge
s = p.solve([0.1, -0.03], tol=1e-11)
gg = rng.standard_normal(g.n_nodes) * 50.0
gg[~p.free] = 0.0
t_old = [t.copy() for t in p._t]
p._t = [t + p.G @ (gg * (k + 1)) for k, t in enumerate(t_old)]
s2 = p.solve([0.1, -0.03], tol=1e-11)
dh = np.max(np.abs(s2.h - s.h)) / np.max(np.abs(s.h))
print("(b) gauge t+Gg: max |dh|/|h| %.2e, Psi rel diff %s" % (dh, np.abs(s2.psi / s.psi - 1)))
p._t = t_old

# (c) tangent against differences of the flux
h0 = s.h.copy()
nl = p._eval_nl(h0)
Kt = p._tangent(nl)
v = rng.standard_normal(g.n_edges) * np.abs(h0).max() * 1e-3
eps = 1e-4
bp, _ = p._flux(h0 + eps * v)
bm, _ = p._flux(h0 - eps * v)
fd = (bp - bm) / (2 * eps)
an = Kt @ v
print("(c) tangent K v vs central difference: rel err %.2e" % (np.linalg.norm(fd - an) / np.linalg.norm(an)))

# (d) energy directly
Hv = p._octant_H(s.h, np.arange(p.mat.size))
Hm = np.linalg.norm(Hv, axis=1)
B = p.mu_lin * Hm
wp = 0.5 * p.mu_lin * Hm ** 2
_, Hm_nl, B_nl, mus, mud, wp_nl = s.nlv
B[p.nl] = B_nl
wp[p.nl] = wp_nl
W_direct = 2 * float(np.sum(p._V8 * (B * Hm - wp)))
print("(d) W direct %.15e  W module %.15e  rel %.2e" % (W_direct, s.W, W_direct / s.W - 1))

# (e) Ampere on faces with normal along x (the winding's axis is y), on a 3 mm grid (nodes inside the winding)
p = ld_field_problem([ld_winding("562_14")], h=0.003, ext=0.1)
g = p.grid
w = p.sources[0]
th, P = w.thickness, w.bore[0]
ncurve = 20000
d = (np.arange(ncurve) + 0.5) / ncurve * th
cx, cz = w.centre


def inside_count(u, vv):
    """fraction of the sampled turns (wound shape: rounded rectangles) that enclose (u, vv) relative to the centre."""
    du = np.abs(u) - P
    dv = np.abs(vv) - P
    out = np.where((du > 0) | (dv > 0), np.hypot(np.maximum(du, 0), np.maximum(dv, 0)), np.maximum(du, dv))
    return np.mean(out[..., None] < d, axis=-1)


# circulation of h round faces in the (y, z) plane (normal x): edges y at (x_i, z_k), (x_i, z_k+1), edges z at y_j, y_j+1
h = 0.1 * p._t[0]                  # circ(h) = circ(t) since circ(G phi) = 0 identically
nx, ny, nz = g.shape
errs, cur_max, partial = [], 0.0, 0
sel_i = np.arange(nx)[np.abs(g.x - cx) < P + th + 0.01]
for i in sel_i:
    for j in range(ny - 1):
        ov = max(0.0, min(g.y[j + 1], w.span[1]) - max(g.y[j], w.span[0]))
        if ov == 0:
            continue
        for k in range(nz - 1):
            hy0 = h[g.edge_y(i, j, k)]; hy1 = h[g.edge_y(i, j, k + 1)]
            hz0 = h[g.edge_z(i, j, k)]; hz1 = h[g.edge_z(i, j + 1, k)]
            circ = hy0 + hz1 - hy1 - hz0       # counter-clockwise in (y, z) seen from +x
            # current through the face along +x: turns enclosing (x, z_k) but not (x, z_k+1), N I/l per unit length
            fr = inside_count(g.x[i] - cx, g.z[k] - cz) - inside_count(g.x[i] - cx, g.z[k + 1] - cz)
            I_face = 0.1 * w.turns / (w.span[1] - w.span[0]) * ov * fr
            cur_max = max(cur_max, abs(I_face))
            errs.append(abs(abs(circ) - abs(I_face)))
            if 1e-9 < abs(fr) < 1 - 1e-9:
                partial += 1
print("(e) %d faces cut the winding partially" % partial)
print("(e) Ampere on %d faces: max | |circ h| - |I_face| | = %.2e A (largest face current %.3f A; sampling error "
      "~ 1/20000 of a face's)" % (len(errs), max(errs), cur_max))
