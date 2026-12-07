# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S36's eye (``engine/eye_bench.py``, ``eye_world.py``; review EX3-optics F2, F4, F5): the retinal image keeps a
point's light absolute (the light that blurs out of the window leaves it; the earlier build put it back), the
spectacle lens of every power of the live control builds and is named by its sign, and the live controls that the
model eye cannot follow are refused before the run with a hint, or kept within its range."""

import math

import numpy as np
import pytest

from lfphys.core.optics import imaging as I
from lfphys.core.optics import rays as R
from lfphys.theories.models import eye as E
from lfviz.errors import Refusal
from s36_lenses.engine import eye_bench as EB
from s36_lenses.eye_world import EyeSimulation


@pytest.mark.parametrize("params", [
    {"eye_scene": "far", "eye_extra": 1.0, "pupil_mm": 5.0},  # the review's ×2.0 (its share inside 0.49)
    {"eye_scene": "far", "eye_extra": 0.0, "pupil_mm": 5.0, "spectacles_D": -4.0},  # ×3.3 (0.30)
])
def test_a_points_light_that_blurs_out_of_the_window_leaves_it(params):
    """Lab work's part 4 set-ups whose blur is wider than the retinal image's window: only the centre pixel of the
    picture lit (129² over 40 mm, so that it sits on the axis), at 555 nm, the eye relaxed. The light in the window
    (the image summed times the pixel's area) against L dA × the point's power (the cone's quadrature, the image's
    own) × the share of the exact rays' spot (an independent sample, 192 × 384 rays over the first surface) landing in
    the window: within 4 % (the window's edge pixels: the source's bilinear splat and the kernel's nearest-pixel
    binning blur the edge by a pixel, ~2 % of these shares). The earlier build put the light outside back: ×2.0 and
    ×3.3."""
    p = dict(params, eye_model="arizona", accommodation="0")
    sc = EB.scene_of(p)
    eye = EB.make_eye(p, 0.0, sc["z_eye"])
    n = 129
    rad = np.zeros((1, n, n))
    rad[0, n // 2, n // 2] = 1.0
    ri = EB.retinal_image(eye, sc["front"], rad, [555.0], 40.0, sc["z_pic"])
    light = float(ri["E"][0].sum()) * ri["pix"] ** 2
    dA = (40.0 / n) ** 2
    system = ri["system"]
    sp = I.spot(system, 555.0, (0.0, 0.0, sc["z_pic"]), (), rays=(192, 384), seed=11, polarization="sp")
    ext = ri["ext"]
    inside = (np.abs(sp.P[:, 0]) <= ext) & (np.abs(sp.P[:, 1]) <= ext)
    share = float(sp.power[inside].sum() / sp.power.sum())
    assert share < 0.9  # the blur is wider than the window: the case of the finding
    assert light == pytest.approx(dA * ri["powers"][0] * share, rel=0.04)


def test_the_retinal_image_of_a_sharp_eye_keeps_all_of_a_points_light():
    """The direct scene at 250 mm, the eye accommodated (its blur far inside the window): the centre pixel's light in
    the window is L dA × the point's power to the kernel's rounding (1e-9)."""
    p = {"eye_scene": "direct", "eye_model": "arizona", "pupil_mm": 3.0, "accommodation": "auto"}
    sc = EB.scene_of(p)
    A = EB.accommodation(p, sc, sc["z_pic"])["A"]
    eye = EB.make_eye(p, A, sc["z_eye"])
    n = 129
    rad = np.zeros((1, n, n))
    rad[0, n // 2, n // 2] = 1.0
    ri = EB.retinal_image(eye, sc["front"], rad, [555.0], 40.0, sc["z_pic"])
    light = float(ri["E"][0].sum()) * ri["pix"] ** 2
    assert light == pytest.approx((40.0 / n) ** 2 * ri["powers"][0], rel=1e-9)


@pytest.mark.parametrize("P", [-10.0, -4.0, 2.0, 4.0, 6.0, 10.0])
def test_every_spectacle_lens_of_the_control_builds(P):
    """The live control spans −10 … +10 D; above +3.5 D the 2 mm lens had an edge below 0.5 mm (from +6 D a
    negative one) and the run failed with the engine's plain error. Now every power builds (a plus lens thickened to a
    1 mm edge), ``check_params`` accepts it, and the lens is named by its sign."""
    p = {"eye_scene": "far", "spectacles_D": P, "accommodation": "0", "pupil_mm": 4.0, "eye_model": "arizona"}
    EyeSimulation.check_params(p)
    lens = EB.scene_of(p)["front"][-1]
    assert lens.name.endswith("plano-convex" if P > 0 else "plano-concave")
    assert R.edge_thickness(lens) >= 1.0 - 1e-12


def test_an_unbuildable_spectacle_lens_is_refused_with_a_hint():
    """A power whose back surface would be smaller than the lens (|R₂| ≤ 20 mm: beyond ±25.8 D for N-BK7, outside
    the control) is refused before the run, with the engine's reason and a hint."""
    with pytest.raises(Refusal) as e:
        EyeSimulation.check_params({"eye_scene": "far", "spectacles_D": 40.0, "accommodation": "0"})
    assert "−10 … +10 D" in str(e.value.hint) and "20" in str(e.value.text)


def test_a_wide_pupil_keeps_the_accommodation_within_the_model():
    """The Arizona eye with an 8 mm pupil can be built only up to 9.2 D (its iris would reach beyond the lens's
    anterior surface): «auto» at 250 mm finds about 4 D within that range (it raised the model's refusal before); the
    frames 0 … 10 D are refused before the run with a hint; a fixed 8 D is accepted."""
    p = {"eye_scene": "direct", "pupil_mm": 8.0, "accommodation": "auto", "eye_model": "arizona", "eye_axis": "none"}
    EyeSimulation.check_params(p)
    acc = EB.accommodation(p, EB.scene_of(p), -250.0)
    assert 3.0 < acc["A"] < 5.0 and 9.1 < acc["A_limit"] < 9.3 and not acc["at_bound"]
    with pytest.raises(Refusal):
        EyeSimulation.check_params(dict(p, eye_axis="accommodation"))
    EyeSimulation.check_params(dict(p, accommodation="8"))
    EyeSimulation.check_params(dict(p, eye_axis="accommodation", pupil_mm=7.0))
    assert E.accommodation_limit(lambda A: EB.make_eye(dict(p, pupil_mm=7.0), A, 0.0)) == E.A_MAX
    assert math.isfinite(acc["A"])


def test_the_rays_psf_through_a_front_lens_has_enough_rays():
    """Found while processing F2: through a −4 D spectacle lens at a 3 mm pupil 21 of the 4608 rays launched over the
    lens reached the retina, and the retinal PSF's shape was a histogram of them. Now grids are added until 8000 reach
    it; their power-weighted rms radius against the quadrature-free second method, the retina's own spot of
    ``eye.retinal_spots`` (a square grid over the iris: 61² rays), within 3 %."""
    p = {"eye_scene": "far", "eye_extra": 1.5, "pupil_mm": 3.0, "spectacles_D": -4.0, "eye_model": "arizona"}
    sc = EB.scene_of(p)
    eye = EB.make_eye(p, 0.0, sc["z_eye"])
    x, y, w = EB._spot_rays(eye.with_front(sc["front"]), 555.0, (0.0, 0.0, sc["z_pic"]))
    assert len(w) >= EB.SPOT_LIVE
    cx, cy = np.dot(w, x) / w.sum(), np.dot(w, y) / w.sum()
    rms = math.sqrt(np.dot(w, (x - cx) ** 2 + (y - cy) ** 2) / w.sum())
    ref = E.retinal_spots(eye, 555.0, [(0.0, 0.0, sc["z_pic"])], front=sc["front"], n_grid=61)[0]["rms"]
    assert rms == pytest.approx(ref, rel=0.03)


def _unzoomed_reference(system, obj, live):
    """The second method: ``imaging.spot``'s grids over the first surface's whole sampling disc (no redrawn disc),
    each with its own seed, until ``live`` rays reach the retina."""
    xs, ys, ws, k = [], [], [], 0
    while sum(len(x) for x in xs) < live:
        sp = I.spot(system, 555.0, obj, (), rays=(128, 256), seed=1000 + k, polarization="sp")
        xs.append(sp.P[:, 0])
        ys.append(sp.P[:, 1])
        ws.append(sp.power)
        k += 1
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ws) / k


def _spot_stats(x, y, w, ext):
    cx, cy = np.dot(w, x) / w.sum(), np.dot(w, y) / w.sum()
    rms = math.sqrt(np.dot(w, (x - cx) ** 2 + (y - cy) ** 2) / w.sum())
    return rms, float(w[(np.abs(x) <= ext) & (np.abs(y) <= ext)].sum() / w.sum()), float(w.sum())


@pytest.mark.parametrize("params", [
    {"eye_scene": "far", "eye_extra": 0.0, "pupil_mm": 5.0, "spectacles_D": -4.0},  # a front lens: the disc redrawn
    {"eye_scene": "far", "eye_extra": 1.0, "pupil_mm": 5.0},  # no front lens
])
def test_the_rays_psf_launched_over_the_passing_light(params):
    """The rays' PSF is launched over the light that passes (the disc redrawn round the rays of a first grid that reach
    the retina; it cost ~1.4·10⁶ rays a kernel through a front lens before): its power equals the cone's quadrature
    (``imaging.etendue_irradiance``: no passing light left outside the redrawn disc; measured 0.9994 and 0.9999), and
    its rms radius and its share in a ±80 µm window agree with 200 000 rays launched over the first surface's whole
    disc (measured within 0.03 % and 0.0021)."""
    p = dict(params, eye_model="arizona")
    sc = EB.scene_of(p)
    eye = EB.make_eye(p, 0.0, sc["z_eye"])
    S = eye.with_front(sc["front"])
    obj = (0.0, 0.0, sc["z_pic"])
    quad = I.etendue_irradiance(S, 555.0, sc["z_pic"], 1.0)["flux_per_area"]
    rms, share, flux = _spot_stats(*EB._spot_rays(S, 555.0, obj), 0.08)
    rms_r, share_r, flux_r = _spot_stats(*_unzoomed_reference(S, obj, 200_000), 0.08)
    assert flux == pytest.approx(quad, rel=2e-3)
    assert flux_r == pytest.approx(quad, rel=2e-3)
    assert rms == pytest.approx(rms_r, rel=5e-3)
    assert share == pytest.approx(share_r, abs=5e-3)

