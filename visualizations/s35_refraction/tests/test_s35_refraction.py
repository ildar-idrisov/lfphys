# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35's benches (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part A; RULES.md §10): the traced light
against closed forms (Snell, Fresnel, the plate's shift, the images in water, the fibre), the readings of the scale
against the geometry of a light that misses the centre, every way of the four lab parts with its computed outcome, the
bent fibre's limits beside the measured points, the worlds' messages (beyond the critical angle no refracted ray and
never a 0 on the scale), the drawn rays, the captions' and the READMEs' numbers (EN and RU).

The tests named «built» read the atlases and the recordings of a private build (``site/record.py --world
s35_refraction``) named by ``LFVIZ_S35_ATLAS=<its folder>``: every point's checks, the lab's readings as the build
gives them, its sizes, its recordings' captions."""

import gzip
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "site"))
import atlas as A  # noqa: E402

from lfphys.core.optics import interfaces as IF  # noqa: E402
from lfphys.core.optics import rays as R  # noqa: E402
from lfphys.i18n import english  # noqa: E402
from lfviz import expr, headless, optical_disc, protocol, registry  # noqa: E402
from lfviz.errors import Refusal  # noqa: E402
from s35_refraction import lab as LB  # noqa: E402
from s35_refraction import viz as VZ  # noqa: E402
from s35_refraction import worlds as WD  # noqa: E402
from s35_refraction.engine import bar as B  # noqa: E402
from s35_refraction.engine import disc as D  # noqa: E402
from s35_refraction.engine import fibre as F  # noqa: E402
from s35_refraction.engine import glass as G  # noqa: E402
from s35_refraction.engine import kit as K  # noqa: E402
from s35_refraction.engine import water as W  # noqa: E402

V = "s35_refraction"
ATLAS_DIR = os.environ.get("LFVIZ_S35_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
NO_ATLAS = "LFVIZ_S35_ATLAS=<recordings folder of a private build>"
README = {lang: " ".join((HERE.parents[1] / f).read_text(encoding="utf-8").split())
          for lang, f in (("en", "README.md"), ("ru", "README.ru.md"))}
TENS = [10.0 * k for k in range(1, 9)]


def sind(x):
    return np.sin(np.radians(x))


def _in_readmes(s):
    """A number's English form in README.md and the Russian one (the decimal comma) in README.ru.md."""
    return s in README["en"] and s.replace(".", ",") in README["ru"]


def _run(preset, **over):
    """A world: (sim, header, [(message, blobs)])."""
    p, errs = VZ.SCHEMA.resolve(preset, over)
    assert not errs, errs
    msgs = []
    sim = VZ.Simulation(p, 1, lambda m, b=None: msgs.append((m, b or {})))
    h, _b = sim.header()
    sim.after_header()
    return sim, h, msgs


def _checks(msgs):
    return {m["id"]: m for m, _b in msgs if m["type"] == "check"}


def _ok(c):
    return c.get("info") or (c["ok"] if "ok" in c else abs(c["rel"]) <= c["tol"])


def _rows(sim):
    out = []
    for x in sim.axis_values():
        sim.advance(x)
        out.append(sim.frame()[0])
    return out


# --- the shared scale and the kit --------------------------------------------------------------------------------------
def test_the_scale_s_helper():
    """The one ray's reading and the many rays' agree; a ray that misses the centre by d is read asin(d/ρ) beyond its
    direction; the sides; S34 and S35 read with the same function."""
    rng = np.random.default_rng(5)
    a = np.radians(rng.uniform(-80, 80, 200))
    U = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    P = np.stack([rng.uniform(-9, 9, 200), 0 * a, rng.uniform(-9, 9, 200)], 1)
    for side in (1.0, -1.0):
        V3 = U * np.array([1.0, 1.0, side])
        one = [optical_disc.rim_angle(p, u, 60.0, side) for p, u in zip(P, V3)]
        assert np.abs(optical_disc.rim_angles(P, V3, 60.0, side) - one).max() < 1e-12
    for d in (0.0, 1.0, 5.0):
        got = optical_disc.rim_angle((d * math.cos(0.5), 0, -d * math.sin(0.5)), (math.sin(0.5), 0, math.cos(0.5)), 60.0,
                                     1.0)
        assert got == pytest.approx(math.degrees(0.5 + math.asin(d / 60.0)), abs=1e-12)
    from s34_mirrors.engine import disc as S34  # noqa: PLC0415
    q, u = (0.7, 0.0, 0.0), (math.sin(0.4), 0.0, -math.cos(0.4))
    assert S34.rim_angle(q, u) == optical_disc.rim_angle(q, u, S34.RHO)


def test_the_media_and_their_critical_angles():
    """The design's table §S35.6: 435.8, 587.6, 635 and 656.3 nm against the air."""
    table = {"water": (48.258, 48.605, 48.671, 48.697), "acrylic": (41.705, 42.067, 42.129, 42.153),
             "crown": (40.921, 41.245, 41.304, 41.327)}
    for m, want in table.items():
        got = [math.degrees(math.asin(1 / K.MEDIA[m].n(x))) for x in (435.8, 587.6, 635.0, 656.3)]
        assert got == pytest.approx(want, abs=6e-4), m
    assert K.BLOCKS["exam"].critical(635.0) == pytest.approx(42.129, abs=5e-4)


def test_the_lamp_s_light_and_the_drawn_colours():
    li = K.LIGHTS["lamp"]
    assert li.weights().sum() == pytest.approx(1.0) and li.seen().sum() == pytest.approx(1.0)
    assert int(np.argmax(li.seen())) in (4, 5)  # the eye's light: 560–590 nm
    rgb = np.array(K.shown_rgb(li))
    assert np.allclose(rgb.sum(0), 1.0) and rgb[0].argmax() == 2 and rgb[2].argmax() == 0  # white together; blue, red
    y, e = D.bundle(li)
    assert len(y) == 100 and np.abs(y).max() < 1.0 and np.abs(e).max() < 0.5
    assert abs(y.mean()) < 1e-12 and abs(e.mean()) < 1e-12
    assert list(K.share_code([1.0, 1e-3, 0.1, 0.0])) == [255, 0, 170, 0]


# --- the disc ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("block", ["acrylic", "crown", "exam"])
def test_the_disc_against_closed_forms(block):
    """A parallel light aimed at the centre: its middle is read at Snell's angle; the share that goes through is
    Fresnel's of the flat face times the round one's at normal incidence (each ray of the width a little off it) times
    what the glass's own absorption leaves over the radius, for each polarisation; the reflected light at the angle of
    incidence."""
    b = K.BLOCKS[block]
    n, tau = b.n(K.LASER), math.exp(-4e6 * math.pi * K.MEDIA[b.medium].kappa(K.LASER) / K.LASER * b.radius)
    assert (tau == 1.0) == (block != "crown") and (block != "crown" or 0.987 < tau < 0.989)
    r = D.measure(block, "into", "laser", [0.0, *TENS])
    R0 = ((n - 1) / (n + 1)) ** 2
    for i, a in enumerate(r["alphas"]):
        assert r["refr"]["mid"][i] == pytest.approx(math.degrees(math.asin(sind(a) / n)), abs=2e-3)
        Rs, Rp = (IF.fresnel(1.0, n, math.radians(a), p)[2] for p in ("s", "p"))
        assert r["refl"]["s"][i] == pytest.approx(Rs, rel=1e-9) and r["refl"]["p"][i] == pytest.approx(Rp, rel=1e-9)
        assert r["refl"]["share"][i] == pytest.approx(0.5 * (Rs + Rp), rel=1e-9)
        assert r["refl"]["mid"][i] == pytest.approx(a, abs=1e-9)
        assert r["refr"]["share"][i] == pytest.approx((1 - 0.5 * (Rs + Rp)) * (1 - R0) * tau, rel=1e-4)
    assert r["balance"] < 1e-12


def test_fresnel_s_numbers_of_the_design():
    """§S35.6: 3.9 % at 0°, 4.9 % at 45°, 8.8 % at 60°, 25 % at 75°, 39 % at 80°; at 60° 17.3 % (s), 0.2 % (p)."""
    r = D.measure("acrylic", "into", "laser", [0.0, 45.0, 60.0, 75.0, 80.0], draw=False)
    R = 100 * r["refl"]["share"]
    assert [round(R[0], 1), round(R[1], 1), round(R[2], 1), round(R[3]), round(R[4])] == [3.9, 4.9, 8.8, 25, 39]
    assert round(100 * r["refl"]["s"][2], 1) == 17.3 and round(100 * r["refl"]["p"][2], 1) == 0.2


def test_beyond_the_critical_angle_there_is_no_refracted_ray():
    """Every bench that goes out of a block: past the light's last ray the share is a true 0, the scale has nothing (None
    with the reason, never 0), the reflected light carries all; the axis and the two meters give a number at every
    position. The three agree: a meter that shows 0.0 % means nothing on the scale and nothing drawn."""
    for block, light in (("acrylic", "lamp"), ("exam", "laser")):
        sim, _h, msgs = _run("critical", block=block, light=light)
        dark = [f for f in _rows(sim) if f["meas"]["P_pass"] == 0.0]
        assert len(dark) > 20 and all(_ok(c) for c in _checks(msgs).values())
        for f in _rows(sim):
            m = f["meas"]
            assert all(isinstance(m[k], float) for k in ("alpha", "refl", "P_pass", "P_refl")), m
            gone = m["P_pass"] < 0.05
            assert not gone or round(m["P_pass"], 1) in (0.0, 0.1)
            for k in ("refr", "refr_near", "refr_far", "ratio"):
                assert (m[k] is None) == (gone or (k == "ratio" and m["alpha"] == 0)), (k, m)
                if gone:
                    assert english(f["meas_note"][k]) == "no refracted ray"
        both = K.BLOCKS[block].critical(K.LASER)
        assert min(abs(f["meas"]["alpha"]) for f in dark) > both
        assert dark[0]["meas"]["P_refl"] > 90.0
    # «into» the block there is always one
    sim, _h, _m = _run("disc", light="laser")
    assert all(f["meas"]["refr"] is not None and f["meas"]["P_pass"] > 0 for f in _rows(sim))


def test_what_the_round_face_sends_back():
    """Beyond the critical angle a faint light still leaves through the flat face, on the other side of the normal: at most
    0.8 % for the acrylic, 2.9 % for the cell with its walls. The refracted light's reading does not count it, the drawer
    says how much it is (this run's own number), and it is drawn."""
    for block, light, most in (("acrylic", "lamp", 0.8), ("acrylic", "laser", 0.4), ("exam", "laser", 0.6),
                               ("water", "laser", 2.9)):
        sim, h, msgs = _run("critical", block=block, light=light)
        text = " ".join(english(a) for a in h["approximations"])
        assert f"at most {most} % here" in text, (block, light, text)
        assert 100 * D.sent_back(sim.res) == pytest.approx(most, abs=0.05)
        b = next(b for m, b in msgs if m["type"] == "light")
        k = next(i for i, f in enumerate(_rows(sim)) if f["meas"]["alpha"] > 0 and f["meas"]["P_pass"] < 0.05)
        xz = b["xz"].reshape(-1, 4)[b["first"][k]:b["first"][k + 1]] * h["bench"]["unit"]
        out = xz[xz[:, 3] < -3.0]
        assert len(out) and (out[:, 2] < 0).all(), (block, light)  # the light goes towards +x
    _s, h, _m = _run("disc")
    assert "sent back" not in " ".join(english(a) for a in h["approximations"])
    _s, h, _m = _run("turntable")
    assert "at most 0.8 % here" in " ".join(english(a) for a in h["approximations"])


def test_every_drawn_way_says_what_its_light_is():
    """The run tells the view of every drawn way whether it is the refracted light, the reflected one or what the round
    face sent back (the view names that one): at every position of every block out of it, the refracted ways end inside the
    scale's refracted stretch and the reflected ones (of a solid block) inside theirs, both by the rays' own ends on the
    scale, and what was sent back and leaves through the flat face lies on the other side of the normal — just before the
    critical angle too."""
    for block, light, span in (("acrylic", "lamp", "explore"), ("crown", "laser", "explore"), ("water", "lamp", "explore"),
                               ("acrylic", "laser", "lab3"), ("exam", "lamp", "lab3"), ("exam", "slit", "lab1")):
        sim, h, msgs = _run("disc", block=block, light=light, way="out", span=span)
        b = next(b for m, b in msgs if m["type"] == "light")
        xz, kind, near = b["xz"].reshape(-1, 4) * h["bench"]["unit"], b["kinds"][b["way"]], 0
        assert set(kind) == {0, D.REFRACTED, D.REFLECTED, D.SENT_BACK}, (block, light)
        # by the drawn ways, also where a point keeps only a part of the positions computed (Lab 1, the round side)
        assert (len(sim.keep) < len(sim.res["alphas"])) == (span == "lab1") and b["way"].max() < len(b["kinds"])
        for k, f in enumerate(_rows(sim)):
            s, m = slice(b["first"][k], b["first"][k + 1]), f["meas"]
            x, z, q = xz[s][:, 2], xz[s][:, 3], kind[s]
            on = np.abs(np.hypot(x, z) - h["bench"]["rho"]) < 0.05
            assert on[q > 0].all() and (q == D.REFRACTED).any() == (m["refr"] is not None), (block, light, m["alpha"])
            if m["refr"] is not None:
                a = np.degrees(np.arctan2(x, -z))[q == D.REFRACTED]
                assert min(m["refr_near"], m["refr_far"]) - 0.01 < a.min(), (block, light, m["alpha"])
                assert a.max() < max(m["refr_near"], m["refr_far"]) + 0.01, (block, light, m["alpha"])
                near += abs(m["refr"]) > 70.0
            if not K.BLOCKS[block].wall:
                assert np.abs(np.degrees(np.arctan2(x, z))[q == D.REFLECTED] - m["refl"]).max() < 1.6
            through = (q == D.SENT_BACK) & (z < -1.0)
            if m["alpha"] and through.any():
                assert (np.sign(x[through]) == -np.sign(m["alpha"])).all() or abs(m["alpha"]) < 10.0, (block, m["alpha"])
        assert near > 3 or span == "lab1"  # the positions just before the critical angle were among them
    sim, h, _m = _run("turntable")
    sim.advance(32.0 + 0.5 * (41.5 - 20.0))  # near the caption about the critical angle
    f, b = sim.frame()
    q = b["kinds"][b["way"]]
    assert f["alpha"] == pytest.approx(41.5) and {D.REFRACTED, D.REFLECTED} <= set(q)


def test_the_light_beside_the_two_rays():
    """What goes neither with the refracted nor with the reflected light: 1–11 % at every position of every block both ways
    (the round face sends it back), and the drawer says this run's own largest. The light that the cell's wall reflects to
    and fro belongs to the reflected light: beyond the critical angle the water cell sends back as much of it at 82° as at
    50° (counted by one reflection only it would be 73 % at 82°)."""
    for block in K.BLOCKS:
        for way in ("into", "out"):
            sim, h, _msgs = _run("disc", block=block, way=way, light="laser")
            rest = 1.0 - sim.res["refr"]["share"] - sim.res["refl"]["share"]
            assert 0.01 < rest.min() and rest.max() < 0.11, (block, way, rest.min(), rest.max())
            text = " ".join(english(a) for a in h["approximations"])
            assert f"up to about {100 * rest.max():.0f} % of the light here" in text, (block, way, text)
    for block in K.BLOCKS:  # no part of the light runs along the cell's wall and out at its end: the edges stay together
        r = D.measure(block, "into", "lamp", D.grid(block, "lamp", "into"), draw=False)
        assert (r["refr"]["hi"] - r["refr"]["lo"]).max() < 500.0 / K.BLOCKS[block].rho, block
    r = D.measure("water", "into", "lamp", [85.0], draw=False)
    assert r["refr"]["hi"][0] - r["refr"]["lo"][0] > 30.0  # why the cell's positions end at 84°
    r = D.measure("water", "out", "lamp", D.grid("water", "lamp", "out"), draw=False)
    assert (1.0 - r["refr"]["share"] - r["refl"]["share"]).max() < 0.11  # at 84° it would be 0.19: why it ends at 82°
    r = D.measure("water", "out", "laser", [50.0, 60.0, 82.0], draw=False)
    assert r["refl"]["share"] == pytest.approx([0.918, 0.918, 0.913], abs=0.002)
    assert (r["refl"]["hi"] - r["refl"]["lo"] < 0.6).all()  # the edges of the light reflected once, 1 mm wide


def test_the_checks_of_the_disc_can_fail(monkeypatch):
    """Snell's, Fresnel's and the critical angle's checks are ✗ for a trace whose rays are not those of the index they
    are compared with."""
    real = D.measure

    def bent(*a, **k):
        r = real(*a, **k)
        r["thin"]["air"] = r["thin"]["air"] * 1.001
        r["thin"]["refl"] = r["thin"]["refl"] * 1.01
        return r
    monkeypatch.setattr(D, "measure", bent)
    _s, _h, msgs = _run("disc", light="laser", way="out")
    c = _checks(msgs)
    assert not _ok(c["snell"]) and not _ok(c["fresnel"]) and _ok(c["ledger"])

    def through(*a, **k):
        r = real(*a, **k)
        r["thin"]["air"] = np.where(np.isfinite(r["thin"]["inner"]), 89.0, np.nan)  # leaves at every angle
        return r
    monkeypatch.setattr(D, "measure", through)
    _s, _h, msgs = _run("disc", light="laser", way="out")
    assert not _ok(_checks(msgs)["critical"])


def test_an_uncentred_ray_meets_the_round_face_askew():
    """The off-centre light's reflection at the flat face is not the plain mean of the two polarisations (the round face
    let more of one in): the check compares with the weighted mean and holds; with the plain mean it would not."""
    _s, _h, msgs = _run("exam", way="out", off_mm=5.0)
    c = _checks(msgs)["fresnel"]
    assert _ok(c)
    n, a = K.ACRYLIC.n(K.LASER), None
    r = D.measure("exam", "out", "slit", D.grid("exam", "slit", "out", "lab1"), 5.0)
    k = int(np.nanargmin(np.abs(r["thin"]["inner"][:, 0] - 38.0)))
    a = math.radians(r["thin"]["inner"][k, 0])
    plain = 0.5 * sum(IF.fresnel(n, 1.0, a, p)[2] for p in ("s", "p"))
    assert abs(r["thin"]["refl"][k, 0] / plain - 1) > 1e-6


# --- Lab part 1 ---------------------------------------------------------------------------------------------------------
def _part1(off, sign=1.0, read="mid", scale=False):
    al = sign * np.asarray(TENS)
    r = D.measure("exam", "into", "slit", al, off=off)
    x = np.array([D.set_on_scale(a, "into", off, 60.0) for a in al]) if scale else al
    return D.slope(sind(r["refr"][read]), sind(x))


def test_ways_of_part_1():
    """§S35.5 Lab 1: the light's middle through the centre; a ray that misses it, on either side, through zero or with a
    free term; both angles from the scale; the two sides averaged; an edge; from the face; the ratio of the angles."""
    assert _part1(0.0)[0] == pytest.approx(1.4907, abs=5e-5)
    want = {1.0: (1.480, 1.497), 2.0: (1.470, 1.504), 5.0: (1.444, 1.519), -1.0: (1.501, 1.484), -2.0: (1.512, 1.478),
            -5.0: (1.540, 1.464)}
    for off, (k0, k1) in want.items():
        s = 1.0 if off > 0 else -1.0
        got = _part1(abs(off), s)
        assert (round(got[0], 3), round(got[1], 3)) == (k0, k1), off
        assert abs(got[2]) > 0.003  # the free term that shows the fault
    assert [round(_part1(o, 1.0, scale=True)[0], 3) for o in (1.0, 2.0, 5.0)] == [1.468, 1.446, 1.383]
    assert [round(_part1(o, -1.0, scale=True)[0], 3) for o in (1.0, 2.0, 5.0)] == [1.513, 1.535, 1.598]
    for off in (1.0, 2.0, 5.0):  # the two angles of refraction averaged: the miss cancels
        up, dn = (D.measure("exam", "into", "slit", s * np.asarray(TENS), off=off)["refr"]["mid"] for s in (1, -1))
        assert D.slope(sind(0.5 * (up - dn)), sind(TENS))[0] == pytest.approx(1.4907, abs=1.5e-3)
    assert round(_part1(0.0, read="lo")[0], 3) == 1.515 and round(_part1(0.0, read="hi")[0], 3) == 1.467
    g = D.measure("exam", "into", "slit", TENS)["refr"]["mid"]
    face = D.slope(sind(90 - g), sind(90 - np.asarray(TENS)))
    assert round(face[0], 3) == 0.767 and round(face[1], 2) == 3.18
    q = np.asarray(TENS) / g
    assert [round(q[i], 3) for i in (0, 5, 7)] == [1.495, 1.689, 1.935]


def test_reading_errors_of_part_1():
    """±0.5° (evenly) on both angles: n ±0.005 from eight angles, ±0.038 at 20° and ±0.011 at 60° alone; 1.5° (root mean
    square) on the refracted ray: ±0.024 (the design's 4000 readings gave 0.023) and, at 60°, ±0.055 (§S35.5). By 4000 readings and by the formula the drawer
    prints."""
    n, a = K.ACRYLIC.n(K.LASER), np.asarray(TENS)
    g = np.degrees(np.arcsin(sind(a) / n))
    rng = np.random.default_rng(3)
    e1, e2 = rng.uniform(-0.5, 0.5, (4000, 8)), rng.uniform(-0.5, 0.5, (4000, 8))
    sl = [D.slope(sind(g + y), sind(a + x))[0] for x, y in zip(e1, e2)]
    assert round(float(np.std(sl)), 3) == 0.005
    assert LB.slope_error(n, a, 0.5 / math.sqrt(3), True) == pytest.approx(np.std(sl), rel=0.06)
    one = sind(a + e1) / sind(g + e2)
    assert round(float(one[:, 1].std()), 3) == pytest.approx(0.038, abs=1e-3)
    assert round(float(one[:, 5].std()), 3) == pytest.approx(0.011, abs=1e-3)
    big = rng.normal(0, 1.5, (4000, 8))
    assert round(float(np.std([D.slope(sind(g + y), sind(a))[0] for y in big])), 4) == pytest.approx(0.0239, abs=8e-4)
    assert LB.slope_error(n, a, 1.5, False) == pytest.approx(0.0239, abs=1e-4)
    assert float((sind(60.0) / sind(g[5] + big[:, 5])).std()) == pytest.approx(0.055, abs=2e-3)


def test_the_round_side_s_axis_ends_where_the_refracted_ray_does():
    """Part 1 with the round side to the light: a refracted ray at every position on both sides of the normal, the ratio
    of the sines 1/n; two degrees on it has nearly gone or has."""
    for off in (0.0, 1.0, 2.0, 5.0):
        sim, _h, _m = _run("exam", way="out", off_mm=off)
        xs, rows = sim.axis_values(), _rows(sim)
        assert xs[0] == -xs[-1] and 36.0 <= xs[-1] <= 42.0 and all(f["meas"]["refr"] is not None for f in rows)
        r = D.measure("exam", "out", "slit", [xs[-1] + 2.0, -xs[-1] - 2.0], off=off, draw=False)
        assert min(r["refr"]["share"]) <= 0.005
    sim, _h, _m = _run("exam", way="out")
    q = [f["meas"]["ratio"] for f in _rows(sim) if f["meas"]["alpha"] in (10.0, 20.0, 30.0)]
    assert q == pytest.approx([1 / 1.4907] * 3, abs=1.5e-3)


def test_part_1_shows_the_misplaced_ray_where_it_runs():
    """The drawn middle ray of a light that misses the centre by 5 mm crosses the flat face 5 mm from it, at every angle;
    the scale reads the line where it crosses, not the angle it was set to."""
    sim, h, msgs = _run("exam", off_mm=5.0)
    b = next(b for m, b in msgs if m["type"] == "light")
    assert h["bench"]["off"] == 5.0 and h["bench"]["turns"] is False
    xz = b["xz"].reshape(-1, 4) * h["bench"]["unit"]
    for k in (5, 40, 60):  # three rays are drawn, the middle one is number 1
        seg = [xz[i] for i in range(b["first"][k], b["first"][k + 1])
               if b["ray"][i] == 1 and b["way"][i] == b["way"][b["first"][k]]]
        assert len(seg) == 1 and seg[0][2:] == pytest.approx([5.0, 0.0], abs=6e-3)  # it ends on the flat face there
        assert np.hypot(seg[0][0] - 5.0, seg[0][1]) == pytest.approx(60.0, abs=0.01)
    f = _rows(sim)[70]
    assert f["meas"]["alpha"] == 60.0 and abs(f["meas"]["alpha_scale"] - 60.0) > 1.0


def test_the_readings_of_a_misplaced_light_on_the_scale():
    """The incident light 5 mm off crosses the scale (60 mm) asin(5·cos α/60) before the angle it was set along, on both
    sides of the normal, into the block and out of it; the edge nearer the normal and the other one, on both sides."""
    for way in ("into", "out"):
        sim, _h, _m = _run("exam", way=way, off_mm=5.0)
        for f in _rows(sim):
            m = f["meas"]
            want = m["alpha"] - math.degrees(math.asin(5.0 * math.cos(math.radians(m["alpha"])) / 60.0))
            assert m["alpha_scale"] == pytest.approx(want, abs=1e-4), (way, m["alpha"])
    sim, _h, _m = _run("exam")
    for f in _rows(sim):
        m = f["meas"]
        if m["alpha"]:
            assert abs(m["refr_near"]) < abs(m["refr"]) < abs(m["refr_far"]), m["alpha"]


# --- Lab part 3 ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("block, light, gone, band", [
    ("acrylic", "lamp", (42.442, 1.4818), (1.4891, 1.4804)), ("exam", "lamp", (42.748, 1.4732), (1.4837, 1.4712)),
    ("acrylic", "laser", (42.322, 1.4852), (1.4895, 1.4837)), ("exam", "laser", (42.467, 1.4811), (1.4873, 1.4805)),
    ("water", "lamp", (48.999, 1.3250), (1.3305, 1.3235)), ("water", "laser", (48.875, 1.3275), (1.3309, 1.3272))])
def test_the_critical_angle_as_the_kit_shows_it(block, light, gone, band):
    """§S35.5 Lab 3: “gone” below 1 % of the light, the band 10–0.3 % (the atlas's own positions, 0.1° apart)."""
    xs = [a for a in D.grid(block, light, "out", "lab3") if a >= 30]
    s = D.measure(block, "out", light, xs, draw=False)["refr"]["share"]
    a = D.falls_below(xs, s, 0.01)
    assert a == pytest.approx(gone[0], abs=2e-3) and 1 / sind(a) == pytest.approx(gone[1], abs=1e-4)
    assert [1 / sind(D.falls_below(xs, s, q)) for q in (0.1, 0.003)] == pytest.approx(band, abs=1e-4)


def test_the_critical_angle_between_the_positions():
    """The design's 42.30° (laser, R 45 mm) is the light's own 1 % angle; a straight line between the bench's positions,
    0.1° apart, reads it 0.02° later. The closed form in the plane: a ray y off the axis meets the round face at
    asin(y/R) and the flat one at α + asin(y/R) − asin(y/(nR))."""
    n, R0 = K.ACRYLIC.n(K.LASER), 45.0
    xs = np.arange(42.2, 42.4, 0.005)
    y = np.linspace(-0.5, 0.5, 4001)

    def share(a):
        c, t = np.arcsin(y / R0), np.arcsin(y / (n * R0))
        i = np.radians(a) + c - t
        u = n * np.sin(i)
        co, g = np.sqrt(np.maximum(0.0, 1 - u * u)), np.where(u < 1, 1.0, 0.0)
        rs, rp = ((n * np.cos(i) - co) / (n * np.cos(i) + co)) ** 2, ((np.cos(i) - n * co) / (np.cos(i) + n * co)) ** 2
        Ts, Tp = (4 * n * np.cos(c) * np.cos(t) / q ** 2 for q in (np.cos(c) + n * np.cos(t), n * np.cos(c) + np.cos(t)))
        return np.trapezoid(g * 0.5 * (Ts * (1 - rs) + Tp * (1 - rp)), y)
    want = D.falls_below(xs, [share(a) for a in xs], 0.01)
    got = D.falls_below(xs, D.measure("acrylic", "out", "laser", xs, draw=False)["refr"]["share"], 0.01)
    assert want == pytest.approx(42.305, abs=2e-3) and got == pytest.approx(want, abs=0.015)
    assert round(1 / float(sind(want)), 3) == 1.486


def test_one_side_and_both_sides():
    """A ray 1 mm off the centre: n too low on one side, too high on the other, half the angle between the two as for the
    centred ray (lamp R 25 mm: 1.458, 1.489, 1.474; laser R 45 mm: 1.476, 1.495, 1.485)."""
    for block, light, want in (("exam", "lamp", (1.458, 1.489, 1.4735)), ("acrylic", "laser", (1.4763, 1.4945, 1.4854))):
        up = [a for a in D.grid(block, light, "out", "lab3") if a >= 30]
        a = [D.falls_below(up, D.measure(block, "out", light, [s * x for x in up], off=1.0, draw=False)["refr"]["share"],
                           0.01) for s in (1, -1)]
        got = (1 / sind(a[0]), 1 / sind(a[1]), 1 / sind(0.5 * (a[0] + a[1])))
        assert got == pytest.approx(want, abs=1e-3), block


def test_judged_by_the_spot_s_brightness():
    """The spot's brightest 1 mm on the scale a tenth, a hundredth of what it was 10° before the critical angle (laser,
    R 45 mm): 1.498 and 1.486 — the first errs the other way, n too high."""
    b, li = K.BLOCKS["acrylic"], K.LIGHTS["laser"]
    n = b.n(K.LASER)
    y = ((np.arange(400) + 0.5) / 400 - 0.5) * li.width

    def bright(a):
        P, U = D.rays([a], "out", li, 0.0, b.rho, y, 0 * y)
        r = R.trace_scene(D.scene("acrylic"), K.LASER, P, U, floor=1e-7, max_events=14)
        k = np.flatnonzero(r.escaping & (r.n_fresnel == 0))
        if not len(k):
            return 0.0
        mm = np.radians(optical_disc.rim_angles(r.P0[k], r.D[k], b.rho, -1.0)) * b.rho
        o = np.argsort(mm)
        c = np.concatenate([[0.0], np.cumsum(r.power0[k][o])])
        return float((c[np.searchsorted(mm[o], mm[o] + 1.0, side="right")] - c[:-1]).max())
    xs = np.arange(41.0, 42.8, 0.02)
    f = np.array([bright(a) for a in xs]) / bright(b.critical(K.LASER) - 10.0)
    got = [1 / float(sind(D.falls_below(xs, f, q))) for q in (0.1, 0.01)]
    assert got == pytest.approx([1.498, 1.486], abs=1.5e-3) and got[0] > n > got[1]


def test_the_last_colour_is_red():
    """White light, R 45 mm: at the green's critical angle 5 % of the blue, 18 % of the green, 26 % of the red still
    leave; 0.3° later 0, 3 and 9 % (§S35.5: at 450, 550 and 650 nm)."""
    a = K.BLOCKS["acrylic"].critical(550.0)
    assert round(a, 1) == 42.0
    r = D.measure("acrylic", "out", "lamp", [a, a + 0.3], draw=False)["refr"]["by"]
    at = [np.interp((450.0, 550.0, 650.0), K.LAMS, r[i]) for i in (0, 1)]
    assert [round(100 * v) for v in at[0]] == [5, 18, 26] and [round(100 * v) for v in at[1]] == [0, 3, 9]
    sim, _h, _m = _run("disc", way="out")
    last = {k: max(f["meas"]["alpha"] for f in _rows(sim) if f["meas"][k] > 1.0) for k in ("P_blue", "P_green", "P_red")}
    assert last["P_blue"] < last["P_green"] < last["P_red"]


# --- plate, prism, paper, water -----------------------------------------------------------------------------------------
def test_the_plate():
    for m, want in (("acrylic", (5.75, 15.27)), ("crown", (9.86, 25.88))):
        r = G.plate_point(m, [0.0, 30.0, 60.0, 80.0])
        assert [round(v, 2) for v in r["shift"][1:3]] == list(want)
        assert np.abs(r["out"] - [0, 30, 60, 80]).max() < 1e-9 and r["shift"][0] < 1e-12
        n = r["n"]
        T1 = 1 - 0.5 * sum(IF.fresnel(1.0, n, math.radians(30), p)[2] for p in ("s", "p"))
        assert r["first"][1] == pytest.approx(1 - T1, rel=1e-9) and r["through"][1] < T1
    sim, _h, msgs = _run("plate")
    assert all(_ok(c) for c in _checks(msgs).values()) and len(sim.axis_values()) == 81
    # the numbers beside the leaving rays: the light let through and the first face's reflection at every position
    tags = next(b for m, b in msgs if m["type"] == "light")["tags"]
    for k, f in enumerate(_rows(sim)):
        got = tags[tags[:, 0] == k][:, 3]
        assert got.max() == pytest.approx(max(f["meas"]["sent_on"], f["meas"]["first"]), rel=1e-3) and got.min() >= 0.5
        assert np.abs(got - f["meas"]["first"]).min() < 2e-3 * f["meas"]["first"] + 1e-3


def test_the_plate_s_second_face():
    """The light the second face reflects: Fresnel's, (1 − R)²·R of each polarisation (acrylic takes nothing), at every
    angle at which it does not end on the matt side; there the reading has its reason."""
    sim, h, _m = _run("plate")
    n, seen = h["bench"]["n"], 0
    for f in _rows(sim):
        m = f["meas"]
        if m["second"] is None:
            assert "matt" in english(f["meas_note"]["second"])
            continue
        R2 = [IF.fresnel(1.0, n, math.radians(m["turn"]), p)[2] for p in ("s", "p")]
        assert m["second"] == pytest.approx(50.0 * sum((1 - r) ** 2 * r for r in R2), rel=1e-4), m["turn"]
        seen += 1
    assert seen > 40


def test_the_readings_of_the_two_prisms():
    """What the screen says of a prism turned by t: turned from its light by 90° − 2t or by 180°; it meets the reflecting face at
    45° + asin(sin t/n), the prism that sends back both legs, the smaller angle at 45° − asin(sin |t|/n); no angle where
    hardly any light goes that way; both prisms are drawn turned by t."""
    for piece, behind in (("turn", "air"), ("back", "air"), ("back", "water")):
        sim, h, _m = _run("prism", piece=piece, material="acrylic", behind=behind)
        n, phi = h["bench"]["n"], h["bench"]["phi"]
        for f, p in zip(_rows(sim), phi):
            m = f["meas"]
            t = m["turn"]
            i = math.degrees(math.asin(math.sin(math.radians(t)) / n))
            assert m["inc"] == pytest.approx(45.0 + i if piece == "turn" else 45.0 - abs(i), abs=1e-4), (piece, t)
            assert p == pytest.approx(-45.0 + t if piece == "turn" else 90.0 - t)
            if behind == "water":
                assert m["dev"] is None and m["sent_on"] is None and "hardly any" in english(f["meas_note"]["dev"])
            else:
                assert m["dev"] == pytest.approx(90.0 - 2 * t if piece == "turn" else 180.0, abs=1e-3), (piece, t)


def test_the_prism_as_a_mirror():
    """§S35.6: crown 90.9 %, acrylic 92.4 %, a bare aluminium mirror 90.3 %; the crown prism total until 5.60° towards
    the normal, the acrylic one 4.28°, 51.6 % turned at 6°; water behind: 1.05 % turned, 94.3 % into it."""
    assert round(100 * G.aluminium_mirror(), 1) == 90.3
    for m, share, edge in (("crown", 90.9, 5.60), ("acrylic", 92.4, 4.28)):
        r = G.prism_point(m, "air", "turn", [0.0, -edge + 0.02, -edge - 0.02])
        assert round(100 * r["turned"][0], 1) == share and r["dev"][0] == pytest.approx(90.0, abs=1e-9)
        assert r["leak"][1] == 0.0 and r["leak"][2] > 0.0, m
    assert round(100 * G.prism_point("crown", "air", "turn", [-6.0])["turned"][0], 1) == 51.6
    r = G.prism_point("crown", "water", "turn", [0.0])
    assert round(100 * r["turned"][0], 2) == 1.05 and round(100 * r["behind"][0], 1) == 94.3
    back = G.prism_point("acrylic", "air", "back", [-8.0, 0.0, 5.0])
    assert np.abs(back["dev"] - 180.0).max() < 1e-6 and round(100 * back["turned"][1], 1) == 92.4
    turn = G.prism_point("acrylic", "air", "turn", [0.0, 3.0])
    assert turn["dev"][0] - turn["dev"][1] == pytest.approx(6.0, abs=1e-9)  # as a mirror's: twice the turn


def test_the_prism_s_checks_can_fail(monkeypatch):
    real = G.prism_point

    def lossy(*a, **k):
        r = real(*a, **k)
        return {**r, "turned": 0.999 * r["turned"], "leak": r["leak"] + 1e-6}
    monkeypatch.setattr(G, "prism_point", lossy)
    _s, _h, msgs = _run("prism")
    c = _checks(msgs)
    assert not _ok(c["total"]) and not _ok(c["none"])


def test_ways_of_part_2():
    """§S35.5 Lab 2: the outline true, 0.5 and 1 mm wide, the block turned by ±2°, moved; by the chords and the
    protractor alike; n from the shift is the block's whatever the outline."""
    def n(m, a, **k):
        r = G.paper_point(m, [a], **k)
        assert r["chord_in"][0] / r["chord_out"][0] == pytest.approx(sind(a) / sind(r["gamma"][0]), rel=1e-12)
        d = G.index_from_shift(a, r["shift"], r["t"])[0]
        if not k.get("turn"):
            assert d == pytest.approx(K.MEDIA[m].n(K.SODIUM), rel=1e-9)
        return round(float(sind(a) / sind(r["gamma"][0])), 3)
    assert n("acrylic", 60) == 1.492 and n("crown", 60) == 1.517
    assert (n("acrylic", 60, gap=0.5), n("acrylic", 60, gap=1.0)) == (1.449, 1.412)
    assert (n("acrylic", 70, gap=0.5), n("acrylic", 70, gap=1.0)) == (1.429, 1.379)
    assert (n("crown", 60, gap=0.5), n("crown", 60, gap=1.0)) == (1.488, 1.462)
    assert (n("acrylic", 60, turn=2.0), n("acrylic", 60, turn=-2.0)) == (1.422, 1.580)
    assert (n("crown", 60, turn=2.0), n("crown", 60, turn=-2.0)) == pytest.approx((1.443, 1.609), abs=1.1e-3)
    assert n("acrylic", 60, moved=3.0) == 1.492 and n("crown", 40, moved=3.0) == 1.517


def test_reading_errors_of_part_2():
    """A ruler ±0.5 mm, a protractor ±0.5° and 1.6°, the shift ±0.5 mm (§S35.5; errors spread evenly but for 1.6°)."""
    rng = np.random.default_rng(4)
    u, w = rng.uniform(-0.5, 0.5, (2, 200000))
    n = {}
    for m in G.THICK:
        for a in (10.0, 30.0, 60.0):
            r = G.paper_point(m, [a])
            ci, co, g, d = (float(r[k][0]) for k in ("chord_in", "chord_out", "gamma", "shift"))
            n[m, a] = [np.std((ci + u) / (co + w)), np.std(sind(a + u) / sind(g + w)),
                       np.std(sind(a) / sind(g + rng.normal(0, 1.6, len(u)))) if a > 20 else 0,
                       np.std(G.index_from_shift(a, d + u, r["t"])) if a > 20 else 0]
    A3, A6, C3, C6 = n["acrylic", 30.0], n["acrylic", 60.0], n["crown", 30.0], n["crown", 60.0]
    assert n["acrylic", 10.0][0] == pytest.approx(0.112, abs=2e-3)
    assert (A3[0], A6[0]) == pytest.approx((0.039, 0.022), abs=1.1e-3)
    assert (A3[1], A6[1]) == pytest.approx((0.025, 0.011), abs=1.1e-3)
    assert (A3[2], A6[2]) == pytest.approx((0.12, 0.06), abs=6e-3)
    assert (A3[3], A6[3]) == pytest.approx((0.042, 0.027), abs=1.1e-3)
    assert (C3[3], C6[3]) == pytest.approx((0.026, 0.017), abs=1.1e-3)


def test_looking_into_water_and_glass():
    """§S35.6: 100 mm of water from straight above 75.0 mm; at 45° 62.6 mm (eyes side by side) and 43.5 mm, 19 mm nearer
    (one above the other); at 60° 49.3 and 21.3 mm; 50 mm of crown 33.0 mm, at 45° 26.3 and 16.8 mm; the window."""
    r = W.look("water", [0.0, 45.0, 60.0])
    assert round(r["side"][0], 1) == 75.0 and [round(v, 1) for v in r["side"][1:]] == [62.6, 49.3]
    assert [round(v, 1) for v in r["up"][1:, 1]] == [43.5, 21.3] or [round(v, 1) for v in r["up"][1:, 1]] == [43.5, 21.2]
    assert round(r["up"][1, 0]) == 19
    g = W.look("glass", [0.0, 45.0])
    assert [round(g["side"][0], 1), round(g["side"][1], 1), round(g["up"][1, 1], 1)] == [33.0, 26.3, 16.8]
    b = W.from_below([0.0, 48.5, 48.7, 70.0])
    assert round(b["critical"], 1) == 48.6 and round(100 * b["share"][1]) == 30
    assert list(b["share"][2:]) == [0.0, 0.0] and np.isnan(b["out"][2:]).all()
    for place in ("above", "glass", "below"):
        sim, _h, msgs = _run("above", place=place)
        assert all(_ok(c) for c in _checks(msgs).values()), place
        for f in _rows(sim):
            assert all(v is not None or k in f["meas_note"] for k, v in f["meas"].items())


def test_the_readings_of_the_images():
    """The screen's readings, not only the engine's: each image under its own name against its formula; 45° is a position
    (the READMEs' numbers stand there); from under the water the eye is as deep as the text says and the window as wide."""
    for place, H, side, up, nearer in (("above", 100.0, "62.6", "43.5", "19"), ("glass", 50.0, "26.3", "16.8", None)):
        sim, h, _m = _run("above", place=place)
        n = h["bench"]["n"]
        for f in _rows(sim):
            m = f["meas"]
            c = math.radians(m["view"])
            g = math.asin(math.sin(c) / n)
            assert m["deep_up"] == pytest.approx(H * math.cos(c) ** 3 / (n * math.cos(g) ** 3), abs=0.15), (place, m)
            assert m["deep_side"] == pytest.approx(H * math.tan(g) / math.tan(c) if c else H / n, abs=0.15), (place, m)
            assert m["other"] == pytest.approx(math.degrees(g), abs=1e-4)
        m = next(f["meas"] for f in _rows(sim) if f["meas"]["view"] == 45.0)
        assert (f"{m['deep_side']:.1f}", f"{m['deep_up']:.1f}") == (side, up) and _in_readmes(side) and _in_readmes(up)
        assert nearer is None or f"{m['nearer']:.0f}" == nearer
    _s, h, msgs = _run("below")
    b = next(b for m, b in msgs if m["type"] == "sight")
    assert "300 mm under the water" in english(h["text"]) and h["bench"]["depth"] == 300.0
    assert h["bench"]["window"] == pytest.approx(300.0 * math.tan(math.radians(h["bench"]["critical"])), abs=1e-3)
    assert b["exit"][15] == pytest.approx(300.0 * math.tan(math.radians(30.0)), abs=0.01)


# --- the light guides ---------------------------------------------------------------------------------------------------
def test_the_s_shaped_bar():
    """§S35.6: in the air 92.4 % at 0°, 73 % at 45°; in water 8.5 % at 0° (all guided), 18.5 % at 20° (7.8 % guided all
    the way), 6.6 % at 60° (none guided); 2 mm of light 92.5 % and 30.6 %; the radii that keep light along the axis."""
    a = B.point("air", "whole", [0.0, 45.0])
    assert round(100 * a["end"][0], 1) == 92.4 and round(100 * a["end"][1]) == 73
    w = B.point("water", "whole", [0.0, 20.0, 60.0])
    got = [(round(100 * e, 1), round(100 * g, 1)) for e, g in zip(w["end"], w["guided"])]
    assert got[0] == (8.5, 8.5) and got[1][1] == 7.8 and got[1][0] == pytest.approx(18.6, abs=0.15)
    assert got[2][1] == 0.0 and got[2][0] == pytest.approx(6.6, abs=0.1)
    assert max(a["gap"], w["gap"]) < 1e-12 and max(a["floor"], w["floor"]) < 2e-3
    for r in (a, w):
        assert np.allclose(r["end"] + r["sides"] + r["near"], 1.0, atol=2e-3)
    assert round(B.tightest("air"), 1) == 50.8 and round(B.tightest("water")) == 177
    assert round(B.shape()["path"]) == 253
    spot = [round(100 * float(B.point(x, "spot", [0.0])["end"][0]), 1) for x in ("air", "water")]
    assert spot[0] == 92.5 and 30.0 < spot[1] < 31.2


def _straight_bar(L=B.LENGTH):
    """The bar without its bends: flat walls in the air, the two ends."""
    g, h, f = K.ACRYLIC, B.HALF, []
    for k in (-1.0, 1.0):
        f.append(R.flat_face([(0, -h, k * h), (L, -h, k * h), (L, h, k * h), (0, h, k * h)], (0, 0, -k), inside=g,
                             outside=R.AIR, name=f"wall{k:+.0f}"))
    for x, nx, nm in ((0.0, 1.0, "in"), (L, -1.0, "out")):
        f.append(R.flat_face([(x, -h, -h), (x, h, -h), (x, h, h), (x, -h, h)], (nx, 0, 0), inside=g, outside=R.AIR, name=nm))
    return R.Scene(f)


def test_the_arrival_times_in_a_straight_bar(monkeypatch):
    """A straight bar has a closed form: light at θ goes n_g·L/cos θ′ inside, and its plane front meets the end at the
    height z sin θ/c later, so it arrives spread over 0.9 of 2h·sin θ; it is reflected L·tan θ′/2h times (the mean over the
    end). With the front's term taken away instead of added, every time would be 10–24 mm late."""
    sc = _straight_bar()
    monkeypatch.setattr(B, "scene", lambda *_a, **_k: sc)
    n, ng = K.ACRYLIC.n(K.LASER), K.ACRYLIC.group_index(K.LASER)
    th = np.array([0.0, 10.0, 20.0, 30.0, 45.0])
    r = B.point("air", "whole", th)
    inside = np.arcsin(sind(th) / n)
    way = ng * B.LENGTH / np.cos(inside)
    assert r["early"] == pytest.approx(way - 0.9 * B.HALF * sind(th), abs=0.1)
    assert r["late"] == pytest.approx(way + 0.9 * B.HALF * sind(th), abs=0.1)
    assert r["spread"] == pytest.approx(1e3 * 1.8 * B.HALF * sind(th) / B.C_MM_NS, abs=0.5)
    # the ends send a little light to and fro once more, with three times the reflections
    assert r["bounces"] == pytest.approx(B.LENGTH * np.tan(inside) / (2 * B.HALF), abs=0.08)


@pytest.mark.parametrize("around, want", [("air", (37.5, 30.8, 41.2, 79.8, 198.4, 159.4)),
                                          ("water", (21.7, 29.0, 237.3, 238.0, 260.0, 39.0))])
def test_the_flash_s_spread_in_the_bar(around, want):
    """The readout «comes out spread over», at 0–60° (the values of the review's own tracer too): against a count of its
    own, every ray from the place and the moment at which the plane front meets the end. The straight fibre's reading is
    another quantity under another name: light at one angle comes out all at once, later than light along the axis."""
    th = [0.0, 10.0, 20.0, 30.0, 45.0, 60.0]
    sim, h, _m = _run("bar", around=around)
    got = {f["meas"]["theta"]: f["meas"]["spread"] for f in _rows(sim)}
    assert [got[a] for a in th] == pytest.approx(want, abs=0.6)
    sc = B.scene(around)
    names = [s.name for s in sc.surfaces]
    for a in (20.0, 45.0):
        z = ((np.arange(801) + 0.5) / 801 - 0.5) * 2 * B.HALF
        d = np.array([math.cos(math.radians(a)), 0.0, math.sin(math.radians(a))])
        P = np.stack([0 * z, 0 * z, z], 1)
        r = R.trace_scene(sc, K.LASER, P - 1e-3 * d, np.repeat(d[None], len(z), 0), floor=1e-4, max_events=200)
        by = np.where(r.parent >= 0, r.surface[r.parent], -1)
        k = np.flatnonzero(r.escaping & (by == names.index("out")) & (r.born == 1) & (r.D[:, 0] > 0))
        t = r.gpl0[k] - 1e-3 + z[r.origin[k]] * math.sin(math.radians(a))
        o = np.argsort(t)
        c = np.cumsum(r.power0[k][o]) / r.power0[k].sum()
        t5, t95 = (t[o][np.searchsorted(c, q)] for q in (0.05, 0.95))
        assert got[a] == pytest.approx(1e3 * (t95 - t5) / B.C_MM_NS, abs=3.0), (around, a)
    label = {m["id"]: english(m["label"]) for m in h["measurables"]}["spread"]
    assert "spread over" in label and "one angle set" in " ".join(english(x) for x in h["approximations"])


def test_where_the_light_leaves_the_bar_in_water():
    """The caption's two shares (40 % at the first bend, 48 % at the second, at 0°) and what the bench says: up to 42° the
    light leaves in the two bends, at 45° most of it before the first one; at 20° some comes back."""
    sc, end = B.scene("water"), B.shape()["end"]
    names = [s.name for s in sc.surfaces]

    def out(theta):  # the shares of the light sent that first leave the bar through its sides, by the place
        m = 401
        P, d = B._light("whole", m, theta)
        r = R.trace_scene(sc, K.LASER, P, d, floor=B.FLOOR, max_events=B.EVENTS)
        by = np.where(r.parent >= 0, r.surface[r.parent], -1)
        side = np.isin(by, [i for i, x in enumerate(names) if x not in ("in", "out")]) & (r.born == 1)
        crossed = np.zeros(len(by), int)
        for j in np.argsort(r.gen, kind="stable"):
            if r.parent[j] >= 0:
                crossed[j] = crossed[r.parent[j]] + side[j]
        k = np.flatnonzero(side & (crossed == 1))
        x, w = r.P0[k, 0], 100 * r.power0[k] / m
        return w[x <= end].sum(), w[(x > end) & (x < B.LENGTH / 2)].sum(), w[(x > B.LENGTH / 2) & (x < B.LENGTH - end)].sum()
    a = out(0.0)
    assert [round(float(v)) for v in a] == [0, VZ.FACTS["bend1"], VZ.FACTS["bend2"]]
    assert B.straight_limit("water") == pytest.approx(42.06, abs=0.01) and B.straight_limit("air") == 90.0
    assert out(40.0)[0] < 1e-6 and out(45.0)[0] > 60.0
    sim, h, _m = _run("bar", around="water")
    assert "up to 42° in the two bends" in english(h["text"])
    back = {f["meas"]["theta"]: f["meas"]["P_back"] for f in _rows(sim)}
    assert back[0.0] == 0.0 and back[20.0] == pytest.approx(11.0, abs=0.2)
    cap = next(english(c["text"]) for c in VZ.RECORDINGS[1]["captions"] if "goes out" in english(c["text"]))
    assert "40 % of it at the first, 48 % at the second" in cap
    assert all(s in README["en"] for s in ("40 % at the first", "48 % at the second"))


def test_the_assumed_arcs_band():
    """The drawer's band for the arcs' assumed radius, 60–120 mm: in the air at 0° under 2 points, in water 1 to 23 %."""
    air = [100 * float(B.point("air", "whole", [0.0], arc=r)["end"][0]) for r in (60.0, 90.0, 120.0)]
    wet = [100 * float(B.point("water", "whole", [0.0], arc=r)["end"][0]) for r in (60.0, 90.0, 120.0)]
    assert max(air) - min(air) < 2.0 and round(wet[0]) == 1 and round(wet[2]) == 23


def test_the_straight_fibre_and_the_ways_of_part_4():
    """§S35.5 Lab 4: a half of the reading at 31.9° (1 m, a wide beam: NA 0.529) and 31.1° (50 m), 0.86 at 30°; the spot
    keeps 0.99 up to 30.0° and halves by 30.1°; the cut-back's errors with ±5 % on each piece; 7.6 % at the ends."""
    def half(L, spot):
        r0, lo, hi = F.straight(L, 0.0, spot)["out"], 20.0, 40.0
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if F.straight(L, mid, spot)["out"] > 0.5 * r0 else (lo, mid)
        return lo
    assert round(half(1e3, False), 1) == 31.9 and round(float(sind(half(1e3, False))), 3) == 0.529
    assert round(half(5e4, False), 1) == 31.1 and round(float(sind(half(5e4, False))), 3) == 0.517
    assert round(half(1e3, True), 1) == 30.1
    r = {a: F.straight(1e3, a, s)["out"] / F.straight(1e3, 0.0, s)["out"] for a, s in ((30.0, False),)}
    assert round(r[30.0], 2) == 0.86 and F.straight(1e3, 29.99, True)["out"] / F.straight(1e3, 0, True)["out"] > 0.99
    for L, want in ((2, 307), (10, 34), (50, 6)):
        assert round(10 / math.log(10) * 0.05 * math.sqrt(2) / (L - 1) * 1e3) == want
    assert round(100 * (1 - F.straight(1e3, 0.0, False)["ends"]), 1) == 7.6
    assert [round(100 * F.straight(1e3 * L, 0.0, False)["bulk"], 1) for L in (1, 10, 50)] == [95.5, 63.1, 10.0]
    sim, h, _m = _run("fibre", span="lab4", length_m=10.0)  # the reading's error is the assumed ±5 %, as its note says
    assert all(f["meas"]["P_err"] == pytest.approx(0.05 * f["meas"]["P_abs"], rel=1e-5) for f in _rows(sim))
    assert "±5 % (assumed)" in " ".join(english(x) for x in h["approximations"])
    assert "±5 %" in english(LB.INSTRUMENTS["meter_abs"]["error_note"])
    f = {x["meas"]["theta"]: x["meas"] for x in _rows(sim)}
    assert f[0.0]["P_rel"] == 100.0 and all(m["P_rel"] == pytest.approx(100 * m["P_abs"] / f[0.0]["P_abs"], rel=1e-5)
                                            for m in f.values())
    sim, h, msgs = _run("fibre")  # 1 m: what the screen reads of the delay is the light's against the axis's own
    f = {x["meas"]["theta"]: x["meas"] for x in _rows(sim)}
    assert (f[0.0]["spread"], f[20.0]["spread"], f[30.0]["spread"]) == pytest.approx((0.0, 138.2, 310.1), abs=0.1)
    label = {m["id"]: english(m["label"]) for m in h["measurables"]}["spread"]
    assert "Later than light along the axis" in label
    assert "spread over 310 ps per metre" in " ".join(english(x) for x in h["approximations"])
    b = next(b for m, b in msgs if m["type"] == "fibre")  # the drawn piece: its rays within it and in the jacket's hole
    assert h["bench"]["shown"] == WD.SHOWN == 8.0  # drawn to scale: a longer piece would be a thinner one on the screen
    assert b["s"].max() == pytest.approx(WD.SHOWN, abs=1e-6) and np.abs(b["x"]).max() <= 0.501
    s = F.straight(1e3, 30.0, False)
    assert s["reflections"] == pytest.approx(364, abs=1) and s["delay_ns"] - F.straight(1e3, 0, False)["delay_ns"] == \
        pytest.approx(0.310, abs=1e-3)


@pytest.fixture(scope="module")
def turns():
    return {(R, o): F.turn(R, o, n=8000) for R in F.MEASURED if R != 35.0 for o in ("jacket", "bare")}


def test_the_bent_fibre_s_limits(turns):
    """§S35.6's table (one turn; even / 30° wide / 18°), within three standard errors and the design's own; the jacket
    takes more at every angle; the measured points between the two limits with the wide launches."""
    table = {(3.0, "jacket"): (8.48, 7.31, 6.72), (3.0, "bare"): (2.13, 1.90, 1.76), (6.0, "jacket"): (6.70, 5.33, 4.66),
             (6.0, "bare"): (1.05, 0.78, 0.64), (13.0, "jacket"): (2.43, 1.44, 0.98), (13.0, "bare"): (0.34, 0.15, 0.06),
             (25.0, "jacket"): (0.55, 0.16, 0.03), (25.0, "bare"): (0.12, 0.03, 0.01)}
    for key, want in table.items():
        r = turns[key]
        for k, w in zip(F.LAUNCHES, want):
            assert abs(r["loss"][k][-1] - w) < 4 * r["err"][k][-1] + 0.1 * w + 0.01, (key, k, r["loss"][k][-1], w)
        assert r["gap"] < 1e-12
    for R in (3.0, 6.0, 13.0, 25.0):
        j, b = turns[R, "jacket"], turns[R, "bare"]
        assert (j["loss"]["even"] >= b["loss"]["even"] - 0.05).all()
        assert b["loss"]["wide"][-1] - 0.1 < F.MEASURED[R] < j["loss"]["even"][-1], R


def test_a_bare_bend_s_loss_does_not_grow_steadily(turns):
    """At 3 mm, bare in the bend, 30° of the turn lose more than 90° (2.8 against 1.8 dB, far over the errors); with the
    jacket the loss only grows. The drawer says so and nothing says the opposite."""
    r = turns[3.0, "bare"]
    at = {a: (r["loss"]["even"][int(a / F.STEP)], r["err"]["even"][int(a / F.STEP)]) for a in (30, 90, 180, 360)}
    assert at[30][0] - at[90][0] > 5 * math.hypot(at[30][1], at[90][1])
    assert at[180][0] > at[90][0]
    j = turns[3.0, "jacket"]["loss"]["even"]
    assert (np.diff(j) >= -1e-9).all()
    _s, h, _m = _run("bend", rays=300)
    text = " ".join(english(a) for a in h["approximations"])
    assert "need not grow steadily" in text and "hypothesis" in text and "Losada" in text
    assert "steadily" not in README["en"] or "not grow steadily" in README["en"]


def test_the_bend_s_screen():
    """The measured point at the whole turn only, with its error, and only where it was measured; below 25 mm the maker's
    minimum is said; the message carries both limits, the chosen one first, and the drawn rays end inside the fibre."""
    for R in (25.0, 6.0, 7.0):
        sim, h, msgs = _run("bend", radius_mm=R, outside="bare", rays=300)
        rows = _rows(sim)
        assert h["bench"]["below"] is (R < 25.0) and h["bench"]["min"] == 25.0
        assert h["bench"]["measured"] == F.MEASURED.get(R) and h["bench"]["measured_err"] == F.MEASURED_ERROR.get(R)
        assert h["bench"]["turns"] == [f["meas"]["turn"] for f in rows]  # the chart's axis, whole from a live run's start
        assert rows[-1]["meas"]["measured_err"] == {25.0: 0.05, 6.0: 0.16, 7.0: None}[R]  # what the paper's bars show
        assert h["bench"]["stretch"] == pytest.approx(100 * 0.5 / R, rel=5e-3)  # the outer side of a rod 1 mm thick: r/R
        assert f"stretches the fibre's outer side by {50.0 / R:.1f} %" in " ".join(english(a) for a in h["approximations"])
        for f in rows:  # the loss is that of the light that goes on, and the rest is lost
            m = f["meas"]
            assert m["goes_on"] + m["lost"] == pytest.approx(100.0, abs=0.01)
            assert m["loss_even"] == pytest.approx(-10 * math.log10(m["goes_on"] / 100), abs=2e-3), m["turn"]
        assert rows[-1]["meas"]["measured"] == F.MEASURED.get(R) and all(f["meas"]["measured"] is None for f in rows[:-1])
        assert english(rows[0]["meas_note"]["measured"]) == ("for a whole turn only" if R != 7.0 else
                                                             "measured at this radius: none")
        m, b = next((m, b) for m, b in msgs if m["type"] == "turn")
        assert m["limits"] == ["bare", "jacket"] and b["curves"].shape == (2, 3, 73)
        assert b["curves"][0, 0, -1] == pytest.approx(rows[-1]["meas"]["loss_even"], abs=1e-3)
        assert np.abs(b["x"]).max() <= 0.501 and b["first"][-1] == len(b["a"]) and len(b["lost"]) == 12
        text = " ".join(english(a) for a in h["approximations"])
        assert "no bend tighter than 25 mm" in text


def test_shares_do_not_depend_on_single_rays():
    """One ray after a whole turn differs between machines, a share does not: two seeds agree within their errors."""
    a, b = (F.turn(6.0, "bare", n=4000, seed=s) for s in (1, 2))
    d = abs(a["loss"]["even"][-1] - b["loss"]["even"][-1])
    assert d < 4 * math.hypot(a["err"]["even"][-1], b["err"]["even"][-1]) and d > 0


# --- the worlds ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("preset", [p for p in VZ.SCHEMA.presets if p not in ("turntable", "flash")])
def test_every_axis_bench(preset):
    """Every axis bench: its checks ✓, its positions strictly increasing, the axis's reading at each finite and the
    position's own, a reason for every reading it has not, every reading declared, every declared one sent."""
    over = {"rays": 300} if preset == "bend" else {}
    sim, h, msgs = _run(preset, **over)
    c = _checks(msgs)
    assert "ledger" in c or preset == "fibre"
    assert all(_ok(x) for x in c.values()), [k for k, x in c.items() if not _ok(x)]
    xs, ids = sim.axis_values(), {m["id"] for m in h["measurables"]}
    assert all(b > a for a, b in zip(xs, xs[1:]))
    key = {"disc": "alpha", "exam": "alpha", "critical": "alpha", "plate": "turn", "prism": "turn", "paper": "alpha",
           "above": "view", "below": "view", "bar": "theta", "fibre": "theta", "bend": "turn"}[preset]
    for m in h["measurables"]:  # a reading names a reference only in a point that has it
        assert "ref" not in m or any(f["meas"][m["ref"]] is not None for f in _rows(sim)), m["id"]
    for x, f in zip(xs, _rows(sim)):
        assert f["meas"][key] == pytest.approx(x) and set(f["meas"]) == ids
        for k, v in f["meas"].items():
            assert (v is None) <= (k in f.get("meas_note", {}) or k in ("aluminium", "measured_err")), (x, k)
            assert v is None or math.isfinite(v)
    assert all(m["t"] == xs[0] for m, _b in msgs)


def test_the_acrylic_s_light_is_called_an_upper_bound():
    """Every bench with acrylic says that its light is an upper bound; the bar's reading says «at most»."""
    for preset, over in (("disc", {}), ("exam", {}), ("critical", {}), ("plate", {}), ("prism", {"material": "acrylic"}),
                         ("bar", {}), ("flash", {})):
        _s, h, _m = _run(preset, **over)
        assert "upper bound" in " ".join(english(a) for a in h["approximations"]), preset
    label = next(m["label"] for m in WD.MEAS_GUIDE if m["id"] == "P_end")
    assert "at most" in english(label)
    cap = next(c for c in VZ.RECORDINGS[1]["captions"] if "leaves the far end" in english(c["text"]))
    assert "at most" in english(cap["text"])


def test_what_is_assumed_is_said():
    said = {"disc": ("±0.5° (assumed", "1.485 and 1.493"), "exam": ("60 mm (assumed)",), "bar": ("is assumed",),
            "bend": ("assumption", "two limits")}
    for preset, parts in said.items():
        _s, h, _m = _run(preset, **({"rays": 300} if preset == "bend" else {}))
        text = " ".join(english(a) for a in h["approximations"])
        assert all(p in text for p in parts), (preset, text)
    _s, h, _m = _run("disc", light="laser", block="water")
    text = " ".join(english(a) for a in h["approximations"])
    assert "no maker prints its width" in text and "walls of 2 mm of acrylic (assumed" in text


def test_the_refusals():
    for preset, over in (("disc", {"off_mm": 12.0}), ("fibre", {"length_m": 1000.0}), ("bend", {"radius_mm": 1.0})):
        p, errs = VZ.SCHEMA.resolve(preset, over)
        if errs:  # the schema refuses it first
            continue
        with pytest.raises(Refusal):
            VZ.Simulation.check_params(p)
    good = VZ.SCHEMA.resolve("disc", {})[0]
    for bad in ({"block": "flint"}, {"light": "sun"}, {"way": "up"}):
        with pytest.raises(Refusal):
            VZ.Simulation.check_params({**good, **bad})
    with pytest.raises(Refusal):
        VZ.Simulation.check_params({**VZ.SCHEMA.resolve("bar", {})[0], "around": "oil"})


@pytest.mark.parametrize("block", ["acrylic", "exam"])
def test_the_drawn_rays_are_the_trace_s(block):
    """The packed segments: joined end to end along every ray (a child begins where its parent ends), each share's byte
    its light, and beyond the critical angle no refracted ray (what the round face sent back leaves on the other side of
    the normal and stays)."""
    sim, h, msgs = _run("critical", light="laser", block=block)
    b = next(b for m, b in msgs if m["type"] == "light")
    xs, u = sim.axis_values(), h["bench"]["unit"]
    xz = b["xz"].reshape(-1, 4) * u
    assert b["first"][0] == 0 and b["first"][-1] == len(xz) and (np.diff(b["first"]) > 0).all()
    for k, a in enumerate(xs):
        s = slice(b["first"][k], b["first"][k + 1])
        air = (xz[s][:, 3] < -0.1) & (xz[s][:, 2] * np.sign(a) >= 0)
        sim.advance(a)
        assert air.any() == (sim.frame()[0]["meas"]["P_pass"] >= 0.05), a
        starts, ends = xz[s][:, :2], xz[s][:, 2:]
        born = [i for i, p in enumerate(starts) if np.hypot(*p) < h["bench"]["rho"] - 1]  # not a ray fresh from the slit
        assert all(np.hypot(*(ends - starts[i]).T).min() < 0.02 for i in born), a
    assert len(b["spots"]) == len(xs) and np.isnan(b["spots"][0, 0, 1]) and b["spots"][0, 1, 1] == pytest.approx(-80.0, abs=0.7)


def test_the_turntable():
    """The day of the disc: 0–60° into the block at 2° a second, the light off while it is turned round, 20–60° out of it;
    each frame carries its own rays; the scale's readings are the run's."""
    t = WD.turntable
    assert t(0)["alpha"] == 0 and t(29.9)["way"] == "into" and t(29.9)["alpha"] == pytest.approx(59.8)
    assert t(31.0)["on"] is False and t(31.0)["flip"] == pytest.approx(0.5) and t(32.0) == {
        "way": "out", "alpha": 20.0, "on": True, "flip": 1.0}
    assert t(42.0)["alpha"] == 40.0 and t(99.0)["alpha"] == 60.0
    sim, h, _m = _run("turntable")
    assert sim.axis_values() == [] and h["mode"] == "turntable"
    sim.advance(31.0)
    f, b = sim.frame()
    assert f["on"] is False and b == {}
    for tt, way, gone in ((10.0, "into", False), (40.0, "out", False), (50.0, "out", True)):
        sim.advance(tt)
        f, b = sim.frame()
        assert f["way"] == way and len(b["xz"]) == len(b["lam"]) > 5 and (f["shown"]["refr"] is None) == gone
        assert math.isnan(b["spots"][0, 1]) == gone and b["spots"][1, 3] > 0


def test_the_flash_s_front():
    sim, h, msgs = _run("flash")
    lights = [(m, b) for m, b in msgs if m["type"] == "light"]
    assert [m["around"] for m, _b in lights] == ["air", "water"]
    sim.advance(1.0e-9)
    f, _ = sim.frame()
    assert f["k"] == 0 and f["front"] == pytest.approx(299.79, abs=0.01)
    sim.advance(1.9e-9)
    assert sim.frame()[0] == {"k": 1, "front": pytest.approx(0.0, abs=1e-6)}
    for m, b in lights:  # each segment's start is one parent's end, on the front's clock too
        gp, xz = b["gp"], b["xz"].reshape(-1, 4) * h["bench"]["unit"]
        L = np.hypot(xz[:, 2] - xz[:, 0], xz[:, 3] - xz[:, 1])
        n = np.array(m["index"])[b["med"]]
        for i in np.flatnonzero(gp > 1e-6):
            d = np.hypot(xz[:, 2] - xz[i, 0], xz[:, 3] - xz[i, 1])
            j = [k for k in np.flatnonzero(d < 0.03) if abs(gp[k] + n[k] * L[k] - gp[i]) < 0.1]
            assert j, (m["around"], i)
    # 95 % of the light is out when «out of the far end» is written: longer than along the axis, from wall to wall
    arrive = [m["arrives"] for m, _b in lights]
    m, b = lights[0]
    xz = b["xz"].reshape(-1, 4) * h["bench"]["unit"]
    out = b["gp"][(np.abs(xz[:, 0] - h["bench"]["length"]) < 0.02) & (xz[:, 2] > xz[:, 0])]  # the drawn rays' own arrivals
    assert 12.0 + 1.274 * B.C_MM_NS < out.min() < arrive[0] and np.sort(out)[: len(out) // 2].max() < arrive[0] + 0.1
    assert (out > arrive[0] + 0.1).sum() <= 1  # of the 11 drawn rays at most one is still on its way then
    assert arrive == pytest.approx([12.0 + 1.372 * B.C_MM_NS, 12.0 + 1.356 * B.C_MM_NS], abs=0.3)


def test_the_captions_numbers():
    """``viz.FACTS`` from the engine."""
    f = VZ.FACTS
    r = D.measure("acrylic", "into", "lamp", [0.0, 60.0], draw=False)["refl"]["share"]
    assert [round(100 * v, 1) for v in r] == [f["straight"], f["at60"]]
    n = K.ACRYLIC.n(587.6)
    c = math.degrees(math.asin(1 / n))
    assert round(c, 1) == f["critical"]
    for d, k in ((1.0, "deg1"), (0.1, "deg01")):
        i = math.radians(c - d)
        T = 1 - 0.5 * sum(IF.fresnel(n, 1.0, i, p)[2] for p in ("s", "p"))
        assert round(100 * T) == f[k]  # of the light that meets the flat face
    assert round(B.shape()["path"]) == f["axis_mm"]
    r = B.point("air", "whole", [0.0])
    assert [round(r[k][0] / B.C_MM_NS, 2) for k in ("early", "late")] == [f["early_ns"], f["late_ns"]]
    _s, _h, msgs = _run("flash")
    assert "5–8 % farther" in english(_checks(msgs)["time"]["note"])
    text = " ".join(english(c["text"]) for rec in VZ.RECORDINGS for c in rec["captions"])
    assert "1.33–1.37 ns" in text and "the flat face still lets out 66 % at 1°" in text and "30 % at 0.1°" in text
    assert "1.33–1.37 ns" in README["en"] and "1,33–1,37" in README["ru"]
    assert [round(100 * float(B.point(a, "whole", [0.0])["end"][0]), 1) for a in ("air", "water")] == [f["air"], f["water"]]
    assert round(1e-9 / VZ.RECORDINGS[1]["speed"], 1) == f["slower"]
    # the captions stand where the run is there
    parts = VZ.played()
    assert parts[-1][0] == VZ.RECORDINGS[0]["seconds"] and sum(s * w / s for s, w in VZ._TURN) <= WD.OUT_END

    def world(at):
        t, prev, sp = 0.0, 0.0, None
        for p, s in parts:
            if at <= p and sp is not None:
                break
            t, prev, sp = t + (p - prev) * (sp or 0.0), p, s
        return t + (at - prev) * (sp or 0.0)
    caps = {english(c["text"]).split(".")[0].split(":")[0]: WD.turntable(world(c["at"])) for c in VZ.RECORDINGS[0]["captions"]}
    k = [v for t_, v in caps.items() if t_.startswith("Beyond the critical angle")][0]
    assert k["alpha"] > 42.2 and k["way"] == "out"
    assert WD.turntable(world(11.0))["on"] is False and WD.turntable(world(12.01))["way"] == "out"


def test_lab_references():
    """«Computed for this bench»: each law's value and what it says of the errors."""
    r = LB.lab_reference("refraction", {}, {}, "n")
    assert r["value"] == pytest.approx(1.4907, abs=1e-4)
    how = english(r["how"])
    assert "±0.005" in how and "±0.024" in how and "0.6708" in how
    r = LB.lab_reference("index", {}, {}, "n")
    assert r["value"] == pytest.approx(1.4925, abs=1e-4) and "1.5167" in english(r["how"])
    for v, n in (({"material": "crown"}, 1.5167), ({"set_material": "crown"}, 1.5167),
                 ({"set_material": ["acrylic", "crown"], "outline": ["true", "moved"]}, 1.4925)):  # as the site asks it
        assert LB.lab_reference("index", {}, v, "n")["value"] == pytest.approx(n, abs=1e-4)
    loss, ends = (LB.lab_reference("guide", {"span": "lab4"}, {}, k) for k in ("loss", "ends"))
    assert loss["value"] == pytest.approx(-0.2, abs=1e-9) and ends["value"] == pytest.approx(-0.343, abs=1e-3)
    assert "343 dB/km" in english(ends["how"]) and "7.6 %" in english(ends["how"])
    with pytest.raises(ValueError):
        LB.lab_reference("critical", {}, {}, "n")


def _table(step_id, **values):
    """A lab part as the student has it: its columns at every position of one of its points, read by its instruments (their
    ``reads``) and computed by its own formulas (``expr``); values by the controls' names."""
    step = next(s for s in LB.STEPS if s["id"] == step_id)
    p = LB._defaults(step_id, step["fixed"], values)
    sim = VZ.Simulation(p, 1, lambda *_a, **_k: None)
    rows = []
    for f in _rows(sim):
        row = {}
        for c in step["columns"]:
            if "from" in c:
                assert c["from"] in step["instruments"], c
                v = f["meas"][LB.INSTRUMENTS[c["from"]]["reads"]]
                row[c["id"]] = v if v is not None else math.nan
            else:
                try:
                    row[c["id"]] = expr.evaluate(expr.parse(c["expr"], list(row)), row)[0]
                except expr.Undefined:
                    row[c["id"]] = math.nan
        rows.append(row)
    return step, rows


def test_the_lab_s_own_formulas():
    """Every column of the four parts through its instruments and its formula gives what the READMEs print: part 1 by the
    middle, by either edge, from the face, the ratio of the angles; part 2 by the protractor, the ruler and the shift for
    every outline (the block turned one way and the other); part 3's 1/sin α on both sides; part 4's decibels."""
    step, rows = _table("refraction")
    ten = [r for r in rows if r["a"] in TENS]
    s = {k: D.slope([r[k[0]] for r in ten], [r[k[1]] for r in ten]) for k in (("sg", "sa"), ("sge", "sa"), ("sgf", "sa"),
                                                                              ("sg", "sas"), ("fg", "fa"))}
    assert [round(s[k][0], 4) for k in (("sg", "sa"), ("sg", "sas"))] == [1.4907, 1.4907]
    assert (round(s["sge", "sa"][0], 3), round(s["sgf", "sa"][0], 3)) == (1.515, 1.467) and _in_readmes("1.467")
    assert (round(s["fg", "fa"][0], 3), round(s["fg", "fa"][1], 2)) == (0.767, 3.18)  # from the face: no straight line
    assert [round(next(r["r"] for r in rows if r["a"] == a), 3) for a in (10.0, 60.0, 80.0)] == [1.495, 1.689, 1.935]
    assert all(r["q"] == pytest.approx(1.4907, abs=1e-3) for r in ten)
    mean = [0.5 * (r["ge"] + r["gf"]) for r in ten]  # the two edges averaged give the middle's n
    assert D.slope(sind(mean), sind(TENS))[0] == pytest.approx(1.4907, abs=2e-3)
    assert {(w["x"], w["y"]) for w in step["laws"]} == {("sg", "sa")}
    for o, m, n in (("true", "acrylic", 1.492), ("wide05", "acrylic", 1.449), ("wide1", "acrylic", 1.412),
                    ("plus2", "acrylic", 1.422), ("minus2", "acrylic", 1.580), ("moved", "acrylic", 1.492),
                    ("true", "crown", 1.517), ("wide1", "crown", 1.462), ("minus2", "crown", 1.609)):
        _s, rows = _table("index", outline=o, set_material=m)
        r = next(r for r in rows if r["a"] == 60.0)
        assert r["np"] == pytest.approx(n, abs=1e-3) and r["nc"] == pytest.approx(r["np"], rel=1e-5), (o, m)
        if o not in ("plus2", "minus2"):
            assert r["nd"] == pytest.approx(K.MEDIA[m].n(K.SODIUM), abs=1e-4), (o, m)
    _s, rows = _table("critical", set_light="laser")
    for sgn in (1, -1):
        r = next(r for r in rows if r["a"] == sgn * 42.3)
        assert r["n"] == pytest.approx(1 / sind(42.3), rel=1e-9) and 1.0 < r["P"] < 2.0 and r["b"] * sgn > 0
    pts = [_table("guide", length_m=x)[1] for x in (1.0, 2.0, 10.0, 50.0)]
    _k, k, c = D.slope([p[0]["L"] for p in pts], [p[0]["dB"] for p in pts])
    assert k == pytest.approx(-0.2, abs=1e-5) and c == pytest.approx(-0.343, abs=1e-3)
    r = next(r for r in pts[0] if r["th"] == 30.0)
    assert (r["NA"], r["c"], r["P"]) == pytest.approx((0.5, 86.6025, 86.09), abs=0.01)


# --- a private build ----------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built():
    if not ATLAS_DIR:
        pytest.skip(NO_ATLAS)
    spec = importlib.util.spec_from_file_location("sitelib_s35", HERE.parents[2] / "site" / "sitelib.py")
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


def _point(built, aid, **values):
    """A built point's frames' readings."""
    spec = SPECS[aid]
    keys = {c.get("param", c.get("id")) for c in spec["controls"]}
    vals, i = {**A.defaults(spec), **{k if k in keys else f"set_{k}": v for k, v in values.items()}}, 0
    assert set(vals) == keys
    for c in spec["controls"]:
        i = i * len(c["values"]) + c["values"].index(vals[c.get("param", c.get("id"))])
    mf, man, pool = _manifest(built, aid)
    p = man["points"][i]
    assert p and p[0], (aid, values)
    msgs = headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)
    return [m["meas"] for m, _b in msgs if m.get("type") == "frame"]


def test_built_ways_of_the_lab(built):
    """The labs as the built points give them: part 1's slopes, part 2's index by every outline, part 3's angles, part 4's
    loss and half angle — the numbers the READMEs print."""
    def part1(key="refr", sgn=1, **v):
        r = [m for m in _point(built, "lab.refraction", **v) if sgn * m["alpha"] in TENS]
        return D.slope(sind([m[key] for m in r]), sind([m["alpha"] for m in r]))
    assert round(part1()[0], 4) == 1.4907 and _in_readmes("1.4907")
    for off, sgn, s in ((1.0, 1, "1.480"), (2.0, 1, "1.470"), (5.0, 1, "1.444"), (1.0, -1, "1.501"), (2.0, -1, "1.512"),
                        (5.0, -1, "1.540")):
        assert f"{part1(sgn=sgn, off_mm=off)[0]:.3f}" == s and _in_readmes(s), off
    assert f"{part1('refr_near')[0]:.3f}" == "1.515" and _in_readmes("1.515")
    for o, m, s in (("wide05", "acrylic", "1.449"), ("wide1", "acrylic", "1.412"), ("plus2", "acrylic", "1.422"),
                    ("minus2", "acrylic", "1.580"), ("moved", "acrylic", "1.492"), ("true", "crown", "1.517")):
        r = next(x for x in _point(built, "lab.index", outline=o, material=m) if x["alpha"] == 60.0)
        assert f"{r['chord_in'] / r['chord_out']:.3f}" == s and _in_readmes(s), (o, m)
    for b, li, s in (("acrylic", "lamp", "1.482 (1.489–1.480)"), ("exam", "lamp", "1.473 (1.484–1.471)"),
                     ("acrylic", "laser", "1.485 (1.489–1.484)"), ("exam", "laser", "1.481 (1.487–1.480)"),
                     ("water", "lamp", "1.325 (1.331–1.324)"), ("water", "laser", "1.328 (1.331–1.327)")):
        r = [x for x in _point(built, "lab.critical", block=b, light=li) if x["alpha"] >= 30]
        n1, n10, n03 = (1 / sind(D.falls_below([x["alpha"] for x in r], [x["P_pass"] for x in r], q)) for q in (1.0, 10.0,
                                                                                                                0.3))
        assert f"{n1:.3f} ({n10:.3f}–{n03:.3f})" == s and _in_readmes(s), (b, li, n1, n10, n03)
    r = _point(built, "lab.critical", block="exam", light="lamp", off_mm=1.0)
    a = [D.falls_below(*zip(*[(sgn * x["alpha"], x["P_pass"]) for x in r[::sgn] if sgn * x["alpha"] >= 30]), 1.0)
         for sgn in (1, -1)]
    for v, s in zip((a[0], a[1], 0.5 * (a[0] + a[1])), ("1.458", "1.489", "1.474")):
        assert f"{1 / sind(v):.3f}" == s and _in_readmes(s), (v, s)
    L = [1.0, 2.0, 10.0, 50.0]
    dB = [10 * math.log10(_point(built, "lab.guide", length_m=x)[0]["P_abs"] / 100) for x in L]
    assert D.slope(L, dB)[1] == pytest.approx(-0.2, abs=1e-5)


def test_built_bend_beside_the_measured_points(built):
    """The bend's table of the READMEs as built, and what they say of the measured points: with the 30° launch between the
    two limits (at 3 mm on the edge), with the aperture filled evenly up to 0.3 dB below the lower one; «bare in the
    bend» within two of the paper's own standard deviations for both."""
    even = {}
    for R in (25.0, 13.0, 6.0, 3.0):
        jacket, bare = (_point(built, "bend", radius_mm=R, outside=o)[-1] for o in ("jacket", "bare"))
        for m in (jacket, bare):
            assert m["measured"] == F.MEASURED[R] and m["measured_err"] == F.MEASURED_ERROR[R]
            assert _in_readmes(f"{F.MEASURED[R]:.2f} ± {F.MEASURED_ERROR[R]:.2f}")
            assert max(m[f"err_{k}"] for k in F.LAUNCHES) < 0.115
            s = f"{m['loss_even']:.2f} / {m['loss_wide']:.2f} / {m['loss_narrow']:.2f}"
            assert _in_readmes(s), (R, s)
        assert bare["loss_wide"] - 0.02 < m["measured"] < jacket["loss_wide"], R
        assert m["measured"] < jacket["loss_even"]
        assert max(abs(m["measured"] - bare[k]) for k in ("loss_even", "loss_wide")) < 2 * F.MEASURED_ERROR[R], R
        even[R] = m["measured"] - bare["loss_even"]
    assert [R for R, d in even.items() if d < 0] == [25.0, 13.0, 3.0] and min(even.values()) > -0.3


@pytest.mark.parametrize("aid", list(SPECS))
def test_built_atlases_end_with_every_check(built, aid):
    mf, man, _pool = _manifest(built, aid)
    for i, p in enumerate(man["points"]):
        assert p and p[0], (aid, i)
        data = gzip.decompress((mf.parent / p[0]).read_bytes())
        last = {}
        for _off, m in protocol.iter_stream(data, len(protocol.MAGIC)):
            m = protocol.peek_meta(m)
            if m.get("type") == "check":
                last[m["id"]] = m
        assert last and all(_ok(c) for c in last.values()), (aid, i, [k for k, c in last.items() if not _ok(c)])


def test_built_sizes(built):
    """The budgets (design §4.3): a point under 150 kB, an atlas under 6 MB, the world under 12 MB; the READMEs' total."""
    total = sum(x["bytes_gz"] for k in built.values() for x in k.values())
    assert total < 12e6 and _in_readmes(f"{total / 1e6:.1f}")
    for aid, a in built["atlases"].items():
        _mf, man, _pool = _manifest(built, aid)
        assert a["bytes_gz"] < 6e6 and max(p[1] for p in man["points"]) < 150e3, aid


def test_built_recordings(built):
    """The disc's frames: the captions' numbers and moments as recorded; the last blue light goes before the last red."""
    path = Path(ATLAS_DIR) / V / built["recordings"]["turning"]["file"]
    fr = [m for m, _b in headless.read_stream(gzip.decompress(path.read_bytes())) if m.get("type") == "frame"]
    assert len(fr) == 600 and fr[0]["alpha"] == 0.0 and round(fr[0]["shown"]["P_refl"], 1) == VZ.FACTS["straight"]
    i = min(range(200), key=lambda j: abs(fr[j]["alpha"] - 60.0))
    assert round(fr[i]["shown"]["P_refl"], 1) == pytest.approx(VZ.FACTS["at60"], abs=0.2)
    gone = next(j for j, f in enumerate(fr) if f["way"] == "out" and f["on"] and f["shown"]["refr"] is None)
    assert 20 * 21.5 < gone < 20 * 26 and all(f["shown"]["refr"] is None for f in fr[gone:])
