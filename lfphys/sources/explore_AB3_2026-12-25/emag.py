# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Prototype of the engine step E-MAG (AB3 design, S29): the magnetic field of currents and magnets in open space, field
lines, forces and torques. The other prototypes of this folder import it; run on its own it prints its checks, each
closed form against a second method. Units SI; B in T; points (..., 3) in m."""
from __future__ import annotations

import argparse
import math

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy import constants as sc
from scipy.integrate import solve_ivp
from scipy.special import ellipe, ellipk

MU0 = sc.mu_0


def gl(a, b, n, panels=1):
    x, w = leggauss(n)
    e = np.linspace(a, b, panels + 1)
    m, h = 0.5 * (e[1:] + e[:-1]), 0.5 * (e[1:] - e[:-1])
    return (m[:, None] + h[:, None] * x).ravel(), (h[:, None] * w).ravel()


# ---------------------------------------------------------------------------------------------- straight segments, paths
def segment_B(P1, P2, X, I=1.0):
    """B of a straight filament from P1 to P2 (closed form, no cancellation off the line's own interior)."""
    r1 = np.asarray(X, float) - np.asarray(P1, float)
    r2 = np.asarray(X, float) - np.asarray(P2, float)
    n1 = np.linalg.norm(r1, axis=-1)
    n2 = np.linalg.norm(r2, axis=-1)
    den = n1 * n2 * (n1 * n2 + np.sum(r1 * r2, axis=-1))
    with np.errstate(divide="ignore", invalid="ignore"):
        k = MU0 * I / (4 * math.pi) * (n1 + n2) / den
    return np.nan_to_num(k)[..., None] * np.cross(r1, r2)


class Path:
    """A closed or open polyline of filaments carrying I (a wire with its return leads)."""

    def __init__(self, points, I=1.0, closed=False):
        self.p = np.asarray(points, float)
        if closed:
            self.p = np.vstack([self.p, self.p[:1]])
        self.I = float(I)

    def B(self, X):
        X = np.asarray(X, float)
        return sum(segment_B(a, b, X, self.I) for a, b in zip(self.p[:-1], self.p[1:]))

    def nodes(self, n=24, panels=4):
        """Quadrature nodes along the path: positions and I dl (for the force of an outer field on it)."""
        X, L = [], []
        for a, b in zip(self.p[:-1], self.p[1:]):
            s, w = gl(0.0, 1.0, n, panels)
            X.append(a + s[:, None] * (b - a))
            L.append(self.I * w[:, None] * (b - a))
        return np.concatenate(X), np.concatenate(L)


def frame(axis):
    e3 = np.asarray(axis, float) / np.linalg.norm(axis)
    ref = np.array([1.0, 0, 0]) if abs(e3[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = ref - ref @ e3 * e3
    e1 /= np.linalg.norm(e1)
    return np.stack([e1, np.cross(e3, e1), e3])


# ---------------------------------------------------------------------------------------------------- axisymmetric sources
def loop_rz(R, r, z, I=1.0):
    """(B_r, B_z) of a circular loop by complete elliptic integrals (series on the axis for B_r)."""
    r, z = np.broadcast_arrays(np.asarray(r, float), np.asarray(z, float))
    D = (R + r) ** 2 + z * z
    d = (R - r) ** 2 + z * z
    m = 4 * R * r / D
    K, E = ellipk(m), ellipe(m)
    c = MU0 * I / (2 * math.pi * np.sqrt(D))
    Bz = c * (K + (R * R - r * r - z * z) / d * E)
    with np.errstate(divide="ignore", invalid="ignore"):
        Br = c * z / r * (-K + (R * R + r * r + z * z) / d * E)
    lead = 3 * MU0 * I * R * R * r * z / (4 * (R * R + z * z) ** 2.5)
    return np.where(m < 1e-6, lead, Br), Bz


def cel(kc, p, c, s):
    """Bulirsch's generalised complete elliptic integral ∫₀^{π/2} (c cos² + s sin²)/((cos² + p sin²)√(cos² + kc² sin²))
    dφ, vectorised (p > 0)."""
    kc, p, c, s = (np.array(v, float) for v in np.broadcast_arrays(kc, p, c, s))
    k = np.abs(kc)
    em = np.ones_like(k)
    p = np.sqrt(p)
    s = s / p
    f = c.copy()
    c = c + s / p
    g = k / p
    s = 2 * (s + f * g)
    p = g + p
    g = em.copy()
    em = k + em
    kk = k.copy()
    for _ in range(60):
        if np.all(np.abs(g - k) <= g * 1e-9):
            break
        k = 2 * np.sqrt(kk)
        kk = k * em
        f = c.copy()
        c = c + s / p
        g = kk / p
        s = 2 * (s + f * g)
        p = g + p
        g = em.copy()
        em = k + em
    return (math.pi / 2) * (s + c * em) / (em * (em + p))


def sheet_rz(a, h, K, r, z):
    """(B_r, B_z) of a cylindrical current sheet of radius a, length h, K A/m (an ideal solenoid's K = N I/h, an axially
    magnetised cylinder's K = M: B, also inside it): Derby & Olbert (2010), eqs. with Bulirsch's cel."""
    r, z = np.broadcast_arrays(np.asarray(r, float), np.asarray(z, float))
    B0 = MU0 * K / math.pi
    g = (a - r) / (a + r)
    Br = Bz = 0.0
    for sgn in (1, -1):
        zs = z + sgn * h / 2
        q = np.sqrt(zs ** 2 + (r + a) ** 2)
        kc = np.sqrt((zs ** 2 + (a - r) ** 2)) / q
        Br = Br + sgn * a / q * cel(kc, 1.0, 1.0, -1.0)
        g2 = np.where(g == 0, 1e-30, g * g)
        Bz = Bz + sgn * zs / q * cel(kc, g2, 1.0, g)
    return B0 * Br, B0 * a / (a + r) * Bz


class Axi:
    """An axisymmetric source (loop, sheet, thick coil) posed at ``centre`` along ``axis``."""

    def __init__(self, rz, centre=(0, 0, 0), axis=(0, 0, 1)):
        self.rz, self.c, self.F = rz, np.asarray(centre, float), frame(axis)

    def B(self, X):
        p = (np.asarray(X, float) - self.c) @ self.F.T
        r = np.hypot(p[..., 0], p[..., 1])
        Br, Bz = self.rz(r, p[..., 2])
        with np.errstate(divide="ignore", invalid="ignore"):
            u = np.where(r > 0, p[..., 0] / r, 1.0)
            v = np.where(r > 0, p[..., 1] / r, 0.0)
        return np.stack([Br * u, Br * v, Bz], -1) @ self.F


def loop(R, I, **kw):
    return Axi(lambda r, z: loop_rz(R, r, z, I), **kw)


def solenoid(R, h, N, I, **kw):
    return Axi(lambda r, z: sheet_rz(R, h, N * I / h, r, z), **kw)


def cylinder_magnet(a, h, J, **kw):
    return Axi(lambda r, z: sheet_rz(a, h, J / MU0, r, z), **kw)


def turns(R, zs, I, **kw):
    """Discrete circular turns at the axial places zs (LD's coil 516 242: 30 turns that can be pulled apart)."""
    def rz(r, z):
        b = [loop_rz(R, r, z - z0, I) for z0 in zs]
        return sum(x[0] for x in b), sum(x[1] for x in b)
    return Axi(rz, **kw)


# --------------------------------------------------------------------------------------------------------- block magnets
def block_H(X, half, M):
    """H (A/m) of a cuboid of half-sides ``half`` = (a, b, c) magnetised along its own z by M (A/m): the closed form of the
    two charge sheets ±M on its ends, valid inside and outside."""
    X = np.asarray(X, float)
    a, b, c = half
    H = np.zeros(X.shape)
    for k, sk in ((c, 1.0), (-c, -1.0)):
        w = X[..., 2] - k
        for i, si in ((a, 1.0), (-a, -1.0)):
            u = X[..., 0] - i
            for j, sj in ((b, 1.0), (-b, -1.0)):
                v = X[..., 1] - j
                R = np.sqrt(u * u + v * v + w * w)
                s = sk * si * sj
                # ln(R + v) with the reflected form where v < 0 (its cancelling constant drops out of the corner sum only
                # with ln(u² + w²), kept here)
                with np.errstate(divide="ignore", invalid="ignore"):
                    lv = np.where(v >= 0, np.log(R + v), np.log((u * u + w * w) / (R - v)))
                    lu = np.where(u >= 0, np.log(R + u), np.log((v * v + w * w) / (R - u)))
                H[..., 0] -= s * np.where(np.isfinite(lv), lv, 0.0)
                H[..., 1] -= s * np.where(np.isfinite(lu), lu, 0.0)
                H[..., 2] += s * np.arctan2(u * v * np.where(w < 0, -1.0, 1.0), np.abs(w) * R)   # the principal branch
    return M / (4 * math.pi) * H


class Block:
    """A uniformly magnetised cuboid (half-sides in its own frame, J = µ₀M along its own z), posed by its centre and axes
    (rows: the block's own x, y, z in the lab)."""

    def __init__(self, half, J, centre=(0, 0, 0), axes=np.eye(3)):
        self.half, self.J, self.c, self.F = tuple(half), float(J), np.asarray(centre, float), np.asarray(axes, float)
        self.M = self.J / MU0
        self.moment = self.M * 8 * np.prod(self.half) * self.F[2]

    def local(self, X):
        return (np.asarray(X, float) - self.c) @ self.F.T

    def inside(self, X):
        return np.all(np.abs(self.local(X)) < np.array(self.half), axis=-1)

    def B(self, X):
        p = self.local(X)
        H = block_H(p, self.half, self.M)
        B = MU0 * H
        B[..., 2] += self.J * np.all(np.abs(p) < np.array(self.half), axis=-1)
        return B @ self.F

    def pole_nodes(self, n=10, panels=2):
        """Quadrature nodes on the two pole faces with their charges σ dS (A·m)."""
        a, b, c = self.half
        x, wx = gl(-a, a, n, panels)
        y, wy = gl(-b, b, n, panels)
        X, Y = np.meshgrid(x, y, indexing="ij")
        W = np.outer(wx, wy)
        P = [np.stack([X, Y, np.full_like(X, s * c)], -1).reshape(-1, 3) for s in (1, -1)]
        q = np.concatenate([self.M * W.ravel(), -self.M * W.ravel()])
        return np.concatenate(P) @ self.F + self.c, q

    def sheet_nodes(self, n=10, panels=2):
        """Quadrature nodes on the four sides with their bound current K dS = M × n̂ dS (the second method of the force)."""
        a, b, c = self.half
        z, wz = gl(-c, c, n, panels)
        out = []
        for (h, o, ax) in ((a, b, 0), (b, a, 1)):
            t, wt = gl(-o, o, n, panels)
            T, Z = np.meshgrid(t, z, indexing="ij")
            W = np.outer(wt, wz).ravel()
            for s in (1, -1):
                p = np.zeros((T.size, 3))
                p[:, ax], p[:, 1 - ax], p[:, 2] = s * h, T.ravel(), Z.ravel()
                nrm = np.zeros(3)
                nrm[ax] = s
                K = np.cross([0, 0, self.M], nrm)
                out.append((p, W[:, None] * K))
        return (np.concatenate([o[0] for o in out]) @ self.F + self.c, np.concatenate([o[1] for o in out]) @ self.F)


class Uniform:
    def __init__(self, B):
        self.b = np.asarray(B, float)

    def B(self, X):
        return np.broadcast_to(self.b, np.asarray(X).shape).copy()


class Dipole:
    def __init__(self, m, centre=(0, 0, 0)):
        self.m, self.c = np.asarray(m, float), np.asarray(centre, float)

    def B(self, X):
        r = np.asarray(X, float) - self.c
        n = np.linalg.norm(r, axis=-1)[..., None]
        return MU0 / (4 * math.pi) * (3 * r * np.sum(r * self.m, -1)[..., None] / n ** 5 - self.m / n ** 3)


class Sum:
    def __init__(self, *s):
        self.s = s

    def B(self, X):
        return sum(q.B(X) for q in self.s)


# ------------------------------------------------------------------------------------------------------ forces and torques
def force_on_poles(mag, src, about=None, **kw):
    """(F, torque about ``about``) on a uniformly magnetised block in the field of ``src``: ∮(M·n̂)B dS over its pole faces."""
    X, q = mag.pole_nodes(**kw)
    f = q[:, None] * src.B(X)
    o = mag.c if about is None else np.asarray(about, float)
    return f.sum(0), np.cross(X - o, f).sum(0)


def force_on_sheet(mag, src, about=None, **kw):
    """The same by the bound current: ∫(M × n̂) × B dS over the sides (the torque about ``about``)."""
    X, K = mag.sheet_nodes(**kw)
    f = np.cross(K, src.B(X))
    o = mag.c if about is None else np.asarray(about, float)
    return f.sum(0), np.cross(X - o, f).sum(0)


def force_on_path(path, src, about=(0, 0, 0), **kw):
    X, Idl = path.nodes(**kw)
    f = np.cross(Idl, src.B(X))
    return f.sum(0), np.cross(X - np.asarray(about, float), f).sum(0)


# --------------------------------------------------------------------------------------------------------------- field lines
def field_line(src, x0, length, sign=1, rtol=1e-9, stop=None, n=None):
    """A field line through x0: dx/ds = ±B/|B| by DOP853, up to the arc ``length`` or a stop function's zero."""
    def f(s, x):
        b = src.B(x)
        return sign * b / np.linalg.norm(b)
    ev = []
    if stop is not None:
        stop.terminal = True
        ev = [stop]
    s = solve_ivp(f, (0, length), np.asarray(x0, float), method="DOP853", rtol=rtol, atol=1e-12, events=ev,
                  dense_output=n is not None)
    if n is None:
        return s.t, s.y.T
    t = np.linspace(0, s.t[-1], n)
    return t, s.sol(t).T


# ------------------------------------------------------------------------------------------------------------------- checks
def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    rng = np.random.default_rng(1)
    out = []

    def rep(name, a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        e = float(np.max(np.abs(a - b)) / np.max(np.abs(b)))
        out.append((name, e))
        print(f"{name:88s} {e:9.2e}")

    print("relative differences (largest component against the largest component)")
    # 1 a long wire
    X = np.array([[0.02, 0, 0.0]])
    rep("segment of 200 m against the infinite wire mu0 I/(2 pi r), r = 2 cm",
        segment_B([0, 0, -100], [0, 0, 100], X, 5.0)[0, 1], MU0 * 5 / (2 * math.pi * 0.02))
    # 2 a loop as a polygon and by elliptic integrals
    R = 0.04
    P = rng.uniform(-0.1, 0.1, (200, 3))
    P = P[(np.abs(np.hypot(P[:, 0], P[:, 1]) - R) > 0.01) | (np.abs(P[:, 2]) > 0.01)]
    n = 4000
    ph = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    rad = R * math.sqrt((2 * math.pi / n) / math.sin(2 * math.pi / n))     # the polygon of equal area
    poly = Path(np.stack([rad * np.cos(ph), rad * np.sin(ph), 0 * ph], -1), 3.0, closed=True)
    rep("loop by elliptic integrals against a polygon of 4000 segments", loop(R, 3.0).B(P), poly.B(P))
    # 3 the sheet against the quadrature of loops, in and out
    a, h = 0.0075, 0.03
    Q = rng.uniform(-0.04, 0.04, (300, 3))
    rr = np.hypot(Q[:, 0], Q[:, 1])
    Q = Q[np.abs(rr - a) > 0.002]
    zq, wq = gl(-h / 2, h / 2, 16, 40)
    rr = np.hypot(Q[:, 0], Q[:, 1])
    quad = [sum(w * loop_rz(a, rr, Q[:, 2] - z, 1.3 / MU0)[k] for z, w in zip(zq, wq)) for k in (0, 1)]
    cf = sheet_rz(a, h, 1.3 / MU0, rr, Q[:, 2])
    rep("cylindrical sheet (Derby-Olbert, cel) against 640 loops, inside and outside: B_r", cf[0], quad[0])
    rep("  the same, B_z", cf[1], quad[1])
    z = np.linspace(-0.05, 0.05, 41)
    ax = 0.65 * ((z + h / 2) / np.hypot(z + h / 2, a) - (z - h / 2) / np.hypot(z - h / 2, a))
    rep("  on the axis against (B_r/2)[...]", sheet_rz(a, h, 1.3 / MU0, 0 * z, z)[1], ax)
    # 4 the block against its bound current as rectangles of filaments
    half = (0.0075, 0.003, 0.03)
    b = Block(half, 1.2)
    P = rng.uniform(-0.05, 0.05, (300, 3))
    d = np.max(np.abs(P) - np.array(half), axis=1)
    P = P[np.abs(d) > 0.002]
    inner = rng.uniform(-1, 1, (40, 3)) * (np.array(half) - 0.0015)
    P = np.concatenate([P, inner])
    zq, wq = gl(-half[2], half[2], 16, 40)
    A, Bh = half[0], half[1]
    ref = np.zeros_like(P)
    for z0, w0 in zip(zq, wq):
        c = np.array([[A, -Bh, z0], [A, Bh, z0], [-A, Bh, z0], [-A, -Bh, z0]])
        ref += Path(c, b.M * w0, closed=True).B(P)
    rep("block magnet's closed form against 640 rectangular turns, outside", b.B(P[:-40]), ref[:-40])
    rep("  the same inside, 40 points (B = mu0 H + J)", b.B(P[-40:]), ref[-40:])
    far = rng.normal(size=(20, 3))
    far = 1.0 * far / np.linalg.norm(far, axis=1)[:, None]
    rep("block at 1 m against its dipole (the next multipole ~ (L/r)^2 = 0.9e-3)", b.B(far), Dipole(b.moment).B(far))
    # 5 div B and curl B of the block outside, by differences
    x0 = np.array([0.012, 0.007, 0.02])
    e = 1e-5
    J = np.stack([(b.B(x0 + e * v) - b.B(x0 - e * v)) / (2 * e) for v in np.eye(3)])
    print(f"{'  block: div B and |curl B| over |grad B| (central differences, 10 um)':88s} "
          f"{abs(np.trace(J)) / np.linalg.norm(J):9.2e} {np.linalg.norm(J - J.T) / np.linalg.norm(J):9.2e}")
    # 6 the force between two blocks: poles, bound currents, the dipoles, and the derivative of the energy
    b2 = Block(half, 1.2, centre=(0.002, 0.001, 0.075))
    F1, T1 = force_on_poles(b2, b)
    F2, T2 = force_on_sheet(b2, b, n=12, panels=6)
    rep("force between two bars 15 mm apart, shifted: poles against bound currents", F1, F2)
    rep("  the torque about the magnet's centre", T1, T2)
    F3, _ = force_on_poles(b, b2)
    rep("  Newton's third law (action against reaction)", F1, -F3)
    # 7 Vokoun 2009: contact force of two cylinders
    for L in (0.003, 0.006, 0.009):
        aa, M = 0.0015, 0.859e6
        # F = ∮ σ B_z dS over the second magnet's two poles, the first's field by cel, the near pole at contact
        r, w = gl(0, aa, 24, 6)
        g = 1e-9
        Bz1 = sheet_rz(aa, L, M, r, L / 2 + g)[1]
        Bz2 = sheet_rz(aa, L, M, r, L / 2 + L)[1]
        F = 2 * math.pi * np.sum(w * r * M * (Bz1 - Bz2))
        print(f"  contact force of two cylinders 3 mm x {1e3 * L:.0f} mm, M 0.859 MA/m: {F:.3f} N")
    # 8 two parallel wires
    I = 10.0
    w1 = Path([[0, 0, -50], [0, 0, 50]], I)
    w2 = Path([[0.02, 0, -0.15], [0.02, 0, 0.15]], I)
    F, _ = force_on_path(w2, w1)
    rep("force on 30 cm of a wire 2 cm from a long one, 10 A each, against mu0 I^2 l/(2 pi d)", F[0],
        -MU0 * I * I * 0.3 / (2 * math.pi * 0.02))
    # 9 field lines: a dipole's r = L sin^2(theta); a cylinder's flux function constant along the line
    dp = Dipole((0, 0, 1.0))
    _, y = field_line(dp, (0.1, 0, 0), 0.12)
    r = np.linalg.norm(y, axis=1)
    rep("a dipole's field line: r/sin^2(theta) constant", r / (np.hypot(y[:, 0], y[:, 1]) / r) ** 2, 0.1)
    from lfphys.core.em.induction import Cylinder
    cyl = cylinder_magnet(a, h, 1.3)
    _, y = field_line(cyl, (0.02, 0, 0), 0.018)                   # it ends before the magnet's side
    psi = np.hypot(y[:, 0], y[:, 1]) * Cylinder(a, h, 1.3).A_phi(np.hypot(y[:, 0], y[:, 1]), y[:, 2])
    rep("a cylinder magnet's field line: r A_phi (induction.Cylinder) constant along it", psi, psi[0])
    # 10 the engine's own B_r
    rep("sheet B_r against induction.Cylinder.B_r", sheet_rz(a, h, 1.3 / MU0, 0.02, z)[0],
        Cylinder(a, h, 1.3).B_r(0.02, z))
    # cost
    import time
    X = rng.uniform(-0.2, 0.2, (100000, 3))
    for name, s in (("segment path of 4", Path([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], 1, True)),
                    ("cylindrical sheet", cyl), ("block", b), ("30 loops", turns(0.04, np.linspace(-.2, .2, 30), 1.0))):
        t = time.perf_counter()
        s.B(X)
        print(f"  cost: {name:22s} {1e6 * (time.perf_counter() - t) / len(X):7.3f} us per point")


if __name__ == "__main__":
    main()
