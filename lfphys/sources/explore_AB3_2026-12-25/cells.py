# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Prototype of a permanent magnet with its material's demagnetisation curve (AB3 design, S29): each bar magnet is cut into
cuboid cells magnetised along the bar's axis, the field at every cell's centre is the closed form of all cells' charge
sheets, J = f(H) on the major curve or on a recoil line (Newton). Imported by the other prototypes; run on its own it
prints its checks."""
import argparse
import math

import numpy as np

from emag import MU0, Block, block_H, gl
from magnet_data import ALNICO5, FERRITE, NDFEB, Material

FINE = (48, 4, 2)          # cells of the half width and half thickness (sym=(1, 1)): the tables' resolution, 48 x 8 x 4 in all


class Bar:
    """A bar magnetised along its axis u (a unit vector along +x or -x of the lab), centre c, sides (L along the axis, W,
    T); cells n = (along, across, thick), graded towards the poles (``grade``: 0 even, towards 1 finer at the ends). ``sym``
    = (y, z): the state is even in the bar's own y (z), only the half y > 0 (z > 0) is cut into cells and its mirror images
    are summed; n then counts the cells of the half."""

    def __init__(self, c, u, L, W, T, mat, n=(24, 4, 2), sym=(0, 0), grade=0.8):
        self.c, self.u, self.L, self.W, self.T, self.mat, self.n = np.asarray(c, float), float(u), L, W, T, mat, n
        self.sym, self.hy, self.hz = sym, W / (1 + sym[0]) / n[1] / 2, T / (1 + sym[1]) / n[2] / 2
        self.img = [(p, q) for p in ((1, -1) if sym[0] else (1,)) for q in ((1, -1) if sym[1] else (1,))]
        e = 0.5 * L * np.sin(np.linspace(-math.pi / 2, math.pi / 2, n[0] + 1) * grade) / math.sin(0.5 * math.pi * grade)
        self.ex = e
        x = 0.5 * (e[1:] + e[:-1])
        hx = 0.5 * np.diff(e)
        self.y = (2 * np.arange(n[1]) + 1) * self.hy - (0 if sym[0] else W / 2)
        self.z = (2 * np.arange(n[2]) + 1) * self.hz - (0 if sym[1] else T / 2)
        X, Y, Z = np.meshgrid(x, self.y, self.z, indexing="ij")
        self.x = np.stack([X, Y, Z], -1).reshape(-1, 3)
        self.hx = np.repeat(hx, n[1] * n[2])
        self.vol = len(self.img) * 8 * self.hx * self.hy * self.hz
        self.J = np.full(len(self.x), mat.Br)
        self.hmin = np.full(len(self.x), 0.0)

    @property
    def pos(self):
        return self.x + self.c

    @property
    def moment(self):
        return self.u * float(np.sum(self.J * self.vol)) / MU0

    def H_unit(self, P):
        """(points, cells): H_x (A/m) at the points for J = 1 T in each cell (along +x); with the full vector too."""
        R = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)            # the cell's own x, y, z in the lab
        out = np.zeros((len(P), len(self.x), 3))
        for sy, sz in self.img:
            q = self.x * np.array([1, sy, sz]) + self.c
            for i in range(0, len(P), 1000):
                out[i:i + 1000] += block_H((P[i:i + 1000, None] - q[None]) @ R.T, (self.hy, self.hz, self.hx), 1 / MU0) @ R
        return out

    def Hx_unit(self, P):
        """The axial component alone of ``H_unit`` (the corner sum of arctangents: ten times cheaper than the whole vector)."""
        out = np.zeros((len(P), len(self.x)))
        for sy, sz in self.img:
            q = self.x * np.array([1, sy, sz]) + self.c
            for i in range(0, len(P), 1000):
                d = P[i:i + 1000, None] - q[None]
                a = 0.0
                for si in (1.0, -1.0):
                    w = d[..., 0] - si * self.hx
                    g, sgn = np.abs(w), np.where(w < 0, -1.0, 1.0)
                    for sj in (1.0, -1.0):
                        u = d[..., 1] - sj * self.hy
                        for sk in (1.0, -1.0):
                            v = d[..., 2] - sk * self.hz
                            a = a + si * sj * sk * np.arctan2(u * v * sgn, g * np.sqrt(u * u + v * v + w * w))
                out[i:i + 1000] += a / (4 * math.pi * MU0)
        return out

    def B(self, P):
        """B outside (T)."""
        P = np.asarray(P, float)
        s = P.reshape(-1, 3)
        return MU0 * self.u * np.einsum("ijk,j->ik", self.H_unit(s), self.J).reshape(P.shape)

    def charges(self, m=6):
        """Pole charges: nodes and sigma dS on every interface between cells along the axis and on the two faces."""
        n0, n1, n2 = self.n
        J = self.J.reshape(self.n)
        s = np.concatenate([-J[:1], J[:-1] - J[1:], J[-1:]]) * self.u / MU0
        t, w = gl(-0.5, 0.5, m)
        P, Q = [], []
        for j in range(n1):
            for k in range(n2):
                Y, Z = np.meshgrid(self.y[j] + 2 * t * self.hy, self.z[k] + 2 * t * self.hz, indexing="ij")
                a = np.outer(w, w).ravel() * 4 * self.hy * self.hz
                for sy, sz in self.img:
                    for i in range(n0 + 1):
                        P.append(np.stack([np.full(Y.size, self.ex[i]), sy * Y.ravel(), sz * Z.ravel()], -1))
                        Q.append(a * s[i, j, k])
        return np.concatenate(P) + self.c, np.concatenate(Q)


def solve(bars, Hext=0.0, tol=1e-10, history=True, blocks=None):
    """The bars' polarisations in each other's field (their axes parallel to x). ``history``: the lowest field each cell
    has met is kept (an irreversible loss). ``blocks``: a cache of the interaction matrices."""
    P = [b.pos for b in bars]

    def own(b):
        if not hasattr(b, "_own"):
            b._own = b.Hx_unit(b.pos)                 # a bar's action on itself does not depend on its place
        return b._own
    N = np.block([[own(bars[j]) if i == j else bars[j].u * bars[i].u * bars[j].Hx_unit(P[i]) for j in range(len(bars))] for i in range(len(bars))])
    k = np.cumsum([0] + [len(b.J) for b in bars])

    def law(H):
        o = [b.mat.J(H[i:j], np.minimum(b.hmin, H[i:j]) if history else b.hmin) for b, i, j in zip(bars, k[:-1], k[1:])]
        return np.concatenate([a[0] for a in o]), np.concatenate([a[1] for a in o])

    # the start: the last solution, else inside the curve; no iterate leaves the curve (H >= its zero of J)
    H = np.concatenate([getattr(b, "H", np.full(len(b.J), -0.8 * abs(getattr(b.mat, "Hmin", 0.0)))) for b in bars])
    J = H
    floor = np.concatenate([np.full(len(b.J), getattr(b.mat, "Hmin", -np.inf)) for b in bars])
    curved = np.isfinite(floor).any()
    I = np.eye(len(J))

    def sweep(H):
        """Nonlinear Gauss-Seidel: each cell's own equation solved by bisection in turn (N_ii < 0, J increasing: one root;
        the sweeps descend the bars' convex magnetic energy, so they lead back from any iterate)."""
        H = H.copy()
        j, _ = law(H)
        q = 0
        for b, i0, i1 in zip(bars, k[:-1], k[1:]):
            for i in range(i0, i1):
                rest = N[i] @ j - N[i, i] * j[i] + Hext_[i]
                hm = np.array([b.hmin[i - i0]])
                val = lambda h: float(b.mat.J(np.array([h]), np.minimum(hm, h) if history else hm)[0][0])
                lo, hi = rest - 1.3e6 * 1.5, rest + 1e3
                for _ in range(40):
                    q = 0.5 * (lo + hi)
                    if q - N[i, i] * val(q) - rest > 0:
                        hi = q
                    else:
                        lo = q
                H[i] = max(q, floor[i])
                j[i] = val(H[i])
        return H

    Hext_ = np.broadcast_to(np.asarray(Hext, float), H.shape)
    lim, last, bad = (5e3 if curved else math.inf), math.inf, 0
    for it in range(1000):                              # Newton with a bounded step; sweeps when it cycles on the kinks
        j, d = law(H)
        r = H - N @ j - Hext_
        e = float(np.max(np.abs(r)))
        if e < tol * 1e5:
            break
        bad = bad + 1 if e > 0.9 * last else 0
        last = min(e, last)
        if bad > 12:
            H, last, bad = sweep(sweep(H)), math.inf, 0
            continue
        dH = np.linalg.solve(I - N * d[None, :], -r)
        H = np.maximum(H + dH * min(1.0, lim / np.max(np.abs(dH))), floor)
    else:
        raise RuntimeError(f"no convergence ({e:.3g} A/m)")
    j, _ = law(H)
    for b, i, m in zip(bars, k[:-1], k[1:]):
        b.J = j[i:m]
        b.H = H[i:m]
        if history:
            b.hmin = np.minimum(b.hmin, H[i:m])
    return it


class isotropic:
    """The check's magnet: the bar's cells with J = Br x + chi mu0 H in every direction (a linear solve for the vectors)."""

    def __init__(self, bar, Br, chi):
        self.bar = bar
        T3 = self.tensor(bar.pos)
        n = len(bar.x)
        A = T3.transpose(0, 2, 1, 3).reshape(3 * n, 3 * n)
        r = np.zeros(3 * n)
        r[::3] = Br
        self.J = np.linalg.solve(np.eye(3 * n) - chi * MU0 * A, r).reshape(n, 3)

    def tensor(self, P):
        """(points, cells, 3, 3): H (A/m) of each cell for J = 1 T along x, y, z."""
        b = self.bar
        a, c = b.hy, b.hz
        out = np.empty((len(P), len(b.x), 3, 3))
        for j, (q, h) in enumerate(zip(b.pos, b.hx)):
            hs = (h, a, c)
            for e in range(3):
                R = np.eye(3)[[(e + 1) % 3, (e + 2) % 3, e]]
                out[:, j, :, e] = block_H((P - q) @ R.T, (hs[(e + 1) % 3], hs[(e + 2) % 3], hs[e]), 1 / MU0) @ R
        return out

    def __call__(self, P):
        return MU0 * np.einsum("ijke,je->ik", self.tensor(np.asarray(P, float)), self.J)


def force(b2, b1, m=6):
    """F (N) on b2 in the field of b1: sum of sigma dS B over b2's pole charges."""
    P, q = b2.charges(m)
    return (q[:, None] * b1.B(P)).sum(0)


def force_x(b2, b1, face=4, inner=2):
    """The axial component of ``force`` by the axial field alone: Gauss nodes face x face on the cells of the two pole faces,
    inner x inner on the interfaces within; the folded halves count once and are multiplied."""
    n0 = b2.n[0]
    J = b2.J.reshape(b2.n)
    s = np.concatenate([-J[:1], J[:-1] - J[1:], J[-1:]]) * b2.u / MU0
    P, Q = [], []
    for m, idx in ((face, (0, n0)), (inner, range(1, n0))):
        t, w = gl(-0.5, 0.5, m)
        Ty, Tz = np.meshgrid(2 * t * b2.hy, 2 * t * b2.hz, indexing="ij")
        a = np.outer(w, w).ravel() * 4 * b2.hy * b2.hz * len(b2.img)
        for i in idx:
            for j, y in enumerate(b2.y):
                for k, z in enumerate(b2.z):
                    P.append(np.stack([np.full(Ty.size, b2.ex[i]), y + Ty.ravel(), z + Tz.ravel()], -1))
                    Q.append(a * s[i, j, k])
    return float(np.concatenate(Q) @ (MU0 * b1.u * b1.Hx_unit(np.concatenate(P) + b2.c) @ b1.J))


def force_plane(b1, b2, x, half=0.12, n=20, p=8):
    """The same by Maxwell's stress over the plane x (the second method): F_x on the part at larger x."""
    t, w = gl(-1, 1, n, p)
    t, w = half * t ** 3, half * 3 * t ** 2 * w                     # nodes crowd to the axis
    Y, Z = np.meshgrid(t, t, indexing="ij")
    X = np.stack([np.full(Y.size, x), Y.ravel(), Z.ravel()], -1)
    B = b1.B(X) + b2.B(X)
    s = (B[:, 0] ** 2 - B[:, 1] ** 2 - B[:, 2] ** 2) / (2 * MU0)
    return -float(np.sum(np.outer(w, w).ravel() * s))


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    S = (0.060, 0.015, 0.006)
    print("(1) convergence: Alnico 5 bar 60 x 15 x 6 mm (supermagnete EDU-7) in open air: mean J over Br")
    for n in ((12, 3, 1), (24, 4, 2), (36, 6, 3), (48, 8, 4)):
        b = Bar((0, 0, 0), 1, *S, ALNICO5, n)
        it = solve([b])
        P = np.array([[0.03 + 0.01, 0, 0], [0.03 + 0.05, 0, 0]])
        print(f"  cells {n}: {np.sum(b.J * b.vol) / np.prod(S) / b.mat.Br:.5f}, B 10 / 50 mm before the pole "
              f"{1e3 * b.B(P)[0, 0]:.3f} / {1e3 * b.B(P)[1, 0]:.4f} mT, Newton {it}")
    ref = None
    for n, g in (((24, 2, 1), .8), (FINE, .95), ((72, 6, 3), .97)):
        b = Bar((0, 0, 0), 1, *S, ALNICO5, n, (1, 1), g)
        solve([b])
        P = np.array([[0.03 + v, 0, 0] for v in (.0005, .01, .05)])
        J = b.J.reshape(b.n)
        print(f"  a quarter of {n[0]} x {2 * n[1]} x {2 * n[2]} cells, graded {g}: {np.sum(b.J * b.vol) / np.prod(S) / b.mat.Br:.5f}, pole layer {1e3 * 2 * b.hx[-1]:.3f} mm thick "
              f"with J {J[-1].mean() / b.mat.Br:.3f} Br, B 0.5 / 10 / 50 mm " + " / ".join(f"{1e3 * v:.3f}" for v in b.B(P)[:, 0]) + " mT", flush=True)
    print("(2) a straight recoil magnet (Br 0.6 T, mu_rec 3.7) against the finite-integration solver "
          "(core.em.magnetostatics: Linear(3.7) with a current sheet Br/(mu0 mu_rec))")
    from lfphys.core.em import magnetostatics as ms
    mat = Material("line", 3.7, Br=0.6)
    b = Bar((0, 0, 0), 1, *S, mat, (48, 8, 4))
    solve([b])
    L, W, T = S
    # the cells with the same linear law in all three directions (the finite-integration block is isotropic)
    jx = isotropic(b, 0.6, 2.7)
    probes = np.array([[L / 2 + 0.010, 0, 0], [L / 2 + 0.030, 0, 0]])
    ax, iso = b.B(probes)[:, 0], jx(probes)[:, 0]
    fl = []
    for J3 in (None, jx):
        yy, wy = gl(-W / 2, W / 2, 8, 8)
        zz, wz = gl(-T / 2, T / 2, 8, 8)
        Y, Z = np.meshgrid(yy, zz, indexing="ij")
        X = np.stack([np.full(Y.size, 1e-6), Y.ravel(), Z.ravel()], -1)
        w2 = np.outer(wy, wz).ravel()
        if J3 is None:
            i0 = b.J.reshape(b.n)[b.n[0] // 2]
            fl.append(float(np.sum(w2 * b.B(X)[:, 0])) + float(i0.mean()) * W * T)
        else:
            fl.append(float(np.sum(w2 * jx(X)[:, 0])) + float(jx.J[:, 0].reshape(b.n)[b.n[0] // 2].mean()) * W * T)
    print(f"  cells, axial response only / isotropic: mid-section flux {1e6 * fl[0]:.4f} / {1e6 * fl[1]:.4f} uWb; B at 10 / 30 mm before the pole "
          f"{1e3 * ax[0]:.4f} / {1e3 * ax[1]:.4f} mT, {1e3 * iso[0]:.4f} / {1e3 * iso[1]:.4f} mT")
    res = []
    for h in (0.0015, 0.00075, 0.000375):
        half = lambda v, lim: (lambda g: g[g >= -1e-12])(ms.axis([-x for x in v] + [0] + v, h, -lim, lim, 1.15))
        g = ms.Grid(half([L / 2], 0.3), half([W / 2], 0.3), half([T / 2], 0.3))
        win = ms.Winding(0, (0, 0), (-L / 2, L / 2), (W / 2, T / 2), 0.0, 1.0)
        pr = ms.Magnetostatics(g, iron=[(ms.Box(-1, L / 2, -1, W / 2, -1, T / 2), ms.Linear(3.7))], sources=[win],
                               boundary={"y-": "neumann", "z-": "neumann"}, symmetry=8.0)
        s = pr.solve([0.6 / (MU0 * 3.7) * L])
        Bc = s.cell_B()
        inx = g.yc < W / 2, g.zc < T / 2
        flux = 4 * np.sum(Bc[0][np.ix_(*inx)][..., 0] * np.outer(g.dy[inx[0]], g.dz[inx[1]]))
        at = [int(np.argmin(np.abs(g.xc - p[0]))) for p in probes]           # the cells' centres themselves: no interpolation
        bx = [Bc[i, 0, 0, 0] / jx(np.array([[g.xc[i], g.yc[0], g.zc[0]]]))[0, 0] for i in at]
        res.append((flux, *bx))
        print(f"  FIT h {1e3 * h:g} mm ({g.n_nodes} nodes, {s.cpu:.1f} s): mid-section flux {1e6 * flux:.4f} uWb, B {1e3 * (g.xc[at[0]] - L / 2):.1f} / {1e3 * (g.xc[at[1]] - L / 2):.1f} mm before the pole over the isotropic cells' {bx[0]:.4f} / {bx[1]:.4f}")
    e = 2 * np.array(res[2]) - np.array(res[1])
    print(f"  FIT extrapolated (first order in h, the sheet between two cells): {1e6 * e[0]:.4f} uWb; the isotropic cells over it {fl[1] / e[0]:.4f}; "
          f"B's ratios {e[1]:.4f}, {e[2]:.4f}")
    print("(3) the force of two bars by the pole charges against Maxwell's stress on the plane between them; third law")
    for mt in (ALNICO5, NDFEB):
        for u2 in (1, -1):
            b1, b2 = Bar((-0.035, 0, 0), 1, *S, mt), Bar((0.035, 0.002, 0), u2, *S, mt)
            solve([b1]); solve([b2]); solve([b1, b2])
            f = force(b2, b1)
            print(f"  {mt.name[:8]:8s} {'attract' if u2 > 0 else 'repel':8s} gap 10 mm: F_x {f[0]:+.5f} N, reaction "
                  f"{force(b1, b2)[0]:+.5f} N, stress {force_plane(b1, b2, 0.0):+.5f} N")
        q = [Bar((x, 0, 0), 1, *S, mt, FINE, (1, 1), .95) for x in (-.035, .035)]
        solve([q[0]]); solve([q[1]]); solve(q)
        print(f"  {mt.name[:8]:8s} attract, folded 48 x 8 x 4 cells: force_x {force_x(q[1], q[0]):+.5f} N, with 6 x 6 nodes on every interface {force_x(q[1], q[0], 6, 6):+.5f}, "
              f"by the whole field {force(q[1], q[0], 3)[0]:+.5f} N", flush=True)


if __name__ == "__main__":
    main()
