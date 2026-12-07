# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.optics.imaging (EX3 E-L2; design ``sources/explore_EX3_lenses_2026-11-29_design.md`` §3.3–§3.5, §4.4): the
radiometric image by the direct trace against closed forms (the étendue, the view factor of a disc and of a
rectangle), against a second method (the sum of point-spread functions), the sampling error's estimate against an
independent larger sample, the flux balance, the ghosts, the screens between lenses, the colour of nine wavelengths
against 31, and the refusals."""

import math

import numpy as np
import pytest
from scipy.integrate import dblquad

from lfphys.codes import code_of
from lfphys.core.optics import imaging as IM
from lfphys.core.optics import rays as R
from lfphys.theories.approx import ray_optics as RO
from lfphys.tools import colour

LD = 587.5618
BK7 = R.Material("schott_n_bk7")
SF11 = R.Material("schott_n_sf11")
LENS = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)  # the design's default lens


def _iris(a):
    return R.Surface(-4.5, math.inf, a, stop=True)


def _picture_F(npx, lams, z=-300.0):
    """The design's test picture (an F and three colour squares on 40 mm) with three smooth spectra times a
    2856 K black body (normalised at a fixed wavelength)."""
    u = (np.arange(npx) + 0.5) / npx * 40.0 - 20.0
    X, Y = np.meshgrid(u, -u)
    F = (((abs(X + 8) < 2) & (Y > -12) & (Y < 12)) | ((Y > 8) & (Y < 12) & (X > -10) & (X < 4))
         | ((Y > -2) & (Y < 2) & (X > -10) & (X < 0)))
    W = np.zeros((npx, npx, 3))
    W[F] = 1
    for (cx, cy, k) in ((10, 10, 0), (10, 0, 1), (10, -10, 2)):
        W[(abs(X - cx) < 3.5) & (abs(Y - cy) < 3.5), k] = 1
    lams = np.asarray(lams, float)
    g = lambda c, s: np.exp(-0.5 * ((lams - c) / s) ** 2)  # noqa: E731
    planck = (lams * 1e-9) ** -5 / (np.exp(1.4388e-2 / (lams * 1e-9 * 2856.0)) - 1) / 1e30
    B = np.stack([g(615, 40), g(535, 35), g(455, 30)], -1) * planck[:, None]
    return IM.LambertianPicture(np.einsum("yxk,lk->lyx", W, B), lams, 40.0, z)


# --- closed forms -------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("a,b,z", [(1.0, 1.0, 1.0), (0.3, 2.0, 1.0), (5.0, 0.1, 1.0), (-2.0, 3.0, 0.7), (40, 40, 0.5)])
def test_view_factor_of_a_rectangle_against_quadrature(a, b, z):
    num = dblquad(lambda y, x: z * z / (math.pi * (x * x + y * y + z * z) ** 2), 0, abs(a), 0, abs(b),
                  epsabs=1e-15, epsrel=1e-13)[0] * np.sign(a) * np.sign(b)
    assert IM.view_factor_corner(a, b, z) == pytest.approx(num, rel=1e-11, abs=1e-15)


def test_free_space_is_the_exact_sum_of_the_pixels():
    """Screens before the lens: every value is sum L pi F over the pixels (a quadrature of z^2/(r^2+z^2)^2 over each
    lit pixel as the reference), at the centres of the extended lattice."""
    rng = np.random.default_rng(1)
    L = rng.random((2, 5, 6)) * (rng.random((5, 6)) > 0.3)
    pic = IM.LambertianPicture(L, [500.0, 600.0], (6.0, 4.0), -10.0, centre=(0.5, -0.25))
    fs = IM.free_space_planes(pic, [0.3, 2.0], margin=2)
    xc, yc = pic.pixel_centres()
    dx, dy = pic.pixel
    for iz, z in enumerate(fs.dz):
        for (i, j) in ((0, 0), (3, 4), (8, 9), (5, 2)):
            px, py = fs.x[j], fs.y[i]
            ref = np.zeros(2)
            for a in range(5):
                for b in range(6):
                    if L[:, a, b].max() == 0:
                        continue
                    v = dblquad(lambda y, x: z * z / ((x - px) ** 2 + (y - py) ** 2 + z * z) ** 2,
                                xc[b] - dx / 2, xc[b] + dx / 2, yc[a] - dy / 2, yc[a] + dy / 2,
                                epsabs=1e-14, epsrel=1e-12)[0]
                    ref += L[:, a, b] * v
            assert fs.E[iz, :, i, j] == pytest.approx(ref, rel=1e-9, abs=1e-12)


def test_free_space_of_a_disc_and_of_a_large_picture():
    """A finely pixelated uniform disc: the centre's irradiance pi L R^2 / (R^2 + z^2) within the disc's pixelation
    (its area error bounds it); a picture much larger than z: pi L at its centre."""
    n, size, Rd = 401, 8.0, 3.0
    u = (np.arange(n) + 0.5) / n * size - size / 2
    X, Y = np.meshgrid(u, -u)
    disc = (X ** 2 + Y ** 2 <= Rd ** 2).astype(float)
    pic = IM.LambertianPicture(disc[None], [550.0], size, 0.0)
    area_err = abs(disc.sum() * (size / n) ** 2 - math.pi * Rd ** 2) / (math.pi * Rd ** 2)
    for z in (0.5, 2.0, 6.0):
        E = IM.free_space_planes(pic, [z]).E[0, 0, n // 2, n // 2]
        ref = math.pi * Rd ** 2 / (Rd ** 2 + z * z)
        assert abs(E / (math.pi) - ref / math.pi) / (ref / math.pi) < 2e-3 + 2 * area_err
    big = IM.LambertianPicture(np.ones((1, 101, 101)), [550.0], 1000.0, 0.0)
    E = IM.free_space_planes(big, [0.5]).E[0, 0, 50, 50]
    assert math.pi * (1 - 1e-3) < E < math.pi


def test_point_flux_equals_the_etendue_integral():
    """The power of an axial point's rays (1152 jittered rays) against the 1-D quadrature over the cone with each
    meridional ray's own weight (measured 4e-6 rms over 20 seeds); the closed form with the axial ray's weight only
    differs by the oblique Fresnel and the thinner glass at the rim (+3.7e-4)."""
    S = R.System([LENS])
    m = RO.image(S, LD, -300.0)["m"]
    et = IM.etendue_irradiance(S, LD, -300.0, m)
    for seed in (1, 2, 3):
        sp = IM.spot(S, LD, (0.0, 0.0, -300.0), rays=(24, 48), seed=seed)
        assert sp.flux / et["flux_per_area"] - 1 == pytest.approx(0.0, abs=5e-5)
    assert et["sinU"] == pytest.approx(0.083273, abs=1e-6)  # the design's sin U (the first surface's rim)
    assert et["E_over_L"] / et["E_over_L_T0"] - 1 == pytest.approx(3.68e-4, abs=2e-5)


def test_off_axis_point_through_a_disc_is_the_disc_view_factor():
    """A plane iris only (no refraction, weights 1): the power of a point per unit area and radiance equals pi times
    the view factor of the disc from the point (quadrature), on and off the axis, with the rim's disc and with the
    general bound (forced by a curved first surface seen steeply)."""
    S = R.System([R.Surface(0.0, math.inf, 10.0, stop=True)])
    for h, z in ((0.0, -100.0), (30.0, -100.0), (60.0, -40.0)):
        ref = dblquad(lambda r, p: z * z * r / ((r * math.cos(p)) ** 2 + (r * math.sin(p) - h) ** 2 + z * z) ** 2,
                      0, 2 * math.pi, 0, 10.0, epsabs=1e-14, epsrel=1e-12)[0]
        sp = IM.spot(S, LD, (0.0, h, z), rays=(48, 96), seed=4)
        assert sp.flux == pytest.approx(ref, rel=2e-4)
        assert sp.launched == pytest.approx(sp.flux, rel=1e-14)
    # a steep first surface (|dz/dr| at the rim 2.3) seen from close by: the general bound; its flux against the
    # same through a disc twice as wide (no ray of the cone can be missed by either)
    ball = R.Lens(0.0, 6.0, -6.0, 8.0, 5.5, BK7)
    Sb = R.System([ball])
    O = np.array([[0.0, 8.0, -6.0]])
    zs, c, rad = IM.sampling_discs(Sb, O)
    assert zs == pytest.approx(0.0) and rad[0] > 5.5  # the bound, not the rim's disc
    a = IM.spot(Sb, LD, O[0], rays=(48, 96), seed=1).flux
    orig = IM.sampling_discs
    try:
        IM.sampling_discs = lambda s, o: (lambda z_, c_, r_: (z_, c_, 2 * r_))(*orig(s, o))
        b = IM.spot(Sb, LD, O[0], rays=(96, 192), seed=2).flux
    finally:
        IM.sampling_discs = orig
    assert a == pytest.approx(b, rel=5e-3)


def test_extended_object_irradiance_against_the_etendue():
    """A uniform picture much larger than the blur (iris 10 mm): the image's irradiance at the axis equals the
    point's flux per unit area over the local magnification squared (from the spots' centroids), within the sampling
    error; with the paraxial m (the closed form) it is 0.42 % lower (the centroids' magnification at the paraxial
    plane exceeds m by 0.21 %)."""
    S = R.System([_iris(10.0), LENS])
    im = RO.image(S, LD, -300.0)
    et = IM.etendue_irradiance(S, LD, -300.0, im["m"])
    pic = IM.LambertianPicture(np.ones((1, 41, 41)), [LD], 8.2, -300.0)
    out = IM.image_planes(S, pic, [im["z"]], window=1.0, pixels=2, rays=(24, 48), seed=5, check_diffraction=False)
    E = out.E[0, 0].mean()
    err = math.sqrt((out.half_diff[0, 0] ** 2).sum()) / out.E[0, 0].sum()
    c = [IM.spot(S, LD, (0.0, y, -300.0), [im["z"]], rays=(24, 48), seed=7).centroid[0, 1] for y in (-0.5, 0.5)]
    m_loc = (c[1] - c[0]) / 1.0
    assert m_loc / im["m"] - 1 == pytest.approx(2.1e-3, abs=3e-4)
    assert E == pytest.approx(et["flux_per_area"] / m_loc ** 2, rel=3 * err + 1e-4)
    assert E / et["E_over_L"] - 1 == pytest.approx(-4.2e-3, abs=1e-3)


# --- the image: balance, second method, sampling error ------------------------------------------------------------
def test_flux_balance_and_a_lossless_stop():
    """The light in a window that catches everything is the light behind the lens on every plane (the same rays:
    1e-12); through a bare iris every launched ray arrives with weight 1."""
    pic = _picture_F(16, [550.0])
    S = R.System([_iris(10.0), LENS])
    out = IM.image_planes(S, pic, [60.0, 147.4, 400.0], window=400.0, pixels=32, rays=(6, 12), seed=1)
    assert out.flux_window[:, 0] == pytest.approx(np.full(3, out.flux_out[0]), rel=1e-12)
    assert out.fates["alive"] + out.fates["vignetted"] == 2 * 6 * 6 * (pic.radiance[0] > 0).sum()
    Sb = R.System([R.Surface(0.0, math.inf, 5.0, stop=True)])
    o2 = IM.image_planes(Sb, pic, [10.0], window=400.0, pixels=8, rays=(6, 12), seed=1, check_diffraction=False)
    assert o2.flux_out == pytest.approx(o2.flux_launched, rel=1e-12)


SETUPS = {
    "iris 10 mm": (R.System([_iris(10.0), LENS]), [100.0, 147.4, 200.0]),
    "open lens": (R.System([LENS]), [120.0, 140.0, 180.0]),
    "N-SF11, iris 12 mm": (R.System([_iris(12.0), R.Lens(-4.0, 100.0, -100.0, 6.0, 20.0, SF11)]), [80.0, 110.0, 150.0]),
}


@pytest.mark.parametrize("name", list(SETUPS))
def test_direct_trace_against_the_psf_sum(name):
    """The second method (design §3.4): on three set-ups, before, at and behind the image, the two images differ by
    their combined sampling errors (the rms ratio over the lit pixels within 0.6–1.5; measured 0.82–1.06 with 17,
    33 and 65 heights alike: the interpolation between heights is below the sampling error), and their flux to 1e-4."""
    S, zs = SETUPS[name]
    lams = np.array([470.0, 560.0, 650.0])
    pic = _picture_F(24, lams)
    d = IM.image_planes(S, pic, zs, window=40.0, pixels=48, rays=(16, 32), seed=1, check_diffraction=False)
    p = IM.image_psf_sum(S, pic, zs, window=40.0, pixels=48, heights=17, rays_per_height=(64, 64), samples=512,
                         seed=2)
    assert p.flux_out == pytest.approx(d.flux_out, rel=1e-4)
    for i in range(len(zs)):
        a, b = d.E[i], p.E[i]
        lit = np.broadcast_to(a.sum(0) > 0.05 * a.sum(0).max(), a.shape)
        ratio = math.sqrt(np.sum((a - b)[lit] ** 2) / np.sum((d.half_diff[i] ** 2 + p.half_diff[i] ** 2)[lit]))
        assert 0.6 < ratio < 1.5, (name, zs[i], ratio)


def test_the_sampling_error_estimate_against_a_larger_sample():
    """The half-sample estimate of the error against the difference from an independent sample with four times the
    rays (design §4.4: within a factor 1.5; measured 0.91–0.99)."""
    S = R.System([_iris(10.0), LENS])
    pic = _picture_F(32, [550.0])
    zs = [100.0, 147.4, 200.0]
    a = IM.image_planes(S, pic, zs, window=40.0, pixels=48, rays=(8, 16), seed=11)
    b = IM.image_planes(S, pic, zs, window=40.0, pixels=48, rays=(16, 32), seed=12)
    for i in range(3):
        m = a.E[i, 0] > 0.05 * a.E[i, 0].max()
        actual = math.sqrt(np.sum((a.E[i, 0] - b.E[i, 0])[m] ** 2))
        est = math.sqrt(np.sum(a.half_diff[i, 0][m] ** 2 + b.half_diff[i, 0][m] ** 2))
        assert 1 / 1.5 < actual / est < 1.5
    err = a.sampling_error()
    assert np.all(np.isfinite(err)) and err[1] < err[0] and err[1] < err[2]  # sharpest at the image


def test_ghosts_add_their_own_light():
    """A plane-parallel N-BK7 plate behind a 10 mm iris: the two-reflection ghost carries R^2 of the light near
    normal incidence (R the normal Fresnel reflectance; the cone's 1.9 deg and the ghost's extra 10 mm of glass
    change it by < 0.5 %; without the iris 4 % of the ghost's rays drift past the plate's rim); the images with ghosts
    are the images without them plus the ghosts' (same seed: 1e-12)."""
    plate = R.System([_iris(10.0), R.Lens(0.0, math.inf, math.inf, 5.0, 25.0, BK7)])
    pic = IM.LambertianPicture(np.ones((1, 4, 4)), [LD], 2.0, -300.0)
    g0 = IM.image_planes(plate, pic, [20.0, 300.0], window=200.0, pixels=32, rays=(12, 24), seed=2,
                         check_diffraction=False)
    g1 = IM.image_planes(plate, pic, [20.0, 300.0], window=200.0, pixels=32, rays=(12, 24), seed=2, ghosts=True,
                         check_diffraction=False)
    n = BK7.n(LD)
    R0 = ((n - 1) / (n + 1)) ** 2
    assert g1.flux_ghost[0] / g1.flux_out[0] == pytest.approx(R0 ** 2, rel=1e-2)
    assert np.max(np.abs(g1.E - g1.E_ghost - g0.E)) <= 1e-12 * g0.E.max()


def test_screens_between_lenses():
    """A screen between two lenses sees the first lens's light: the same image as the first lens alone (the same
    rays, 1e-12); a screen that cuts a lens is refused."""
    l2 = R.Lens(60.0, 80.0, math.inf, 5.0, 25.0, BK7)
    two = R.System([_iris(10.0), LENS, l2])
    one = R.System([_iris(10.0), LENS])
    pic = _picture_F(12, [550.0])
    a = IM.image_planes(two, pic, [30.0, 200.0], window=40.0, pixels=24, rays=(6, 12), seed=3)
    b = IM.image_planes(one, pic, [30.0], window=40.0, pixels=24, rays=(6, 12), seed=3)
    assert np.max(np.abs(a.E[0] - b.E[0])) <= 1e-12 * b.E.max()
    assert a.flux_window[1, 0] > 0
    with pytest.raises(ValueError):
        IM.image_planes(two, pic, [61.0], window=40.0, pixels=24, rays=(6, 12))
    with pytest.raises(ValueError):
        IM.image_planes(two, pic, [-100.0], window=40.0, pixels=24, rays=(6, 12))


def test_colour_of_nine_wavelengths_against_31():
    """Nine wavelengths (440–680 nm by 30) against 31 (400–700 by 10) for the design's picture at the image, each
    strip with its own exposure (its white at the 99.5th percentile of Y): CIE76 Delta E <= 2 on the lit pixels
    (measured 0.86 at most, 0.26 on average)."""
    S = R.System([_iris(10.0), LENS])
    l9, l31 = np.arange(440.0, 681.0, 30.0), np.arange(400.0, 701.0, 10.0)
    o9 = IM.image_planes(S, _picture_F(32, l9), [147.4], window=40.0, pixels=48, rays=(12, 24), seed=3)
    o31 = IM.image_planes(S, _picture_F(32, l31), [147.4], window=40.0, pixels=48, rays=(12, 24), seed=3)
    X9 = IM.to_xyz(o9.E, l9, colour.cmfs(l9))[0]
    X31 = IM.to_xyz(o31.E, l31, colour.cmfs(l31))[0]

    def lab(X, Xn):
        f = lambda t: np.where(t > (6 / 29) ** 3, np.cbrt(t), t / (3 * (6 / 29) ** 2) + 4 / 29)  # noqa: E731
        fx, fy, fz = f(X[..., 0] / Xn[0]), f(X[..., 1] / Xn[1]), f(X[..., 2] / Xn[2])
        return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)

    Yn = np.percentile(X31[..., 1], 99.5)
    white = X31[..., 1] >= 0.99 * Yn
    Xn31 = X31[white].mean(0) / X31[white].mean(0)[1] * Yn
    Xn9 = X9[white].mean(0) / X9[white].mean(0)[1] * np.percentile(X9[..., 1], 99.5)
    lit = X31[..., 1] > 0.05 * Yn
    dE = np.linalg.norm(lab(X9, Xn9) - lab(X31, Xn31), axis=-1)[lit]
    assert dE.max() <= 2.0 and dE.mean() < 0.5


def test_band_weights_and_xyz():
    assert IM.band_weights([440.0, 470.0, 500.0]) == pytest.approx([30.0, 30.0, 30.0])
    assert IM.band_weights([400.0, 410.0, 430.0]) == pytest.approx([10.0, 15.0, 20.0])
    lam = np.arange(400.0, 701.0, 10.0)
    E = np.ones((2, len(lam), 3, 3))
    X = IM.to_xyz(E, lam, colour.cmfs(lam))
    assert X.shape == (2, 3, 3, 3)
    assert X[0, 0, 0] == pytest.approx((colour.cmfs(lam) * 10.0).sum(0), rel=1e-14)


# --- refusals -----------------------------------------------------------------------------------------------------
def test_refusals():
    S = R.System([_iris(10.0), LENS])
    pic = _picture_F(8, [550.0])
    with pytest.raises(ValueError) as e:  # 0.5 um pixels: the Airy radius (5.1 um) is ten of them
        IM.image_planes(S, pic, [147.4], window=0.05, pixels=100, rays=(4, 8))
    assert code_of(e.value) == "imaging.diffraction_limited"
    with pytest.raises(ValueError) as e:
        IM.image_planes(S, pic, [147.4], window=1.0, pixels=4, rays=(4, 8), window_centre=(500.0, 0.0))
    assert code_of(e.value) == "imaging.window"
    assert IM.airy_radius(S, LD, -300.0) == pytest.approx(5.10e-3, rel=1e-2)
    with pytest.raises(ValueError):
        IM.image_planes(S, pic, [147.4], window=10.0, pixels=4, rays=(4, 7))


def test_arrival_map_through_a_plate():
    """The earliest group path per pixel (the flash's arrival-time map): through a 5 mm N-BK7 plate on the axis the
    light arrives after the straight distance plus (n_g - 1) t (n_g the glass's group index), within the slack of
    the pixels' size (a ray's extra path over the axis's at most (r^2) / (2 dz) for r the pixels' half-diagonals)."""
    plate = R.System([_iris(0.3), R.Lens(0.0, math.inf, math.inf, 5.0, 25.0, BK7)])
    pic = IM.LambertianPicture(np.ones((1, 1, 1)), [LD], 0.1, -300.0)
    out = IM.image_planes(plate, pic, [100.0, 200.0], window=1.0, pixels=11, rays=(12, 24), seed=4, arrival=True,
                          check_diffraction=False)
    ng = BK7.group_index(LD)
    for k, z in enumerate((100.0, 200.0)):
        ref = (z + 300.0) + (ng - 1.0) * 5.0
        slack = (0.05 * math.sqrt(2) + 0.5 / 11 * math.sqrt(2)) ** 2 / (2 * (z + 300.0))
        assert ref - 1e-9 <= out.arrival[k, 5, 5] <= ref + slack + 1e-9
        assert np.all(np.isnan(out.arrival[k]) | (out.arrival[k] >= out.arrival[k, 5, 5] - 1e-9))


def test_rays_going_backwards_reach_no_screen_behind_the_lens():
    """Review EX3-optics F1: a near-hemispherical N-SF66 lens (R ±6 mm, clear semi-diameter 5.5 mm) seen from a point
    15 mm off the axis 20 mm before it sends some rays out of its back surface going backwards (D_z < 0); they reach
    no screen behind the lens. The spot's rays, positions, centroid and rms against ``Rays.to_plane`` on the same
    rays (the second method: a carry that refuses t < 0); ``_carry`` gives NaN for them; the direct trace bins only
    the forward light (the window catches all of it: its light is ``flux_out``) and books the rest apart. Before the
    fix the backward rays were carried to |y| of tens of metres and moved the centroid by 25 mm."""
    sf66 = R.Material("schott_n_sf66")
    S = R.System([R.Surface(-0.5, math.inf, 5.5, stop=True), R.Lens(0.0, 6.0, -6.0, 7.71, 5.5, sf66)])
    obj = np.array([0.0, 15.0, -20.0])
    z = 7.71 + 30.0
    # the spot's own rays, launched as ``spot`` launches them, carried by Rays.to_plane
    rng = np.random.default_rng(5)
    ux, uy = IM.disc_cells(400, 500, rng)
    P0, D0, g = IM._launch(S, np.repeat(obj[None], ux.shape[1], axis=0), ux[0], uy[0])
    r = R.trace(S, 550.0, P0, D0, polarization="sp")
    back = r.alive & (r.D[:, 2] < 0)
    assert back.sum() >= 5  # the case exists (18 of 71 656 live rays)
    tp = r.to_plane(z)
    assert not tp["ok"][back].any()
    pw = g[tp["ok"]] / ux.shape[1] * r.w[tp["ok"]]
    cen = (tp["P"][tp["ok"], :2] * pw[:, None]).sum(0) / pw.sum()
    rms = math.sqrt((((tp["P"][tp["ok"], :2] - cen) ** 2).sum(1) * pw).sum() / pw.sum())
    sp = IM.spot(S, 550.0, obj, [z], rays=(400, 500), seed=5, polarization="sp")
    assert np.all(sp.D[:, 2] > 0) and np.all(np.isfinite(sp.H))
    assert sp.flux == pytest.approx(pw.sum(), rel=1e-12)
    assert sp.centroid[0] == pytest.approx(cen, rel=1e-9, abs=1e-9)
    assert sp.rms[0] == pytest.approx(rms, rel=1e-9)
    H = IM._carry(r.P[back], r.D[back], [z])
    assert np.all(np.isnan(H))
    # the direct trace: one tiny pixel at the point, a window that catches every forward ray
    pic = IM.LambertianPicture(np.ones((1, 1, 1)), [550.0], 1e-3, -20.0, centre=(0.0, 15.0))
    out = IM.image_planes(S, pic, [z], window=1e7, pixels=8, rays=(200, 250), seed=3, polarization="sp",
                          object_sampling="centre", check_diffraction=False)
    back_share = out.info["flux_backward"][0] / (out.info["flux_backward"][0] + out.flux_out[0])
    assert 0 < back_share < 1e-3
    assert out.flux_window[0, 0] == pytest.approx(out.flux_out[0], rel=1e-12)
