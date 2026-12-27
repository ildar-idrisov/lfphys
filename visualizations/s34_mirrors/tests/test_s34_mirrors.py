# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S34's benches (AB4 design §3.2; RULES.md §10): the kit's coatings against the transfer matrices; the disc against
closed forms (the law of reflection, Fresnel's and the silver's reflectances, the rays' separation, the scale's
reading of a ray beside the centre); the bench's near-pole images against the mirror formula and Coddington's
equations, a sphere's marginal ray against its closed form, the paraboloid's focus; the screens' positions (no card
sees the picture directly, the lightbox, the mirror's body); the glass plate's images and the candle seen through it;
the worlds' messages; every way of the bench with its computed outcome, read as the instruments read it and pinned to
the digits the README prints (EN and RU); the Watch captions' numbers.

A way's points are read from a built atlas when ``LFVIZ_S34_ATLAS=<a recordings folder>`` names one (a private build
of ``site/record.py --world s34_mirrors``) with the keys this code expects — the tests named «built» then also check
every point of every atlas (its checks all ✓) and the recording's captions; otherwise the cheap points are computed by
the atlas's own runner (``site/atlas.py run_point``), which gives the same numbers, and the costly ones are skipped."""

import gzip
import importlib.util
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
import atlas as A  # noqa: E402

from lfphys.core.optics import interfaces as IF  # noqa: E402
from lfphys.core.optics import rays as R  # noqa: E402
from lfviz import headless, protocol, registry  # noqa: E402
from s34_mirrors import viz as VZ  # noqa: E402
from s34_mirrors.engine import bench as B  # noqa: E402
from s34_mirrors.engine import candle as C  # noqa: E402
from s34_mirrors.engine import disc as D  # noqa: E402
from s34_mirrors.engine import kit as K  # noqa: E402

V = "s34_mirrors"
ATLAS_DIR = os.environ.get("LFVIZ_S34_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S34_ATLAS=<recordings folder of a private build>"
README = {lang: (HERE.parents[1] / f).read_text(encoding="utf-8") for lang, f in (("en", "README.md"),
                                                                                  ("ru", "README.ru.md"))}
COSTLY = ("plane", "curved", "lab.focal")  # minutes of CPU a point: read from a build only


def _printed(x, fmt, unit=""):
    """A number as the README prints it in English (the minus sign U+2212)."""
    return format(x, fmt).replace("-", "−") + unit


def _in_readmes(s):
    """The English form in README.md and the Russian (the decimal comma) in README.ru.md."""
    return s in README["en"] and s.replace(".", ",") in README["ru"]


# --- the kit ---------------------------------------------------------------------------------------------------------
def test_the_coatings_against_the_transfer_matrices():
    """Every coating's r_s, r_p (the engine's ``Coating``) against ``interfaces.stack`` (a second implementation of
    the characteristic matrices) at three angles and three wavelengths; the film's band as the drawer prints it."""
    for coat in (K.AL, K.GOLD, K.al_coating(0.0), K.al_coating(K.AL_QUARTER_NM)):
        for lam in (450.0, 550.0, 650.0):
            ns = [1.0] + [complex(m.n(lam), m.kappa(lam)) for m, _ in coat.layers] + \
                 [complex(coat.metal.n(lam), coat.metal.kappa(lam))]
            ds = [d for _, d in coat.layers]
            for a in (0.0, 30.0, 60.0):
                Rs, Rp, _ = K.reflectance(coat, lam, a)
                assert Rs == pytest.approx(IF.stack(ns, ds, lam, math.radians(a), "s")["R"], abs=1e-12)
                assert Rp == pytest.approx(IF.stack(ns, ds, lam, math.radians(a), "p")["R"], abs=1e-12)
    fb = K.film_band()
    # the bare aluminium as the design's (R): 92.21 / 91.57 / 90.57 %
    assert [round(100 * r, 2) for r in fb["bare"]["R"]] == [92.21, 91.57, 90.57]
    assert K.AL_FILM_NM == pytest.approx(550.0 / (2 * K._SIO2.n(550.0)), abs=0.05)
    assert fb["quarter"]["R"][1] < fb["half"]["R"][1] < fb["bare"]["R"][1] + 1e-3


def test_the_picture_is_s36_s():
    """The picture's definitions copied from S36: the same radiance at every pixel and wavelength."""
    spec = importlib.util.find_spec("s36_lenses.engine.bench")
    if spec is None:
        pytest.skip("s36_lenses is not here")
    from s36_lenses.engine import bench as S36  # noqa: PLC0415
    assert np.array_equal(K.picture_radiance(), S36.picture_radiance(K.LAMS))
    assert K.WHITE_K == S36.WHITE_K and K.F_MARKS == S36.F_MARKS


# --- the disc --------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kind", ["al", "gold", "silvered"])
@pytest.mark.parametrize("alpha", [0.0, 20.0, 45.0, 80.0])
def test_the_disc_against_closed_forms(kind, alpha):
    """The traced direction is the angle of incidence (the law of reflection); a metal's share at 560 nm is the
    transfer matrices' (unpolarised); the back-silvered mirror's front face is Fresnel's, its silver the closed form
    T·R_Ag·T·τ per polarisation, the two rays 2t·tan θ_t·cos α apart; the ledger closes; the scale reads the ray's
    middle where it crosses the rim, arcsin(offset/ρ) beyond its direction."""
    r = D.trace(kind, alpha, 4.0)
    lam, il = 560.0, 4
    th = math.radians(alpha)
    g = r["groups"]
    assert abs(r["balance"]) < 1e-12
    assert g["main"]["dir"] == pytest.approx(alpha, abs=1e-9)
    for e in g.values():
        if e is g.get("ghosts"):
            continue
        assert e["rim"] == pytest.approx(alpha + math.degrees(math.asin(e["offset"] / D.RHO)), abs=1e-9)
    if kind in ("al", "gold"):
        coat = K.AL if kind == "al" else K.GOLD
        assert g["main"]["power"][il] == pytest.approx(K.reflectance(coat, lam, alpha)[2], rel=1e-10)
        assert g["main"]["offset"] == pytest.approx(0.0, abs=1e-9) and set(g) == {"main"}
        return
    n = float(K.GLASS.n(lam))
    Rf = 0.5 * sum(IF.fresnel(1.0, n, th, p)[2] for p in ("s", "p"))
    assert g["front"]["power"][il] == pytest.approx(Rf, rel=1e-10)
    tht = math.asin(math.sin(th) / n)
    tau = math.exp(-4 * math.pi * K.GLASS.kappa(lam) * (8.0 / math.cos(tht)) * 1e6 / lam)
    nag = complex(K.SILVER.metal.n(lam), K.SILVER.metal.kappa(lam))
    ref = sum(0.5 * IF.fresnel(1.0, n, th, p)[3] ** 2 * IF.stack([n, nag], [], lam, tht, p)["R"] for p in ("s", "p"))
    assert g["main"]["power"][il] == pytest.approx(ref * tau, rel=1e-10)
    assert g["main"]["offset"] - g["front"]["offset"] == pytest.approx(8.0 * math.tan(tht) * math.cos(th), abs=1e-9)


def test_the_disc_s_design_numbers():
    """The design's (R) with soda-lime glass in place of N-BK7 (STATUS V59 (w)): at 45° and 560 nm the front face
    5.37 %, the silver through 4 mm 83.38 % (the design's 87.62 % without the glass's absorption), the rays 2.96 mm
    apart (2.977 for N-BK7); the gold mirror yellow, the aluminium one nearly white."""
    r = D.trace("silvered", 45.0, 4.0)["groups"]
    assert round(100 * r["front"]["power"][4], 2) == 5.37 and round(100 * r["main"]["power"][4], 2) == 83.38
    assert round(r["main"]["offset"] - r["front"]["offset"], 2) == 2.96
    au, al = D.trace("gold", 30.0)["groups"]["main"]["rgb"], D.trace("al", 30.0)["groups"]["main"]["rgb"]
    assert au[2] < 0.5 * au[0] and min(al) > 0.9


# --- the mirror bench ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("mirror,d,tilt", [("concave", 300.0, 0.0), ("concave", 300.0, 10.0), ("convex", 150.0, 10.0),
                                           ("parabolic", 500.0, 0.0), ("concave", 60.0, 0.0), ("al", 100.0, 10.0)])
def test_near_pole_images_against_the_mirror_formula_and_coddington(mirror, d, tilt):
    b = B.build({"mirror": mirror, "d_mm": d, "tilt": tilt})
    L, n = B.school_laws(b), B.near_pole_image(b)
    if tilt == 0.0 or mirror == "al":
        assert n["s_t"] == pytest.approx(L["s_formula"], rel=1e-7) and n["s_s"] == pytest.approx(L["s_formula"],
                                                                                                  rel=1e-7)
    else:
        assert n["s_t"] == pytest.approx(L["s_t"], rel=1e-7) and n["s_s"] == pytest.approx(L["s_s"], rel=1e-7)


def test_the_sphere_s_marginal_ray_and_the_paraboloid_s_focus():
    """A ray parallel to the axis at the height h, reflected by the concave sphere, crosses the axis |R|/2 − |R|/(2 cos
    u) − … : at |R| − |R|/(2 cos u) from the pole, u = arcsin(h/|R|) (the design's 0.0313 mm at 5 mm, 0.816 mm at the
    rim: 0.8163 mm); the paraboloid's at |R|/2 for every h."""
    for kind, closed in (("concave", lambda h: 200.0 - 100.0 / math.cos(math.asin(h / 200.0))),
                         ("parabolic", lambda h: 100.0)):
        b = B.build({"mirror": kind, "d_mm": 300.0})
        for h in (5.0, 20.0, 25.4 - 1e-9):
            r = R.trace_scene(b["scene"], 560.0, [[0.0, h, -250.0]], [[0.0, 0.0, 1.0]])  # inside the lightbox
            k = int(np.flatnonzero(r.n_mirror == 1)[0])
            P, Dv = r.P0[k], r.D[k]
            z = P[2] - P[1] * Dv[2] / Dv[1]
            assert -z == pytest.approx(closed(h), abs=1e-9)
    shift = [100.0 - (200.0 - 100.0 / math.cos(math.asin(h / 200.0))) for h in (5.0, 20.0, 25.4)]
    assert [round(s, 4) for s in shift] == [0.0313, 0.5038, 0.8163]


def test_the_screens_positions():
    """No card is built where it would see the picture directly (``direct_light``: such light is not in
    ``image_screens``); at 0° none beyond the lightbox; none nearer than the mirror's body allows."""
    for mirror, d, tilt in (("concave", 150.0, 10.0), ("concave", 60.0, 10.0), ("convex", 300.0, 10.0),
                            ("silvered", 50.0, 10.0), ("concave", 300.0, 0.0)):
        b = B.build({"mirror": mirror, "d_mm": d, "tilt": tilt, "t_mm": 4.0})
        n = B.near_pole_image(b)
        best = B.smallest_blur(b, n)
        pos, left = B.positions(b, n, best)
        assert pos and not any(B.direct_light(b, s) for s in pos)
        assert min(pos) >= B.s_min(b)
        if tilt == 0.0:
            assert max(pos) < d - 3.0
    # the direct-light test itself: a card at the picture's distance beside it at 10° sees it
    b = B.build({"mirror": "concave", "d_mm": 150.0, "tilt": 10.0})
    assert B.direct_light(b, 150.0) and not B.direct_light(b, 300.0)


@pytest.mark.parametrize("d,tilt", [(150.0, 10.0), (300.0, 10.0), (100.0, 5.0)])
def test_direct_light_against_its_closed_form(d, tilt):
    """Review AB4-S34 F-5 (M08): ``direct_light`` against an independent closed form. The card at s along the reflected
    axis (turned by 2θ) sees the picture directly when one of its points lies on the picture's emitting side (z > −d:
    its highest point −s cos 2θ + (w/2) sin 2θ) and light from some picture point travels towards its face ((c − p)·a >
    0 with c·a = s for every card point and p·a lowest at the picture's edge: s > d cos 2θ − (P/2) sin 2θ): a
    point-and-square pair exists exactly when both hold, both linear and so decided at the corners."""
    b = B.build({"mirror": "concave", "d_mm": d, "tilt": tilt})
    two = math.radians(2 * tilt)
    assert np.allclose(B.reflected_axis(tilt), [0.0, -math.sin(two), -math.cos(two)], atol=1e-15) or \
        np.allclose(B.reflected_axis(tilt), [0.0, math.sin(two), -math.cos(two)], atol=1e-15)
    lo = d * math.cos(two) - K.PICTURE_SIZE / 2 * math.sin(two)
    hi = (d + B.WINDOWS["card"] / 2 * math.sin(two)) / math.cos(two)
    for s in np.arange(math.floor(lo) - 3, math.ceil(hi) + 4, 0.5):
        if min(abs(s - lo), abs(s - hi)) < 1e-6:
            continue
        assert B.direct_light(b, float(s)) == (lo < s < hi), (s, lo, hi)


def test_the_lightbox_cut_bites():
    """Review AB4-S34 F-5 (M07): straight, the positions at or beyond 3 mm before the picture's lightbox are left out —
    on a set-up where it removes a position the run would otherwise build (d 155 mm: the bench's position 154 mm)."""
    b = B.build({"mirror": "concave", "d_mm": 155.0, "tilt": 0.0})
    n = B.near_pole_image(b)
    best = B.smallest_blur(b, n)
    pos, left = B.positions(b, n, best)
    z0 = B.s_min(b)
    cand = [z0 + dz for dz in (0, 5, 10, 20, 40, 60, 80, 100, 150, 200, 300)]  # no image in front of the lightbox
    assert best["why"] == "stopped" and pos == [s for s in cand if s < 152.0]
    assert left["lightbox"] == sum(s >= 152.0 for s in cand) == 3 and 154.0 in cand


@pytest.mark.parametrize("mirror,d", [("concave", 150.0), ("parabolic", 150.0), ("parabolic", 200.0)])
def test_no_sharpest_place_where_the_lightbox_stops_the_light(mirror, d):
    """Review AB4-S34 F-1: straight, the light is stopped by the picture's lightbox (0.5 mm behind the picture's plane,
    on the reflected axis) before it gathers (the image at 300, 300 and 202 mm): the scan's smallest spot is then the
    last lit position, not a sharpest place — no value, the reason «stopped» and where the light stops."""
    b = B.build({"mirror": mirror, "d_mm": d, "tilt": 0.0})
    best = B.smallest_blur(b, B.near_pole_image(b), seed=1)
    assert best["s_best"] is None and best["s_bx"] is None and best["s_by"] is None
    assert best["why"] == "stopped" and best["stop_at"] == pytest.approx(d + 0.5, abs=0.5)


def test_the_sharpest_place_in_front_of_the_lightbox():
    """The straight concave sphere with the picture at 300 mm gathers the light at 149.86 mm (the image in front of the
    lightbox: a value)."""
    b = B.build({"mirror": "concave", "d_mm": 300.0, "tilt": 0.0})
    best = B.smallest_blur(b, B.near_pole_image(b), seed=1)
    assert "why" not in best and best["s_best"] == pytest.approx(149.86, abs=0.03)


@pytest.mark.parametrize("mirror", ["concave", "parabolic", "convex"])
def test_the_spots_weight_is_the_projected_solid_angle(mirror):
    """Review AB4-S34 F-4 (M09): the single points' weight cos θ_o dΩ / dA_proj summed over the mirror's clear disc
    (equal-area midpoint cells) is the projected solid angle of the mirror's rim seen from an axial picture point,
    π sin²β with tan β = a / (d + sag(a)) — the surface's slope included (without it the rim's weight is off by ~1 %
    and the sum by ~2·10⁻³)."""
    d = 300.0
    b = B.build({"mirror": mirror, "d_mm": d, "tilt": 0.0})
    a = K.SEMI
    ux, uy = I_disc(400, 800)
    O = np.repeat(np.array([[0.0, 0.0, -d]]), ux.size, 0)
    _D, w = B._toward_mirror(b, O, a * ux, a * uy)
    total = float(w.sum()) * math.pi * a * a / ux.size
    zr = float(b["scene"].surfaces[0].shape.sag(a))
    beta = math.atan2(a, d + zr)
    assert total == pytest.approx(math.pi * math.sin(beta) ** 2, rel=2e-5)


def I_disc(n_r, n_a):
    """Equal-area midpoint cells of the unit disc (``imaging.disc_cells`` without jitter)."""
    from lfphys.core.optics import imaging as IM  # noqa: PLC0415
    ux, uy = IM.disc_cells(n_r, n_a, np.random.default_rng(0), jitter=False)
    return ux[0], uy[0]


def test_the_iris_stops_the_rim():
    """Review AB4-S34 F-5 (M21): the iris 3 mm before the rim stops the light beyond its radius: with the 12.7 mm iris
    the light leaving the mirror is a quarter of the full mirror's (the area's ratio), for a far picture straight."""
    out = []
    for iris in (0.0, 12.7):
        b = B.build({"mirror": "concave", "d_mm": 3000.0, "tilt": 0.0, "iris_mm": iris, "screen": "small"})
        st = B.trace_strip(b, [100.0], rays=(2, 4), seed=[1], lams=[560.0])
        out.append(float(st["flux_out"][0]))
    assert out[1] / out[0] == pytest.approx((12.7 / 25.4) ** 2, rel=0.03)


def test_straight_the_card_stops_all_the_light():
    """Review AB4-S34 F-3 (M18): straight, the 60 mm card is wider than the 50.8 mm mirror and the 40 mm picture, so
    every ray from the picture to the mirror crosses its plane within it (a convex combination of the two): no light
    lands at any position (the README's «at every position»); the 10 mm card of Lab part 3 lets most of it through."""
    b = B.build({"mirror": "concave", "d_mm": 300.0, "tilt": 0.0})
    pts = [(0.0, 0.0), (18.0, 18.0), (-18.0, 10.0)]
    sp = B.spots(b, pts, [4.0, 60.0, 150.0, 250.0], seed=1)
    assert np.isnan(sp["rms"]).all() and np.all(sp["share"] == 0.0)
    small = B.build({"mirror": "concave", "d_mm": 300.0, "tilt": 0.0, "screen": "small"})
    sp2 = B.spots(small, [(0.0, 0.0)], [150.0], seed=1)
    assert 0.6 < float(sp2["share"][0, 0]) < 0.95


# --- the glass plate -------------------------------------------------------------------------------------------------
def test_the_plate_s_images_and_the_candle_through_it():
    """The front face's image lies a behind the face (a plane mirror), seen by both eyes at one place; the second
    candle seen through the plate appears nearer by about t(1 − 1/n) at a near-normal view (the eyes 4.6° apart:
    within 3 %); the aimed rays pass the eyes within 10⁻⁶ mm; the parallax vanishes where the candle stands at an
    image's apparent place (the secant's root against the scan)."""
    n = float(K.GLASS.n(C.LAM))
    for t in (2.0, 6.0):
        v = C.view(t, 100.0, 110.0, 5.0)
        assert v["front"]["z"] == pytest.approx(100.0, abs=1e-6)
        assert 110.0 - v["wick"]["z"] == pytest.approx(t * (1 - 1 / n), rel=0.03)
        assert max(v[p]["miss"] for p in C.PATHS) < 1e-6
        b0 = C.no_parallax(t, 100.0, 15.0, "front")
        w = C.view(t, 100.0, b0, 15.0)
        # no parallax: the two directions differ by the same angle for both eyes (the plate shifts the candle aside)
        assert abs(w["front"]["parallax"]) < 1e-6 and w["wick"]["z"] == pytest.approx(100.0, abs=5e-3)
        # the fainter image: the back face's, a + 2t/n behind the front face at a near-normal view (review AB4-S34 F-5,
        # M11: a later inner reflection would be a + 4t/n)
        assert v["back"]["z"] == pytest.approx(100.0 + 2 * t / n, abs=0.05 * t)
    # the eyes as the README states them: 65 mm apart, 400 mm from the middle of the front face (F-5, M10; F-10)
    E = C.eyes(15.0)
    assert np.linalg.norm(E[1] - E[0]) == pytest.approx(65.0, abs=1e-12)
    assert np.linalg.norm(E.mean(0)) == pytest.approx(400.0, abs=1e-12)


# --- the worlds ------------------------------------------------------------------------------------------------------
def _run(preset, **over):
    p, err = VZ.SCHEMA.resolve(preset, over)
    assert not err, err
    msgs = []
    sim = VZ.Simulation(p, 1, lambda m, b=None: msgs.append((m, b)))
    h, blobs = sim.header()
    sim.after_header()
    return sim, h, msgs


def test_the_disc_world_and_its_sweep():
    sim, h, msgs = _run("disc", mirror="silvered", alpha=45.0)
    assert h["mode"] == "disc" and [m["type"] for m, _ in msgs].count("tree") == 1
    chk = {m["id"]: m for m, _ in msgs if m["type"] == "check"}
    assert all(c.get("ok", True) and (c.get("rel") is None or abs(c["rel"]) <= c["tol"]) for c in chk.values())
    f, _ = sim.frame()
    assert f["meas"]["refl_face"] == pytest.approx(90.0 - f["meas"]["refl"], abs=1e-9)
    sim2, _h2, msgs2 = _run("disc", mirror="al", sweep=True)
    assert sim2.axis_values() == D_SWEEP and [m["type"] for m, _ in msgs2].count("tree") == len(D_SWEEP)
    sim2.advance(60.0)
    f2, _ = sim2.frame()
    assert f2["meas"]["alpha_in"] == 60.0 and f2["meas"]["faint"] is None and "faint" in f2["meas_note"]


D_SWEEP = [float(a) for a in range(0, 81, 10)]


def test_the_disc_s_segment_groups():
    """Review AB4-S34 F-9: the group the view draws each segment in is the run's: every reflected ray leaving the mirror
    in the group ``group_of`` gives it, for every mirror the disc accepts (the glass plate's back-face ray: «main»)."""
    for kind in ("al", "gold", "silvered", "glass"):
        P, dvec, _off = D.incident(45.0)
        r = R.trace_scene(D.scene(kind, 4.0), 560.0, P, np.repeat(dvec[None, :], len(P), 0), floor=D.FLOOR)
        out = np.flatnonzero(r.escaping & (r.D[:, 2] < 0))
        for k in out:
            m, q, g = int(r.n_mirror[k]), int(r.n_partial[k]), int(r.gen[k])
            assert D.segment_group(m, q, g, kind) == D.group_of(m, q, g, kind)
    tr = D.trace("glass", 45.0, 4.0)["tree"]
    back = [k for k in range(len(tr["gen"])) if tr["gen"][k] in (2, 3) and tr["partial"][k] == 1]
    assert len(back) >= 2 and all(D.segment_group(int(tr["mirror"][k]), 1, int(tr["gen"][k]), "glass") == "main"
                                  for k in back)  # the back face's ray inside the glass and as it leaves
    assert D.segment_group(0, 1, 1, "glass") == "front" and D.segment_group(0, 0, 1, "glass") == "in"


def test_the_law_check_can_fail(monkeypatch):
    """Review AB4-S34 F-5 (M13): the disc's law check fails when the traced direction is not the angle of incidence."""
    from s34_mirrors import worlds as WD  # noqa: PLC0415
    real = WD.DS.trace

    def off(kind, alpha, t=4.0):
        r = real(kind, alpha, t)
        r["groups"]["main"]["dir"] += 1e-6
        return r
    monkeypatch.setattr(WD.DS, "trace", off)
    _sim, _h, msgs = _run("disc", mirror="al", alpha=30.0)
    law = [m for m, _ in msgs if m.get("type") == "check" and m["id"] == "law"][-1]
    assert law["ok"] is False


def _synthetic_strip(**over):
    """A mirror bench's simulation without its traces (the checks and readouts of ``frame`` and ``after_header`` on
    given numbers): review AB4-S34 F-5, the checks that must be able to fail."""
    from s34_mirrors import worlds as WD  # noqa: PLC0415
    sim = object.__new__(WD.StripSimulation)
    msgs = []
    sim.emit = lambda m, b=None: msgs.append(m)
    b = B.build({"mirror": "concave", "d_mm": 300.0, "tilt": 0.0})
    sim.b, sim.params, sim.seed = b, {}, 1
    sim.laws, sim.near, sim.front = B.school_laws(b), B.near_pole_image(b), None
    sim.best = {"s_best": 149.86, "s_bx": 149.86, "s_by": 149.86}
    sim.positions, sim.left = [100.0, 150.0], {"near": 0, "lightbox": 0, "direct": 0}
    sim.st_info = {"balance": 0.0, "flux_out": np.ones(9), "flux_launched": np.ones(9), "flux_missed": np.zeros(9)}
    sim.planes = [{"s": s, "n": 8, "err": 0.01, "disp": 0.001, "img": np.zeros((8, 8, 3), np.float32), "light": 1.0,
                   "blur": 1.0, "bx": 1.0, "by": 1.0, "image_h": 12.0} for s in sim.positions]
    sim.airy, sim.m_img, sim.dark, sim.t, sim.shown = 0.01, -0.5, False, 100.0, None
    for k, v in over.items():
        setattr(sim, k, v)
    return sim, msgs


def _check_of(msgs, cid):
    return [m for m in msgs if m.get("type") == "check" and m["id"] == cid][-1]


def test_the_strip_s_checks_can_fail():
    """Review AB4-S34 F-5 (M22, M23): the sampling check fails on an image too noisy by both measures, the Airy check
    on a pixel smaller than four Airy radii; both pass on good numbers."""
    sim, msgs = _synthetic_strip()
    sim.after_header()
    sim.frame()
    assert _check_of(msgs, "airy")["ok"] is True and _check_of(msgs, "sampling")["ok"] is True
    noisy = [dict(pl, err=0.2, disp=0.05) for pl in sim.planes]
    sim, msgs = _synthetic_strip(airy=0.3, planes=noisy)
    sim.after_header()
    sim.frame()
    assert _check_of(msgs, "airy")["ok"] is False and _check_of(msgs, "sampling")["ok"] is False
    # S36's rule or, at 8², the display's: either passes
    sim, msgs = _synthetic_strip(planes=[dict(pl, err=0.2, disp=0.005) for pl in noisy])
    sim.frame()
    assert _check_of(msgs, "sampling")["ok"] is True


def test_the_readouts_say_why_they_are_empty():
    """Review AB4-S34 F-1 and F-3: where the lightbox stops the light the sharpest place is empty with its reason; where
    no light reaches the card at any position no readout describes the light it does not receive."""
    sim, _m = _synthetic_strip(best={"s_best": None, "s_bx": None, "s_by": None, "why": "stopped", "stop_at": 150.5},
                               m_img=None)
    f, _ = sim.frame()
    assert f["meas"]["s_best"] is None and "lightbox" in str(f["meas_note"]["s_best"])
    assert "150.5" in str(f["meas_note"]["m_img"])
    sim, _m = _synthetic_strip(dark=True, m_img=None)
    f, _ = sim.frame()
    for key in ("s_best", "s_bx", "s_by", "s_t", "s_s", "m_img", "s_front", "sep2"):
        assert f["meas"][key] is None and "no light reaches the card" in str(f["meas_note"][key])
    assert "60 mm card" in str(f["meas_note"]["s_t"]) and "50.8 mm mirror" in str(f["meas_note"]["s_t"])


def test_a_live_point_is_sized_by_its_own_positions():
    """Review AB4-S34 F-2: the memory estimate counts the set-up's own screen positions, so a live point the budget
    cannot hold is refused at once with the world's words (``limits.check_estimate``: the code path of the server's live
    point), and a set-up spread over more than ``MAX_POSITIONS`` is refused before it is traced."""
    from lfviz import limits  # noqa: PLC0415
    from lfviz.errors import Refusal  # noqa: PLC0415
    from s34_mirrors import worlds as WD  # noqa: PLC0415
    p, _ = VZ.SCHEMA.resolve("curved", {"d_mm": 175.0, "tilt": 10.0})
    nb, what, _change = WD.StripSimulation.estimate_bytes(p)
    n = len(WD._layout(B.build(p), p, WD.ESTIMATE_SEED)[2])
    assert 30 <= n <= B.MAX_POSITIONS and nb == B.memory_estimate(n) and str(n) in str(what)
    with pytest.raises(Refusal) as e:
        limits.check_estimate(VZ.Simulation, p, budget=int(1.2 * limits.GIB))  # a 4 GB server's live point
    assert str(n) in str(e.value)
    limits.check_estimate(VZ.Simulation, p, budget=int(1.8 * limits.GIB))  # the owner's 6 GB server: it fits
    far, _ = VZ.SCHEMA.resolve("curved", {"d_mm": 130.0, "tilt": 10.0})

    def traced(*_a, **_k):
        raise AssertionError("traced: the set-up was not refused before its strip")
    mp = pytest.MonkeyPatch()
    mp.setattr(B, "trace_strip", traced)
    try:
        with pytest.raises(Refusal) as e:
            VZ.Simulation(far, 1, lambda m, b=None: None)
    finally:
        mp.undo()
    assert "more than the bench computes at once" in str(e.value)


def test_the_refusals():
    from lfviz.errors import Refusal  # noqa: PLC0415
    p, _ = VZ.SCHEMA.resolve("disc", {"mirror": "concave"})
    with pytest.raises(Refusal):
        VZ.Simulation.check_params(p)
    for over in ({"iris_mm": 30.0}, {"d_mm": 30.0}):
        with pytest.raises(B.BenchError):
            B.build({"mirror": "concave", "d_mm": 300.0, **over})


@pytest.mark.parametrize("tilt,dark", [(0.0, True), (10.0, False)])
def test_a_strip_run_straight_and_turned(monkeypatch, tilt, dark):
    """The mirror bench's own run, cheaply (2 rays per picture pixel; review AB4-S34 F-3): straight, no light reaches
    the 60 mm card at any position — the strip is dark, every image black, the image readouts empty with the reason, and
    every drawn ray ends at the card's back at every position (``_fan``'s stops); turned by 10° the light lands."""
    monkeypatch.setattr(B, "RAYS", {"atlas": (1, 2), "coarse": (1, 2)})
    p, _ = VZ.SCHEMA.resolve("curved", {"d_mm": 300.0, "tilt": tilt})
    msgs = []
    sim = VZ.Simulation(p, 1, lambda m, b=None: msgs.append((m, b)))
    h, blobs = sim.header()
    sim.after_header()
    assert sim.dark is dark and h["bench"]["dark"] is dark
    st = blobs["stop"]
    drawn = np.isfinite(blobs["rays"][:, 0, 0])
    assert st.shape == (len(blobs["rays"]), len(sim.positions), 2)
    f, _ = sim.frame()
    if dark:
        assert all(float(np.max(b["img"])) == 0.0 for m, b in msgs if m.get("type") == "plane")
        assert np.isfinite(st[drawn, :, 0]).all()  # the card's back stops every drawn ray at every position
        for key in ("s_best", "s_t", "m_img"):
            assert f["meas"][key] is None and "no light reaches the card" in str(f["meas_note"][key])
        ids = {m["id"] for m, _b in msgs if m.get("type") == "check"}
        assert "best_focus" not in ids and "airy" not in ids  # no image on any card to compare or resolve
    else:
        assert f["meas"]["s_t"] is not None and np.isnan(st[drawn, -1, 0]).all()


# --- the README's numbers (review AB4-S34 F-5: every number the README prints pinned) -------------------------------
def test_readme_numbers_of_the_bench():
    """«Concave and convex» turned by 10°, the picture at 300 mm: the sharpest place 149.82 mm, along 146.46 mm, across
    153.38 mm (the scan refined at 0.02 mm, the screens' seed 1), Coddington's near-axis 146.61 and 153.50 mm; the
    virtual images −75.0 mm (convex, 300 mm) and −150 mm (concave, 60 mm) by the formula and by the rays; the silver's
    image 5.0 mm beyond the front face's (4 mm glass, d 100 mm, 10°); the focus of an infinitely far picture 99.46 mm
    (the lab's reference) against R/2 = 100.00 mm; the gold mirror's 40.8 % / 95.9 % at 450 / 650 nm (normal); the ray
    counts of the strips."""
    b = B.build({"mirror": "concave", "d_mm": 300.0, "tilt": 10.0})
    n = B.near_pole_image(b)
    best = B.smallest_blur(b, n, seed=1)
    for v, s in ((best["s_best"], "149.82"), (best["s_by"], "146.46"), (best["s_bx"], "153.38"),
                 (n["s_t"], "146.61"), (n["s_s"], "153.50")):
        assert _printed(v, ".2f") == s and _in_readmes(s), (v, s)
    for mirror, d, s in (("convex", 300.0, "−75.0 mm"), ("concave", 60.0, "−150 mm")):
        bb = B.build({"mirror": mirror, "d_mm": d, "tilt": 0.0})
        f = B.school_laws(bb)["s_formula"]
        assert B.near_pole_image(bb)["s_t"] == pytest.approx(f, rel=1e-7)
        assert _printed(f, ".1f" if "." in s else ".0f", " mm") == s and _in_readmes(s.replace(" mm", ""))
    sv = B.build({"mirror": "silvered", "d_mm": 100.0, "tilt": 10.0, "t_mm": 4.0})
    gap = B.near_pole_image(sv, which="front")["s_t"] - B.near_pole_image(sv)["s_t"]
    assert _printed(gap, ".1f") == "5.0" and "5.0 mm (4 mm glass" in README["en"]
    assert re.search(r"5,0 \S+ \S+ \(\S+ 4 ", README["ru"])  # «5,0 mm farther (glass 4 mm» in Russian
    ref = VZ.Simulation.lab_reference("focal", {}, {}, "f_far")
    assert _printed(ref["value"], ".2f") == "99.46" and _in_readmes("99.46") and _in_readmes("100.00")
    au = [K.reflectance(K.GOLD, lam)[2] for lam in (450.0, 650.0)]
    assert [_printed(100 * x, ".1f", " %") for x in au] == ["40.8 %", "95.9 %"]
    assert _in_readmes("40.8 %") and _in_readmes("95.9 %")
    atlas, coarse = (int(np.prod(B.RAYS[q])) for q in ("atlas", "coarse"))
    assert (atlas, coarse) == (1152, 512) and f"{atlas} rays per picture" in README["en"]
    assert re.search(rf"{atlas} \S+ \S+ \S+ \S+", README["ru"]) and re.search(rf", {coarse} \S+ \S+", README["ru"])
    assert f"{coarse} on the plane" in README["en"]


def test_readme_numbers_of_the_plate():
    """Part 2 (review AB4-S34 F-5, F-7): over the six set-ups (2, 4, 6 mm × 15°, 30°) the brighter image's no-parallax
    place read from the plate's middle spans 99.2–99.9 mm (not one value), and the fainter image's 103.1–109.8 mm from
    the front face; the lab's two references are these two paths (M20)."""
    mid, back = [], []
    for t in (2.0, 4.0, 6.0):
        for th in (15.0, 30.0):
            mid.append(C.no_parallax(t, 100.0, th, "front") - t / 2)
            back.append(C.no_parallax(t, 100.0, th, "back"))
    assert _printed(min(mid), ".1f") == "99.2" and _printed(max(mid), ".1f") == "99.9" and _in_readmes("99.2–99.9")
    assert _printed(min(back), ".1f") == "103.1" and _printed(max(back), ".1f") == "109.8"
    assert _in_readmes("103.1") and _in_readmes("109.8")
    fr = VZ.Simulation.lab_reference("plate", {}, {}, "b0_front")["value"]
    bk = VZ.Simulation.lab_reference("plate", {}, {}, "b0_back")["value"]
    assert fr == pytest.approx(C.no_parallax(4.0, 100.0, 15.0, "front"), abs=1e-9)
    assert bk == pytest.approx(C.no_parallax(4.0, 100.0, 15.0, "back"), abs=1e-9)
    assert fr == pytest.approx(101.48, abs=0.01) and bk == pytest.approx(106.52, abs=0.01)  # the review's own values


def test_the_widest_gap():
    """Part 1b's law (review AB4-S34 F-17: the step's own law, as the other steps have): the angle of the widest gap by
    the engine's rays against the closed form's maximum of 2t·tan θ_t·cos α (Snell's θ_t at 560 nm), 49.0° as printed,
    the same for every thickness."""
    from s34_mirrors import lab as LB  # noqa: PLC0415
    n = float(K.GLASS.n(560.0))

    def closed(a):
        th = math.radians(a)
        return 2 * math.tan(math.asin(math.sin(th) / n)) * math.cos(th)
    lo, hi = 30.0, 70.0
    for _ in range(200):  # a golden-section search on the closed form (independent of the traced one)
        m1, m2 = lo + 0.382 * (hi - lo), lo + 0.618 * (hi - lo)
        lo, hi = (lo, m2) if closed(m1) > closed(m2) else (m1, hi)
    a_max = 0.5 * (lo + hi)
    ref = VZ.Simulation.lab_reference("double", {}, {}, "a_widest")
    assert ref["value"] == pytest.approx(a_max, abs=1e-3) and _printed(ref["value"], ".1f") == "49.0"
    assert _in_readmes("49.0°")
    for t in (2.0, 6.0):
        a, gap = LB.widest_gap(t)
        assert a == pytest.approx(a_max, abs=1e-3) and gap == pytest.approx(t * closed(a_max), rel=1e-9)


def test_the_flash_s_numbers():
    """Review AB4-S34 F-5 (M14): the Watch captions' numbers (``viz.FLASH``) are the run's, computed without a build:
    the front face's luminous share, the rays' distance and the delay."""
    g = D.trace("silvered", 45.0, 4.0)["groups"]
    assert round(100 * g["front"]["share"], 1) == VZ.FLASH["front_pct"]
    assert round(g["main"]["offset"] - g["front"]["offset"], 2) == VZ.FLASH["sep_mm"]
    assert round(VZ.flash_delay_ps(), 0) == VZ.FLASH["delay_ps"]


def test_the_strip_s_resolution_ladder():
    """Review AB4-S34 F-5 (M25): a plane's pixels by S36's rule — a sharp image (blur below 1/120 of the window): 128²,
    below 1/40 at 96², else 64² — when its sampling error allows."""
    Ey = np.ones((B.BASE, B.BASE))
    hy = np.zeros((B.BASE, B.BASE))
    w = B.WINDOWS["card"]
    assert [B.choose_resolution(Ey, hy, r, w)[0] for r in (w / 200, w / 60, w / 10)] == [128, 96, 64]


# --- the ways of the bench (README §1) -------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built():
    """The build's index and the keys this code expects (a key missing from the build fails the test)."""
    if not ATLAS_DIR:
        return None
    spec = importlib.util.spec_from_file_location("sitelib_s34", HERE.parents[2] / "site" / "sitelib.py")
    sl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sl)
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    want = sl.expected(sl.planned_world(V))
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


_MAN = {}


def _manifest(built, aid):
    if aid not in _MAN:
        mf = Path(ATLAS_DIR) / V / built["atlases"][aid]["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        _MAN[aid] = (mf, man, pool)
    return _MAN[aid]


def _index(spec, vals):
    i = 0
    for c in spec["controls"]:
        key = c.get("param", c.get("id"))
        i = i * len(c["values"]) + c["values"].index(vals[key])
    return i


def _point(built, aid, values):
    """The messages [(meta, blobs)] of a point: the built atlas's, or computed now (cheap atlases only)."""
    spec = SPECS[aid]
    vals = {**A.defaults(spec), **values}
    if built is not None:
        mf, man, pool = _manifest(built, aid)
        p = man["points"][_index(spec, vals)]
        if not p or not p[0]:
            return None
        return list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool))
    if aid in COSTLY:
        pytest.skip(f"{aid}: minutes of CPU a point ({NO_ATLAS})")
    msgs, _oc = A.run_point(V, spec, vals)
    return msgs


def _frames(msgs):
    return [m for m, _b in msgs if m.get("type") == "frame"]


def _reading(x, division):
    return division * round(x / division)


def test_ways_of_the_angle(built):
    """Part 1a and Explore «Law of reflection»: read by the ray's middle the scale gives β = α for a metal (the
    reading's whole degrees); by its edge nearer the normal 0.57° less (asin(1/100)); from the mirror's face 90° − α;
    the back-silvered mirror's brighter ray reads 1.6° more than its direction at 40° (it leaves 2.85 mm beside the
    centre); the light shares the README prints at 40°."""
    al = _frames(_point(built, "disc", {"kind": "al", "alpha": 40.0}))[-1]["meas"]
    assert _reading(al["refl"], 1) == 40 and _reading(al["refl_face"], 1) == 50
    assert al["refl"] - al["refl_edge"] == pytest.approx(math.degrees(math.asin(1.0 / D.RHO)), abs=1e-4)
    assert _printed(al["P_main"], ".1f") == "90.9" and _in_readmes("90.9 %")
    sv = _frames(_point(built, "disc", {"kind": "silvered", "alpha": 40.0}))[-1]["meas"]
    assert _printed(sv["refl"] - sv["refl_dir"], ".1f") == "1.6" and _in_readmes("1.6°")
    assert _printed(sv["P_main"], ".1f") == "83.0" and _printed(sv["P_faint"], ".1f") == "4.9"
    assert _printed(sv["sep"], ".2f") == "2.85" and _in_readmes("2.85")
    assert _in_readmes("83.0 %") and _in_readmes("4.9 %")  # «%» is the same in both languages
    au = _frames(_point(built, "disc", {"kind": "gold", "alpha": 40.0}))[-1]["meas"]
    assert _printed(au["P_main"], ".1f") == "81.9" and _in_readmes("81.9 %")
    # part 1a's own atlas reads the same as the Explore screen at every angle
    sweep = {f["meas"]["alpha_in"]: f["meas"] for f in _frames(_point(built, "lab.angle", {"kind": "silvered"}))}
    assert sweep[40.0]["refl"] == sv["refl"] and sorted(sweep) == D_SWEEP


def test_ways_of_the_two_rays(built):
    """Part 1b: the two rays' distance grows in proportion to the glass (2.96 mm at 45° for 4 mm; three times as much
    for 6 mm as for 2 mm) and the fainter ray outshines the brighter one at grazing incidence (80°: 39.2 % against
    35.6 %); the ruler reads the distance to half a millimetre."""
    fr = {t: {f["meas"]["alpha_in"]: f["meas"] for f in _frames(_point(built, "lab.double", {"t_mm": t}))}
          for t in (2.0, 4.0, 6.0)}
    assert sorted(fr[4.0]) == D_SWEEP
    assert _printed(fr[4.0][40.0]["sep"], ".2f") == _printed(D.trace("silvered", 40.0)["groups"]["main"]["offset"]
                                                              - D.trace("silvered", 40.0)["groups"]["front"]["offset"],
                                                              ".2f")
    assert fr[6.0][45.0 if 45.0 in fr[6.0] else 50.0]["sep"] == pytest.approx(
        3 * fr[2.0][45.0 if 45.0 in fr[2.0] else 50.0]["sep"], rel=1e-5)  # the frames' 6 digits
    assert _printed(fr[4.0][80.0]["P_faint"], ".1f") == "39.2" and _printed(fr[4.0][80.0]["P_main"], ".1f") == "35.6"
    assert _in_readmes("39.2 %") and _in_readmes("35.6 %")


def test_ways_of_the_plate(built):
    """Part 2: the brighter image's parallax vanishes with the second candle behind the front face by the candle's
    distance plus the plate's apparent shift (b0 printed by the README for 2 mm at 15° and 6 mm at 30°; the range
    from the plate's middle over the six set-ups: ``test_readme_numbers_of_the_plate``); the computed parallax crosses
    zero there along the axis."""
    want = {(2.0, 15.0): "100.7", (6.0, 30.0): "102.7"}
    for (t, th), s in want.items():
        b0 = C.no_parallax(t, 100.0, th, "front")
        assert _printed(b0, ".1f") == s and _in_readmes(s)
        m = _point(built, "lab.plate", {"t_mm": t, "view_deg": th})
        fr = _frames(m)
        p = np.array([f["meas"]["par_front"] for f in fr])
        b = np.array([f["meas"]["b"] for f in fr])
        k = int(np.flatnonzero(np.diff(np.sign(p)))[0])
        cross = b[k] - p[k] * (b[k + 1] - b[k]) / (p[k + 1] - p[k])
        assert cross == pytest.approx(b0, abs=0.02)


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
def test_built_ways_of_the_focal_length(built):
    """Part 3 on the built atlas: with the mirror straight the sharpest image of the picture 3 m away lies 0.51 mm
    nearer than the near-axis rays' focus; the iris brings it within 0.13 mm; the mirror turned by 10° makes the spot
    narrowest along and across 3.3 mm apart."""
    def best(vals):
        f = _frames(_point(built, "lab.focal", vals))[-1]["meas"]
        return f
    full = best({"d_mm": 3000.0, "iris_mm": 0.0, "tilt": 0.0})
    iris = best({"d_mm": 3000.0, "iris_mm": 12.7, "tilt": 0.0})
    turn = best({"d_mm": 3000.0, "iris_mm": 0.0, "tilt": 10.0})
    assert _printed(full["s_t"] - full["s_best"], ".2f") == "0.51" and _in_readmes("0.51")
    assert _printed(iris["s_t"] - iris["s_best"], ".2f") == "0.13" and _in_readmes("0.13")
    assert _printed(turn["s_bx"] - turn["s_by"], ".1f") == "3.3" and _in_readmes("3.3")


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
def test_built_ways_of_the_plane_mirror(built):
    """Explore «Plane mirror»: no real image anywhere (no sharpest image), the near-axis image d behind
    the mirror (the aluminium) and the back-silvered mirror's two images: the front face's at d, the silver's beyond,
    0.45 / 0.90 / 1.35 mm apart across for 2 / 4 / 6 mm at 10°."""
    seps = []
    for pid in ("s2", "s4", "s6"):
        f = _frames(_point(built, "plane", {"plane": pid, "d_mm": 100.0}))[-1]
        assert f["meas"]["s_best"] is None and f["meas"]["s_front"] == pytest.approx(-100.0, abs=1e-6)
        seps.append(f["meas"]["sep2"])
    assert [_printed(s, ".2f") for s in seps] == ["0.45", "0.90", "1.35"]
    assert _in_readmes("0.45") and _in_readmes("0.90") and _in_readmes("1.35")
    al = _frames(_point(built, "plane", {"plane": "al", "d_mm": 100.0}))[-1]["meas"]
    assert al["s_t"] == pytest.approx(-100.0, abs=1e-6)


_BASE = {}


def _header(built, aid, msgs) -> dict:
    """A built point's full header: its delta merged with the atlas's base header (``headless.merge_header``)."""
    mf, man, pool = _manifest(built, aid)
    if aid not in _BASE:
        bm = headless.read_stream(gzip.decompress((mf.parent / man["base"]["file"]).read_bytes()), pool=pool)
        _BASE[aid] = next((m, b) for m, b in bm if m.get("type") == "header")
    return headless.merge_header(_BASE[aid], next((m, b) for m, b in msgs if m.get("type") == "header"))[0]


ATLAS_ROWS = ("disc", "plane", "curved", "lab.angle", "lab.double", "lab.plate", "lab.focal")  # README §5's order


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
def test_built_left_out_and_sizes(built):
    """Review AB4-S34 F-5: README §5 as built — the positions left out over the strips' atlases (a card that would see
    the picture directly; straight, at or beyond the lightbox), every atlas's points, gzip size and largest point, and
    the world's total, in both languages; «Concave and convex»'s straight points dark (F-3): every image black and the
    image readouts empty with the reason at every position."""
    left = {"direct": 0, "lightbox": 0}
    for aid in ("plane", "curved", "lab.focal"):
        mf, man, _pool = _manifest(built, aid)
        for i, p in enumerate(man["points"]):
            msgs = list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=_pool))
            h = _header(built, aid, msgs)
            for k in left:
                left[k] += int(h["bench"]["left"].get(k, 0))
            if aid == "curved" and h["bench"]["tilt"] == 0.0:
                assert h["bench"]["dark"] is True, (aid, i)
                assert all(float(np.max(b["img"])) == 0.0 for m, b in msgs if m.get("type") == "plane")
                for f in _frames(msgs):
                    for key in ("s_best", "s_t", "s_s", "m_img"):
                        assert f["meas"][key] is None and key in (f.get("meas_note") or {}), (i, key)
            elif aid == "curved":
                assert h["bench"]["dark"] is False
    flat = {k: " ".join(v.split()) for k, v in README.items()}  # the README's lines joined
    assert f"{left['direct']} where a card would see the picture directly" in flat["en"]
    assert f"{left['lightbox']} at or beyond the picture's lightbox" in flat["en"]
    assert re.search(rf": {left['direct']}, \S+", flat["ru"]) and re.search(rf"\S+ {left['lightbox']} \S", flat["ru"])
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    by = {a["id"]: a for a in idx["atlases"]}
    total = sum(a["bytes_gz"] for a in idx["atlases"]) + sum(r["bytes_gz"] for r in idx["recordings"])
    said = re.search(r"([\d.]+) MB in all", README["en"]).group(1)
    assert abs(total / 1e6 - float(said)) <= 0.01 * total / 1e6 + 0.005 and re.search(said.replace(".", ",") + r" \S+", README["ru"])
    for aid in ATLAS_ROWS:
        mf, man, _pool = _manifest(built, aid)
        kb, big = by[aid]["bytes_gz"] / 1000, max(p[1] for p in man["points"]) / 1000
        pts = str(len(man["points"])) if not aid.startswith("lab.") or aid in ("lab.plate", "lab.focal") else "3 × 9"
        # a size is right to 1 % and a unit of its last digit: a header's text or another processor moves some bytes
        en = re.findall(rf"\| {re.escape(pts)}(?: \S+)? \| (\d+) kB \| ([\d.]+) kB \|", README["en"])
        ru = re.findall(rf"\| {re.escape(pts)} \S* ?\| (\d+) \S+ \| ([\d,]+) \S+ \|", README["ru"])
        right = [q for q in en if abs(float(q[0]) - kb) <= 1 + 0.01 * kb and abs(float(q[1]) - big) <= 0.1 + 0.01 * big]
        assert right, (aid, kb, big, en)
        assert any((a, b.replace(",", ".")) in right for a, b in ru), (aid, ru)


def _read(path: Path):
    data = gzip.decompress(path.read_bytes())
    return [m for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
@pytest.mark.parametrize("aid", ["disc", "plane", "curved", "lab.angle", "lab.double", "lab.plate", "lab.focal"])
def test_built_atlases_end_with_every_check(built, aid):
    mf, man, _pool = _manifest(built, aid)
    n_ok = 0
    for i, p in enumerate(man["points"]):
        if not p or not p[0]:
            continue
        msgs = [protocol.peek_meta(m) for m in _read(mf.parent / p[0])]
        last = {}
        for m in msgs:
            if m.get("type") == "check":
                last[m["id"]] = m
        for cid, c in last.items():
            if c.get("info"):
                continue
            ok = c["ok"] if "ok" in c else (c.get("rel") is None or abs(c["rel"]) <= c["tol"])
            assert ok, (aid, i, cid, c.get("value"), c.get("ref"))
        n_ok += 1
    assert n_ok == len(man["points"])


@pytest.mark.skipif(not ATLAS_DIR, reason=NO_ATLAS)
def test_built_recording_captions(built):
    """The flash's captions: the front face's share and the silver ray's offset and delay are the recording's."""
    msgs = [protocol.peek_meta(m) for m in _read(Path(ATLAS_DIR) / V / built["recordings"]["flash"]["file"])]
    trees = [m for m in msgs if m.get("type") == "tree"]
    g = trees[0]["groups"]
    cap = VZ.FLASH
    assert round(100 * g["front"]["share"], 1) == cap["front_pct"]
    assert round(g["main"]["offset"] - g["front"]["offset"], 2) == cap["sep_mm"]
    assert round(VZ.flash_delay_ps(), 0) == cap["delay_ps"]
