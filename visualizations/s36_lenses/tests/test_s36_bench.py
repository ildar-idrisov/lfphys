# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S36's bench (``engine/bench.py``): the apparatus against independent computations. The physics itself (the rays,
the images, the free-space kernel, the PSF) is the engine's and tested there (``lfphys/tests/test_rays.py``,
``test_imaging.py``, ``test_ray_optics.py``); here: the bench's definitions (the lamp's white, the lenses' signs, the
iris's place, the screens' positions), the school's laws against their closed forms, the design's numbers for the six
lenses, the delays of the flash, the rays drawn, and that the images do not depend on the threads that computed them."""

import math

import numpy as np
import pytest

from lfphys.core.optics import materials
from lfphys.tools import colour
from s36_lenses.engine import bench as B


def bench_of(set_id="biconvex", d=300.0, a=10.0):
    return B.build(dict(B.set_params(set_id), d_mm=d, iris_mm=a))


# --- the picture ------------------------------------------------------------------------------------------------------
def test_the_white_has_the_set_luminance():
    # an independent integration on a 0.1 nm grid by the trapezoid rule: L_v = 683 ∫ L_λ ȳ dλ
    lam = np.arange(360.0, 830.0 + 1e-9, 0.1)
    Lv = 683.0 * np.trapezoid(B.white_radiance(lam) * colour.cmf(lam, "y"), lam)
    assert Lv == pytest.approx(B.L_WHITE, rel=1e-5)


def test_the_chart():
    W = B.chart()
    assert W.shape == (128, 128, 3)
    u = (np.arange(128) + 0.5) / 128 * 40 - 20
    # the F's stem at x = −8 mm, from y = −12 to 12 mm, white; the red square at (10, 10) red only
    i = np.argmin(abs(-u - 0.0)); j = np.argmin(abs(u + 8.0))
    assert W[i, j].tolist() == [1.0, 1.0, 1.0]
    i = np.argmin(abs(-u - 10.0)); j = np.argmin(abs(u - 10.0))
    assert W[i, j].tolist() == [1.0, 0.0, 0.0]
    assert W[0, 0].tolist() == [0.0, 0.0, 0.0]


def test_colour_of_nine_wavelengths_against_the_continuous_white():
    # the luminance of the white's exitance π L from the nine samples against the 1 nm integral (the midpoint bands):
    # the colour sampling's error, stated in the README
    Y9 = float((B.white_radiance(B.LAMS) * math.pi * B.luminous_weights()).sum())
    assert Y9 == pytest.approx(math.pi * B.L_WHITE, rel=0.02)
    rgb = B.to_rgb((B.white_radiance(B.LAMS) * math.pi)[:, None, None], axis=0)[0, 0]
    assert np.all(rgb > 0) and rgb[0] > rgb[2]  # the lamp at 2856 K: a warm white


# --- the lenses -------------------------------------------------------------------------------------------------------
DESIGN_EFL = {"biconvex": 98.086004, "plano_curved": 99.999993, "plano_flat": 99.999993, "dense_flint": 64.857685,
              "biconcave": -96.257272}  # s36_design_numbers.txt §1


@pytest.mark.parametrize("set_id", list(DESIGN_EFL))
def test_the_lens_sets_are_the_designs(set_id):
    L = B.school_laws(bench_of(set_id))
    assert L["efl"] == pytest.approx(DESIGN_EFL[set_id], abs=2e-6)
    ln = bench_of(set_id)["lenses"][0]
    n = float(materials.index(ln["glass"], B.LAM_D).real)
    c1 = 0.0 if math.isinf(ln["R1"]) else 1 / ln["R1"]
    c2 = 0.0 if math.isinf(ln["R2"]) else 1 / ln["R2"]
    assert L["f_thin"] == pytest.approx(1 / ((n - 1) * (c1 - c2)), rel=1e-12)  # the lensmaker's formula
    assert L["f_gullstrand"] == pytest.approx(L["efl"], rel=1e-12)


def test_signs_of_the_surfaces():
    assert B.radius("convex", 50, 1) == 50 and B.radius("convex", 50, 2) == -50
    assert B.radius("concave", 50, 1) == -50 and B.radius("concave", 50, 2) == 50
    assert math.isinf(B.radius("flat", 50, 1))
    ln = bench_of("plano_flat")["lenses"][0]
    assert math.isinf(ln["R1"]) and ln["R2"] == pytest.approx(-51.68)


def test_thin_lens_image_and_two_lenses_closed_forms():
    b = bench_of("biconvex", 300.0)
    L = B.school_laws(b)
    f = L["f_thin"]
    assert L["z_thin"] == pytest.approx(1 / (1 / f - 1 / 300.0), rel=1e-12)  # 1/d + 1/d′ = 1/f from the middle
    assert L["m_thin"] == pytest.approx(-L["z_thin"] / 300.0, rel=1e-12)
    b2 = bench_of("two", 1000.0)
    L2 = B.school_laws(b2)
    f1, f2 = L2["f_thin_each"]
    assert L2["f_thin"] == pytest.approx(1 / (1 / f1 + 1 / f2 - 40.0 / (f1 * f2)), rel=1e-12)
    s1 = 1 / (1 / f1 - 1 / 1000.0)  # the first image, then the second lens 40 mm on
    s2 = 1 / (1 / f2 - 1 / (40.0 - s1))
    assert L2["z_thin"] == pytest.approx(40.0 + s2, rel=1e-12)


def test_the_iris_stands_before_the_lens_and_its_rim():
    for sid in B.LENS_SETS:
        for a in (5.0, 10.0, 25.0):
            b = bench_of(sid, 300.0, a)
            s = b["system"].surfaces[1]
            rim = s.z + min(0.0, float(s.sag(min(a, s.semi))))
            assert b["iris"]["z"] == pytest.approx(rim - B.IRIS_GAP, abs=1e-12)


def test_refusals():
    with pytest.raises(B.BenchError) as e:  # the edge of a thin biconvex lens
        B.build(dict(B.set_params("biconvex"), d_mm=300.0, iris_mm=10.0, l1_t=2.0))
    assert e.value.hint is not None
    with pytest.raises(B.BenchError):  # a radius below the semi-diameter
        B.build(dict(B.set_params("biconvex"), d_mm=300.0, iris_mm=10.0, l1_r1=20.0))
    with pytest.raises(B.BenchError):  # the picture at the iris
        B.build(dict(B.set_params("biconvex"), d_mm=6.0, iris_mm=10.0))


# --- the screens' positions -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("set_id,d", [("biconvex", 300.0), ("biconvex", 60.0), ("two", 1000.0), ("plano_curved", 150.0),
                                      ("biconcave", 300.0)])
def test_positions(set_id, d):
    b = bench_of(set_id, d)
    L = B.school_laws(b)
    best = B.smallest_blur(b, L)
    before, behind = B.screen_positions(b, L, best)
    zs = before + behind
    assert all(float(z).is_integer() for z in zs) and np.all(np.diff(zs) > 0)  # whole mm of the bench's scale
    assert before[0] > b["z_pic"] and before[-1] < b["iris"]["z"] - 1.0
    assert behind[0] >= b["z_back"] + 1.0
    if best["z_best"] is not None:
        zb = round(best["z_best"])
        assert set(range(zb - 6, zb + 7)) <= set(behind)  # every millimetre around the smallest blur
        zp = round(L["z_par"])
        assert zp in behind or abs(zp - zb) <= 6
    assert len(behind) <= 50  # the estimate of the memory (viz.Simulation.estimate_bytes)


def test_smallest_blur_is_a_minimum():
    b = bench_of("biconvex", 300.0)
    L = B.school_laws(b)
    best = B.smallest_blur(b, L)
    _, rms = B.white_spots(b, [(0.0, 0.0)], [best["z_best"] - 1.0, best["z_best"], best["z_best"] + 1.0], rays=(24, 48))
    assert rms[0, 1] < rms[0, 0] and rms[0, 1] < rms[0, 2]
    assert best["z_best"] < L["z_par"]  # spherical aberration: the marginal rays focus nearer (design §0.5)
    assert B.smallest_blur(bench_of("biconvex", 60.0), B.school_laws(bench_of("biconvex", 60.0)))["z_best"] is None


# --- the flash --------------------------------------------------------------------------------------------------------
def test_glass_delay_against_the_design():
    dl, ref = B.glass_delay(bench_of("biconvex"), 550.0)
    assert dl == pytest.approx(ref, rel=1e-9)
    assert dl * 1e12 == pytest.approx(14.58, abs=0.005)  # design §2.3, computed
    d450, _ = B.glass_delay(bench_of("biconvex"), 450.0)
    d650, _ = B.glass_delay(bench_of("biconvex"), 650.0)
    assert d450 * 1e12 == pytest.approx(15.12, abs=0.005) and d650 * 1e12 == pytest.approx(14.28, abs=0.005)


def test_drawn_rays_group_paths():
    b = bench_of("two", 1000.0)
    f = B.fans(b, 400.0)
    ok = np.isfinite(f["gpl_engine"])
    assert ok.sum() > 30
    assert np.max(np.abs(f["gp_last"][ok] - f["gpl_engine"][ok])) < 1e-9
    assert set(np.unique(f["lam"]).tolist()) == set(B.FAN_LAMS)


def test_free_arrival_on_a_lit_pixel_is_the_distance():
    b = bench_of("biconvex", 300.0)
    z = b["z_pic"] + 20.0
    arr = B.free_arrival(b, z, 192)  # 0.3125 mm pixels: centres on the picture's lattice
    c = (np.arange(192) + 0.5) / 192 * 60 - 30
    i, j = np.argmin(abs(-c - 0.0)), np.argmin(abs(c + 8.0))  # on the F's stem: lit right below
    assert arr[i, j] == pytest.approx(20.0, abs=1e-9)
    assert np.nanmin(arr) == pytest.approx(20.0) and np.nanmax(arr) > 20.0


# --- the images -------------------------------------------------------------------------------------------------------
def test_images_do_not_depend_on_the_threads(monkeypatch):
    b = bench_of("biconvex", 300.0)
    zs = [140.0, 146.0]
    one = B.trace_strip(b, zs, rays=(4, 8), seed=[1, 2])
    monkeypatch.setattr(B, "_threads", lambda *a, **k: 1)
    two = B.trace_strip(b, zs, rays=(4, 8), seed=[1, 2])
    assert np.array_equal(one["E"], two["E"]) and np.array_equal(one["half"], two["half"])


def test_the_light_reaches_the_window_and_the_ghosts():
    b = bench_of("biconvex", 300.0)
    st = B.trace_strip(b, [146.0], rays=(6, 12), seed=[3])
    # at the sharp image all the light through the lens lands in the window: the window's light = the light out of the
    # lens + the ghosts' (two traces, each an unbiased estimate of its part)
    total = st["flux_out"] + st["flux_ghost"]
    assert np.allclose(st["flux_window"][0], total, rtol=2e-3)
    n = float(materials.index("schott_n_bk7", 560.0).real)
    R0 = ((n - 1) / (n + 1)) ** 2
    assert st["flux_ghost"][4] / st["flux_out"][4] == pytest.approx(R0 * R0, rel=0.05)  # iris 10 mm: no rim cuts it


def test_choose_resolution_coarsens_a_noisy_plane():
    rng = np.random.default_rng(1)
    E = np.ones((B.BASE, B.BASE))
    noisy = 0.2 * rng.standard_normal((B.BASE, B.BASE))  # 20 % per base pixel: 128² (3 × 3) 6.7 %, 64² 3.3 %, 48² 2.5 %
    n, err = B.choose_resolution(E, noisy, 0.1)
    assert n == 48 and err <= B.SAMPLING_TOL
    n, err = B.choose_resolution(E, 0.01 * noisy, 0.1)
    assert n == 128
    n, _ = B.choose_resolution(E, 0.01 * noisy, 1.0)
    assert n == 96


def test_threads_fit_the_memory_limit(monkeypatch):
    import resource
    shared, per = B._memory_parts(28, False)
    monkeypatch.setattr(resource, "getrlimit", lambda what: (int(shared + 2.5 * per), -1))
    assert B._threads(28) == min(2, B._threads())
    monkeypatch.setattr(resource, "getrlimit", lambda what: (int(shared + 0.5 * per), -1))
    assert B._threads(28) == 1  # always one at least: the estimate refuses a world that cannot have it
    assert B.memory_estimate(28) == pytest.approx(shared + per)


# --- the glasses: the catalogue and the model glass (the owner, 2026-12-04; engine step E-L4) -------------------------
def test_the_glass_catalogue_and_the_model_glass():
    assert set(materials.LENS_GLASSES) | {B.MODEL_GLASS} == set(B.GLASSES)
    # a model glass of N-BK7's own n_d and V_d gives N-BK7's focal length (the d line exactly; the dispersion within
    # E-L4's 1e-4 of the index)
    d = materials.dispersion("schott_n_bk7")
    real = B.school_laws(bench_of("biconvex"))
    p = dict(B.set_params("biconvex"), d_mm=300.0, iris_mm=10.0, l1_glass=B.MODEL_GLASS, l1_nd=d["nd"], l1_vd=d["vd"])
    model = B.school_laws(B.build(p))
    assert model["efl"] == pytest.approx(real["efl"], rel=1e-12)
    b = B.build(p)
    for lam in (450.0, 650.0):
        assert b["lenses"][0]["medium"].n(lam) == pytest.approx(materials.index("schott_n_bk7", lam).real, abs=1e-4)
    w, wref = B.axial_weight(b, 560.0)
    assert w == pytest.approx(wref, rel=1e-12)  # no absorption: Fresnel alone
    with pytest.raises(B.BenchError) as e:  # outside the model glass's range: the engine's coded refusal, with a hint
        B.build(dict(p, l1_nd=2.5))
    assert e.value.hint is not None


@pytest.mark.parametrize("glass", list(materials.LENS_GLASSES))
def test_every_catalogue_glass_builds_the_default_lens(glass):
    b = B.build(dict(B.set_params("biconvex"), d_mm=300.0, iris_mm=10.0, l1_glass=glass))
    L = B.school_laws(b)
    n = float(materials.index(glass, B.LAM_D).real)
    assert L["f_gullstrand"] == pytest.approx(L["efl"], rel=1e-12) and L["n_d"] == pytest.approx(n, rel=1e-15)
    w, wref = B.axial_weight(b, 560.0)
    assert w == pytest.approx(wref, rel=1e-12)


def test_a_model_glass_lens_is_listed_as_an_idealisation():
    from s36_lenses.viz import SCHEMA, Simulation
    p = {**SCHEMA.defaults(), **B.set_params("biconvex"), "d_mm": 300.0, "iris_mm": 10.0, "quality": "preview",
         "l1_glass": B.MODEL_GLASS, "l1_nd": 1.7, "l1_vd": 30.0}
    sim = Simulation(p, 1, lambda *a: None)
    h, _ = sim.header()
    lines = [a for a in h["approximations"] if "model glass" in a.msgid]
    assert len(lines) == 1 and lines[0].args["nd"] == 1.7 and lines[0].args["vd"] == 30.0
    info = sim.bench["lenses"][0]["medium"].info()
    assert lines[0].args["what"] == info["idealisation"] and lines[0].args["law"] == info["law"]
    assert h["bench"]["lenses"][0]["model"] is True and h["bench"]["lenses"][0]["n_d"] == pytest.approx(1.7)
    assert all(not m.startswith("core.data:model") for m in sim.engine_modules())


# --- the photometer's central 5 mm (review EX3-optics F3) -------------------------------------------------------------
@pytest.mark.parametrize("n", [8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 384])
def test_central_light_of_a_uniform_field_is_pi_r_squared(n):
    """A uniform irradiance of 1 W m⁻² nm⁻¹ at one wavelength of luminous weight 1 gives π r² · 10⁻³ mlm on the
    central disc at every resolution the screens use (the free screens' 192², 96², 64², the base 384² behind the
    lens, the ladder's coarser grids): each pixel weighted by its exact area inside the disc. Counting the pixels whose
    centres lie in the disc gave +7.4 % at 64², +3.5 % at 96² and 192², +1.0 % at 384²."""
    exact = math.pi * 2.5 ** 2 * 1e-3
    assert B.central_light(np.ones((1, n, n)), np.ones(1)) == pytest.approx(exact, rel=1e-12, abs=0.0)
    assert B.central_light(np.full((2, n, n), 3.0), np.array([0.25, 0.5])) == pytest.approx(
        2.25 * exact, rel=1e-12, abs=0.0)


def test_disc_weights_against_a_fine_subsampling():
    """Each pixel's area inside the disc (the closed form of ``_rect_disc_area``) against the share of a 600² grid of
    sub-pixel centres inside it (the second method; its error at most the boundary's sub-cells, ~(perimeter in the
    pixel) × the sub-cell side), on every pixel the circle crosses, for 64² and 96² and for discs of radius 2.5 and
    7 mm."""
    for n, r in ((64, 2.5), (96, 2.5), (64, 7.0)):
        w = B.disc_weights(n, r)
        pix = B.WINDOW / n
        edges = np.arange(n + 1) / n * B.WINDOW - B.WINDOW / 2
        s = (np.arange(600) + 0.5) / 600
        crossed = np.argwhere((w > 0) & (w < pix * pix * (1 - 1e-12)))
        assert len(crossed) > 8
        for i, j in crossed:
            X, Y = np.meshgrid(edges[j] + s * pix, edges[i] + s * pix)
            share = float(np.mean(X * X + Y * Y <= r * r)) * pix * pix
            assert w[i, j] == pytest.approx(share, abs=4 * pix * pix / 600)
        assert w.sum() == pytest.approx(math.pi * r * r, rel=1e-12, abs=0.0)
