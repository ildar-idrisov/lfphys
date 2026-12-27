# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S36's Lab work «Lenses» (design ``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`` §2.5; step W-S36b):
every way of the bench gives its stated outcome on the built atlases (``LFVIZ_RECORDINGS`` or
``visualizations/recordings``, with the key the code would build), else on the points computed by the atlases' own
runner (``headless.run_spec``). The student's readings are the instruments' (the bench scale's 1 mm division, half
up as ``lab.js`` rounds; the screen ruler's 1 mm); «the sharpest image» is the position whose blur readout is the
smallest (the RMS of the white light of the picture's centre, the run's).

The outcomes (measured on the built atlas; the design's paraxial predictions in brackets):

part 1 — the picture at 60 mm gives no image anywhere (the blur is ≥ 7 mm, narrowest right behind the lens; the
paraxial image is virtual, 144.7 mm before the lens); from 150 mm on a real, inverted image, larger only at 150 mm.

part 2a (the biconvex N-BK7 lens, EFL 98.09 mm, its rear focus 99.41 mm from the middle):
 way 1, f = d′ at 1 m: +9.9 mm (design +12.0, paraxial from the middle): wrong, the picture is not far;
 way 2, at 3 m and 5 m: +3.9 and +1.9 mm (design +4.6, +3.3): still wrong at the scale's 0.5 mm;
 way 3, the lens formula f = d·d′/(d + d′): within 1 mm of the EFL at every distance (design 99.2–99.4 from the
   middle; the sharpest image lies 1.4 mm before the paraxial one with the iris at 10 mm);
 way 4, the iris open: the sharpest image 6–8 mm before the paraxial one (design 7.4), f by the formula 5–6 mm short;
 way 5, the iris at 10 mm: the sharpest image within 2 mm of the paraxial one (design −1.10 mm);
 way 6, white light against the green filter: the filter's smallest blur is smaller at every distance;
 the fit of f₁ against 1/d: its intercept within 2 mm of the rear focus.

part 2b: 1/d′ against 1/d (d 150–1000 mm, iris 10 mm): the line's 1/f gives f within 2 % of the EFL (design 0.7–0.9 %
long from the middle, the best-focus shift on top), its slope −1 within 0.06.

part 3: Γ = h′/h against d′/d: the line through the origin's slope within 3 % of 1; against d/d′ no line through the
origin holds (relative scatter above 20 %).

part 4 (the Arizona eye, the picture at 5 m): with the accommodation at 0 and a 3 mm pupil the sharpest lens is 0,
−1, −3, −4 D for eyes longer by 0, 0.5, 1.0, 1.5 mm (the references 0.03, −1.34, −2.71, −4.06 D), a slope of about
−2.8 D/mm (design −2.6); with the accommodation free a lens one step stronger is as sharp (the eye accommodates:
wrong, the optometrist's rule takes the weakest); with a 5 mm pupil a lens one step off blurs more than with 3 mm."""

import gzip
import itertools
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "site"))
import sitelib  # noqa: E402

from lfviz import headless, registry  # noqa: E402
from s36_lenses.engine import bench as B  # noqa: E402
from s36_lenses.viz import Simulation, SCHEMA  # noqa: E402

V = "s36_lenses"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
EFL, Z_FP = 98.086, 99.412
_CACHE: dict = {}


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def _built(aid):
    try:
        want = next(a["key"] for a in sitelib.planned_world(V)["atlases"] if a["id"] == aid)
        idx = json.loads((REC / V / "index.json").read_text(encoding="utf-8"))
        entry = next(a for a in idx["atlases"] if a["id"] == aid)
        if entry["key"] != want:
            return None
        mf = REC / V / entry["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
    except (OSError, ValueError, StopIteration, KeyError, TypeError):
        return None
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    return {i: [m["meas"] for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)
                if m.get("type") == "frame"] for i, p in enumerate(man["points"]) if p and p[0]}


def frames(aid, seed=None, **values):
    """The frames' readouts of a point of the atlas ``aid`` (the built one, or computed; another seed: computed)."""
    spec = SPECS[aid]
    key = (aid, seed, tuple(sorted(values.items())))
    if key in _CACHE:
        return _CACHE[key]
    grid = _grid(spec)
    built = _CACHE.setdefault(("built", aid), _built(aid)) if seed is None else None
    if built is not None:
        out = built[grid.index({c["param"]: values[c["param"]] for c in spec["controls"]})]
    else:
        vals = {**spec["fixed"], **registry.expand_values(spec["controls"], values)}
        msgs = []
        headless.run_spec(V, spec["preset"], vals, spec["seed"] if seed is None else seed, {"axis": True},
                          {"frames": "all"}, emit=lambda m, b=None: msgs.append(m), end_reason="atlas")
        out = [m["meas"] for m in msgs if m.get("type") == "frame"]
    _CACHE[key] = out
    return out


def reading(value, division):
    """A reading as lab.js makes it: the division times the value over it rounded half up."""
    return division * math.floor(value / division + 0.5)


def sharpest(fr):
    return min((m for m in fr if m.get("blur") is not None), key=lambda m: m["blur"])


# --- part 1 -----------------------------------------------------------------------------------------------------------
def test_part1_no_image_inside_the_focal_length():
    fr = frames("explore", lens="biconvex", d_mm=60.0, iris_mm=10.0)
    behind = [m for m in fr if m.get("blur") is not None]
    assert min(m["blur"] for m in behind) > 5.0 and fr[0]["d_best"] is None
    blurs = [m["blur"] for m in behind]
    assert blurs == sorted(blurs)  # the light only spreads: narrowest right behind the lens
    assert fr[0]["d_par"] == pytest.approx(-144.7, abs=0.1)  # the paraxial image is virtual, before the lens


@pytest.mark.parametrize("d", [150.0, 200.0, 300.0, 500.0, 1000.0])
def test_part1_a_real_inverted_image(d):
    s = sharpest(frames("explore", lens="biconvex", d_mm=d, iris_mm=10.0))
    assert s["m_img"] < 0 and s["blur"] < 0.1  # inverted, sharp
    assert (abs(s["m_img"]) > 1) == (d == 150.0)  # larger only at 150 mm
    assert reading(s["image_h"], 1) == pytest.approx(reading(24 * abs(s["m_img"]), 1), abs=1)


# --- part 2a ----------------------------------------------------------------------------------------------------------
def _far(d, a=10.0, f="white", seed=None):
    s = sharpest(frames("lab.far", seed=seed, d_mm=d, iris_mm=a, filter=f))
    dp = reading(s["screen_z"], 1)
    return s, dp, d * dp / (d + dp)


def test_part2a_way1_2_a_far_picture_is_not_infinitely_far():
    gaps = {d: _far(d)[1] - EFL for d in (1000.0, 3000.0, 5000.0)}
    assert gaps[1000.0] > 8.0 and gaps[3000.0] > 2.0 and gaps[5000.0] > 1.0  # beyond the scale's 0.5 mm: wrong
    assert gaps[1000.0] > gaps[3000.0] > gaps[5000.0]


def test_part2a_way3_the_lens_formula():
    for d in (1000.0, 3000.0, 5000.0):
        for f in ("white", "green"):
            assert abs(_far(d, 10.0, f)[2] - EFL) < 1.0, (d, f)


def test_part2a_way4_5_the_iris():
    for d in (1000.0, 3000.0, 5000.0):
        s_open, _dp, f2_open = _far(d, 25.0)
        s_ten, _dp, _f2 = _far(d, 10.0)
        assert s_open["d_par"] - s_open["screen_z"] > 6.0 and EFL - f2_open > 4.0  # spherical aberration: wrong
        assert abs(s_ten["d_par"] - s_ten["screen_z"]) < 2.0  # one sharp plane near the paraxial image


def test_part2a_way6_the_green_filter():
    for d in (1000.0, 3000.0, 5000.0):
        assert _far(d, 10.0, "green")[0]["blur"] < _far(d, 10.0, "white")[0]["blur"]


def test_part2a_the_fit_and_its_reference():
    x = [1 / d for d in (1000.0, 3000.0, 5000.0)]
    y = [_far(d)[1] for d in (1000.0, 3000.0, 5000.0)]
    slope, icpt = np.polyfit(x, y, 1)
    ref = Simulation.lab_reference("far", {**SCHEMA.presets["far"]["params"], "strip": "fine"}, {}, "f_far")
    assert ref["value"] == pytest.approx(Z_FP, abs=1e-3)
    assert abs(icpt - ref["value"]) < 2.0 and slope > 0


@pytest.mark.parametrize("seed", [2, 3, 4])
def test_part2a_ways_on_other_seeds(seed):
    """The ways' outcomes on three more seeds (the strip's rays and the spots' jitter are drawn per seed)."""
    gaps = {d: _far(d, seed=seed)[1] - EFL for d in (1000.0, 5000.0)}
    assert gaps[1000.0] > 8.0 and gaps[5000.0] > 1.0
    assert abs(_far(1000.0, seed=seed)[2] - EFL) < 1.0


# --- part 2b ----------------------------------------------------------------------------------------------------------
def _rows():
    out = []
    for d in (150.0, 200.0, 300.0, 500.0, 1000.0):
        s = sharpest(frames("explore", lens="biconvex", d_mm=d, iris_mm=10.0))
        out.append((d, reading(s["screen_z"], 1), reading(s["image_h"], 1)))
    return out


def test_part2b_the_lens_formula_line():
    rows = _rows()
    slope, icpt = np.polyfit([1 / d for d, _dp, _h in rows], [1 / dp for _d, dp, _h in rows], 1)
    assert abs(1 / icpt - EFL) / EFL < 0.02 and slope == pytest.approx(-1.0, abs=0.06)
    ref = Simulation.lab_reference("formula", SCHEMA.presets["bench"]["params"], {}, "inv_f")
    assert ref["value"] == pytest.approx(1 / EFL, rel=1e-5)


def test_the_computed_focal_length_names_its_lens():
    """The site asks for a law's value once, for the default lens, and prints it beside every lens and variant (AB3 W29's
    review, F-1): the text names the lens it belongs to and gives the others' focal lengths."""
    from lfviz.i18n import render_in  # noqa: PLC0415
    base = SCHEMA.presets["bench"]["params"]
    ref = Simulation.lab_reference("formula", base, {}, "inv_f")
    assert "biconvex N-BK7" in render_in(ref["label"], "en")
    how = render_in(ref["how"], "en")
    for k, digits, name in (("plano_curved", 2, "plano-convex"), ("dense_flint", 2, "biconvex N-SF11"),
                            ("biconcave", 2, "biconcave"), ("two", 1, "the biconvex with the biconcave")):
        other = Simulation.lab_reference("formula", {**base, **B.set_params(k)}, {}, "inv_f")
        value = f"{1 / other['value']:.{digits}f}"
        assert re.search(rf"(?<![\d.-]){re.escape(value)} mm \([^)]*{re.escape(name)}", how.replace("−", "-")), (k, value, how)
        assert render_in(B.LENS_SETS[k]["label"], "en") in render_in(other["label"], "en")


# --- part 3 -----------------------------------------------------------------------------------------------------------
def test_part3_the_magnification():
    rows = _rows()
    G = np.array([h / 24.0 for _d, _dp, h in rows])
    r = np.array([dp / d for d, dp, _h in rows])
    q = 1 / r
    k = float(np.dot(r, G) / np.dot(r, r))
    assert k == pytest.approx(1.0, rel=0.03)
    kq = float(np.dot(q, G) / np.dot(q, q))
    assert np.sqrt(np.mean(((G - kq * q) / G) ** 2)) > 0.2  # against d/d′: a hyperbola, no line


# --- part 4 -----------------------------------------------------------------------------------------------------------
def _eye(dl, pupil=3.0, relax="0"):
    return {m["lens_power"]: m for m in frames("lab.glasses", eye_extra=dl, pupil_mm=pupil, relax=relax)}


def test_part4_the_correcting_lenses():
    chosen = []
    for dl, tag in ((0.0, "0"), (0.5, "05"), (1.0, "10"), (1.5, "15")):
        fr = _eye(dl)
        best = min(fr, key=lambda P: fr[P]["retina_blur"])
        ref = Simulation.lab_reference("glasses", SCHEMA.presets["glasses"]["params"], {}, f"p_star_{tag}")["value"]
        assert abs(best - ref) < 0.7, (dl, best, ref)
        chosen.append(best)
    assert chosen == [0.0, -1.0, -3.0, -4.0]
    slope = np.polyfit([0.0, 0.5, 1.0, 1.5], chosen, 1)[0]
    assert -3.4 < slope < -2.2  # about −2.8 D per mm of length


def test_part4_free_accommodation_hides_a_too_strong_lens():
    for dl, best in ((0.0, 0.0), (0.5, -1.0), (1.0, -3.0)):
        fr = _eye(dl, relax="auto")
        stronger = fr[best - 1.0]
        assert stronger["retina_blur"] < 1.3 * fr[best]["retina_blur"] and stronger["acc"] > 0.3


def test_part4_a_wider_pupil_blurs_a_wrong_lens_more():
    for dl, best in ((0.0, 0.0), (0.5, -1.0), (1.0, -3.0), (1.5, -4.0)):
        P = best - 1.0 if best == 0.0 else best + 1.0  # one step off (the lenses end at 0 D)
        assert _eye(dl, 5.0)[P]["retina_blur"] > _eye(dl, 3.0)[P]["retina_blur"]
