# SPDX-License-Identifier: CC0-1.0
"""Check 02: core.optics.rays by independent means.
(a) Snell's law in 3-D on random skew rays through conics: tangential n D x N conserved, D' coplanar with D and N.
(b) Energy: T_s + R_s = 1 and T_p + R_p = 1 from the module's own T and an independent R (Born & Wolf).
(c) TIR at the critical angle inside a glass block, both sides.
(d) Thick-lens cardinal points against textbook closed forms (Hecht §6.1: f, BFL, H, H' of a lens in air).
(e) Seidel S_I and S_V against exact rays (LSA by the h^2 law, distortion by the H^3 law) for a plano-convex lens.
(f) Rays that leave the last surface going backwards (D_z <= 0): do they occur in the S36 live parameter box, and
    what do imaging._bin_rays / imaging._carry do with them (to_plane refuses them)."""
import math

import numpy as np

from lfphys.core.optics import imaging as I
from lfphys.core.optics import rays as R
from lfphys.theories.approx import ray_optics as RO

rng = np.random.default_rng(7)
BK7 = R.Material("schott_n_bk7")
lam = 550.0

# (a)/(b) ------------------------------------------------------------------------------------------------------------
print("(a) Snell in 3-D, random skew rays through conic surfaces")
worst_t, worst_cop = 0.0, 0.0
for K in (-3.0, -1.0, -0.25, 0.0, 0.7):
    for Rv in (30.0, -30.0):
        s = R.Surface(10.0, Rv, 12.0, BK7, K=K)
        sysm = R.System([s])
        N = 2000
        P = np.zeros((N, 3))
        P[:, :2] = rng.uniform(-8, 8, (N, 2))
        P[:, 2] = -5.0
        D = np.column_stack([rng.uniform(-0.3, 0.3, (N, 2)), np.ones(N)])
        D /= np.linalg.norm(D, axis=1)[:, None]
        r = R.trace(sysm, lam, P, D, record=True)
        a = r.alive
        hit = r.history[a, 1]
        Pv = hit.copy()
        Pv[:, 2] -= s.z
        c = s.c
        Nn = np.column_stack([c * Pv[:, 0], c * Pv[:, 1], c * (1 + K) * Pv[:, 2] - 1])
        Nn /= np.linalg.norm(Nn, axis=1)[:, None]
        n2 = BK7.n(lam)
        t_in = np.cross(D[a], Nn)
        t_out = n2 * np.cross(r.D[a], Nn)
        worst_t = max(worst_t, float(np.max(np.linalg.norm(t_in - t_out, axis=1))))
        cop = np.abs(np.einsum("ij,ij->i", np.cross(D[a], Nn), r.D[a]))
        worst_cop = max(worst_cop, float(cop.max()))
        # the hit lies on the quadric
        F = c * (Pv[:, 0] ** 2 + Pv[:, 1] ** 2 + (1 + K) * Pv[:, 2] ** 2) - 2 * Pv[:, 2]
        assert np.max(np.abs(F)) < 1e-12, (K, Rv, np.max(np.abs(F)))
print(f"  max |n1 D x N - n2 D' x N| = {worst_t:.2e};  max coplanarity residual = {worst_cop:.2e}")

print("(b) T + R = 1 per polarisation (the module's T from a trace of one surface, R from Born & Wolf)")
worst = 0.0
for th in np.radians([0.0, 10, 30, 50, 70, 85]):
    n1, n2 = 1.0, BK7.n(lam)
    s = R.Surface(0.0, math.inf, 50.0, BK7)
    r = R.trace(R.System([s]), lam, [[0, 0, -1]], [[0, math.sin(th), math.cos(th)]], polarization="sp")
    ci = math.cos(th)
    ct = math.sqrt(1 - (n1 / n2 * math.sin(th)) ** 2)
    rs = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct)
    rp = (n2 * ci - n1 * ct) / (n2 * ci + n1 * ct)
    worst = max(worst, abs(r.Ts[0] + rs * rs - 1), abs(r.Tp[0] + rp * rp - 1))
print(f"  max |T + R - 1| = {worst:.2e}")

# (c) -----------------------------------------------------------------------------------------------------------
print("(c) TIR inside a glass block at the critical angle")
n = BK7.n(lam)
thc = math.asin(1 / n)
blk = R.System([R.Surface(10.0, math.inf, 50.0, R.AIR)], medium_in=BK7)  # glass to the left, air to the right
for dth in (-1e-9, 1e-9):
    th = thc + dth
    r = R.trace(blk, lam, [[0, 0, 1.0]], [[0, math.sin(th), math.cos(th)]])
    print(f"  theta - theta_c = {dth:+.0e} rad: fate {R.FATES[r.fate[0]]}, T = {r.T[0]:.3e}")

# (d) -----------------------------------------------------------------------------------------------------------
print("(d) thick lens in air: cardinal points vs Hecht's closed forms")
for (R1, R2, t, g) in ((100.0, -100.0, 8.0, "schott_n_bk7"), (51.68, math.inf, 6.0, "schott_n_bk7"),
                       (math.inf, -51.68, 6.0, "schott_n_bk7"), (-100.0, 100.0, 3.0, "schott_n_bk7"),
                       (40.0, 120.0, 5.0, "schott_n_sf11")):
    ln = R.Lens(0.0, R1, R2, t, 18.0, R.Material(g))
    S = R.System([ln])
    cp = RO.cardinal_points(S, 587.5618)
    n = R.Material(g).n(587.5618)
    c1 = 0 if math.isinf(R1) else 1 / R1
    c2 = 0 if math.isinf(R2) else 1 / R2
    P = (n - 1) * (c1 - c2 + (n - 1) * t * c1 * c2 / n)
    f = 1 / P
    h1 = -f * (n - 1) * t * c2 / n   # Hecht: h1 = -f (n-1) d / (R2 n), from V1 to H (positive to the right)
    h2 = -f * (n - 1) * t * c1 / n   # h2 = -f (n-1) d / (R1 n), from V2 to H'
    bfl = f + h2
    print(f"  R1 {R1:8.2f} R2 {R2:8.2f}: f {cp['efl']:.9f} vs {f:.9f}; BFL {cp['bfl']:.9f} vs {bfl:.9f}; "
          f"z_H {cp['z_H']:.9f} vs {h1:.9f}; z_H' {cp['z_Hp']:.9f} vs {t + h2:.9f}")

# (e) -----------------------------------------------------------------------------------------------------------
print("(e) Seidel S_I (LSA) and S_V (distortion) vs exact rays, plano-convex N-BK7 f~100, object at infinity")
iris = R.Surface(-2.0, math.inf, 5.0, stop=True)
ln = R.Lens(0.0, 51.68, math.inf, 6.0, 20.0, BK7)
S = R.System([iris, ln])
sd = RO.seidel(S, lam, -math.inf, field_angle=math.radians(1.0))
cp = RO.cardinal_points(S, lam)
zF = cp["z_Fp"]
for rho in (0.05, 0.1, 0.2):
    h = rho * 5.0
    r = R.trace(S, lam, [[0, h, -10.0]], [[0, 0, 1]])
    z_cross = r.P[0, 2] - r.P[0, 1] * r.D[0, 2] / r.D[0, 1]
    lsa = z_cross - zF
    pred = sd["S"][0] * rho ** 2 / (2 * sd["n_img"] * sd["u_img"] ** 2)
    print(f"  rho {rho}: exact LSA {lsa:.6e} mm, Seidel {pred:.6e} mm, ratio {lsa / pred:.6f}")
# distortion: the chief ray through the iris centre at small field angles, its height on the paraxial focal plane
for deg in (0.25, 0.5, 1.0):
    th = math.radians(deg)
    a = R.aim(S, lam, [[0, -10 * math.tan(th), -12.0]], [[0, 0]], 0, D=[[0, math.sin(th), math.cos(th)]],
              vary="position")
    r = R.trace(S, lam, a["P"], a["D"])
    y = r.to_plane(zF)["P"][0, 1]
    y_par = cp["efl"] * math.tan(th)
    H = deg / 1.0
    pred = RO.seidel_transverse(sd, 0.0, 0.0, H)[1]
    print(f"  field {deg} deg: exact - paraxial height {y - y_par:.6e} mm (the Petzval/astig. do not enter the "
          f"chief ray); Seidel S_V term {float(pred):.6e}; ratio {(y - y_par) / float(pred):.5f}")

# (f) -----------------------------------------------------------------------------------------------------------
print("(f) rays leaving the last surface backwards (D_z <= 0) inside the S36 live box")
# a strong biconvex lens within the world's schema: r1 = r2 = 5.01 mm (min 5), clear diameter 10 mm, t to keep 0.5 mm
for (Rr, semi, g) in ((5.05, 5.0, "schott_n_sf66"), (6.0, 5.5, "schott_n_sf66"), (5.2, 5.0, "schott_n_bk7")):
    tmin = 2 * R.sag(R.Surface(0, Rr, semi, BK7), semi) + 0.5
    ln = R.Lens(0.0, Rr, -Rr, tmin, semi, R.Material(g))
    iris = R.Surface(-0.5, math.inf, semi, stop=True)
    S = R.System([iris, ln])
    # a point of the picture 20 mm before the lens (the schema's minimum distance), off axis, rays over the iris
    Nr = 200_000
    ux, uy = I.disc_cells(400, 500, rng)
    O = np.repeat(np.array([[0.0, 15.0, -20.0]]), Nr, axis=0)
    P0, D0, g_ = I._launch(S, O, ux[0], uy[0])
    r = R.trace(S, lam, P0, D0, polarization="sp")
    a = r.alive
    back = a & (r.D[:, 2] <= 0)
    share = float((g_[back] * r.w[back]).sum() / (g_[a] * r.w[a]).sum()) if a.any() else 0
    print(f"  {g} R +-{Rr} semi {semi} t {tmin:.2f}: alive {a.sum()}, D_z<=0 among them {back.sum()} "
          f"({share:.3%} of the transmitted power); TIR {np.sum(r.fate == R.TIR)}")
    if back.any():
        z_screen = ln.z + ln.t + 30.0
        H = I._carry(r.P[back], r.D[back], [z_screen])[0]
        tp = r.to_plane(z_screen)
        print(f"    _carry puts them on the screen 30 mm behind at |y| up to {np.max(np.abs(H[:, 1])):.1f} mm "
              f"(t = (z - P_z)/D_z < 0: a backward extension), while Rays.to_plane marks "
              f"{np.sum(~tp['ok'][back])} of {back.sum()} as not reaching it")
