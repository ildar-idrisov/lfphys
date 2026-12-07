# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.optics.pupil_psf (EX3 E-L2; design §3.6, §4.4): the wave PSF against the Airy pattern, the defocus Strehl
ratios in closed form, the angular-spectrum propagation, a perfect paraboloid, Seidel's spherical aberration
coefficient, and the second method (the direct sum over the rays) on a real lens on and off the axis."""

import math

import numpy as np
import pytest
from scipy import special

from lfphys.codes import code_of
from lfphys.core.optics import angular_spectrum as AS
from lfphys.core.optics import pupil_psf as PP
from lfphys.core.optics import rays as R
from lfphys.theories.approx import ray_optics as RO

LD = 587.5618
BK7 = R.Material("schott_n_bk7")
LENS = R.Lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)


def test_bessel_functions_against_scipy():
    x = np.linspace(0.0, 80.0, 2001)
    for n, f in ((0, special.j0), (1, special.j1)):
        assert np.max(np.abs(PP.bessel_j(n, x) - f(x))) < 5e-15
    assert PP.J1_ZERO == pytest.approx(special.jn_zeros(1, 1)[0], rel=1e-15, abs=0.0)
    r = np.linspace(0, 0.02, 7)
    assert PP.airy_encircled(r, 550.0, 0.1) == pytest.approx(
        1 - special.j0(2 * np.pi * 0.1 * r / 550e-6) ** 2 - special.j1(2 * np.pi * 0.1 * r / 550e-6) ** 2, abs=1e-14)


def test_airy_pattern_of_a_uniform_circular_pupil():
    """Its first zero 0.60983 lam / NA, the encircled energy 0.8378 there, the peak pi NA^2 P / lam^2 and the
    profile (measured at n = 128: 2e-5, 3e-5, 3e-6 and 3e-5 of the peak)."""
    lam, NA, n = 550.0, 0.1, 128
    pu = PP.circular_pupil(lam, NA, n)
    p = PP.psf(pu, 0.0, M=8 * n)
    I = p.I[0]
    c = len(p.x) // 2
    r0 = PP.airy_first_zero(lam, NA)
    assert r0 == pytest.approx(0.609835 * lam * 1e-6 / NA, rel=1e-6)
    U, dx = PP.psf_field(pu, 0.0, M=8 * n)
    u = (U[c, c:] * np.conj(U[c, c]) / abs(U[c, c])).real
    xs = p.x[c:]
    j = np.nonzero(np.sign(u[1:]) != np.sign(u[:-1]))[0][0]
    roots = np.roots(np.polyfit(xs[j - 1:j + 3], u[j - 1:j + 3], 3))
    roots = roots[np.isreal(roots)].real
    zero = roots[np.argmin(abs(roots - xs[j]))]
    assert zero / r0 - 1 == pytest.approx(0.0, abs=1e-4)
    X, Y = np.meshgrid(p.x, p.y)
    s = 8
    off = ((np.arange(s) + 0.5) / s - 0.5) * p.dx
    frac = sum((np.hypot(X + ox, Y + oy) <= r0).astype(float) for ox in off for oy in off) / s ** 2
    ee = np.sum(I * frac) * p.dx ** 2 / pu.power
    assert ee == pytest.approx(float(PP.airy_encircled(r0, lam, NA)), abs=2e-4)
    assert float(PP.airy_encircled(r0, lam, NA)) == pytest.approx(0.8378, abs=1e-4)
    peak = pu.power * math.pi * NA ** 2 / (lam * 1e-6) ** 2
    assert I[c, c] / peak - 1 == pytest.approx(0.0, abs=1e-4)
    quarter = len(xs) // 4
    assert np.max(np.abs(I[c, c:c + quarter] - PP.airy_pattern(xs[:quarter], lam, NA) * I[c, c])) < 1e-4 * I[c, c]
    assert np.sum(I) * p.dx ** 2 == pytest.approx(pu.power * (1 - 0.0055), abs=3e-3)  # the pixelated edge's power


@pytest.mark.parametrize("w20", [0.1, 0.25, 0.5])
def test_defocus_strehl_in_closed_form(w20):
    """A uniform pupil with W_20 rho^2: sinc^2(pi W_20 / lam) (0.811 at a quarter wave; measured 1.1e-4 at most)."""
    lam = 550.0
    pu = PP.circular_pupil(lam, 0.1, 128, W=lambda rho, th: w20 * lam * 1e-6 * rho ** 2)
    assert PP.strehl(pu) == pytest.approx(PP.defocus_strehl(w20 * lam * 1e-6, lam), rel=1e-3)
    assert PP.defocus_strehl(0.25 * lam * 1e-6, lam) == pytest.approx(0.8106, abs=1e-4)


@pytest.mark.parametrize("dz_um", [0.5, 1.0, 2.0])
def test_debye_defocus_of_a_uniform_radiance_pupil(dz_um):
    """A plane dz off focus in Debye's integral with |a|^2 uniform per solid angle: exactly
    sinc^2(pi n' dz (1 - cos U) / lam) (the 1/gamma of A cancels the Jacobian of gamma); NA 0.3."""
    lam, NA = 550.0, 0.3
    pu = PP.circular_pupil(lam, NA, 128, apodization="uniform_radiance")
    dz = dz_um * 1e-3
    ref = PP.defocus_strehl(dz * (1 - math.sqrt(1 - NA * NA)), lam)
    assert PP.strehl(pu, dz) == pytest.approx(ref, rel=2e-4)
    p = PP.psf(pu, [0.0, dz], M=256)
    assert p.strehl[1] == pytest.approx(PP.strehl(pu, dz), rel=1e-12)
    assert p.I.sum(axis=(1, 2))[1] == pytest.approx(p.I.sum(axis=(1, 2))[0], rel=1e-12)  # a pure phase


@pytest.mark.parametrize("dz", [5e-3, 2e-2])
def test_fft_against_the_angular_spectrum(dz):
    """The focal field propagated by ``angular_spectrum.propagate_field`` equals the PSF computed at dz: with the
    window periodic (pad 1) to round-off (the same plane waves: a check of the conventions), with zero padding
    (pad 2, the field taken as non-periodic) to 1e-4 of the peak (measured 3e-6: the window's wrapped tails)."""
    lam = 550.0
    pu = PP.circular_pupil(lam, 0.1, 64)
    U0, dx = PP.psf_field(pu, 0.0, M=256)
    U1, _ = PP.psf_field(pu, dz, M=256)
    k = 2 * math.pi / (lam * 1e-6)
    peak = np.max(np.abs(U1) ** 2)
    for pad, tol in ((1, 1e-12), (2, 1e-4)):
        Ua = AS.propagate_field(U0, dx, k, dz, pad=pad)
        assert np.max(np.abs(np.abs(Ua) ** 2 - np.abs(U1) ** 2)) <= tol * peak


def test_a_paraboloid_focuses_a_plane_wave_perfectly():
    """A concave paraboloid mirror (K = -1, R = -200 mm) and an axial plane wave: the wavefront to its focus is flat
    to round-off and the Strehl ratio 1; off the axis (0.5 deg) coma appears."""
    mirror = R.System([R.Surface(0.0, -200.0, 20.0, mirror=True, K=-1.0)])
    pu = PP.pupil_field(mirror, 550.0, field_angle=0.0, image_point=(0.0, 0.0, -100.0), n_grid=32)
    assert np.nanmax(np.abs(pu.W)) < 1e-12
    assert PP.strehl(pu) == pytest.approx(1.0, abs=1e-12)
    assert pu.info["nodes_lost"] == 0
    off = PP.pupil_field(mirror, 550.0, field_angle=math.radians(0.5), n_grid=32)
    assert off.rms_wavefront() > 1e-6


def test_a_first_surface_much_wider_than_the_beam():
    """Found while processing the review EX3-optics (F2): a plane wave through a wide plate (semi 20 mm), a 2 mm stop
    and the perfect paraboloid (NA 0.02): the light that passes fills a tenth of the first surface, and the entrance
    grid over that surface left most of the aimed grid's nodes without a ray near them (a comb of a pupil, its PSF
    a halo of replicas). Now the grid is redrawn over the light: every node inside the pupil is aimed (the node count
    against the disc's), the wavefront flat, and the encircled energy at the Airy pattern's first zero the closed
    form's 0.8378 within the 64-node pupil's pixelated edge (measured 4e-4)."""
    lam, n = 550.0, 64
    S = R.System([R.Lens(-60.0, math.inf, math.inf, 5.0, 20.0, BK7), R.Surface(-10.0, math.inf, 2.0, stop=True),
                  R.Surface(0.0, -200.0, 20.0, mirror=True, K=-1.0)])
    pu = PP.pupil_field(S, lam, field_angle=0.0, image_point=(0.0, 0.0, -100.0), n_grid=n)
    al, be = np.meshgrid(pu.alpha, pu.beta)
    hw = pu.d * (n // 2 - 1)
    disc = np.hypot(al, be) <= hw * (1 - 1e-9)
    assert np.all(pu.inside[disc])  # every node inside the pupil is aimed
    assert np.nanmax(np.abs(pu.W)) < 1e-9
    NA = 2.0 / 100.0
    p = PP.psf(pu, 0.0, M=8 * n)
    X, Y = np.meshgrid(p.x, p.y)
    r0 = PP.airy_first_zero(lam, NA)
    s_ = 8
    off = ((np.arange(s_) + 0.5) / s_ - 0.5) * p.dx
    frac = sum((np.hypot(X + ox, Y + oy) <= r0).astype(float) for ox in off for oy in off) / s_ ** 2
    ee = float(np.sum(p.I[0] * frac) / np.sum(p.I[0]))
    assert ee == pytest.approx(0.8378, abs=3e-3)


def test_spherical_aberration_is_seidels():
    """On the axis, the wavefront referred to the paraxial image is W_40 rho^4 + higher orders with W_40 = -S_I / 8
    (the engine's W is the ray's optical path to Q's plane minus the mean; Seidel's sum from ray_optics), rho the
    direction cosine over the paraxial marginal ray's n' u' (measured 5e-7 and 2e-7 relative at irises of 1 and
    2 mm)."""
    for a in (1.0, 2.0):
        S = R.System([R.Surface(-4.5, math.inf, a, stop=True), LENS])
        im = RO.image(S, LD, -300.0)
        sd = RO.seidel(S, LD, -300.0, stop=0)
        pu = PP.pupil_field(S, LD, (0.0, 0.0, -300.0), image_point=(0.0, 0.0, im["z"]), n_grid=64)
        al, be = np.meshgrid(pu.alpha, pu.beta)
        m = pu.inside
        x = (al ** 2 + be ** 2)[m] / (sd["u_img"] * sd["n_img"]) ** 2
        cf = np.polynomial.polynomial.polyfit(x, pu.W[m], 4)
        assert cf[2] / (-sd["S"][0] / 8) - 1 == pytest.approx(0.0, abs=1e-5)
        assert abs(cf[1]) < 1e-12  # no defocus about the paraxial image


@pytest.mark.parametrize("h", [0.0, 20.0])
def test_fft_against_the_direct_sum_on_a_real_lens(h):
    """The second method: the PSF of the default lens behind a 5 mm iris (Strehl 0.94 on the axis, 0.19 with the
    coma and astigmatism at 20 mm) by the FFT of the aimed grid against the direct sum over the entrance grid's rays;
    the rms difference over the core (relative to the peak) shrinks with the grid (measured 5.9e-4, 7.7e-4 at n = 64;
    0.9e-4, 2.0e-4 at 128)."""
    S = R.System([R.Surface(-4.5, math.inf, 5.0, stop=True), LENS])
    out = []
    for n in (64, 128):
        pu = PP.pupil_field(S, LD, (0.0, h, -300.0), n_grid=n)
        p = PP.psf(pu, 0.0, M=4 * n)
        c, w = len(p.x) // 2, 16
        sl = slice(c - w, c + w)
        X, Y = np.meshgrid(p.x[sl], p.y[sl])
        If = p.I[0][sl, sl]
        Id = PP.psf_direct(pu, X, Y)
        mm = If > 1e-3 * If.max()
        out.append(math.sqrt(np.mean(((If - Id) / If.max())[mm] ** 2)))
        assert np.sum(p.I[0]) * p.dx ** 2 == pytest.approx(pu.power, rel=1e-12)
    assert out[0] < 2e-3 and out[1] < 4e-4 and out[1] < out[0]


def test_psf_centroid_is_the_rays_centroid():
    """The wave PSF's centroid lies at Q, the rays' power-weighted centroid on the plane of the smallest spot
    (measured within 0.05 of a 1 um sample at 20 mm off the axis)."""
    S = R.System([R.Surface(-4.5, math.inf, 5.0, stop=True), LENS])
    pu = PP.pupil_field(S, LD, (0.0, 20.0, -300.0), n_grid=64)
    p = PP.psf(pu, 0.0, M=512)
    X, Y = np.meshgrid(p.x, p.y)
    I = p.I[0]
    assert abs((I * X).sum() / I.sum()) < 0.1 * p.dx and abs((I * Y).sum() / I.sum()) < 0.1 * p.dx


def test_sampling_refusal():
    S = R.System([R.Surface(-4.5, math.inf, 10.0, stop=True), LENS])
    pu = PP.pupil_field(S, LD, (0.0, 0.0, -300.0), n_grid=32)
    with pytest.raises(ValueError) as e:
        PP.psf(pu)
    assert code_of(e.value) == "psf.sampling"
    with pytest.raises(ValueError) as e:
        PP.pupil_field(R.System([R.Surface(0.0, math.inf, 1.0, stop=True), R.Surface(1.0, math.inf, 0.01, stop=True)]),
                       LD, (50.0, 0.0, -1.0), n_grid=16)
    assert code_of(e.value) == "rays.no_light"
