# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.optics.rays``: the exact tracer against closed forms and second methods (design EX3 lenses §4.4: the
paraxial limit, Seidel's sums, conics, Snell and TIR, the Fresnel weights and the polarisation, the bulk and the
group paths, the ghosts; the refusals). Units mm and nm."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import materials as MAT
from lfphys.core.optics import rays as R
from lfphys.theories.approx import ray_optics as RO

LF, LD, LC = 486.1327, 587.5618, 656.2725
BK7, F2, SF11 = R.Material("schott_n_bk7"), R.Material("schott_n_f2"), R.Material("schott_n_sf11")
C_MM_PS = 299792458e3 / 1e12  # mm per ps

LENSES = {  # the design's lenses (§2.4, s36_design_numbers.txt §1)
    "biconvex N-BK7": R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7),
    "plano-convex curved first": R.Lens(0.0, 51.68, math.inf, 6.0, 20.0, BK7),
    "plano-convex flat first": R.Lens(0.0, math.inf, -51.68, 6.0, 20.0, BK7),
    "biconcave N-BK7": R.Lens(0.0, -100.0, 100.0, 3.0, 20.0, BK7),
    "biconvex N-SF11": R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, SF11),
    "biconvex N-F2": R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, F2),
}


def systems():
    out = {k: R.System([v]) for k, v in LENSES.items()}
    out["two lenses"] = R.System([LENSES["biconvex N-BK7"], R.Lens(48.0, -100.0, 100.0, 3.0, 20.0, BK7)])
    return out


def axial_intercept(r):
    return r.P[:, 2] - r.P[:, 1] * r.D[:, 2] / r.D[:, 1]


def parallel(h, z0):
    h = np.atleast_1d(np.asarray(h, float))
    return np.stack([np.zeros_like(h), h, np.full_like(h, z0)], 1), np.tile([0.0, 0.0, 1.0], (len(h), 1))


# --- Snell's law, TIR, the intersection -------------------------------------------------------------------------
def test_snell_in_vector_form_at_a_plane():
    rng = np.random.default_rng(3)
    for n1, n2 in ((1.0, BK7.n(LD)), (SF11.n(LD), 1.0), (1.0, 2.5)):
        s = R.System([R.Surface(0.0, math.inf, math.inf, R.Constant(n2))], medium_in=R.Constant(n1))
        D = rng.normal(size=(2000, 3))
        D[:, 2] = np.abs(D[:, 2]) + 0.05
        D /= np.linalg.norm(D, axis=1)[:, None]
        P = np.zeros_like(D)
        P[:, 2] = -1.0
        P[:, :2] = -D[:, :2] / D[:, 2:3]
        r = R.trace(s, LD, P, D)
        sin1 = np.hypot(D[:, 0], D[:, 1])
        sin2 = np.hypot(r.D[:, 0], r.D[:, 1])
        crit = IF.critical(n1, n2)
        tir = sin1 > (n2 / n1 if n2 < n1 else 2.0)
        assert np.array_equal(r.fate == R.TIR, tir)
        a = r.alive
        assert np.allclose(n1 * sin1[a], n2 * sin2[a], rtol=1e-14, atol=0)
        # the refracted ray lies in the plane of incidence, on the other side of the normal
        trip = np.einsum("ij,ij->i", np.cross(D[a], [0, 0, 1.0]), r.D[a])
        assert np.max(np.abs(trip)) < 1e-15
        assert np.all(np.einsum("ij,ij->i", D[a, :2], r.D[a, :2]) >= 0)
        if crit is not None:  # just below and just above the critical angle
            th = np.array([crit * (1 - 1e-9), crit * (1 + 1e-9)])
            Pc = np.stack([np.zeros(2), -np.tan(th), -np.ones(2)], 1)
            rc = R.trace(s, LD, Pc, np.stack([np.zeros(2), np.sin(th), np.cos(th)], 1))
            assert list(rc.fate) == [R.ALIVE, R.TIR]


def test_the_intersection_lies_on_the_vertex_sheet():
    """Every hit satisfies the quadric's equation and lies on the sheet through the vertex; for a concave surface met
    from outside its sphere the prototype's root t_1 (the root nearest the start) is on the far sheet [error in
    earlier, latent: no design number used such a ray]."""
    rng = np.random.default_rng(5)
    for R0, K in ((100.0, 0.0), (-100.0, 0.0), (-50.0, -0.5), (40.0, 0.7), (30.0, -1.0), (-30.0, -4.0)):
        surf = R.Surface(2.0, R0, 20.0, R.Constant(1.5), K=K)
        s = R.System([surf])
        P = np.column_stack([rng.uniform(-10, 10, 500), rng.uniform(-10, 10, 500), np.full(500, -300.0)])
        tgt = np.column_stack([rng.uniform(-14, 14, 500), rng.uniform(-14, 14, 500), np.full(500, 2.0)])
        r = R.trace(s, LD, P, tgt - P, record=True)
        H = r.history[:, 1]
        q = H - [0, 0, surf.z]
        c = surf.c
        F = c * (q[:, 0] ** 2 + q[:, 1] ** 2 + (1 + K) * q[:, 2] ** 2) - 2 * q[:, 2]
        assert np.all(r.alive)
        # the distance F / |grad F| from the surface within 8 u of the path's coordinates (round-off of p + t d;
        # measured 3 u after the Newton step on F at the hit, 45 u without it)
        G = np.linalg.norm(np.stack([c * q[:, 0], c * q[:, 1], c * (1 + K) * q[:, 2] - 1], 1), axis=1)
        scale = np.linalg.norm(P, axis=1) + np.linalg.norm(H - P, axis=1)
        assert np.all(np.abs(F) / G < 8 * 2.0 ** -53 * scale)
        assert np.all(1 - (1 + K) * c * q[:, 2] >= 0)
        assert np.allclose(q[:, 2], surf.sag(np.hypot(q[:, 0], q[:, 1])), rtol=0, atol=1e-12)
    # the prototype's root: t1 = 2q / (-b - sgn(b) sqrt(b^2 - 4 a q)), here on the far sheet (z = -199.5)
    c, pz, y = -0.01, -300.0, 10.0
    a, b, q = c, 2 * c * pz - 2, c * (y * y + pz * pz) - 2 * pz
    t1 = 2 * q / (-b - math.copysign(1, b) * math.sqrt(b * b - 4 * a * q))
    assert pz + t1 == pytest.approx(-100.0 - math.sqrt(100.0 ** 2 - y * y), abs=1e-9)
    s = R.System([R.Surface(0.0, -100.0, 20.0, R.Constant(1.5))])
    r = R.trace(s, LD, [[0, y, pz]], [[0, 0, 1.0]])
    assert r.P[0, 2] == pytest.approx(-100.0 + math.sqrt(100.0 ** 2 - y * y), abs=1e-12)


# --- the paraxial limit and Seidel's sums ------------------------------------------------------------------------
@pytest.mark.parametrize("name", list(systems()))
def test_the_paraxial_limit_is_the_matrices(name):
    """Rays at h = 1e-5 of the semi-diameter cross the axis at the paraxial focus of the matrices within 1e-9 of f
    (the h^2 term is below 2e-11 of f, the intercept's round-off 3e-11), objects at infinity and at 300 mm, at F, d,
    C."""
    s = systems()[name]
    semi = s.surfaces[0].semi
    for lam in (LF, LD, LC):
        cp = RO.cardinal_points(s, lam)
        P, D = parallel(1e-5 * semi, -1.0)
        r = R.trace(s, lam, P, D)
        assert abs(axial_intercept(r)[0] - cp["z_Fp"]) < 1e-9 * abs(cp["efl"])
        im = RO.image(s, lam, -300.0)
        u = 1e-5 * semi / 300.0
        r = R.trace(s, lam, [[0, 0, -300.0]], [[0, u, 1.0]])
        assert abs(axial_intercept(r)[0] - im["z"]) < 1e-9 * abs(im["z"] - s.surfaces[-1].z)


def _lsa_fit(s, lam, z_obj, hs):
    """LSA(h) = z_par - z(h) of meridional rays at heights h on the first vertex plane, fitted as a h^2 + … + d h^8."""
    if math.isinf(z_obj):
        P, D = parallel(hs, s.surfaces[0].z - 1.0)
        zp = RO.cardinal_points(s, lam)["z_Fp"]
    else:
        P = np.tile([0.0, 0.0, z_obj], (len(hs), 1))
        D = np.stack([np.zeros_like(hs), hs, np.full_like(hs, s.surfaces[0].z - z_obj)], 1)
        zp = RO.image(s, lam, z_obj)["z"]
    lsa = zp - axial_intercept(R.trace(s, lam, P, D))
    A = np.stack([hs ** 2, hs ** 4, hs ** 6, hs ** 8], 1)
    return np.linalg.lstsq(A, lsa, rcond=None)[0][0], zp


@pytest.mark.parametrize("name", [k for k in systems() if k not in ("biconcave N-BK7",)])
def test_spherical_aberration_tends_to_seidel(name):
    """LSA = a h^2 + … of exact rays on h/semi in [0.01, 0.1]: a equals Seidel's S_I / (2 n' u'^2 y_m^2) to 1e-6
    (measured <= 1.3e-8: the two lenses at 300 mm, whose h^4 term is 0.3 % of the h^2 term per mm^2), objects at
    infinity and at 300 mm, the stop at the first surface."""
    s = systems()[name]
    semi = s.surfaces[0].semi
    hs = np.linspace(0.01, 0.1, 10) * semi
    for z_obj in (-math.inf, -300.0):
        a, _ = _lsa_fit(s, LD, z_obj, hs)
        sd = RO.seidel(s, LD, z_obj, stop=0)
        # the marginal ray's height at the first vertex is y_m (infinity) or u_m (z_1 - z_obj) (finite)
        y1 = sd["y_m"] if math.isinf(z_obj) else sd["u_m"] * (s.surfaces[0].z - z_obj)
        c3 = sd["S"][0] / (2 * sd["n_img"] * sd["u_img"] ** 2) / y1 ** 2
        assert a == pytest.approx(c3, rel=1e-6)


def _seidel_from_rays(s, lam, z_obj, h_full, ang_full, stop):
    """S_I … S_V from exact rays: the transverse aberrations in the paraxial image plane at small rho and H, fitted by
    the polynomials their symmetry allows (module docstring of ``ray_optics``)."""
    sd = RO.seidel(s, lam, z_obj, h_obj=h_full, field_angle=ang_full, stop=stop)
    zi, semi = sd["z_img"], s.surfaces[stop].semi
    z0 = z_obj if math.isfinite(z_obj) else s.surfaces[0].z
    _, yend, uend = RO._par_trace(s, lam, sd["ybar"], sd["ubar"], z0)
    ybar_img = yend + uend * (zi - s.surfaces[-1].z)

    def eps(rho, phi, H):
        tg = np.array([[rho * semi * math.sin(phi), rho * semi * math.cos(phi)]])
        if math.isfinite(z_obj):
            a = R.aim(s, lam, [[0, H * h_full, z_obj]], tg, stop, tol=1e-13)
        else:
            a = R.aim(s, lam, [[0, 0, s.surfaces[0].z - 30]], tg, stop, D=[[0, H * math.tan(ang_full), 1.0]],
                      vary="position", tol=1e-13)
        assert a["ok"].all()
        p = R.trace(s, lam, a["P"], a["D"]).to_plane(zi)["P"][0]
        return p[0], p[1] - H * ybar_img

    k = 1.0 / (2 * sd["n_img"] * sd["u_img"])
    rs = np.linspace(0.02, 0.2, 8)
    out = {}
    e = np.array([eps(r, 0, 0)[1] for r in rs])
    out["S1"] = np.linalg.lstsq(np.stack([rs ** 3, rs ** 5, rs ** 7], 1), e, rcond=None)[0][0] / k
    e = np.array([eps(0, 0, h)[1] for h in rs])
    out["S5"] = np.linalg.lstsq(np.stack([rs ** 3, rs ** 5, rs ** 7], 1), e, rcond=None)[0][0] / k
    g = [(r, h) for r in rs for h in rs]
    rr, hh = np.array(g).T
    e0 = {h: eps(0, 0, h)[1] for h in rs}
    ep = {(r, h): eps(r, 0, h)[1] for r, h in g}
    em = {(r, h): eps(r, math.pi, h)[1] for r, h in g}
    coma = np.array([ep[x] + em[x] - 2 * e0[x[1]] for x in g])
    tang = np.array([ep[x] - em[x] for x in g])
    sag = np.array([eps(r, math.pi / 2, h)[0] for r, h in g])
    A = np.stack([rr ** 2 * hh, rr ** 4 * hh, rr ** 2 * hh ** 3, rr ** 6 * hh, rr ** 4 * hh ** 3, rr ** 2 * hh ** 5], 1)
    out["S2"] = np.linalg.lstsq(A, coma, rcond=None)[0][0] / (6 * k)
    A = np.stack([rr * hh ** 2, rr ** 3, rr ** 5, rr ** 3 * hh ** 2, rr * hh ** 4, rr ** 7, rr ** 5 * hh ** 2,
                  rr ** 3 * hh ** 4, rr * hh ** 6], 1)
    t34 = np.linalg.lstsq(A, tang, rcond=None)[0][0] / (2 * k)  # 3 S_III + S_IV
    s34 = np.linalg.lstsq(A, sag, rcond=None)[0][0] / k  # S_III + S_IV
    out["S3"] = (t34 - s34) / 2
    out["S4"] = s34 - out["S3"]
    return sd, out


@pytest.mark.parametrize("case", ["finite", "infinite"])
def test_seidel_sums_against_exact_rays(case):
    """Coma, astigmatism, field curvature and distortion (and spherical aberration) of a lens behind an iris: the
    small-aperture, small-field limits of real rays equal Seidel's S_I … S_V (measured to 5e-10; tolerance 1e-8)."""
    s = R.System([R.Surface(-20.0, math.inf, 6.0, stop=True), LENSES["biconvex N-BK7"]])
    if case == "finite":
        sd, got = _seidel_from_rays(s, LD, -296.0, 30.0, 0.0, 0)
    else:
        sd, got = _seidel_from_rays(s, LD, -math.inf, 0.0, math.radians(5), 0)
    for i, key in enumerate(("S1", "S2", "S3", "S4", "S5")):
        assert got[key] == pytest.approx(sd["S"][i], rel=1e-8), key


def test_petzval_of_a_thin_lens():
    """S_IV = H^2 phi / n for a lens of any thickness with the curvatures of a thin lens of power phi = (n - 1)(c1 -
    c2): the Petzval radius -n f (design §4.4), and the Lagrange invariant is the same at every surface."""
    s = R.System([R.Surface(-10.0, math.inf, 5.0, stop=True), LENSES["biconvex N-BK7"]])
    sd = RO.seidel(s, LD, -300.0, h_obj=10.0, stop=0)
    n = BK7.n(LD)
    phi = 1.0 / RO.lensmaker_f(n, 100.0, -100.0)
    assert sd["S"][3] == pytest.approx(sd["H"] ** 2 * phi / n, rel=1e-13, abs=0.0)
    rows_m, _, _ = RO._par_trace(s, LD, 0.0, sd["u_m"], -300.0)
    rows_c, _, _ = RO._par_trace(s, LD, sd["ybar"], sd["ubar"], -300.0)
    for (y, u, u2, n1, n2, *_), (yb, ub, ub2, *_) in zip(rows_m, rows_c):
        assert n2 * (ub2 * y - u2 * yb) == pytest.approx(sd["H"], rel=1e-13, abs=0.0)


# --- conics -------------------------------------------------------------------------------------------------------
def _distance_to_point(r, X):
    v = X - r.P
    return np.linalg.norm(np.cross(v, r.D), axis=1)


def test_conic_mirrors_image_perfectly():
    """A paraboloid mirror images an axial point at infinity at R/2, an ellipsoidal one its near focus R/(1 + e) at
    its far focus R/(1 - e): every ray, skew ones too, passes the focus within 1e-12 of the focal length."""
    rng = np.random.default_rng(7)
    xy = rng.uniform(-35, 35, (400, 2))
    xy = xy[np.hypot(*xy.T) < 50]
    par = R.System([R.Surface(0.0, -200.0, 50.0, K=-1.0, mirror=True)])
    P = np.column_stack([xy, np.full(len(xy), -500.0)])
    r = R.trace(par, LD, P, np.tile([0, 0, 1.0], (len(xy), 1)))
    assert r.alive.all() and np.all(r.D[:, 2] < 0) and np.allclose(r.T, 1.0, rtol=0, atol=1e-15)
    assert np.max(_distance_to_point(r, np.array([0, 0, -100.0]))) < 1e-12 * 100
    e = 0.6
    Rv = -100.0
    ell = R.System([R.Surface(0.0, Rv, 40.0, K=-e * e, mirror=True)])
    near, far = Rv / (1 + e), Rv / (1 - e)
    D = np.column_stack([xy * 0.5, np.full(len(xy), -near)])
    r = R.trace(ell, LD, np.tile([0, 0, near], (len(xy), 1)), D)
    assert r.alive.all()
    assert np.max(_distance_to_point(r, np.array([0, 0, far]))) < 1e-12 * abs(far)


def test_cartesian_surfaces_refract_perfectly():
    """Refraction from air into glass at an ellipsoid of K = -1/n^2 focuses a parallel beam at n R / (n - 1); from
    glass into air at a hyperboloid of K = -n^2 at -R / (n - 1) (Descartes' ovals for an object at infinity): within
    1e-12 of the focal length, skew rays included, with the real N-BK7 index at one wavelength."""
    rng = np.random.default_rng(8)
    n = BK7.n(LD)
    xy = rng.uniform(-14, 14, (400, 2))
    xy = xy[np.hypot(*xy.T) < 19.9]
    P = np.column_stack([xy, np.full(len(xy), -5.0)])
    D = np.tile([0, 0, 1.0], (len(xy), 1))
    ell = R.System([R.Surface(0.0, 50.0, 20.0, BK7, K=-1 / n ** 2)])
    r = R.trace(ell, LD, P, D)
    f = n * 50.0 / (n - 1)
    assert r.alive.all() and np.max(_distance_to_point(r, np.array([0, 0, f]))) < 1e-12 * f
    hyp = R.System([R.Surface(0.0, -30.0, 20.0, R.AIR, K=-n ** 2)], medium_in=BK7)
    P[:, 2] = -20.0  # in the glass, before the hyperboloid's rim (its sag at 20 mm is -5.9 mm)
    r = R.trace(hyp, LD, P, D)
    f = 30.0 / (n - 1)
    assert r.alive.all() and np.max(_distance_to_point(r, np.array([0, 0, f]))) < 1e-12 * f


# --- Fresnel weights, the polarisation, the bulk, the paths -------------------------------------------------------
def test_fresnel_weights_are_the_engines_fresnel():
    """At a plane and at a sphere every ray's T_s, T_p are ``interfaces.fresnel`` at its own angle of incidence (to
    1e-12); the exact unpolarised factor equals the mean of the s and p products for meridional rays (1e-15)."""
    n = BK7.n(LD)
    th = np.radians(np.linspace(0, 85, 18))
    s = R.System([R.Surface(0.0, math.inf, math.inf, BK7)])
    P = np.stack([np.zeros_like(th), -np.tan(th), -np.ones_like(th)], 1)
    r = R.trace(s, LD, P, np.stack([np.zeros_like(th), np.sin(th), np.cos(th)], 1))
    for i, t in enumerate(th):
        assert r.Ts[i] == pytest.approx(IF.fresnel(1.0, n, t, "s")[3], rel=1e-12, abs=1e-15)
        assert r.Tp[i] == pytest.approx(IF.fresnel(1.0, n, t, "p")[3], rel=1e-12, abs=1e-15)
    sph = R.System([R.Surface(0.0, 40.0, 30.0, BK7)])
    h = np.linspace(-29, 29, 31)
    r = R.trace(sph, LD, *parallel(h, -1.0), record=True)
    Q = r.history[:, 1]
    N = np.stack([Q[:, 0] / 40, Q[:, 1] / 40, (Q[:, 2] - 40) / 40], 1)
    ang = np.arccos(np.abs(N[:, 2]))
    Ts = np.array([IF.fresnel(1.0, n, a, "s")[3] for a in ang])
    Tp = np.array([IF.fresnel(1.0, n, a, "p")[3] for a in ang])
    assert np.allclose(r.Ts, Ts, rtol=1e-12, atol=0) and np.allclose(r.Tp, Tp, rtol=1e-12, atol=0)
    assert np.allclose(r.T, 0.5 * (r.Ts + r.Tp), rtol=0, atol=1e-15)


def test_the_carried_fields_satisfy_the_boundary_conditions():
    """At a sphere, for random skew rays and both carried fields: the incident and reflected fields' tangential E and
    H (∝ n k × E) equal the transmitted ones (to 1e-13), with the fields unscaled from the power factors — the sign
    convention p = s × k and the coefficients checked directly; the reflected and transmitted power is the incident."""
    rng = np.random.default_rng(11)
    n = BK7.n(LD)
    sph = R.System([R.Surface(0.0, 40.0, 30.0, BK7)])
    m = 300
    P = np.column_stack([rng.uniform(-5, 5, m), rng.uniform(-5, 5, m), np.full(m, -50.0)])
    tg = np.column_stack([rng.uniform(-15, 15, m), rng.uniform(-15, 15, m), np.zeros(m)])
    D = tg - P
    D /= np.linalg.norm(D, axis=1)[:, None]
    st = sph.forward.steps[0]
    inc = R.trace(sph, LD, P, D, path=R.Path("inc", (R.Step(0, "stop", R.AIR, R.AIR),)))
    tr = R.trace(sph, LD, P, D)
    rf = R.trace(sph, LD, P, D, path=R.Path("refl", (R.Step(0, "reflect", R.AIR, R.AIR, st.after),)))
    assert tr.alive.all() and rf.alive.all()
    Q = tr.P
    N = np.stack([Q[:, 0] / 40, Q[:, 1] / 40, (Q[:, 2] - 40) / 40], 1)
    cosi = np.abs(np.einsum("ij,ij->i", N, D))
    cost = np.abs(np.einsum("ij,ij->i", N, tr.D))
    scale = np.sqrt(n * cost / cosi)
    for k in range(2):
        Ei, Er, Et = inc.fields[:, k], rf.fields[:, k], tr.fields[:, k] / scale[:, None]
        Hi, Hr, Ht = np.cross(D, Ei), np.cross(rf.D, Er), n * np.cross(tr.D, Et)

        def tang(V):
            return V - np.einsum("ij,ij->i", V, N)[:, None] * N

        assert np.max(np.abs(tang(Ei + Er - Et))) < 1e-13
        assert np.max(np.abs(tang(Hi + Hr - Ht))) < 1e-13
        pw = np.sum(np.abs(rf.fields[:, k]) ** 2, 1) + np.sum(np.abs(tr.fields[:, k]) ** 2, 1)
        assert np.allclose(pw, 1.0, rtol=0, atol=1e-14)


def test_skew_rays_polarisation_difference_is_measured():
    """The exact unpolarised factor of skew rays against the mean of the s and p products (design §3.1, §7): through
    the default lens from a point 30 mm off axis at 300 mm, the whole clear aperture: the products' mean is never
    below the exact value and exceeds it by at most 4.2e-5 (measured 4.1e-5; 4.5e-5 relative)."""
    rng = np.random.default_rng(1)
    m = 50000
    s = R.System([LENSES["biconvex N-BK7"]])
    P = np.tile([0.0, 30.0, -296.0], (m, 1))
    xy = rng.uniform(-25, 25, (m, 2))
    D = np.stack([xy[:, 0], xy[:, 1] - 30, np.full(m, 296.0)], 1)
    ex = R.trace(s, LD, P, D)
    sp = R.trace(s, LD, P, D, polarization="sp")
    a = ex.alive
    d = sp.T[a] - ex.T[a]
    assert np.array_equal(ex.alive, sp.alive) and np.allclose(ex.P, sp.P, equal_nan=True)
    assert d.min() > -1e-15 and d.max() < 4.2e-5 and d.max() > 3e-5
    meridional = np.abs(xy[a, 0]) < 1e-3
    assert np.max(np.abs(d[meridional])) < 1e-12


def test_bulk_absorption_and_the_optical_and_group_paths():
    """Through a plate of N-BK7 8 mm thick at the angle theta: tau is ``materials.internal_transmittance`` of the
    path 8/cos(theta_t) (1e-14), the optical path n L, the group path n_g L (n_g = n - lam dn/dlam); at normal incidence
    the extra delay of the glass over air 15.12, 14.58, 14.28 ps at 450, 550, 650 nm (design §2.3, §9)."""
    plate = R.System([R.Surface(0.0, math.inf, 30.0, BK7), R.Surface(8.0, math.inf, 30.0, R.AIR)])
    for lam in (400.0, 450.0, 550.0, 650.0):
        n = BK7.n(lam)
        ng = n - lam * float(MAT.dindex("schott_n_bk7", lam).real)
        for th in np.radians([0.0, 20.0, 45.0]):
            P = np.array([[0.0, -math.tan(th), -1.0]])
            r = R.trace(plate, lam, P, [[0.0, math.sin(th), math.cos(th)]])
            L = 8.0 / math.sqrt(1 - (math.sin(th) / n) ** 2)
            assert r.tau[0] == pytest.approx(MAT.internal_transmittance("schott_n_bk7", lam, L), rel=1e-14)
            a1 = 1.0 / math.cos(th)
            out = r.to_plane(20.0)
            a2 = 12.0 / math.cos(th)
            assert out["opl"][0] == pytest.approx(a1 + n * L + a2, rel=1e-14)
            assert out["gpl"][0] == pytest.approx(a1 + ng * L + a2, rel=1e-14)
    for lam, ps in ((450.0, 15.12), (550.0, 14.58), (650.0, 14.28)):
        r = R.trace(plate, lam, [[0, 0, 0.0]], [[0, 0, 1.0]])
        assert (r.gpl[0] - 8.0) / C_MM_PS == pytest.approx(ps, abs=0.005)


def test_reflection_coefficients_including_total_reflection():
    """A "reflect" step at a plane from N-BK7 into air, below and beyond the critical angle: the carried fields'
    s and p amplitude ratios are ``interfaces.fresnel``'s complex r_s, r_p (the decaying branch beyond the critical
    angle, |r| = 1; to 1e-13), so a ghost path that meets total reflection keeps its phase."""
    n = BK7.n(LD)
    surf = R.System([R.Surface(0.0, math.inf, math.inf, R.AIR)], medium_in=BK7)
    path = R.Path("tir", (R.Step(0, "reflect", BK7, BK7, R.AIR),))
    for deg in (10.0, 30.0, 41.0, 45.0, 60.0, 80.0):
        th = math.radians(deg)
        P, D = [[0.0, -math.tan(th), -1.0]], [[0.0, math.sin(th), math.cos(th)]]
        start = R.trace(surf, LD, P, D, path=R.Path("in", (R.Step(0, "stop", BK7, BK7),)))
        r = R.trace(surf, LD, P, D, path=path)
        Dn = np.array(D[0])
        sv = np.array([1.0, 0.0, 0.0])  # d x N / |d x N| for this plane of incidence (y-z), N = +z
        assert np.allclose(np.cross(Dn, [0, 0, 1.0]) / math.sin(th), sv)
        p_in, p_out = np.cross(sv, Dn), np.cross(sv, r.D[0])
        E0, E1 = start.fields[0], r.fields[0]
        for k in range(2):
            if abs(E0[k] @ sv) > 0.1:
                assert (E1[k] @ sv) / (E0[k] @ sv) == pytest.approx(IF.fresnel(n, 1.0, th, "s")[0], abs=1e-13)
            if abs(E0[k] @ p_in) > 0.1:
                assert (E1[k] @ p_out) / (E0[k] @ p_in) == pytest.approx(IF.fresnel(n, 1.0, th, "p")[0], abs=1e-13)
        if math.sin(th) * n > 1:
            assert r.T[0] == pytest.approx(1.0, abs=1e-15) and r.Ts[0] == pytest.approx(1.0, abs=1e-15)


# --- ghosts ------------------------------------------------------------------------------------------------------
def test_the_ghost_of_a_plate():
    """The two-reflection ghost of a plane-parallel N-BK7 plate: its power (T_s^2 R_s^2 + T_p^2 R_p^2)/2 tau^3 —
    R^2 (1 - R)^2 tau^3 at normal incidence —, its exit point 2 d tan(theta_t) beyond the direct ray's, the same
    direction, and the path difference 2 n d cos(theta_t) on a plane normal to the rays (to 1e-12)."""
    d = 8.0
    plate = R.System([R.Surface(0.0, math.inf, 40.0, BK7), R.Surface(d, math.inf, 40.0, R.AIR)])
    (g,) = R.ghost_paths(plate)
    assert g.reflections == (1, 0) and [s.action for s in g.steps] == ["refract", "reflect", "reflect", "refract"]
    n = BK7.n(LD)
    for deg in (0.0, 10.0, 30.0, 50.0):
        th = math.radians(deg)
        P, D = np.array([[0.0, -math.tan(th), -1.0]]), np.array([[0.0, math.sin(th), math.cos(th)]])
        direct, ghost = R.trace(plate, LD, P, D), R.trace(plate, LD, P, D, path=g)
        _, _, Rs, Ts = IF.fresnel(1.0, n, th, "s")
        _, _, Rp, Tp = IF.fresnel(1.0, n, th, "p")
        tht = math.asin(math.sin(th) / n)
        tau = MAT.internal_transmittance("schott_n_bk7", LD, d / math.cos(tht))
        assert ghost.w[0] == pytest.approx(0.5 * (Ts * Ts * Rs * Rs + Tp * Tp * Rp * Rp) * tau ** 3, rel=1e-12)
        assert direct.w[0] == pytest.approx(0.5 * (Ts * Ts + Tp * Tp) * tau, rel=1e-12)
        assert np.allclose(ghost.D, direct.D, rtol=0, atol=1e-15)
        assert ghost.P[0, 1] - direct.P[0, 1] == pytest.approx(2 * d * math.tan(tht), rel=1e-12, abs=1e-14)
        # optical path to a plane normal to the rays through a common point ahead
        X = direct.P[0] + 50 * direct.D[0]
        opl = [r.opl[0] + np.dot(X - r.P[0], r.D[0]) for r in (direct, ghost)]
        assert opl[1] - opl[0] == pytest.approx(2 * n * d * math.cos(tht), rel=1e-12)
        if deg == 0.0:
            R0 = ((n - 1) / (n + 1)) ** 2
            assert ghost.w[0] == pytest.approx(R0 ** 2 * (1 - R0) ** 2 * tau ** 3, rel=1e-12)


def test_ghost_paths_of_a_singlet_and_a_doublet():
    """The pairs j < i of refracting surfaces (an iris is passed both ways, not reflected): 1 for a singlet, 6 for two
    lenses; the singlet's ghost at normal incidence carries R^2 (1 - R)^2 tau^3 (1.778e-3 with the bulk: design §3.5)."""
    s = R.System([R.Surface(-5.0, math.inf, 10.0, stop=True), LENSES["biconvex N-BK7"]])
    gs = R.ghost_paths(s)
    assert [g.reflections for g in gs] == [(2, 1)]
    assert R.ghost_paths(s, max_reflections=0) == []
    assert len(R.ghost_paths(systems()["two lenses"])) == 6
    r = R.trace(s, LD, [[0, 0, -10.0]], [[0, 0, 1.0]], path=gs[0])
    n = BK7.n(LD)
    R0 = ((n - 1) / (n + 1)) ** 2
    tau = MAT.internal_transmittance("schott_n_bk7", LD, 8.0)
    assert r.w[0] == pytest.approx(R0 ** 2 * (1 - R0) ** 2 * tau ** 3, rel=1e-12)
    assert R0 ** 2 == pytest.approx(1.778e-3, abs=5e-7)
    with pytest.raises(ValueError):
        R.ghost_paths(s, max_reflections=4)


# --- aiming, fans, records ---------------------------------------------------------------------------------------
def test_aiming_through_a_refracting_surface_at_an_inner_iris():
    """An eye-like system (a cornea, an iris 3.6 mm behind it, a lens): rays from a near point and a parallel beam
    are aimed at points of the iris within 1e-10 mm; the meridional fan meets the iris at its aimed heights."""
    cornea = R.Surface(0.0, 7.8, 6.0, R.Constant(1.337), K=-0.25)
    iris = R.Surface(3.6, math.inf, 2.0, stop=True)
    lens = R.Lens(4.1, 10.0, -6.0, 3.6, 4.0, R.Constant(1.42), after=R.Constant(1.336))
    eye = R.System([cornea, iris, lens])
    rng = np.random.default_rng(2)
    tg = rng.uniform(-1.4, 1.4, (50, 2))
    a = R.aim(eye, LD, [[0.0, 20.0, -250.0]], tg, 1)
    assert a["ok"].all() and a["miss"].max() <= 1e-10
    r = R.trace(eye, LD, a["P"], a["D"], record=True)
    assert np.max(np.abs(r.history[:, 2, :2] - tg)) <= 1e-10
    a = R.aim(eye, LD, np.tile([0, 0, -10.0], (50, 1)), tg, 1, D=[[0.0, 0.1, 1.0]], vary="position")
    assert a["ok"].all() and a["miss"].max() <= 1e-10 and np.allclose(a["D"][:, 1] / a["D"][:, 2], 0.1)
    fan = R.meridional_fan(eye, LD, 5.0, -250.0, n=7, z_end=30.0)
    assert np.allclose(fan.points[:, 2, 1], fan.heights, rtol=0, atol=1e-10)
    assert np.allclose(fan.points[:, 2, 0], 0.0, atol=1e-12) and np.allclose(fan.points[:, -1, 2], 30.0)
    fan = R.meridional_fan(eye, LD, 0.0, -math.inf, n=5, field_angle=0.05)
    assert np.allclose(fan.points[:, 2, 1], fan.heights, rtol=0, atol=1e-10)
    with pytest.raises(ValueError) as e:
        R.aim(eye, LD, [[0.0, 500.0, -10.0]], [[0.0, 0.0]], 1)
    assert code_of(e.value) == "rays.no_light"


def test_fates_and_records():
    """A ray outside the iris is vignetted at the iris, one inside it but beyond the lens's rim at the lens; a ray
    parallel to a plane or going away from it misses it; the record holds every intersection and NaN after a stop."""
    s = R.System([R.Surface(-5.0, math.inf, 30.0, stop=True), LENSES["biconvex N-BK7"]])
    P = np.array([[0, 5.0, -10.0], [0, 31.0, -10.0], [0, 27.0, -10.0]])
    r = R.trace(s, LD, P, np.tile([0, 0, 1.0], (3, 1)), record=True)
    assert list(r.fate) == [R.ALIVE, R.VIGNETTED, R.VIGNETTED] and list(r.where) == [-1, 0, 1]
    assert np.isnan(r.history[1, 2:]).all() and np.isfinite(r.history[0]).all()
    assert np.allclose(r.history[0, -1], r.P[0])
    m = R.trace(R.System([R.Surface(0.0, math.inf, 9.0, R.Constant(1.5))]), LD, [[0, 0, -1.0], [0, 0, -1.0]],
                [[0, 1.0, 0.0], [0, 0.0, -1.0]])
    assert list(m.fate) == [R.MISSED, R.MISSED] and not m.alive.any()


# --- refusals -----------------------------------------------------------------------------------------------------
def test_the_refusal_codes():
    with pytest.raises(ValueError) as e:
        R.Surface(0.0, 20.0, 25.0, BK7)
    assert code_of(e.value) == "rays.radius_small" and e.value.data["semi"] == 25.0
    with pytest.raises(ValueError) as e:
        R.Surface(0.0, 20.0, 15.0, BK7, K=1.0)  # an oblate ellipsoid ends before the semi-diameter
    assert code_of(e.value) == "rays.radius_small"
    R.Surface(0.0, 20.0, 1e3, BK7, K=-1.0)  # a paraboloid exists everywhere
    with pytest.raises(ValueError) as e:
        R.Lens(0.0, 100.0, -100.0, 4.0, 25.0, BK7)  # edge 4 - 2 x 3.175 < 0.5
    assert code_of(e.value) == "rays.edge_thickness" and e.value.data["edge"] < 0.5
    assert R.edge_thickness(LENSES["biconvex N-BK7"]) == pytest.approx(8.0 - 2 * (100 - math.sqrt(100 ** 2 - 625)),
                                                                       rel=1e-14)
    with pytest.raises(ValueError) as e:
        R.System([LENSES["biconvex N-BK7"], R.Lens(8.5, -20.0, 100.0, 3.0, 15.0, BK7)])  # the sags cross
    assert code_of(e.value) == "rays.overlap"
    with pytest.raises(ValueError) as e:
        R.System([R.Surface(5.0, math.inf, 10.0, stop=True), R.Surface(0.0, math.inf, 10.0, BK7)])
    assert code_of(e.value) == "rays.overlap"
    with pytest.raises(ValueError):
        R.Constant(-1.0)
    with pytest.raises(ValueError):
        R.Material("no_such_glass")


def test_the_design_prototypes_numbers():
    """The design's numbers (s36_design_numbers.txt §2, §4) reproduced by the engine's tracer: LSA of the default lens
    at h = 0.25, 12.5, 25 mm; T at normal incidence 0.91745 and N-SF11's w on axis 0.8431. The prototype's
    «Fresnel x bulk» column multiplied every surface's unpolarised T: (T_s1 + T_p1)(T_s2 + T_p2)/4 instead of the
    path's (T_s1 T_s2 + T_p1 T_p2)/2, short by (T_s1 - T_p1)(T_s2 - T_p2)/4 [error in earlier: 6.3e-5 at the rim,
    3e-6 at 12.5 mm, nothing near the axis]: the printed values are the engine's minus that term."""
    s = R.System([LENSES["biconvex N-BK7"]])
    zp = RO.cardinal_points(s, LD)["z_Fp"]
    P, D = parallel([0.25, 12.5, 25.0], -1.0)
    r = R.trace(s, LD, P, D)
    lsa = zp - axial_intercept(r)
    assert lsa == pytest.approx([9.902349e-04, 2.531512, 10.90607], rel=2e-6)
    first = R.trace(s, LD, P, D, path=R.Path("1", s.forward.steps[:1]))
    Ts1, Tp1 = first.Ts, first.Tp
    Ts2, Tp2 = r.Ts / Ts1, r.Tp / Tp1
    per_surface = 0.25 * (Ts1 + Tp1) * (Ts2 + Tp2) * r.tau
    assert r.w - per_surface == pytest.approx(0.25 * (Ts1 - Tp1) * (Ts2 - Tp2) * r.tau, rel=1e-9, abs=1e-16)
    assert per_surface == pytest.approx([0.91591, 0.91613, 0.91551], abs=6e-6)
    assert r.w[2] - per_surface[2] == pytest.approx(6.3e-5, abs=1e-6)
    r = R.trace(s, LD, [[0, 0, -1.0]], [[0, 0, 1.0]])
    assert r.T[0] == pytest.approx(0.91745, abs=5e-6)
    r = R.trace(R.System([LENSES["biconvex N-SF11"]]), LD, [[0, 0, -1.0]], [[0, 0, 1.0]])
    assert r.w[0] == pytest.approx(0.8431, abs=5e-5)
