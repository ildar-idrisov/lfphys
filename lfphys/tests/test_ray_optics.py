# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``theories.approx.ray_optics`` for systems of ``core.optics.rays`` (EX3, design §3.8, §4.4): the cardinal points
against Gullstrand's thick-lens formula and the closed forms of the principal planes and of a single surface, the
paraxial image against Newton's equation, the lensmaker's thin lens against its closed-form difference, and the
design's numbers (s36_design_numbers.txt §1, §3, §5a, §5b). Seidel's sums against exact rays: ``test_rays.py``."""

import math

import numpy as np
import pytest

from lfphys.core.optics import rays as R
from lfphys.theories.approx import ray_optics as RO

LF, LD, LC = 486.1327, 587.5618, 656.2725
BK7, F2, SF11 = R.Material("schott_n_bk7"), R.Material("schott_n_f2"), R.Material("schott_n_sf11")
LENSES = [(100.0, -100.0, 8.0, 25.0, BK7), (51.68, math.inf, 6.0, 20.0, BK7), (math.inf, -51.68, 6.0, 20.0, BK7),
          (-100.0, 100.0, 3.0, 20.0, BK7), (100.0, -100.0, 8.0, 25.0, SF11), (100.0, -100.0, 8.0, 25.0, F2)]


@pytest.mark.parametrize("R1,R2,t,semi,glass", LENSES)
def test_thick_lens_cardinal_points(R1, R2, t, semi, glass):
    """The matrices' focal length equals Gullstrand's formula (1e-12; measured 1.5e-16), the principal planes lie
    at -f (n - 1) t / (n R2) from the first vertex and -f (n - 1) t / (n R1) from the second, the nodal points on them
    (a lens in air), BFL = f' - (H' to the last vertex), and the thin lens differs by 1/f - 1/f_thin = (n - 1)^2 t /
    (n R1 R2)."""
    z1 = 10.0
    s = R.System([R.Lens(z1, R1, R2, t, semi, glass)])
    for lam in (LF, LD, LC):
        n = glass.n(lam)
        cp = RO.cardinal_points(s, lam)
        f = RO.thick_lens_f(n, R1, R2, t)
        assert cp["efl"] == pytest.approx(f, rel=1e-12) and cp["fp"] == pytest.approx(f, rel=1e-12)
        c1 = 0.0 if math.isinf(R1) else 1 / R1
        c2 = 0.0 if math.isinf(R2) else 1 / R2
        assert cp["z_H"] == pytest.approx(z1 - f * (n - 1) * t * c2 / n, abs=1e-12 * abs(f))
        assert cp["z_Hp"] == pytest.approx(z1 + t - f * (n - 1) * t * c1 / n, abs=1e-12 * abs(f))
        assert cp["z_N"] == cp["z_H"] and cp["z_Np"] == cp["z_Hp"]
        assert cp["bfl"] == pytest.approx(cp["z_Hp"] + f - (z1 + t), abs=1e-12 * abs(f))
        assert cp["ffl"] == pytest.approx(f - (cp["z_H"] - z1), abs=1e-12 * abs(f))
        diff = 1 / f - 1 / RO.lensmaker_f(n, R1, R2)
        assert diff == pytest.approx((n - 1) ** 2 * t * c1 * c2 / n, abs=1e-12 / abs(f))


def test_a_single_surface_between_two_media():
    """A sphere from n = 1.000 to n' = 1.336 (an eye's cornea reduced to one surface): P = (n' - n)/R, H = H' at the
    vertex, N = N' at the centre of curvature, f = n/P, f' = n'/P (1e-12)."""
    nn = 1.336
    s = R.System([R.Surface(2.0, 7.8, 5.0, R.Constant(nn))])
    cp = RO.cardinal_points(s, LD)
    P = (nn - 1) / 7.8
    assert cp["P"] == pytest.approx(P, rel=1e-13)
    assert cp["z_H"] == pytest.approx(2.0, abs=1e-12) and cp["z_Hp"] == pytest.approx(2.0, abs=1e-12)
    assert cp["z_N"] == pytest.approx(9.8, abs=1e-12) and cp["z_Np"] == pytest.approx(9.8, abs=1e-12)
    assert cp["f"] == pytest.approx(1 / P, rel=1e-13) and cp["fp"] == pytest.approx(nn / P, rel=1e-13)


@pytest.mark.parametrize("z_obj", [-1000.0, -300.0, -150.0, -60.0])
def test_the_paraxial_image_obeys_newtons_equation(z_obj):
    """(z_F - z_o)(z_i - z_F') = f f' and m = -(z_i - z_F')/f' for the default lens, a two-lens system and a single
    surface into n' = 1.336 (to 1e-12); inside the front focal length the image is virtual."""
    systems = [R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7)]),
               R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7), R.Lens(48.0, -100.0, 100.0, 3.0, 20.0, BK7)]),
               R.System([R.Surface(0.0, 7.8, 5.0, R.Constant(1.336))])]
    for s in systems:
        cp = RO.cardinal_points(s, LD)
        im = RO.image(s, LD, z_obj)
        x, xp = cp["z_F"] - z_obj, im["z"] - cp["z_Fp"]
        assert x * xp == pytest.approx(cp["f"] * cp["fp"], rel=1e-12)
        assert im["m"] == pytest.approx(-xp / cp["fp"], rel=1e-12)
        assert im["m"] == pytest.approx(-cp["f"] / x, rel=1e-12)
        assert im["virtual"] == (im["z"] < s.surfaces[-1].z)
    s = systems[0]
    assert RO.image(s, LD, -60.0)["virtual"] and not RO.image(s, LD, -300.0)["virtual"]
    inf = RO.image(s, LD, -math.inf)
    assert inf["z"] == RO.cardinal_points(s, LD)["z_Fp"] and inf["m"] is None


def test_afocal_and_refused_systems_and_the_stop():
    """A plane-parallel plate has no power (its focal points at infinity); a system with a mirror is refused by the
    paraxial functions; the aperture stop is the iris when it limits the axial beam, else the lens."""
    plate = R.System([R.Surface(0.0, math.inf, 20.0, BK7), R.Surface(5.0, math.inf, 20.0, R.AIR)])
    cp = RO.cardinal_points(plate, LD)
    assert cp["P"] == 0.0 and math.isinf(cp["efl"])
    with pytest.raises(ValueError):
        RO.cardinal_points(R.System([R.Surface(0.0, -200.0, 50.0, K=-1.0, mirror=True)]), LD)
    lens = R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7)
    assert RO.aperture_stop(R.System([R.Surface(-0.5, math.inf, 10.0, stop=True), lens]), LD, -300.0) == 0
    assert RO.aperture_stop(R.System([R.Surface(-0.5, math.inf, 30.0, stop=True), lens]), LD, -300.0) == 1
    assert RO.aperture_stop(R.System([R.Surface(-0.5, math.inf, 30.0, stop=True), lens]), LD, -math.inf) == 1


def test_seidel_transverse_is_its_formula():
    """``seidel_transverse`` evaluates the third-order aberrations as stated (rho, phi, H)."""
    s = R.System([R.Surface(-20.0, math.inf, 6.0, stop=True), R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7)])
    sd = RO.seidel(s, LD, -296.0, h_obj=30.0, stop=0)
    S1, S2, S3, S4, S5 = sd["S"]
    k = 1 / (2 * sd["n_img"] * sd["u_img"])
    dx, dy = RO.seidel_transverse(sd, 0.5, 0.3, 0.7)
    assert dy == pytest.approx(k * (S1 * 0.125 * math.cos(0.3) + S2 * 0.7 * 0.25 * (2 + math.cos(0.6))
                                    + (3 * S3 + S4) * 0.49 * 0.5 * math.cos(0.3) + S5 * 0.343), rel=1e-14)
    assert dx == pytest.approx(k * (S1 * 0.125 * math.sin(0.3) + S2 * 0.7 * 0.25 * math.sin(0.6)
                                    + (S3 + S4) * 0.49 * 0.5 * math.sin(0.3)), rel=1e-14)


def test_the_design_numbers():
    """s36_design_numbers.txt §1 (EFL, BFL, principal planes, the thin lens), §3 (EFL at F, d, C; f_C - f_F), §5a, §5b
    (the images from the lens's middle, 1/d + 1/d', the magnifications): reproduced to the printed digits."""
    s = R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7)])
    cp = RO.cardinal_points(s, LD)
    assert cp["efl"] == pytest.approx(98.086004, abs=6e-7) and cp["bfl"] == pytest.approx(95.4124, abs=6e-5)
    assert cp["z_Hp"] == pytest.approx(5.3264, abs=6e-5) and cp["z_H"] == pytest.approx(2.6736, abs=6e-5)
    assert RO.lensmaker_f(BK7.n(LD), 100.0, -100.0) == pytest.approx(96.7492, abs=6e-5)
    e = {lam: RO.cardinal_points(s, lam)["efl"] for lam in (LF, LC, 400.0, 700.0)}
    assert [e[LF], e[LC], e[400.0], e[700.0]] == pytest.approx([97.0485, 98.5542, 95.5137, 98.7937], abs=6e-5)
    assert e[LC] - e[LF] == pytest.approx(1.5057, abs=6e-5)
    sf = R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, SF11)])
    assert RO.cardinal_points(sf, LC)["efl"] - RO.cardinal_points(sf, LF)["efl"] == pytest.approx(2.4604, abs=6e-5)
    mid = 4.0
    for d_m, di in ((1.0, 110.095), (3.0, 102.729), (5.0, 101.376)):
        assert RO.image(s, LD, mid - 1000 * d_m)["z"] - mid == pytest.approx(di, abs=6e-4)
    for d, dp, inv, m in ((150, 289.595, 0.0101198, -1.9389), (300, 147.376, 0.0101187, -0.4890),
                          (500, 123.429, 0.0101018, -0.2449)):
        im = RO.image(s, LD, mid - d)
        assert im["z"] - mid == pytest.approx(dp, abs=6e-4)
        assert 1 / d + 1 / (im["z"] - mid) == pytest.approx(inv, abs=6e-8)
        assert im["m"] == pytest.approx(m, abs=6e-5)
