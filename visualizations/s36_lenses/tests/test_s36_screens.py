# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S36's screens (design ``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`` §2.3, §2.4, §6; step W-S36a):
Explore «Lens and screen» (an axis screen: the strip's positions) and Watch «A flash through the lens».

* every grid point of the Explore atlas builds with every check ✓ (the built atlas when it is here with the key the
  code would build, ``LFVIZ_RECORDINGS`` or ``visualizations/recordings``; else four points chosen to span the grid,
  computed by the atlas's own runner, ``headless.run_spec``), every position a frame, the readouts the header declares;
* the strip: the screens before the lenses are the same for every lens at a picture's distance (the pool shares them);
  at the smallest blur the image's light is the lens's (the window holds it all);
* the Watch's captions against the recording: «by 14.6 ps for green light» is the run's glass delay; each caption no
  later than what it describes (the front reaches the glass after the second, the sharpest image after the third, and
  has passed it by the fourth)."""

import gzip
import itertools
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "site"))
import sitelib  # noqa: E402

from lfviz import headless, registry  # noqa: E402
from s36_lenses.engine import bench as B  # noqa: E402
from s36_lenses.viz import VIZ  # noqa: E402

V = "s36_lenses"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
AXIS = {"axis": True}
STOP = {"frames": "all"}


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def _index():
    try:
        return json.loads((REC / V / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _built(aid):
    """The built atlas's points ({index: [(meta, blobs), …]}) when it is here with the key the code would build."""
    try:
        want = next(a["key"] for a in sitelib.planned_world(V)["atlases"] if a["id"] == aid)
        entry = next(a for a in _index()["atlases"] if a["id"] == aid)
        if entry["key"] != want:
            return None
        mf = REC / V / entry["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
    except (OSError, ValueError, StopIteration, KeyError, TypeError):
        return None
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    base = headless.read_stream((mf.parent / man["base"]["file"]).read_bytes(), pool=pool)[0]
    out = {}
    for i, p in enumerate(man["points"]):
        if p and p[0]:
            msgs = headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)
            out[i] = [headless.merge_header(base, (m, b)) if m.get("type") == "header" else (m, b) for m, b in msgs]
    return out, man


def _computed(spec, values):
    msgs = []
    vals = {**spec["fixed"], **registry.expand_values(spec["controls"], values)}  # as site/atlas.py runs a point
    oc = headless.run_spec(V, spec["preset"], vals, spec["seed"], AXIS, STOP,
                           emit=lambda m, b=None: msgs.append((m, b)), end_reason="atlas")
    return oc, msgs


# --- the registry -----------------------------------------------------------------------------------------------------
def test_the_screens_as_declared():
    viz = registry.load(V)
    assert not registry.check(viz)
    ex = SPECS["explore"]
    assert len(_grid(ex)) == 108 and ex["stop"] == STOP and ex.get("axis", {}).get("measurable") == "screen_z"
    sc = next(s for s in VIZ["screens"] if s["id"] == "explore")
    ids = {m["id"] for m in __import__("s36_lenses.viz", fromlist=["MEASURABLES"]).MEASURABLES}
    assert set(sc["readouts"]) <= ids
    # the compound control sets every lens parameter of the schema, one value per lens set
    assert [c.get("param", c.get("id")) for c in sc["controls"]] == ["d_mm", "lens", "iris_mm"]  # the distance
    # first: Lab part 2b's fit needs the picture's distance varied (and a test that steps the first control varies it)
    lens = next(c for c in sc["controls"] if c.get("id") == "lens")
    assert lens["values"] == list(B.LENS_SETS) and all(len(v) == 6 for v in lens["sets"].values())
    schema_ids = {p.id for p in VIZ["schema"].params}
    assert set(lens["sets"]) <= schema_ids and "l1_gap" not in lens["sets"]


# --- every grid point -------------------------------------------------------------------------------------------------
SAMPLE = [{"lens": "biconvex", "d_mm": 300.0, "iris_mm": 10.0}, {"lens": "biconcave", "d_mm": 60.0, "iris_mm": 25.0},
          {"lens": "two", "d_mm": 1000.0, "iris_mm": 5.0}, {"lens": "dense_flint", "d_mm": 150.0, "iris_mm": 25.0}]


def _check_point(values, msgs):
    checks = {}
    for m, _b in msgs:
        if m.get("type") == "check":
            st = headless.check_state(m)
            checks.setdefault(m["id"], []).append(st)
    assert not any("failed" in v for v in checks.values()), (values, checks)
    assert {"paraxial", "axial_light", "sampling"} <= set(checks), (values, sorted(checks))
    hdr = next(m for m, _b in msgs if m.get("type") == "header")
    frames = [m for m, _b in msgs if m.get("type") == "frame"]
    assert [f["z"] for f in frames] == hdr["bench"]["positions"]  # every position a frame, in order
    assert all(f["meas"]["screen_z"] == f["z"] for f in frames) and [f["k"] for f in frames] == list(range(len(frames)))
    planes = [m for m, _b in msgs if m.get("type") == "plane"]
    assert [p["z"] for p in planes] == hdr["bench"]["positions"]
    kinds = [f["kind"] for f in frames]
    assert kinds == sorted(kinds, key=lambda k: k != "free")  # the screens before the lenses come first
    return hdr, frames


def test_every_grid_point_builds_with_every_check_ok():
    spec = SPECS["explore"]
    got = _built("explore")
    if got is not None:
        points, man = got
        assert len(points) == 108 and not man.get("refused")
        for i, values in enumerate(_grid(spec)):
            _check_point(values, points[i])
        return
    for values in SAMPLE:
        oc, msgs = _computed(spec, values)
        assert oc.check_counts()["failed"] == 0
        _check_point(values, msgs)


def test_the_screens_before_the_lens_are_the_same_for_every_lens():
    got = _built("explore")
    if got is None:
        pytest.skip("the atlas is not built here with the current key (site/record.py --world s36_lenses)")
    points, _man = got
    grid = _grid(SPECS["explore"])
    seen, n_same = {}, 0
    for i, values in enumerate(grid):
        for m, b in points[i]:
            if m.get("type") == "plane" and m["kind"] == "free":  # the same picture's distance and screen: one image
                key = (values["d_mm"], m["z"])
                if key in seen:
                    assert np.array_equal(seen[key], b["img"]), key
                    n_same += 1
                else:
                    seen[key] = b["img"]
    assert n_same > 600  # of the 846 screens before the lenses, all but the first of each distance and place


def test_the_strip_at_the_sharpest_image_holds_the_lens_light():
    """At the smallest blur of the default bench (d 300 mm, iris 10 mm) the window holds all the light through the lens
    (the image is 20 mm high): the light there equals the transmitted share of what enters the iris, and the image's
    traced magnification is within 2 % of the paraxial one (the distortion and the shift of the best focus)."""
    spec = SPECS["explore"]
    got = _built("explore")
    values = SAMPLE[0]
    if got is not None:
        msgs = got[0][_grid(spec).index(values)]
    else:
        _oc, msgs = _computed(spec, values)
    frames = [m for m, _b in msgs if m.get("type") == "frame"]
    hdr = next(m for m, _b in msgs if m.get("type") == "header")
    zb = hdr["bench"]["z_best"]
    f = min(frames, key=lambda f: abs(f["z"] - zb))
    me = f["meas"]
    assert me["blur"] < 0.1 and me["d_best"] == pytest.approx(zb, abs=1e-4)
    assert me["m_img"] == pytest.approx(me["m_par"], rel=0.02) and me["m_img"] < 0
    assert 85.0 < me["trans"] < 93.0  # two Fresnel reflections of 4.2 % and the bulk
    behind = [g for g in frames if g["kind"] == "lens"]
    assert max(g["meas"]["light"] for g in behind) == pytest.approx(me["light"], rel=2e-3)
    # the F's height on the screen nearest the smallest blur (a whole millimetre, up to 0.5 mm from it: the marks' rays
    # still converge or part there by about 0.1 mm per mm) against the traced magnification at the smallest blur
    assert me["image_h"] == pytest.approx(24.0 * abs(me["m_img"]), rel=5e-3)


# --- Watch ------------------------------------------------------------------------------------------------------------
def _story():
    rec = next(r for r in VIZ["recordings"] if r["id"] == "flash")
    idx = _index()
    try:
        want = next(r["key"] for r in sitelib.planned_world(V)["recordings"] if r["id"] == "flash")
        entry = next(r for r in idx["recordings"] if r["id"] == "flash")
        if entry["key"] == want:
            return rec, headless.read_stream((REC / V / entry["file"]).read_bytes())
    except (OSError, ValueError, StopIteration, KeyError, TypeError):
        pass
    msgs = []
    headless.run_spec(V, rec["preset"], None, rec["seed"], {"fps": rec["fps"], "speed": rec["speed"]},
                      {"seconds": rec["seconds"]}, rec.get("script"), emit=lambda m, b=None: msgs.append((m, b)),
                      captions=rec.get("captions"))
    return rec, msgs


def test_the_flash_captions_against_the_recording():
    rec, msgs = _story()
    caps = [m for m, _b in msgs if m["type"] == "caption"]
    assert [c["at"] for c in caps] == [c["at"] for c in rec["captions"]]
    checks = {m["id"]: m for m, _b in msgs if m["type"] == "check"}
    assert headless.check_state(checks["glass_delay"]) == "ok" and headless.check_state(checks["fan_paths"]) == "ok"
    assert round(checks["glass_delay"]["value"], 1) == rec["captions"][1]["text"].args["ps"] == 14.6
    hdr = next(m for m, _b in msgs if m["type"] == "header")
    planes = [(m, b) for m, b in msgs if m["type"] == "plane"]
    frames = [m for m, _b in msgs if m["type"] == "frame"]
    fps = rec["fps"]

    def front(at):  # the group path the light has reached at the played second ``at``
        return frames[int(round(at * fps))]["front"]

    B_ = hdr["bench"]
    to_iris = B_["iris"]["z"] - B_["picture"]["z"]
    sharp = min(planes, key=lambda p: abs(p[0]["z"] - B_["z_best"]))
    arr = np.asarray(sharp[1]["arr"], float)
    first, last = np.nanmin(arr), np.nanmax(arr)
    at = [c["at"] for c in rec["captions"]]
    assert front(at[1]) < to_iris < front(at[2])  # the glass is reached after the second caption, before the third
    assert front(at[2]) < first  # the image forms after the third
    assert front(at[3]) > last  # and has formed, all of it, by the fourth
    assert front(rec["seconds"] - 1 / fps) > max(np.nanmax(np.asarray(b["arr"], float)) for _m, b in planes
                                                 if np.isfinite(np.asarray(b["arr"], float)).any()) * 0.98
    assert rec["captions"][0].get("hold")


# --- Explore «The eye» and the views (W-S36b) -------------------------------------------------------------------------
EYE_SAMPLE = [{"scene": "direct", "pupil_mm": 4.0, "filter": "white"},
              {"scene": "mag80", "pupil_mm": 4.0, "filter": "white"},
              {"scene": "aerial", "pupil_mm": 2.0, "filter": "green"}]


def _eye_points():
    spec = SPECS["eye"]
    got = _built("eye")
    grid = _grid(spec)
    if got is not None:
        return {i: got[0][i] for i in range(len(grid))}, grid
    out = {}
    for v in EYE_SAMPLE:
        msgs = []
        vals = {**spec["fixed"], **registry.expand_values(spec["controls"], v)}
        headless.run_spec(V, spec["preset"], vals, spec["seed"], AXIS, STOP,
                          emit=lambda m, b=None: msgs.append((m, b)), end_reason="atlas")
        out[grid.index(v)] = msgs
    return out, grid


def test_the_eye_screen_points():
    """Every point of Explore «The eye» (an axis screen over the accommodation, 0 … 10 D and the sharpest value): a
    retinal image and a visual field per frame, the readouts, no check failed; the sharpest accommodation is a frame
    and its blur near the point's smallest."""
    points, grid = _eye_points()
    assert len(grid) == 30
    for i, msgs in points.items():
        frames = [m for m, _b in msgs if m.get("type") == "frame"]
        ret = [(m, b) for m, b in msgs if m.get("type") == "retina"]
        checks = [m for m, _b in msgs if m.get("type") == "check"]
        assert len(frames) == len(ret) >= 11 and all(headless.check_state(c) != "failed" for c in checks), grid[i]
        accs = [f["meas"]["acc"] for f in frames]
        assert accs == sorted(accs) and accs[0] == 0.0 and accs[-1] == 10.0
        # the sharpest accommodation (the exact rays at 555 nm) is a frame, and its white-light blur is near the
        # point's smallest (white light focuses a little elsewhere: the eye's chromatic aberration)
        auto = frames[0]["meas"]["acc_auto"]
        at_auto = next(f for f in frames if abs(f["meas"]["acc"] - auto) < 1e-3)["meas"]["retina_blur"]
        least = min(f["meas"]["retina_blur"] for f in frames)
        assert at_auto <= 1.6 * least, (grid[i], at_auto, least)
        assert ret[0][1]["img"].shape[-1] == 3 and ret[0][1]["field"].shape[-1] == 3
    # the magnifier: the «F» on the retina three times as large as seen from 250 mm (design §2.4: ×3.06 for the whole
    # picture at the d line), the eye accommodating about 2.1 D at 555 nm, 4.0 D at 250 mm
    meas = {}
    for i, msgs in points.items():
        if grid[i]["pupil_mm"] == 4.0 and grid[i]["filter"] == "white":
            frames = [m for m, _b in msgs if m.get("type") == "frame"]
            meas[grid[i]["scene"]] = min(frames, key=lambda f: f["meas"]["retina_blur"])["meas"]
    assert meas["mag80"]["f_retina"] / meas["direct"]["f_retina"] == pytest.approx(3.04, abs=0.05)
    assert meas["direct"]["f_retina"] == pytest.approx(1.546, abs=0.01)
    assert meas["mag80"]["acc"] == pytest.approx(2.10, abs=0.1) and meas["direct"]["acc"] == pytest.approx(4.0, abs=0.1)


def test_the_view_offers_2d_and_3d():
    decl = registry.view_declarations(registry.load(V))
    assert decl.get("modes") == ["2d", "3d"]
