# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.optics.imaging.image_screens``: images through posed scenes with mirrors (AB4-b, step E-RP; design
``sources/explore_AB4_2026-12-19_design.md`` §3.1, §3.2): a concave mirror's image against the étendue's closed form
(as EX3's lens), the screen's own shadow against the view factor of its rectangle, the second method (a lens by
``image_planes``), a plane mirror's fold (the same image, its sense reversed), a screen beside an off-axis object
(Coddington's line foci), the back-silvered mirror's ghosts, the arrival map and the refusals; after review
R-AB4b-RP also the light beside the entrance not followed (a wide window, a fold mirror behind a lens), a total shadow
and a prism used as a mirror (no ghost). Units mm and nm."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.optics import imaging as IM
from lfphys.core.optics import rays as R

LAM = 550.0
BK7 = R.Material("schott_n_bk7")
MIRROR = R.PosedSurface(R.Quadric(-200.0), R.Pose(), R.Circle(25.4), "mirror", name="concave")
SAG = float(R._sag(-1 / 200.0, 0.0, 25.4))
SIN2U = 25.4 ** 2 / (25.4 ** 2 + (300.0 + SAG) ** 2)  # the axial point at 300 mm: the cone to the mirror's rim
BACK = IM.Screens((0.0, 0.0, 0.0), (0.0, 0.0, -1.0), [150.0])  # the reflected side: 1/300 + 1/150 = 2/200


def _point(size=0.01, z=-300.0, y=0.0):
    return IM.LambertianPicture(np.ones((1, 1, 1)), [LAM], size, z, centre=(0.0, y))


def _err(out, i=0):
    return math.sqrt(float((out.half_diff[i, 0] ** 2).sum())) / float(out.E[i, 0].sum())


def test_a_points_light_on_the_reflected_side_and_the_screens_shadow():
    """An axial point (a 0.01 mm pixel) 300 mm before a concave mirror (R 200 mm, 50.8 mm across, ideal): every ray
    that meets the mirror lands on the screen at its image 150 mm before the mirror; its power per unit area and
    radiance is pi sin^2 U (the cone to the rim) within the sampling error. With the screen's shadow (14 x 14 mm, inside
    the cone) the screen stops pi F of it on its back, F the view factor of its rectangle from the point (exact), and
    the image gets the rest: pi (sin^2 U - F); the ledger closes."""
    pic = _point()
    sc = R.Scene([MIRROR])
    a = IM.image_screens(sc, pic, BACK, window=14.0, pixels=8, rays=(48, 96), seed=1, shadow=None,
                         check_diffraction=False)
    dA = 1e-4
    assert a.flux_window[0, 0] / dA == pytest.approx(math.pi * SIN2U, rel=1.5e-3)
    b = IM.image_screens(sc, pic, BACK, window=14.0, pixels=8, rays=(48, 96), seed=1, check_diffraction=False)
    F = IM.view_factor_rect(0.0, 0.0, -7.0, 7.0, -7.0, 7.0, 150.0)
    assert b.info["flux_shadow"][0, 0] / dA == pytest.approx(math.pi * F, rel=2e-3)
    assert b.flux_window[0, 0] / dA == pytest.approx(math.pi * (SIN2U - F), rel=6e-3)
    L = b.info["ledger"][0]
    assert abs(L["balance"]) < 1e-12 * L["launched"]
    assert b.flux_window[0, 0] + b.info["flux_shadow"][0, 0] == pytest.approx(a.flux_window[0, 0], rel=1e-12)


def _centroid(scene, pt, screens):
    """The power-weighted centroid (global) of a point's forward rays on the screen plane (a fine midpoint grid)."""
    ux, uy = IM.disc_cells(256, 512, np.random.default_rng(3), jitter=False)
    C, rho = IM._bounding_sphere(scene.surfaces[0])
    O = np.repeat(np.asarray(pt, float)[None], ux.shape[1], 0)
    P, D, g = IM._scene_launch(C, rho, O, ux[0], uy[0])
    r = R.trace_scene(scene, LAM, P, D, split=False)
    o, ex, ey, ax = screens.frame
    e = r.escaping & (r.D @ ax > 0)  # the light that comes to the screen (not the rays that missed the mirror)
    s = screens.distances[0]
    t = (s - (r.P0[e] - o) @ ax) / (r.D[e] @ ax)
    X = r.P0[e] + t[:, None] * r.D[e]
    w = r.power0[e] * g[r.origin[e]]
    return (X * w[:, None]).sum(0) / w.sum()


def test_an_extended_objects_image_against_the_etendue():
    """A uniform picture much larger than the blur, 300 mm before the concave mirror: the irradiance at the image's
    centre equals the axial point's pi sin^2 U over the local magnification squared (from the points' centroids)
    within the sampling error; the paraxial m = -1/2 gives a value 1.1 % higher (at the paraxial image plane the
    sphere's aberration makes the centroids' magnification 0.5 % larger, as EX3's lens's: +0.2 %)."""
    sc = R.Scene([MIRROR])
    pic = IM.LambertianPicture(np.ones((1, 41, 41)), [LAM], 8.2, -300.0)
    out = IM.image_screens(sc, pic, BACK, window=1.0, pixels=2, rays=(24, 48), seed=5, shadow=None)
    E = out.E[0, 0].mean()
    c = [_centroid(sc, (0.0, y, -300.0), BACK)[1] for y in (-1.0, 1.0)]
    m_loc = (c[1] - c[0]) / 2.0
    assert m_loc < 0
    assert E == pytest.approx(math.pi * SIN2U / m_loc ** 2, rel=3 * _err(out) + 1e-4)
    assert m_loc / -0.5 - 1 == pytest.approx(5.3e-3, abs=1e-3)
    assert E / (math.pi * SIN2U / 0.25) - 1 == pytest.approx(-1.07e-2, abs=1.5e-3)
    sinU_img = 25.4 / math.hypot(25.4, 150.0 + SAG)  # the image-space cone of the axial point's light
    rA = IM.airy_radius_scene(sc, LAM, (0.0, 0.0, -300.0))
    assert rA == pytest.approx(0.61 * LAM * 1e-6 / sinU_img, rel=0.03)  # spherical aberration widens the cone
    assert out.airy_ratio == pytest.approx(rA / 0.5, rel=1e-12)


def _picture_F(npx=16, z=-300.0, size=20.0):
    u = (np.arange(npx) + 0.5) / npx * size - size / 2
    X, Y = np.meshgrid(u, -u)
    s = size / 40.0
    F = (((abs(X + 8 * s) < 2 * s) & (Y > -12 * s) & (Y < 12 * s)) | ((Y > 8 * s) & (Y < 12 * s) & (X > -10 * s)
                                                                     & (X < 4 * s)) | ((abs(Y) < 2 * s) &
                                                                                       (X > -10 * s) & (X < 0)))
    return IM.LambertianPicture(F[None].astype(float) * 1.0, [LAM], size, z)


def test_the_second_method_a_lens_by_image_planes():
    """A lens system without mirrors as a scene (``Scene.from_system``, the forward path): its images on three screens
    against ``image_planes`` (the centred direct trace, independently sampled): the difference within the combined
    sampling errors (rms ratio 0.6–1.5 over the lit pixels) and the flux within 3e-3."""
    lens = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)
    S = R.System([lens])
    pic = _picture_F(24, z=-300.0, size=40.0)
    zs = [120.0, 147.4, 180.0]
    a = IM.image_planes(S, pic, zs, window=40.0, pixels=48, rays=(16, 32), seed=1, check_diffraction=False)
    b = IM.image_screens(R.Scene.from_system(S), pic, IM.Screens((0, 0, 0), (0, 0, 1), zs), window=40.0, pixels=48,
                         rays=(16, 32), seed=2, split=False, check_diffraction=False)
    for i in range(3):
        A, B = a.E[i, 0], b.E[i, 0]
        lit = A > 0.05 * A.max()
        ratio = math.sqrt(np.sum((A - B)[lit] ** 2) / np.sum((a.half_diff[i, 0] ** 2 + b.half_diff[i, 0] ** 2)[lit]))
        assert 0.6 < ratio < 1.5, (zs[i], ratio)
    assert b.flux_window[:, 0] == pytest.approx(a.flux_window[:, 0], rel=3e-3)


def test_a_plane_mirror_folds_the_image_and_reverses_its_sense():
    """The same lens with an ideal plane mirror at 45 degrees behind it: the screens on the folded axis (-y) receive
    the unfolded system's image, the same rays (the same launch and seed), mirrored left to right in the screens'
    frame (a mirror reverses the sense): equal pixel by pixel within 1e-9 of the image's maximum except on a few
    pixels where a ray falls on a pixel edge, and the flux equal to 1e-12."""
    lens = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)
    sc0 = R.Scene.from_system(R.System([lens]))
    fold = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 60.0), (0.0, 1.0, 1.0), (0.0, 1.0, -1.0)),
                          R.Rect(30.0, 45.0), "mirror", reflects="both", name="fold")
    sc1 = R.Scene(list(sc0.surfaces) + [fold])
    pic = _picture_F(16, z=-300.0, size=40.0)
    zs = [147.4, 170.0]
    kw = dict(window=40.0, pixels=32, rays=(8, 16), seed=3, split=False, check_diffraction=False)
    a = IM.image_screens(sc0, pic, IM.Screens((0, 0, 0), (0, 0, 1), zs), **kw)
    b = IM.image_screens(sc1, pic, IM.Screens((0, 0, 60.0), (0, -1, 0), [z - 60.0 for z in zs], up=(0, 0, -1)), **kw)
    assert b.flux_window[:, 0] == pytest.approx(a.flux_window[:, 0], rel=1e-12)
    for i in range(2):
        A, B = a.E[i, 0], b.E[i, 0][:, ::-1]
        diff = np.abs(A - B) > 1e-9 * A.max()
        assert diff.sum() <= 0.01 * diff.size, diff.sum()
        assert not np.allclose(a.E[i, 0], b.E[i, 0], rtol=0, atol=1e-3 * A.max())  # not the same without the flip


def test_a_screen_beside_an_off_axis_object():
    """The concave mirror (stopped down to 12 mm: thin pencils) turned by 10 degrees (a real bench keeps the screen out
    of the beam): the screens along the reflected axis (20 degrees from it) beside the picture get all the light that
    meets the mirror (no shadow on the incoming light) and a point's image is two lines: its width across the plane of
    incidence is least at the sagittal focus and along it at the tangential one, as Coddington's 1/s'_t = 2/(R cos a)
    - 1/s, 1/s'_s = 2 cos a / R - 1/s put them (within the 0.25 mm step of the screens)."""
    a = math.radians(10.0)
    sc = R.Scene([R.PosedSurface(R.Quadric(-200.0), R.Pose.rotated(rx=10.0), R.Circle(6.0), "mirror")])
    s = 300.0
    st = 1.0 / (2.0 / (200.0 * math.cos(a)) - 1.0 / s)
    ss = 1.0 / (2.0 * math.cos(a) / 200.0 - 1.0 / s)
    dists = np.round(np.arange(st - 2.0, ss + 2.0, 0.25), 6)
    axis = (0.0, math.sin(2 * a), -math.cos(2 * a))  # the vertex's normal (0, -sin a, cos a) reflects +z
    scr = IM.Screens((0.0, 0.0, 0.0), axis, dists)
    out = IM.image_screens(sc, _point(), scr, window=3.0, pixels=600, rays=(64, 128), seed=4,
                           check_diffraction=False)
    assert np.all(out.info["flux_shadow"] == 0.0)
    assert out.flux_window[:, 0] == pytest.approx(np.full(len(dists), out.flux_out[0]), rel=1e-12)
    E = out.E[:, 0]
    x, y = out.x, out.y

    def width(img, along):
        p = img.sum(axis=0 if along == "x" else 1)
        c = x if along == "x" else y
        m = (p * c).sum() / p.sum()
        return math.sqrt((p * (c - m) ** 2).sum() / p.sum())

    wx = [width(E[i], "x") for i in range(len(dists))]
    wy = [width(E[i], "y") for i in range(len(dists))]
    assert abs(dists[int(np.argmin(wx))] - ss) <= 0.25 and abs(dists[int(np.argmin(wy))] - st) <= 0.25
    assert round(ss - st, 2) == 6.89  # the astigmatic difference of a 300 mm object at 10 degrees
    # the image cone of the light that met the mirror (not the rays launched beside it, which go on along +z)
    assert IM.airy_radius_scene(sc, LAM, (0.0, 0.0, -s)) == pytest.approx(0.61 * LAM * 1e-6 / (6.0 / 150.0), rel=0.03)


def test_the_back_silvered_mirrors_ghost_image():
    """A back-silvered N-BK7 plate (4 mm, silver) at 45 degrees and a small source: the ghosts' light (the front
    surface's 5.3 % and the multiple reflections) is in ``E_ghost`` apart; its share of the light on the screen equals
    the single ray's (design (R): (5.284 + 4.195 + ...) / (sum)) within 1 % for the narrow beam an iris 8 mm wide
    lets through (the iris stops the rest; the ledger closes)."""
    iris = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, -25.0)), R.Annulus(4.0, 60.0), "stop", name="iris")
    sc = R.Scene(R.plate(R.Pose.rotated((0.0, 0.0, 0.0), rx=-45.0), 4.0, 30.0, BK7, back="mirror",
                         coating=R.Coating(R.Material("ag_johnson_christy"))) + [iris])
    scr = IM.Screens((0.0, 0.0, 0.0), (0.0, -1.0, 0.0), [500.0], up=(0.0, 0.0, 1.0))
    pic = _point(size=0.2, z=-500.0)
    out = IM.image_screens(sc, pic, scr, window=40.0, pixels=80, rays=(8, 16), seed=6, check_diffraction=False,
                           floor=1e-9, entrance=((0.0, 0.0, -25.0), 4.0))
    ray = R.trace_scene(sc, LAM, [[0.0, 0.0, -20.0]], [[0.0, 0.0, 1.0]], floor=1e-9)
    e = ray.escaping
    share = ray.power0[e & (ray.n_fresnel > 0)].sum() / ray.power0[e].sum()
    assert out.flux_ghost[0] / out.flux_out[0] == pytest.approx(share, rel=1e-2)
    assert out.flux_window[0, 0] == pytest.approx(out.flux_out[0], rel=1e-4)  # the window catches the light out
    assert out.E_ghost[0, 0].sum() / out.E[0, 0].sum() == pytest.approx(share, rel=1e-2)  # the pixels' ghost image
    assert np.all(out.E_ghost >= 0)
    assert abs(out.info["ledger"][0]["balance"]) < 1e-12 * out.info["ledger"][0]["launched"]


def test_the_arrival_map_of_a_mirror():
    """The earliest group path at the image's centre is the straight path picture - mirror - screen of the axial
    ray (300 + 150 mm, the sag aside) to within the pixel's geometry."""
    out = IM.image_screens(R.Scene([MIRROR]), _point(), BACK, window=2.0, pixels=5, rays=(16, 32), seed=2,
                           shadow=None, check_diffraction=False, arrival=True)
    assert out.arrival[0, 2, 2] == pytest.approx(450.0, abs=0.01)
    assert np.isnan(out.arrival[0, 0, 0])


def test_refusals():
    """A picture inside the entrance's bounding sphere (``imaging.entrance``); a pixel smaller than four Airy radii
    (``imaging.diffraction_limited``); a window that no light reaches from either side (``imaging.window``; a screen
    whose shadow covers the beam is a set-up with a dark image, not refused: ``test_a_total_shadow_is_a_dark_image``);
    a shadow smaller than the window."""
    sc = R.Scene([MIRROR])
    with pytest.raises(ValueError) as e:
        IM.image_screens(sc, _point(z=-10.0), BACK, window=2.0, pixels=4, check_diffraction=False)
    assert code_of(e.value) == "imaging.entrance"
    with pytest.raises(ValueError) as e:
        IM.image_screens(sc, _point(), BACK, window=0.01, pixels=8)
    assert code_of(e.value) == "imaging.diffraction_limited"
    with pytest.raises(ValueError) as e:
        IM.image_screens(sc, _point(), BACK, window=2.0, pixels=4, window_centre=(40.0, 0.0), shadow=None,
                         check_diffraction=False)
    assert code_of(e.value) == "imaging.window"
    with pytest.raises(ValueError):
        IM.image_screens(sc, _point(), BACK, window=2.0, pixels=4, shadow=(1.0, 1.0), check_diffraction=False)


# --- added by the processing of review R-AB4b-RP (2026-12-22) ------------------------------------------------------
def test_no_light_beside_a_lens_on_a_wide_window():
    """A lens as a scene (``Scene.from_system``, no mount) on a window much wider than its image (120 mm at 150 mm
    behind it): only the light that meets the entrance surface first is followed, so no light lands outside the
    lens's image (r > 30 mm), as with ``image_planes`` (its mount opaque); the launched light that passed beside the
    lens is ``flux_missed`` (the review found it as a ring at r = 34-42 mm, 2.4 % of the image); the fluxes agree
    within the sampling error. With a large plane mirror at 45 degrees behind the lens, which the light passing beside
    the lens would meet first, the folded screen is the same: no ring, the same flux to 1e-12."""
    lens = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)
    S = R.System([lens])
    pic = IM.LambertianPicture(np.ones((1, 9, 9)), [LAM], 9.0, -300.0)
    kw = dict(window=120.0, pixels=60, rays=(16, 32), check_diffraction=False)
    a = IM.image_planes(S, pic, [150.0], seed=1, **kw)
    b = IM.image_screens(R.Scene.from_system(S), pic, IM.Screens((0, 0, 0), (0, 0, 1), [150.0]), seed=2,
                         split=False, **kw)
    X, Y = np.meshgrid(b.x, b.y)
    ring = np.hypot(X, Y) > 30.0
    assert a.E[0, 0][ring].max() == 0.0 and b.E[0, 0][ring].max() == 0.0
    assert b.info["flux_missed"][0] > 0.01 * b.flux_out[0]
    assert b.flux_window[0, 0] == pytest.approx(b.flux_out[0], rel=1e-12)
    assert b.flux_window[0, 0] == pytest.approx(a.flux_window[0, 0], rel=3e-3)
    fold = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 60.0), (0.0, 1.0, 1.0), (0.0, 1.0, -1.0)),
                          R.Rect(80.0, 120.0), "mirror", reflects="both", name="fold")
    c = IM.image_screens(R.Scene(list(R.Scene.from_system(S).surfaces) + [fold]), pic,
                         IM.Screens((0, 0, 60.0), (0, -1, 0), [90.0], up=(0, 0, -1)), seed=2, split=False, **kw)
    assert c.E[0, 0][ring].max() == 0.0
    assert c.flux_window[0, 0] == pytest.approx(b.flux_window[0, 0], rel=1e-12)
    assert c.info["flux_missed"][0] == pytest.approx(b.info["flux_missed"][0], rel=1e-12)


def test_a_total_shadow_is_a_dark_image():
    """A screen whose shadow (200 x 200 mm) covers the whole beam to the concave mirror: a dark image (not refused),
    and its shadow is all the light that would have met the mirror: the unshadowed image's flux, to 1e-12 (the light
    launched beside the mirror is not followed, so it casts no shadow)."""
    sc = R.Scene([MIRROR])
    kw = dict(window=14.0, pixels=8, rays=(48, 96), seed=1, check_diffraction=False)
    a = IM.image_screens(sc, _point(), BACK, shadow=None, **kw)
    b = IM.image_screens(sc, _point(), BACK, shadow=(200.0, 200.0), **kw)
    assert np.all(b.E == 0.0) and b.flux_window[0, 0] == 0.0
    assert b.info["flux_shadow"][0, 0] == pytest.approx(a.flux_window[0, 0], rel=1e-12)
    assert b.info["flux_shadow"][0, 0] / 1e-4 == pytest.approx(math.pi * SIN2U, rel=1.5e-3)


def test_a_prism_used_as_a_mirror_forms_no_ghost():
    """A right-angle N-BK7 prism turning the light by total reflection at its hypotenuse (a prism used as a mirror):
    the image on a screen beside it is the main image, not a ghost — a total reflection is not a Fresnel ghost
    (``SceneRays.n_partial``): ``E_ghost`` holds < 1 % of the image (the light of partial reflections that reaches
    the screen), while the light of all rays leaving with partial reflections (the faces' 4 % reflections) is
    under 10 % of the light out."""
    sc = R.Scene(R.prism(R.Pose.rotated((0.0, 0.0, 0.0), rx=-45.0), 90.0, 20.0, 20.0, BK7))
    scr = IM.Screens((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), [60.0], up=(0.0, 0.0, 1.0))
    out = IM.image_screens(sc, _point(size=0.2, z=-200.0), scr, window=30.0, pixels=30, rays=(16, 32), seed=7,
                           check_diffraction=False, floor=1e-6)
    assert out.flux_window[0, 0] > 0.8 * out.flux_out[0]
    assert out.E_ghost[0, 0].sum() < 0.01 * out.E[0, 0].sum()
    assert out.flux_ghost[0] < 0.1 * out.flux_out[0]
