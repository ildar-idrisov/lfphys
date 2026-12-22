# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4 E-RP: the carried fields on posed mirrors, by methods that share no convention with the engine.

(a) The ideal mirror against the perfect conductor's closed form E_r = -E_i + 2 (N . E_i) N (the tangential field
    reverses, the normal one stays) on skew rays at a tilted, decentred concave sphere and paraboloid.
(b) A bare metal (aluminium, silver, gold) against a 4 x 4 boundary-value solve of my own: the reflected and the
    transmitted plane waves (the latter with its complex wave vector, Im k_z > 0) fitted to the continuity of the
    tangential E and H, with no s/p sign convention at all; random skew rays and random elliptical fields at a tilted
    flat mirror and at a decentred concave one.
(c) The same boundary-value solve for a dielectric (N-SF11) face under total internal reflection (the phase of r_s and
    r_p: the evanescent branch).
(d) A metal under a dielectric film: |r_s|^2, |r_p|^2 by an Abeles matrix method of my own in the exp(+i w t),
    n - i k convention (the opposite of the engine's), against the traced powers of s and p fields.

Usage (Docker, snapshot at /lf):  python check_fields.py [--out FILE]
"""
import argparse
import json
import math

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

import numpy as np  # noqa: E402

from lfphys.core.optics import rays as R  # noqa: E402

rng = np.random.default_rng(20261222)
res = {}


def skew(m, z0=-60.0, spread=4.0, reach=12.0, cx=0.0, cy=0.0):
    P = np.column_stack([cx + rng.uniform(-spread, spread, m), cy + rng.uniform(-spread, spread, m), np.full(m, z0)])
    tg = np.column_stack([cx + rng.uniform(-reach, reach, m), cy + rng.uniform(-reach, reach, m), np.zeros(m)])
    D = tg - P
    return P, D / np.linalg.norm(D, axis=1)[:, None]


def random_fields(D):
    """Two random complex (elliptical) fields normal to each ray."""
    m = len(D)
    E = rng.normal(size=(m, 2, 3)) + 1j * rng.normal(size=(m, 2, 3))
    E -= np.einsum("ikj,ij->ik", E, D)[:, :, None] * D[:, None, :]
    return E


def normal_at(srf, P):
    """The unit normal (global) of a posed quadric at the global points P: grad F of my own, F = c (x^2 + y^2 +
    (1 + K) z^2) - 2 z, in the local frame."""
    q = srf.pose.to_local(P)
    c, K = srf.shape.c, srf.shape.K
    g = np.stack([c * q[:, 0], c * q[:, 1], c * (1 + K) * q[:, 2] - 1.0], axis=1)
    g /= np.linalg.norm(g, axis=1)[:, None]
    return srf.pose.vectors_to_global(g)


def pairs(r):
    """(parent, child) segment indices of every reflection."""
    k = np.flatnonzero(r.parent >= 0)
    return r.parent[k], k


# (a) the ideal mirror -----------------------------------------------------------------------------------------------
worst_a = 0.0
for K in (0.0, -1.0):
    srf = R.PosedSurface(R.Quadric(-150.0, K), R.Pose((3.0, -2.0, 0.0), (0.15, -0.25, 1.0)), R.Circle(25.0), "mirror")
    P, D = skew(400, cx=3.0, cy=-2.0)
    E = random_fields(D)
    r = R.trace_scene(R.Scene([srf]), 550.0, P, D, fields=E, keep_fields=True)
    pa, ch = pairs(r)
    N = normal_at(srf, r.P1[pa])
    for j in range(2):
        Ei = r.fields0[pa, j]
        ref = -Ei + 2 * np.einsum("ij,ij->i", N, Ei)[:, None] * N
        worst_a = max(worst_a, float(np.max(np.abs(r.fields0[ch, j] - ref))))
res["a_ideal_mirror_max_abs_dev"] = worst_a
print(f"(a) ideal mirror vs E_r = -E_i + 2(N.E_i)N on {len(pa)} skew rays x 2 fields x 2 shapes: max |dev| = "
      f"{worst_a:.2e}")


# (b), (c) the boundary-value solve ------------------------------------------------------------------------------------
def bvp_reflect(kin, Ein, N, n1, n2c):
    """The reflected field (3,) at a plane interface: incident unit wave vector kin in a medium of real index n1,
    field Ein; N the unit normal pointing into the second medium (complex index n2c, n + i kappa, exp(-i w t)).
    Unknowns: the reflected field in a basis normal to k_r (2) and the transmitted field normal to k_t (2); equations:
    the tangential E and H continuous (4 of the 6 components; solved by least squares over all 6)."""
    N = N / np.linalg.norm(N)
    if np.dot(kin, N) < 0:
        N = -N
    kt_tan = n1 * (kin - np.dot(kin, N) * N)  # the tangential wave vector (units of k0), conserved
    kr = kin - 2 * np.dot(kin, N) * N
    kz = np.sqrt(complex(n2c * n2c - np.dot(kt_tan, kt_tan)))
    if kz.imag < 0 or (kz.imag == 0 and kz.real < 0):
        kz = -kz
    Kt = kt_tan + kz * N  # complex wave vector in the second medium (units of k0)
    # bases normal to the wave vectors (any, no sign convention)
    a1 = np.cross(kr, N)
    if np.linalg.norm(a1) < 1e-12:
        a1 = np.cross(kr, [1.0, 0.0, 0.0]) if abs(kr[0]) < 0.9 else np.cross(kr, [0.0, 1.0, 0.0])
    a1 = a1 / np.linalg.norm(a1)
    a2 = np.cross(kr, a1)
    b1 = a1.astype(complex)  # s is normal to the plane of incidence, so normal to Kt too
    b2 = np.cross(Kt, b1)
    b2 = b2 / np.sqrt(np.dot(b2, b2))

    def H(k, e):  # H ~ k x E (k in units of k0, including the index)
        return np.cross(k, e)

    def tan(v):
        return v - np.dot(v, N) * N
    # unknowns x = (r1, r2, t1, t2): tan(Ein + r1 a1 + r2 a2) = tan(t1 b1 + t2 b2), same for H
    cols = []
    for v, k, sgn in ((a1, n1 * kr, 1), (a2, n1 * kr, 1), (b1, Kt, -1), (b2, Kt, -1)):
        cols.append(np.concatenate([sgn * tan(v), sgn * tan(H(k, v))]))
    A = np.stack(cols, axis=1)
    rhs = -np.concatenate([tan(Ein), tan(H(n1 * kin, Ein))])
    x, *_ = np.linalg.lstsq(A, rhs, rcond=None)
    resid = float(np.max(np.abs(A @ x - rhs)))
    return x[0] * a1 + x[1] * a2, resid


worst_b, worst_res = {}, 0.0
for mat in ("al_rakic", "ag_johnson_christy", "au_johnson_christy"):
    M = R.Material(mat)
    worst_b[mat] = 0.0
    for lam in (450.0, 550.0, 650.0):
        n2c = complex(M.n(lam), M.kappa(lam))
        for srf in (R.PosedSurface(R.Quadric(), R.Pose.rotated((1.0, 2.0, 0.0), rx=35.0, ry=-20.0), R.Circle(40.0),
                                   "mirror", coating=R.Coating(M)),
                    R.PosedSurface(R.Quadric(-120.0), R.Pose((4.0, 0.0, 0.0), (0.1, 0.3, 1.0)), R.Circle(25.0),
                                   "mirror", coating=R.Coating(M))):
            P, D = skew(60)
            E = random_fields(D)
            r = R.trace_scene(R.Scene([srf]), lam, P, D, fields=E, keep_fields=True)
            pa, ch = pairs(r)
            N = normal_at(srf, r.P1[pa]) if srf.shape.c != 0 else np.repeat(srf.pose.matrix[:, 2][None], len(pa), 0)
            for i in range(len(pa)):
                for j in range(2):
                    ref, rr = bvp_reflect(r.D[pa[i]], r.fields0[pa[i], j], N[i], 1.0, n2c)
                    worst_res = max(worst_res, rr)
                    worst_b[mat] = max(worst_b[mat], float(np.max(np.abs(r.fields0[ch[i], j] - ref))))
res["b_metal_vs_bvp_max_abs_dev"] = worst_b
res["b_bvp_residual"] = worst_res
print(f"(b) bare metal vs my boundary-value solve (360 rays x 2 fields per metal): max |dev| {worst_b}; "
      f"solve residual {worst_res:.1e}")

# (b') the same at a back-silvered interface: glass N-BK7 -> silver (the incidence medium's real index)
BK7 = R.Material("schott_n_bk7")
AG = R.Material("ag_johnson_christy")
lam = 550.0
sc = R.Scene(R.plate(R.Pose.rotated(rx=-30.0), 4.0, 30.0, BK7, back="mirror", coating=R.Coating(AG)))
P, D = skew(40, z0=-30.0, spread=2.0, reach=3.0)
r = R.trace_scene(sc, lam, P, D, fields=random_fields(D), keep_fields=True, floor=1e-12)
k = np.flatnonzero(r.born == R.MIRROR_REFLECT)
worst = 0.0
Nb = sc.surfaces[1].pose.matrix[:, 2]
for c in k:
    p = r.parent[c]
    for j in range(2):
        ref, _ = bvp_reflect(r.D[p], r.fields0[p, j], Nb, BK7.n(lam), complex(AG.n(lam), AG.kappa(lam)))
        worst = max(worst, float(np.max(np.abs(r.fields0[c, j] - ref))))
res["b_backsilvered_vs_bvp_max_abs_dev"] = worst
print(f"(b') silver seen through N-BK7, {len(k)} mirror reflections: max |dev| = {worst:.2e}")

# (c) total internal reflection inside an N-SF11 prism
SF11 = R.Material("schott_n_sf11")
sc = R.Scene(R.prism(R.Pose(), 60.0, 30.0, 20.0, SF11, base="refract", ends="stop"))
P, D = skew(300, z0=-40.0, spread=3.0, reach=6.0)
D = np.column_stack([D[:, 0], D[:, 1] - 0.35, D[:, 2]])
D /= np.linalg.norm(D, axis=1)[:, None]
r = R.trace_scene(sc, 550.0, P, D, fields=random_fields(D), keep_fields=True, floor=1e-9)
k = np.flatnonzero(r.born == R.TIR_REFLECT)
worst = 0.0
nsf = SF11.n(550.0)
for c in k:
    p = r.parent[c]
    Ns = sc.surfaces[int(r.surface[p])].pose.matrix[:, 2]
    for j in range(2):
        ref, _ = bvp_reflect(r.D[p], r.fields0[p, j], Ns, nsf, 1.0 + 0j)
        worst = max(worst, float(np.max(np.abs(r.fields0[c, j] - ref))))
res["c_tir_vs_bvp_max_abs_dev"] = worst
res["c_tir_count"] = int(len(k))
print(f"(c) total internal reflection in N-SF11, {len(k)} reflections: max |dev| = {worst:.2e}")


# (d) a film over the metal: an Abeles method in the exp(+i w t), n - i k convention ---------------------------------
def abeles(n0, films, nsub, th0, lam, pol):
    """|r|^2 of a stack, Macleod's characteristic matrices with tilted admittances (exp(+i w t), N = n - i k)."""
    s0 = n0 * math.sin(th0)

    def cos_t(N):
        c = np.sqrt(1 - (s0 / N) ** 2 + 0j)
        return c if c.imag <= 0 else -c  # the exp(+i w t) decaying branch: N cos t in the 4th quadrant

    def eta(N):
        c = cos_t(N)
        return N * c if pol == "s" else N / c
    Mx = np.eye(2, dtype=complex)
    for N, d in films:
        dlt = 2 * math.pi * N * cos_t(N) * d / lam
        Mx = Mx @ np.array([[np.cos(dlt), 1j * np.sin(dlt) / eta(N)], [1j * eta(N) * np.sin(dlt), np.cos(dlt)]])
    B, C = Mx @ np.array([1.0, eta(nsub)])
    e0 = eta(n0 + 0j)
    rr = (e0 * B - C) / (e0 * B + C)
    return abs(rr) ** 2


worst_d = 0.0
sio2, mgf2 = R.Material("sio2_film_gao"), R.Material("mgf2_film_rodriguez")
AL = R.Material("al_rakic")
for coat in (R.Coating(AL, ((sio2, 95.0),)), R.Coating(AG, ((mgf2, 120.0), (sio2, 40.0)))):
    for lam in (450.0, 550.0, 650.0):
        for deg in (0.0, 20.0, 45.0, 70.0):
            srf = R.PosedSurface(R.Quadric(), R.Pose.rotated(rx=deg), R.Circle(30.0), "mirror", coating=coat)
            E = np.array([[[1.0, 0, 0], [1.0, 0, 0]], [[0, 1.0, 0], [0, 1.0, 0]]], complex)
            r = R.trace_scene(R.Scene([srf]), lam, [[0, 0, -5.0]] * 2, [[0, 0, 1.0]] * 2, fields=E)
            e = np.flatnonzero(r.escaping)
            films = [(complex(m.n(lam), -m.kappa(lam)), d) for m, d in coat.layers]
            sub = complex(coat.metal.n(lam), -coat.metal.kappa(lam))
            th = math.radians(deg)
            Rs, Rp = abeles(1.0, films, sub, th, lam, "s"), abeles(1.0, films, sub, th, lam, "p")
            worst_d = max(worst_d, abs(r.power0[e[0]] - Rs), abs(r.power0[e[1]] - Rp))
res["d_film_power_vs_abeles_max_abs_dev"] = worst_d
print(f"(d) coated metal, |r_s|^2 and |r_p|^2 against my Abeles (opposite time convention): max |dev| = "
      f"{worst_d:.2e}")
if args.out:
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1)
