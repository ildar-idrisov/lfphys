# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``theories.models.eye``: the model eyes against their published numbers and second methods (design EX3 lenses
§3.7, §4.4: the Arizona eye's focus at A dioptres, the Navarro eye emmetropic at 543 nm with its published focal
lengths and pupils, the dispersion laws, the accommodation by real rays against the paraxial one and Seidel's
third order, the retinal map, the cone mosaic's density, Nyquist frequency and aliasing, the spectacle correction of
an axially longer eye, the light-adapted pupil; the refusals). Units mm, nm, D."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.optics import rays as R
from lfphys.theories.approx import ray_optics as RO
from lfphys.theories.models import eye as E

LF, LD, LC = E.LAM_F, E.LAM_D, E.LAM_C


def _vergence_steps(geo, media, lam, extra=0.0):
    """Second method for the focused vergence: Gauss's vergences surface by surface (reduced distances), solved
    backwards from the retina for the object vergence (spheres' vertex curvatures; the conics do not enter)."""
    n = [1.0] + [media[k].n(lam) for k in ("cornea", "aqueous", "lens", "vitreous")]
    Rs = [geo["R1"], geo["R2"], geo["R3"], geo["R4"]]
    ts = [geo["t1"], geo["t_aq"], geo["t_lens"], geo["t_vit"] + extra]
    P = [(n[i + 1] - n[i]) / Rs[i] for i in range(4)]
    # the image vergence just after surface 4 that focuses on the retina, then backwards
    V = n[4] / ts[3]
    for i in (3, 2, 1, 0):
        V = V - P[i]                      # just before surface i (vergence n/s in medium n[i])
        if i > 0:
            V = V / (1.0 + ts[i - 1] / n[i] * V)  # back over the gap before surface i
    return 1000.0 * V


# --- the Arizona eye ---------------------------------------------------------------------------------------------
def test_arizona_geometry_and_media_are_the_published_formulas():
    A = 5.0
    g = E.arizona_geometry(A)
    assert g == pytest.approx(dict(R1=7.8, K1=-0.25, t1=0.55, R2=6.5, K2=-0.25, t_aq=2.97 - 0.2, R3=12.0 - 2.0,
                                   K3=-7.518749 + 6.4286, t_lens=3.767 + 0.2, R4=-5.224557 + 1.0,
                                   K4=-1.353971 - 2.15881, t_vit=16.713, R_ret=-13.4), rel=1e-15, abs=1e-15)
    m = E.arizona_media(A)
    assert m["lens"].n(LD) == pytest.approx(1.42 + 0.0128 - 0.0055, abs=1e-15)
    for k, (nd, vd) in {"cornea": (1.377, 57.1), "aqueous": (1.337, 61.3), "vitreous": (1.336, 61.1)}.items():
        assert m[k].n(LD) == pytest.approx(nd, abs=1e-15)
        assert (m[k].n(LF) - m[k].n(LC)) == pytest.approx((nd - 1.0) / vd, rel=1e-13)
    # the derivative of the Cauchy form against a central difference
    assert m["lens"].dn(500.0) == pytest.approx((m["lens"].n(500.001) - m["lens"].n(499.999)) / 0.002, rel=1e-6)
    eye = E.ArizonaEye(A, 3.0, z0=10.0)
    s = eye.surfaces
    assert [x.z for x in s] == pytest.approx([10.0, 10.55, 10.55 + g["t_aq"], 10.55 + g["t_aq"],
                                              10.55 + g["t_aq"] + g["t_lens"], 10.55 + 2.77 + 3.967 + 16.713])
    assert s[2].stop and s[5].stop and s[5].R == -13.4 and s[2].semi == eye.iris_semi


def test_arizona_eye_focuses_at_A_dioptres():
    """The model's design intent (focus at A D for A = 0 … 10) within 1 %, the design's printed values (prototype,
    s36_design_numbers.txt §6) to their last digit, and Gauss's vergences as the second method to 1e-9 D."""
    printed = {0: 0.007, 1: 0.997, 2: 1.994, 4: 4.005, 6: 6.031, 8: 8.061, 10: 10.080}
    powers = {0: 60.623, 10: 72.330}
    for A, v in printed.items():
        eye = E.ArizonaEye(float(A), 4.0)
        V = eye.focused_vergence(LD)
        assert V == pytest.approx(_vergence_steps(E.arizona_geometry(A), E.arizona_media(A), LD), abs=1e-9)
        assert -V == pytest.approx(v, abs=5e-4)
        assert abs(-V - A) <= 0.01 * max(A, 1.0)
        if A in powers:
            assert eye.power(LD) == pytest.approx(powers[A], abs=5e-4)


def test_arizona_chromatic_difference_of_refraction():
    """The difference of the focused vergence between two wavelengths (what is measured as the eye's longitudinal
    chromatic aberration), against the second method; the design's 1.192 and 1.417 D are the power's differences."""
    eye = E.ArizonaEye(0.0, 4.0)
    for l1, l2 in ((LF, LC), (458.0, 632.8)):
        ref = _vergence_steps(E.arizona_geometry(0), E.arizona_media(0), l2) - \
            _vergence_steps(E.arizona_geometry(0), E.arizona_media(0), l1)
        assert eye.chromatic_difference(l1, l2) == pytest.approx(ref, abs=1e-9)
    assert eye.chromatic_difference(LF, LC) == pytest.approx(0.8933, abs=1e-4)
    assert eye.chromatic_difference(458.0, 632.8) == pytest.approx(1.0622, abs=1e-4)
    assert eye.power(LF) - eye.power(LC) == pytest.approx(1.192, abs=5e-4)
    assert eye.power(458.0) - eye.power(632.8) == pytest.approx(1.417, abs=5e-4)


def test_exact_rays_near_the_axis_meet_the_paraxial_focus():
    """The eye's conics (an oblate anterior lens at A = 10) traced exactly: rays at 1e-3 of the pupil cross the axis
    at the paraxial focus (the h^2 term at 1e-6 relative)."""
    for eye in (E.ArizonaEye(0.0, 4.0), E.ArizonaEye(10.0, 3.0), E.NavarroEye(5.0, 4.0)):
        sys_ = eye.system
        h = 1e-3 * eye.pupil_mm / 2
        r = R.trace(sys_, 555.0, [[0.0, h, -10.0]], [[0.0, 0.0, 1.0]])
        z_cross = r.P[0, 2] - r.P[0, 1] * r.D[0, 2] / r.D[0, 1]
        z_par = eye.z_retina + eye.focus_error(555.0)
        assert z_cross == pytest.approx(z_par, abs=1e-6)


# --- the Navarro eye ---------------------------------------------------------------------------------------------
def test_herzberger_coefficients_and_the_1985_misprints():
    """sum a_i = 1 at every wavelength (to 2e-7) and a_i(lambda_j) = delta_ij (to the coefficients' 7e-4) hold with
    0.40352796 and -1.75835059, not with the printed 0.040352796 and +1.75835059."""
    lam = np.linspace(380.0, 1000.0, 63)
    a = E.herzberger_coefficients(lam)
    assert np.max(abs(a.sum(axis=0) - 1.0)) < 2e-7  # the 8-digit coefficients: 1.1e-7 at 1000 nm
    M = np.stack([E.herzberger_coefficients(l) for l in E.HERZBERGER_REFS], axis=1)
    assert np.max(abs(M - np.eye(4))) < 1e-3
    for row, col, printed in ((0, 1, 0.040352796), (3, 0, 1.75835059)):
        C = E.HERZBERGER.copy()
        C[row, col] = printed
        l2 = (np.array([0.55]) ** 2)
        L = 1.0 / (l2 - E.HERZBERGER_LAMBDA0_SQ)
        assert abs((C @ np.stack([np.ones(1), l2, L, L * L])).sum() - 1.0) > 0.1
    m = E.HerzbergerMedium(E.SOURCES["navarro_1985"]["table2"]["lens"])
    assert m.dn(550.0) == pytest.approx((m.n(550.001) - m.n(549.999)) / 0.002, rel=1e-6)


def test_herzberger_1985_gives_the_1999_table():
    """The 1985 dispersion with its Table 2 reproduces the 1999 paper's Table 2 (four decimals) to 1.5e-4 (the
    aqueous at 458 nm: 1.52e-4; every other entry to 8e-5); the cornea at the d line is 1.376 (Table 1 prints
    1.367)."""
    t85, t99 = E.SOURCES["navarro_1985"]["table2"], E.SOURCES["navarro"]["table2"]
    worst = 0.0
    for i, k in enumerate(("cornea", "aqueous", "lens", "vitreous")):
        m = E.HerzbergerMedium(t85[k])
        for lam, row in t99.items():
            d = abs(m.n(lam) - row[i])
            worst = max(worst, d)
            assert d < (1.6e-4 if (k, lam) == ("aqueous", 458.0) else 8e-5), (k, lam, d)
    assert worst > 1.4e-4
    assert E.HerzbergerMedium(t85["cornea"]).n(LD) == pytest.approx(1.376, abs=5e-5)


def test_navarro_eye_published_numbers():
    """Escudero-Sanz & Navarro 1999 at 543 nm: emmetropic (the retina at the paraxial focus), f' 22.03 mm in the
    image space, 16.47 mm in air, 60.7 D, the entrance pupil 3.04 mm behind the cornea, the exit pupil -3.92 mm from
    the lens (the iris at the lens's vertex: 0.5 mm before it would put them at 2.57 and -4.46 mm)."""
    for media, focus_tol in (("table", 1e-4), ("herzberger", 1e-3)):
        eye = E.NavarroEye(0.0, 3.0, media=media)
        assert abs(eye.focus_error(543.0)) < focus_tol
        cp = eye.cardinal_points(543.0)
        assert cp["fp"] == pytest.approx(22.03, abs=5e-3)
        assert cp["f"] == pytest.approx(16.47, abs=5e-3)
        assert eye.power(543.0) == pytest.approx(60.7, abs=0.05)
        assert eye.entrance_pupil(543.0)["distance"] == pytest.approx(3.04, abs=5e-3)
        assert eye.exit_pupil(543.0)["from_lens"] == pytest.approx(-3.92, abs=5e-3)
        assert eye.entrance_pupil(543.0)["diameter"] == pytest.approx(3.0, rel=1e-12)
    eye = E.NavarroEye(0.0, 3.0, media="table")
    assert eye.focus_error(543.0) == pytest.approx(1.4e-5, abs=2e-6)  # the design's prototype value
    assert eye.chromatic_difference(458.0, 632.8) == pytest.approx(1.1885, abs=1e-4)
    assert eye.power(458.0) - eye.power(632.8) == pytest.approx(1.579, abs=5e-4)


def test_navarro_accommodation_is_the_1985_tables():
    A = 4.0
    g, lg = E.navarro_geometry(A), math.log(5.0)
    assert g["R3"] == pytest.approx(10.2 - 1.75 * lg, abs=1e-15)
    assert g["R4"] == pytest.approx(-6.0 + 0.2294 * lg, abs=1e-15)
    assert g["t_aq"] == pytest.approx(3.05 - 0.05 * lg, abs=1e-15)
    assert g["t_lens"] == pytest.approx(4.0 + 0.1 * lg, abs=1e-15)
    assert g["K3"] == pytest.approx(-3.1316 - 0.34 * lg, abs=1e-15)
    assert g["K4"] == pytest.approx(-1.0 - 0.125 * lg, abs=1e-15)
    g0 = E.navarro_geometry(0.0)
    length = lambda g_: g_["t1"] + g_["t_aq"] + g_["t_lens"] + g_["t_vit"]  # noqa: E731
    assert length(g) == pytest.approx(length(g0), abs=1e-14) == 0.55 + 3.05 + 4.0 + 16.3203
    assert E.navarro_lens_shift(A) == pytest.approx(9e-5 * 56.0, abs=1e-17)
    # the 1985 Table 5's recomputed lens indices against the uniform shift: 486-1014 nm within 2.5e-4
    t2, t5 = E.SOURCES["navarro_1985"]["table2"]["lens"], E.SOURCES["navarro_1985"]["table5_lens"]
    for A_, refs in t5.items():
        assert np.max(abs(np.array(refs[1:]) - (np.array(t2[1:]) + E.navarro_lens_shift(A_)))) <= 2.5e-4 + 1e-12
    # what the uniform shift changes against Table 5 at 5 D: the lens index (1e-3 at 400 nm) and the refraction
    ht, hs = E.HerzbergerMedium(t5[5.0]), E.HerzbergerMedium(t2, E.navarro_lens_shift(5.0))
    assert abs(ht.n(400.0) - hs.n(400.0)) == pytest.approx(9.8e-4, abs=5e-5)
    eye5 = E.NavarroEye(5.0, 3.0)
    s = list(eye5.surfaces)
    s[3] = R.Surface(s[3].z, s[3].R, s[3].semi, ht, K=s[3].K)
    V5 = 1000.0 * RO.paraxial_matrix(R.System(s), 543.0)[0, 0] / RO.paraxial_matrix(R.System(s), 543.0)[0, 1]
    assert V5 - eye5.focused_vergence(543.0) == pytest.approx(-0.036, abs=2e-3)
    # the eye accommodates monotonically; its A is not the focused vergence (the functions were fitted to the power)
    V = [E.NavarroEye(a, 3.0).focused_vergence(543.0) for a in (0.0, 1.0, 5.0, 10.0)]
    assert V == pytest.approx([0.0016, -1.2240, -4.7852, -9.5134], abs=1e-3)
    eye = E.NavarroEye(5.0, 3.0)
    assert eye.focused_vergence(543.0) == pytest.approx(
        _vergence_steps(E.navarro_geometry(5.0), E.navarro_media(5.0), 543.0), abs=1e-9)


# --- the pupil ---------------------------------------------------------------------------------------------------
def test_entrance_pupil_and_iris():
    """The iris's semi-diameter makes the entrance pupil (its paraxial image through the cornea) the asked size; an
    independent check: a ray aimed at the iris's rim from far away enters at the entrance pupil's radius."""
    for eye in (E.ArizonaEye(0.0, 6.0), E.NavarroEye(3.0, 4.0)):
        ep = eye.entrance_pupil()
        assert ep["diameter"] == pytest.approx(eye.pupil_mm, rel=1e-12)
        assert ep["m"] == pytest.approx(eye.iris_semi / (eye.pupil_mm / 2), rel=1e-12)
        # a paraxial ray (1e-3 of the rim) aimed through the iris from z0 - 1e6 crosses the EP plane at 1e-3 * EP
        small = 1e-3 * eye.iris_semi
        a = R.aim(eye.system, eye.lam_ref, [[0.0, 0.0, eye.z0 - 1e6]], [[0.0, small]], E.ModelEye.IRIS)
        D = a["D"][0]
        y_ep = D[1] / D[2] * (ep["z"] - (eye.z0 - 1e6))
        assert y_ep == pytest.approx(small / ep["m"], rel=1e-5)
    iris = E.ArizonaEye(0.0, 4.0, pupil="iris")
    assert iris.iris_semi == 2.0


def test_watson_yellott_unified_formula():
    """Eqs. (10), (17)-(20) against the simplified form (27) for ages 20-83 (its rounded coefficients: 1e-4 mm); below
    20 the equivalent age (24)-(25); the limits 7.75 and 2 mm at the reference age; the monocular effect; eq. (23)'s
    7.33 (with y0 = 28.58: the 30 it prints gives 7.397). The paper's simplified form for ages below 20, eq. (28), is
    not (27) at the equivalent age (24) but at Y(y) = 19.4167 + 37.593 exp(-0.208269 y): 0.22 mm apart at 2 years,
    0.01 mm at 15 (recorded)."""
    rng = np.random.default_rng(1)

    def s27(f, y):
        return (18.5172 + 0.122165 * f - 0.105569 * y + 0.000138645 * f * y) / (2 + 0.0630635 * f)

    def s28(f, y):
        return (16.4674 + math.exp(-0.208269 * y) * (-3.96868 + 0.00521209 * f) + 0.124857 * f) / (2 + 0.0630635 * f)

    worst, worst28 = 0.0, 0.0
    for _ in range(400):
        L = 10 ** rng.uniform(-4, 4)
        a = 10 ** rng.uniform(-1, 3.5)
        y = rng.uniform(1.5, 83.0)
        e = int(rng.integers(1, 3))
        f = (L * a * (0.1 if e == 1 else 1.0)) ** 0.41
        Y = y if y >= 20 else 19.291 + 44.03 * math.exp(-y / 4.8441)
        D = E.pupil_diameter(L, a, y, e)
        worst = max(worst, abs(D - s27(f, Y)))
        if y < 20:
            worst28 = max(worst28, abs(s27(f, 19.4167 + 37.593 * math.exp(-0.208269 * y)) - s28(f, y)))
    assert worst < 1e-4
    assert worst28 < 1e-4
    f = (1e-4 * 100) ** 0.41
    assert s28(f, 2.0) - E.pupil_diameter(1e-4, 100.0, 2.0) == pytest.approx(0.22, abs=0.01)
    assert E.pupil_diameter(1e-9, 1.0, E.WY_Y0) == pytest.approx(7.75, abs=1e-3)
    assert E.pupil_diameter(1e12, 1.0, E.WY_Y0) == pytest.approx(2.0, abs=1e-2)
    assert E.pupil_diameter(100.0, 50.0, 40.0, eyes=1) == pytest.approx(E.pupil_diameter(10.0, 50.0, 40.0, 2),
                                                                        rel=1e-15)
    assert E.pupil_diameter(0.174, 100 * math.pi, 20.0, 2) == pytest.approx(7.33, abs=5e-3)
    assert E.field_area_deg2(20.0) == pytest.approx(100 * math.pi, rel=1e-15)
    assert E.pupil_diameter(1.0, 10.0, 20.0 - 1e-9) == pytest.approx(E.pupil_diameter(1.0, 10.0, 20.0), abs=1e-3)


# --- accommodation -----------------------------------------------------------------------------------------------
def test_paraxial_accommodation_solves_the_focus():
    fac = lambda A: E.ArizonaEye(A, 3.0)  # noqa: E731
    pa = E.paraxial_accommodation(fac, -250.0, lam=LD)
    assert pa["in_range"] and abs(pa["error"]) < 1e-9
    assert pa["A"] == pytest.approx(3.995, abs=1e-3)  # the design's 4.00 D (§8, a 0.01 D grid)
    far = E.paraxial_accommodation(fac, -1e9, lam=555.0)
    assert far["A"] == 0.0 and not far["in_range"]  # at 555 nm the relaxed Arizona eye is 0.17 D myopic
    near = E.paraxial_accommodation(fac, -50.0, lam=LD)
    assert near["A"] == E.A_MAX and not near["in_range"]


def test_auto_accommodation_against_paraxial_and_seidel():
    """The A of the smallest RMS blur of exact rays: with a 1 mm pupil it departs from the paraxial A by Seidel's
    third order — the best RMS plane lies 2/3 of the marginal longitudinal aberration from the paraxial focus — within
    2 % (the fifth order and the pupil's sampling); the departure grows as the pupil squared."""
    z = -250.0
    d = {}
    for p in (1.0, 2.0):
        fac = lambda A, p=p: E.ArizonaEye(A, p)  # noqa: E731
        pa = E.paraxial_accommodation(fac, z, lam=555.0)
        ac = E.accommodate(fac, [[0.0, 0.0, z]], lam=555.0, tol=1e-6, n_grid=41)
        d[p] = ac["A"] - pa["A"]
        if p == 1.0:
            eye = fac(pa["A"])
            sd = RO.seidel(eye.system, 555.0, z, stop=E.ModelEye.IRIS)
            lsa = sd["S"][0] / (2 * sd["n_img"] * sd["u_img"] ** 2)
            h = 1e-4
            dfe = (fac(pa["A"] + h).focus_error(555.0, z) - fac(pa["A"] - h).focus_error(555.0, z)) / (2 * h)
            assert d[p] == pytest.approx(2.0 / 3.0 * lsa / dfe, rel=0.02)
    assert d[2.0] / d[1.0] == pytest.approx(4.0, rel=0.03)


def test_auto_accommodation_finds_the_minimum_of_its_scan():
    """The golden-section result against a dense independent scan of the same blur; through a magnifier (the
    design's §8: the picture 80 mm before the lens's middle, the eye 20 mm behind it)."""
    lens = R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, R.Material("schott_n_bk7"))
    fac = lambda A: E.ArizonaEye(A, 3.0, z0=24.0)  # noqa: E731
    pts = [[0.0, 0.0, 4.0 - 80.0]]
    ac = E.accommodate(fac, pts, front=[lens], lam=555.0, tol=1e-5)
    grid = np.linspace(ac["A"] - 0.02, ac["A"] + 0.02, 41)
    rms = [E._blur(fac, float(A), 555.0, pts, [lens], 15) for A in grid]
    assert ac["rms"] <= min(rms) + 1e-12
    pa = E.paraxial_accommodation(fac, pts[0][2], front=[lens], lam=LD)
    assert pa["A"] == pytest.approx(2.408, abs=1e-3)  # the design's 2.41 D
    assert not ac["at_bound"] and abs(ac["A"] - pa["A"]) < 0.3


# --- the retina, the visual field, the cones ---------------------------------------------------------------------
def test_chief_ray_map_and_the_retinal_scale():
    eye = E.ArizonaEye(0.0, 4.0)
    cm = E.chief_ray_map(eye, 555.0, 0.01, n=3)
    mpd = E.mm_per_degree(eye, 555.0)
    # the traced chief ray at 0.01 deg against the paraxial scale (the retina is curved: z differs by rho^2/2R ~ 1e-9)
    assert cm["rho"][-1] / 0.01 == pytest.approx(mpd, rel=1e-6)
    assert E.mm_per_degree(eye, LD) == pytest.approx(0.2879, abs=1e-4)  # the design's 0.2879 mm per degree
    big = E.chief_ray_map(eye, 555.0, 10.0)
    assert np.all(np.diff(big["rho"]) > 0)
    # round trip of the two maps
    ax, ay = np.array([1.5, -2.0, 0.0, 3.0]), np.array([0.5, 2.5, -4.0, 0.0])
    x, y = E.retinal_point(eye, ax, ay, cmap=big)
    bx, by = E.visual_direction(eye, x, y, cmap=big)
    assert np.allclose(bx, ax, atol=1e-12) and np.allclose(by, ay, atol=1e-12)
    assert np.all(np.sign(x[[0, 1, 3]]) == -np.sign(ax[[0, 1, 3]])) and y[2] > 0  # inverted on the retina


def test_retinal_point_is_where_an_object_point_images():
    """Second method for the map: the centroid of the exact rays from a point 250 mm away, 3 deg off the axis seen
    from the entrance pupil's centre, through a 1 mm pupil of the eye accommodated to it, lies at the chief-ray point
    within 0.3 µm (the residual coma of the 1 mm pupil)."""
    fac = lambda A: E.ArizonaEye(A, 1.0)  # noqa: E731
    eye = fac(E.paraxial_accommodation(fac, -250.0, lam=555.0)["A"])
    zep = eye.entrance_pupil(555.0)["z"]
    t = math.tan(math.radians(3.0))
    obj = [0.0, t * (zep + 250.0), -250.0]
    sp = E.retinal_spots(eye, 555.0, [obj], n_grid=21)[0]
    x, y = E.retinal_point(eye, 0.0, 3.0, lam=555.0)
    assert abs(sp["centroid"][0]) < 1e-9 and sp["centroid"][1] == pytest.approx(float(y), abs=3e-4)
    assert sp["rms"] < 1e-3


def test_visual_field_turns_the_retinal_image_upright():
    eye = E.ArizonaEye(0.0, 4.0)
    x = y = np.linspace(-1.0, 1.0, 401)
    X, Y = np.meshgrid(x, y)
    xr, yr = E.retinal_point(eye, 1.0, 2.0)  # a spot imaged from 1 deg right, 2 deg up
    img = np.exp(-((X - xr) ** 2 + (Y - yr) ** 2) / (2 * 0.01 ** 2))
    vf = E.visual_field(eye, img, x, y, half_field_deg=3.0, n=121)
    iy, ix = np.unravel_index(np.argmax(vf["image"]), vf["image"].shape)
    assert vf["alpha_deg"][ix] == pytest.approx(1.0, abs=0.05) and vf["alpha_deg"][iy] == pytest.approx(2.0, abs=0.05)


def test_cone_mosaic_density_nyquist_and_aliasing():
    cm = E.ConeMosaic()
    assert cm.spacing == pytest.approx(2.4088e-3, abs=1e-7)  # the design's 2.409 µm
    assert 1.0 / abs(np.linalg.det(cm.basis)) == pytest.approx(cm.density, rel=1e-12)
    assert cm.nyquist == pytest.approx(1.0 / (math.sqrt(3.0) * cm.spacing), rel=1e-12)
    mpd = E.mm_per_degree(E.ArizonaEye(0.0, 4.0), LD)
    assert cm.nyquist_cpd(mpd) == pytest.approx(69.0, abs=0.05)
    lo, hi = (E.ConeMosaic(d).nyquist_cpd(mpd) for d in E.CONE_DENSITY_RANGE)
    assert (lo, hi) == pytest.approx((48.9, 88.1), abs=0.05)
    pts = cm.lattice(0.1)
    assert len(pts) == pytest.approx(cm.density * math.pi * 0.01, rel=0.01)
    d = np.hypot(*(pts[:, None, :] - pts[None, :, :]).transpose(2, 0, 1))
    d[d == 0] = np.inf
    assert d.min() == pytest.approx(cm.spacing, rel=1e-12)
    # a grating across the rows at f and at 2 f_N - f gives the same samples (aliasing)
    f = 0.7 * cm.nyquist
    g1 = cm.sample(lambda X, Y: np.cos(2 * math.pi * f * Y), None, None, pts, sub=1)
    g2 = cm.sample(lambda X, Y: np.cos(2 * math.pi * (2 * cm.nyquist - f) * Y), None, None, pts, sub=1)
    assert np.max(abs(g1 - g2)) < 1e-9
    # the cells tile the retina: the light sampled by the cones equals the light of the image
    blob = lambda X, Y: np.exp(-(X ** 2 + Y ** 2) / (2 * 0.02 ** 2))  # noqa: E731
    total = cm.sample(blob, None, None, cm.lattice(0.15), sub=6).sum() / cm.density
    assert total == pytest.approx(2 * math.pi * 0.02 ** 2, rel=1e-6)
    # the same from a gridded image (bilinear), to its interpolation error
    x = np.linspace(-0.2, 0.2, 801)
    X, Y = np.meshgrid(x, x)
    total_g = cm.sample(blob(X, Y), x, x, cm.lattice(0.15), sub=6).sum() / cm.density
    assert total_g == pytest.approx(2 * math.pi * 0.02 ** 2, rel=1e-3)


# --- myopia and glasses ------------------------------------------------------------------------------------------
def test_axial_myopia_far_points_and_spectacles():
    """Part 4 of the design's Lab work: the Arizona eye lengthened by 0.5, 1.0, 1.5 mm (A = 0, 587.6 nm): far-point
    vergences -1.355, -2.650, -3.894 D (the design's -1.354, -2.649, -3.894), about -2.59 D per mm; the thin lens at
    12 mm that corrects it F/(1 + dF) = -1.377, -2.737, -4.085 D [the design's -1.33, -2.57, -3.72 used
    F/(1 - dF): an error in earlier]; the exact plano N-BK7 lens's back-vertex power equals it (second method)."""
    V = [E.ArizonaEye(0.0, 4.0).far_point(LD)["vergence"]]
    for dl, v_ref, p_ref in ((0.5, -1.3548, -1.3772), (1.0, -2.6496, -2.7366), (1.5, -3.8945, -4.0854)):
        eye = E.ArizonaEye(0.0, 4.0, extra_length=dl)
        fp = eye.far_point(LD)
        assert fp["vergence"] == pytest.approx(v_ref, abs=1e-4)
        assert fp["vergence"] == pytest.approx(_vergence_steps(E.arizona_geometry(0), E.arizona_media(0), LD, dl),
                                               abs=1e-9)
        thin = E.spectacle_power(fp["vergence"], 12.0)
        assert thin == pytest.approx(p_ref, abs=1e-4)
        exact = E.correcting_power(eye, 12.0)
        assert exact == pytest.approx(thin, abs=1e-9)
        lens = E.spectacle_lens(exact, eye.z0 - 12.0)
        assert abs(eye.focus_error(LD, -math.inf, [lens])) < 1e-9
        V.append(fp["vergence"])
    assert np.polyfit([0.0, 0.5, 1.0, 1.5], V, 1)[0] == pytest.approx(-2.591, abs=1e-3)  # the design's fit


def test_spectacle_lens_back_vertex_power():
    """The back-vertex power by the paraxial matrices (the second method) equals the requested one at any
    thickness; a plus lens is thickened so that its edge keeps 1 mm (review EX3-optics F4: +4 … +10 D were refused
    as edges thinner than 0.5 mm, even negative), the edge by ``rays.edge_thickness`` (the sags, independently)."""
    for P in (-10.0, -4.0, -1.0, 0.0, 2.0, 3.5, 4.0, 6.0, 10.0):
        lens = E.spectacle_lens(P, 0.0, t=2.0)
        cp = RO.cardinal_points(R.System([lens]), LD)
        bvp = 1000.0 / cp["bfl"] if P else 1000.0 * cp["P"]
        assert bvp == pytest.approx(P, abs=1e-12)
        assert lens.surfaces()[1].z == 0.0
        edge = R.edge_thickness(lens)
        if P <= 2.0:  # minus lenses and weak plus lenses keep t = 2 mm (+2 D: edge 1.22 mm)
            assert lens.t == 2.0 and edge >= 1.0
        else:
            assert lens.t > 2.0 and edge == pytest.approx(1.0, abs=1e-12)
        kind = "plano" if P == 0 else ("plano-convex" if P > 0 else "plano-concave")
        assert lens.name.endswith(kind)
    R2 = (1.0 - R.Material("schott_n_bk7").n(LD)) / 0.01  # +10 D: the sphere's sag at 20 mm, plus the 1 mm edge
    assert E.spectacle_lens(10.0, 0.0).t == pytest.approx(1.0 + abs(R2) - math.sqrt(R2 * R2 - 400.0), abs=1e-12)


def test_the_accommodation_stays_where_the_model_eye_can_be_built():
    """Review EX3-optics F5: the Arizona lens's anterior surface grows more oblate with A, so an 8 mm pupil's iris
    reaches beyond it from about 9.2 D (``_build`` refuses). ``accommodation_limit`` against the closed form of that
    condition, the iris's semi-diameter = 0.995 × the reach of the conic |R_3| / √(1 + K_3) (the iris's semi-diameter
    by the paraxial ray from infinity at the pupil's edge through the cornea and the aqueous, whose depth shrinks with
    A; root-found here by bisection on the geometry alone); ``accommodate`` and ``paraxial_accommodation`` with the
    8 mm pupil no longer leave the range (they raised the eye's refusal), give the object at 250 mm its accommodation
    (the paraxial one within 0.4 D of the smallest blur's) and say the range's top; at 6 mm the range is the models'
    0–10 D."""
    fac = lambda A: E.ArizonaEye(A, 8.0)  # noqa: E731
    lim = E.accommodation_limit(fac)

    def y_iris(A):
        geo, med = E.arizona_geometry(A), E.arizona_media(A)
        nc, na = med["cornea"].n(LD), med["aqueous"].n(LD)
        h = 4.0
        p1, p2 = (nc - 1.0) / geo["R1"], (na - nc) / geo["R2"]
        y2 = h * (1.0 - geo["t1"] * p1 / nc)
        return y2 + geo["t_aq"] * (-h * p1 - y2 * p2) / na

    def g(A):
        geo = E.arizona_geometry(A)
        return (0.995 * geo["R3"] / math.sqrt(1.0 + geo["K3"]) if geo["K3"] > -1 else math.inf) - y_iris(A)

    for A in (0.0, 5.0, 9.0):
        assert y_iris(A) == pytest.approx(fac(A).iris_semi, rel=1e-12)
    lo, hi = 0.0, E.A_MAX
    assert g(lo) > 0 > g(hi)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if g(mid) > 0 else (lo, mid)
    assert lim == pytest.approx(lo, abs=2e-6)
    assert 9.1 < lim < 9.3
    fac(lim)
    with pytest.raises(ValueError) as e:
        fac(lim + 1e-5)
    assert code_of(e.value) == "eye.pupil_size"
    ac = E.accommodate(fac, [[0.0, 0.0, -250.0]], lam=555.0)
    pa = E.paraxial_accommodation(fac, -250.0, lam=555.0)
    assert ac["A_limit"] == lim and pa["A_limit"] == lim and not ac["at_bound"]
    assert 3.0 < ac["A"] < 5.0 and abs(ac["A"] - pa["A"]) < 0.4 and pa["in_range"]
    assert ac["scan"][0][-1] == lim
    # an object nearer than the model can focus (60 mm; paraxially beyond reach): the range's top, said
    near = E.accommodate(fac, [[0.0, 0.0, -60.0]], lam=555.0)
    assert near["at_bound"] and near["A"] == pytest.approx(lim, abs=2e-3)
    assert not E.paraxial_accommodation(fac, -60.0, lam=555.0)["in_range"]
    assert E.accommodation_limit(lambda A: E.ArizonaEye(A, 6.0)) == E.A_MAX
    assert E.accommodation_limit(lambda A: E.NavarroEye(A, 8.0)) == E.A_MAX
    with pytest.raises(ValueError) as e:  # an eye the model cannot build at all: the model's refusal
        E.accommodation_limit(lambda A: E.ArizonaEye(A, 9.0))
    assert code_of(e.value) == "eye.pupil_size"


# --- refusals ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("code, call", [
    ("eye.accommodation_range", lambda: E.ArizonaEye(10.5)),
    ("eye.accommodation_range", lambda: E.NavarroEye(-0.1)),
    ("eye.pupil_size", lambda: E.ArizonaEye(0.0, 9.0)),
    ("eye.pupil_size", lambda: E.ArizonaEye(10.0, 8.0)),  # the oblate lens ends at 3.18 mm from the axis
    ("eye.pupil_input", lambda: E.pupil_diameter(100.0, 10.0, age=90.0)),
    ("eye.pupil_input", lambda: E.pupil_diameter(0.0, 10.0)),
    ("eye.wavelength", lambda: E.ArizonaEye().power(300.0)),
    ("eye.wavelength", lambda: E.NavarroEye(media="table").power(555.0)),
    ("eye.wavelength", lambda: E.NavarroEye().power(1100.0)),
])
def test_refusals(code, call):
    with pytest.raises(ValueError) as e:
        call()
    assert code_of(e.value) == code
