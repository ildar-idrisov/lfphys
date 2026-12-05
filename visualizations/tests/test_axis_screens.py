# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 step F-L (design ``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`` §5.3), on the toy world
``tests/site_worlds/s97_axis_toy`` (a laser beam, a lens and a screen; its frames are the screen's positions):

* F-L1, frames that are positions: an axis screen (``time: "axis"``, ``axis: {label, unit, measurable}``, stop
  ``{"frames": "all"}``) and an axis lab step (its own atlas, or an axis Explore screen's) are accepted and reach the
  catalogue and the atlases' specs; the registry refuses a clock, a speed, another stop, a missing or malformed
  ``axis``, ``acts: "next"``, an ``axis`` on a screen in time, ``{"frames": "all"}`` on a screen in time, a manual
  stopwatch on an axis step, a step's unknown ``time`` and a step on an Explore screen's atlas that declares its own
  ``time`` or ``axis``; every other atlas keeps its spec's form (no ``axis`` key); ``headless.run_spec`` makes one frame
  at each of the world's ``axis_values()`` (the frame's ``t`` the position), and fails without them, with an unordered
  list, or when ``advance`` leaves the world elsewhere; ``site/atlas.py`` builds the toy's atlases with the axis in the
  manifest, every check ✓, the axis's measurable in every frame, and checks every frame of an axis atlas for its
  instruments' readings (not only the last);
* F-L2, the view switch: the view's ``MODES`` literal is read by ``registry.view_declarations`` and refused unless it is
  two or more of ``registry.VIEW_MODES``, each once;
* F-L3, images in a point: ``headless.quantize_image`` (``rgb6``, ``rgb6sqrt``): codes 0…63 one per byte that the
  existing decoder reads as the 6-bit levels, its measured error at most half a level, its refusals; the registry's
  quantisation checks accept the image encodings, finer ones where an image's is declared safe and nothing coarser; the
  pool keeps the images that several points share once (the toy's planes before the lens, the same for every lens); and
  the measurement behind «one code per byte»: gzip of the toy's images is smaller than of the same codes packed four
  into three bytes.
"""

from __future__ import annotations

import copy
import gzip
import importlib.util
import json
import sys

import numpy as np
import pytest

from lfviz import headless, protocol, registry

VIZ = registry.ROOT
SITE_WORLDS = VIZ / "tests" / "site_worlds"
W = "s97_axis_toy"


def _site(name):
    if f"lfsite_{name}" in sys.modules:
        return sys.modules[f"lfsite_{name}"]
    spec = importlib.util.spec_from_file_location(f"lfsite_{name}", VIZ / "site" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def _extra(monkeypatch):
    monkeypatch.setenv("LFVIZ_EXTRA", str(SITE_WORLDS))


def _viz():
    return registry.load(W)


def _screen(viz, sid):
    return next(s for s in viz["screens"] if s["id"] == sid)


def _run(values, stop=None, clock=None, vid=W, base="bench", **kw):
    msgs = []
    oc = headless.run_spec(vid, base, values, 1, clock or {"axis": True}, stop or {"frames": "all"},
                           emit=lambda m, b=None: msgs.append((m, b)), end_reason="atlas", **kw)
    return msgs, oc


# --- F-L1: the registry --------------------------------------------------------------------------------------------------
def test_the_toys_axis_screens_reach_the_catalogue_and_the_atlases():
    viz = _viz()
    assert registry.check_screens(viz) == []
    sc = {s["id"]: s for s in registry.screens_of(viz)}
    ex = sc["explore"]
    assert ex["time"] == "axis" and ex["acts"] == "now" and ex["frame_dt"] is None and ex["fps"] is None
    assert ex["stop"] == {"frames": "all"} and ex["axis"]["measurable"] == "screen_z"
    steps = {s["id"]: s for s in sc["lab"]["steps"]}
    assert steps["focus"]["shared"] and steps["focus"]["time"] == "axis" and steps["focus"]["axis"] == ex["axis"]
    assert not steps["fine"]["shared"] and steps["fine"]["time"] == "axis" and steps["fine"]["atlas"] == "lab.fine"
    specs = {a["id"]: a for a in registry.atlases_of(viz)}
    assert set(specs) == {"explore", "lab.fine"} and all(a["axis"]["measurable"] == "screen_z" for a in specs.values())
    assert _site("atlas").clock_of(specs["explore"]) == {"axis": True}
    # every atlas in time keeps its spec's form: no axis key, its steps no time key (the keys of the built atlases stay)
    for vid in ("s98_atlas_toy", "u96_lab_toy"):
        v = registry.load(vid)
        assert all("axis" not in a for a in registry.atlases_of(v))
        assert all("time" not in st for s in registry.screens_of(v) if s["kind"] == "lab" for st in s["steps"])


def _refusals(mutate):
    viz = copy.deepcopy(_viz())
    mutate(viz)
    return " | ".join(registry.check_screens(viz))


@pytest.mark.parametrize("mutate,says", [
    (lambda v: _screen(v, "explore").update(fps=20), "declares no ['fps']"),
    (lambda v: _screen(v, "explore").update(frame_dt=0.1, speed=2.0), "declares no ['frame_dt', 'speed']"),
    (lambda v: _screen(v, "explore").update(stop={"world_s": 1.0}), "an axis screen's stop is {'frames': 'all'}"),
    (lambda v: _screen(v, "explore").update(stop={"event": "x", "max_world_s": 1}), "an axis screen's stop is"),
    (lambda v: _screen(v, "explore").pop("axis"), "axis None is {'label': T"),
    (lambda v: _screen(v, "explore")["axis"].update(measurable="Screen Z"), "axis: measurable names"),
    (lambda v: _screen(v, "explore")["axis"].update(colour="red"), "axis {"),
    (lambda v: _screen(v, "explore")["axis"].update(label=7), "axis: label is a T"),
    (lambda v: _screen(v, "explore").update(acts="next"), "an axis screen launches nothing"),
    (lambda v: _screen(v, "explore").update(time="buildup", fps=10), "axis is declared by an axis screen only"),
    (lambda v: _screen(v, "explore").update(time="flight", fps=10, axis=None), "stop {'frames': 'all'} is"),
    (lambda v: _screen(v, "lab")["steps"][1].update(time="buildup"), "time 'buildup' is none of ('flight', 'axis')"),
    (lambda v: _screen(v, "lab")["steps"][0].update(time="axis"), "it does not declare ['time']"),
    (lambda v: _screen(v, "lab")["steps"][0].update(axis={}), "it does not declare ['axis']"),
    (lambda v: (_screen(v, "lab")["instruments"].update(
        sw={"kind": "stopwatch", "label": "a", "unit": "s", "division": 0.01, "manual": True}),
        _screen(v, "lab")["steps"][1]["instruments"].append("sw")), "an axis step (EX3 F-L1) has nothing to time"),
])
def test_the_registry_refuses_what_an_axis_screen_cannot_have(mutate, says):
    assert says in _refusals(mutate)


# --- F-L1: the headless runner and the atlases -----------------------------------------------------------------------------
def test_an_axis_points_frames_are_the_worlds_positions():
    msgs, oc = _run({"f_mm": 50.0})
    sim = _viz()["simulation"](headless.resolve(_viz(), "bench", {"f_mm": 50.0}), 1, lambda *a: None)
    zs = sim.axis_values()
    ts = [m["t"] for m, _b in msgs if m["type"] == "frame"]
    assert ts == zs and oc.frames == len(zs) == 17 and oc.t_end == zs[-1]
    assert msgs[-1][0]["type"] == "end" and oc.check_counts()["failed"] == 0 and oc.check_counts()["ok"] == 2
    assert all(m["meas"]["screen_z"] == pytest.approx(m["t"] - 60.0) for m, _b in msgs if m["type"] == "frame")
    # the fine planes (the lab's own atlas): around the focus only
    msgs, _oc = _run({"planes": "fine"})
    assert len([1 for m, _b in msgs if m["type"] == "frame"]) == 17


def test_an_axis_run_fails_without_proper_positions(monkeypatch):
    with pytest.raises(headless.RunFailed, match="axis_values"):  # a world in time has no positions
        _run({}, vid="s98_atlas_toy", base="field")
    with pytest.raises(ValueError, match="takes no script"):
        _run({}, stop={"world_s": 1.0})
    with pytest.raises(ValueError, match="takes no script"):
        _run({}, script=[{"at": 0.1, "cmd": "speed", "args": {"value": 2}}])
    sim = _viz()["simulation"]
    monkeypatch.setattr(sim, "axis_values", lambda self: [0.0, 10.0, 10.0])
    with pytest.raises(headless.RunFailed, match="increase strictly"):
        _run({})
    monkeypatch.undo()
    monkeypatch.setenv("LFVIZ_EXTRA", str(SITE_WORLDS))
    monkeypatch.setattr(sim, "advance", lambda self, t: None)  # the screen never moves
    with pytest.raises(headless.RunFailed, match="sets its t to z"):
        _run({})
    monkeypatch.undo()
    monkeypatch.setenv("LFVIZ_EXTRA", str(SITE_WORLDS))
    frame = sim.frame

    def bad_middle(self):  # a ✗ at one position only, ✓ at the last: in time it would pass, on an axis it fails
        meta, blobs = frame(self)
        if self.t == 30.0:
            self.emit({"type": "check", "t": self.t, "id": "light", "label": "light", "value": 2.0, "ref": 1.0,
                       "rel": 1.0, "tol": 1e-12})
        return meta, blobs
    monkeypatch.setattr(sim, "frame", bad_middle)
    with pytest.raises(headless.RunFailed, match=r"a check ends ✗ at a position: \['light \(world 1\) at z = 30'\]"):
        _run({})


class _World:
    def __init__(self, zs):
        self.zs = zs

    def axis_values(self):
        return self.zs


def test_the_positions_are_checked():
    assert headless.axis_values(_World([-2, 0.5, 3])) == [-2.0, 0.5, 3.0]  # any coordinate of the world's, increasing
    for zs, says in (([], "no position"), ([0.0, float("nan")], "not finite"), ([0.0, float("inf")], "not finite"),
                     ([1.0, 1.0], "increase strictly"), ([2.0, 1.0], "increase strictly"), ("ab", "a list of numbers"),
                     (None, "a list of numbers")):
        with pytest.raises(ValueError, match=says):
            headless.axis_values(_World(zs))
    with pytest.raises(ValueError, match="defines axis_values"):
        headless.axis_values(object())


def test_the_toys_atlases_build_with_the_axis_and_the_pool(tmp_path):
    A = _site("atlas")
    entries, problems, _w = A.build_world(W, tmp_path)
    assert problems == [] and [e["id"] for e in entries] == ["explore", "lab.fine"]
    man = {e["id"]: json.loads((tmp_path / W / e["file"]).read_text(encoding="utf-8")) for e in entries}
    ex = man["explore"]
    assert ex["frame_dt"] is None and "fps" not in ex and ex["stop"] == {"frames": "all"}
    assert ex["axis"]["measurable"] == "screen_z" and ex["checks"]["failed"] == 0 and ex["checks"]["ok"] > 0
    assert ex["quant"]["frame.img"]["enc"] == "rgb6" and ex["quant"]["frame.img"]["max_rel"] <= 0.5 / 63 + 1e-12
    # the pool: the four planes before the lens are the same images for both lenses of a laser (EX3 F-L3)
    assert "pool" in ex
    folder = tmp_path / W / "atlas" / "explore"
    pool = headless.read_pool_file((folder / ex["pool"]["file"]).read_bytes())
    pooled_frames = 0
    for name, _n, state in ex["points"]:
        assert state == 0
        items = headless.read_stream((folder / name).read_bytes(), raw=True, pool=pool)
        frames = [m for m, _b in items if m["type"] == "frame"]
        assert all(np.isfinite(m["meas"]["screen_z"]) for m in frames)
        pooled = [m["t"] for m in frames if any("pool" in d for d in m.get("blobs", []))]
        assert pooled == [0.0, 15.0, 30.0, 45.0]
        pooled_frames += len(pooled)
    assert pooled_frames == 16 and len(pool) == 8  # 2 lasers × 4 planes, each stored once for the two lenses
    # the lab's own axis atlas and its law: the focus behind the 100 mm lens, the beam parameter's closed form
    fine = man["lab.fine"]
    sim = _viz()["simulation"](headless.resolve(_viz(), "bench", {"f_mm": 100.0, "planes": "fine"}), 1, lambda *a: None)
    assert fine["references"]["focus"]["value"] == pytest.approx(sim.z_focus - 60.0, rel=1e-12)
    assert fine["axis"]["measurable"] == "screen_z" and fine["checks"]["failed"] == 0


def _frame(t, meas):
    return ({"type": "frame", "t": t, "meas": meas}, {})


def test_an_axis_atlas_reads_every_frame_and_carries_its_measurable():
    A = _site("atlas")
    spec = next(a for a in registry.atlases_of(_viz()) if a["id"] == "lab.fine")
    msgs = [_frame(0.0, {"screen_z": 1.0, "spot_w": 0.1}), _frame(1.0, {"screen_z": 2.0, "spot_w": None}),
            _frame(2.0, {"screen_z": None, "spot_w": 0.1})]
    un = A.unread(_viz(), spec, msgs)  # a middle frame too, not only the last
    assert len(un) == 2 and "instrument spot has nothing to read at t = 1 " in un[0] \
        and "instrument bench has nothing to read at t = 2 " in un[1]
    assert A.axis_problems(spec, msgs) == ["the axis's measurable 'screen_z' is not a finite number at the frames t = [2.0]"]
    in_time = {**spec}
    in_time.pop("axis")  # an atlas in time: only its last frame, and no axis
    un = A.unread(_viz(), in_time, msgs)
    assert len(un) == 1 and "instrument bench has nothing to read at the point's end" in un[0]
    assert A.axis_problems(in_time, msgs) == []
    probs = A.check_declarations(_viz(), {**spec, "axis": {**spec["axis"], "measurable": "nowhere"}},
                                 {"measurables": [{"id": "screen_z"}, {"id": "spot_w"}]})
    assert any("axis: its measurable 'nowhere'" in p for p in probs)


# --- F-L2: the view's modes -----------------------------------------------------------------------------------------------
def test_the_views_modes(monkeypatch):
    viz = _viz()
    assert registry.view_declarations(viz)["modes"] == ["2d", "3d"]
    assert "modes" not in registry.view_declarations(registry.load("s98_atlas_toy"))  # its form as before
    js = registry._view_js(viz)
    for bad in ('["2d"]', '["2d", "4d"]', '["3d", "3d"]'):
        monkeypatch.setattr(registry, "_view_js", lambda v, b=bad: js.replace('export const MODES = ["2d", "3d"]',
                                                                             f"export const MODES = {b}"))
        assert "the view's MODES" in " | ".join(registry.check_screens(viz)), bad
    monkeypatch.setattr(registry, "_view_js", lambda v: js.replace('["2d", "3d"]', '["3d", "2d"]'))
    assert registry.check_screens(viz) == []


# --- F-L3: images in a point ---------------------------------------------------------------------------------------------
def _levels(codes, lo, hi, sqrt=False):
    v = codes.astype(np.float64) / 63
    return (hi * v * v if sqrt else lo + v * (hi - lo)).astype(np.float32)


def test_an_image_quantised_to_six_bits():
    rng = np.random.default_rng(3)
    img = rng.uniform(0.2, 7.5, (20, 30, 3))
    q = headless.quantize_image(img, "rgb6")
    assert q.codes.dtype == np.uint8 and q.codes.shape == img.shape and q.codes.max() == 63 and q.codes.min() == 0
    lo, hi = q.q["lo"], q.q["lo"] + q.span
    assert q.q["enc"] == "lin" and q.q["bits"] == 6 and lo <= img.min() and hi >= img.max()
    assert q.q["hi"] == pytest.approx(lo + (hi - lo) * 255 / 63, rel=1e-12)
    dec = protocol.dequantize(q.codes, "u1", q.q)  # the existing decoder, unchanged
    ref = _levels(q.codes, lo, hi)
    assert np.max(np.abs(dec.astype(np.float64) - ref) / np.spacing(np.abs(ref))) <= 2  # the 6-bit levels, to float32
    err = np.abs(dec.astype(np.float64) - img).max()
    assert err == pytest.approx(q.max_err) and err <= (hi - lo) / 126 * (1 + 1e-6)
    # through the format: encoded and decoded as an ordinary quantised u1 blob
    meta, blobs = protocol.decode(protocol.encode({"type": "frame", "t": 0.0}, {"img": q}))
    assert meta["blobs"][0]["dtype"] == "u1" and np.array_equal(blobs["img"], dec)
    # the square-root scale: from 0, negative values clipped
    img2 = img.copy()
    img2[0, 0, 0] = -1.0
    s = headless.quantize_image(img2, "rgb6sqrt")
    assert s.q["enc"] == "sqrt" and s.q["lo"] == 0.0 and s.codes[0, 0, 0] == 0
    ds, rs = protocol.dequantize(s.codes, "u1", s.q), _levels(s.codes, 0.0, s.span, sqrt=True)
    assert np.max(np.abs(ds.astype(np.float64) - rs) / np.spacing(np.abs(rs))) <= 2
    # a constant image, and what is refused
    c = headless.quantize_image(np.full((4, 4, 3), 2.5), "rgb6")
    assert (c.codes == 0).all() and np.all(protocol.dequantize(c.codes, "u1", c.q) == np.float32(2.5))
    for bad in (np.zeros((4, 4)), np.zeros((4, 4, 4)), np.full((2, 2, 3), np.nan), np.full((2, 2, 3), np.inf)):
        with pytest.raises(ValueError):
            headless.quantize_image(bad, "rgb6")
    with pytest.raises(ValueError):
        headless.quantize_image(img, "u8")


def test_the_packer_and_the_registry_take_the_image_encodings():
    pk = headless.Packer({"frame.img": "rgb6"})
    meta, blobs = pk.packed({"type": "frame", "t": 0.0}, {"img": np.linspace(0, 1, 48).reshape(4, 4, 3), "x": np.ones(3)})
    assert isinstance(blobs["img"], protocol.Quantized) and blobs["img"].q["bits"] == 6
    assert not isinstance(blobs["x"], protocol.Quantized) and pk.quant["frame.img"]["enc"] == "rgb6"
    assert registry._check_quantize({"frame.img": "rgb6", "frame.b": "rgb6sqrt"}) == []
    assert registry._check_quantize({"frame.img": "rgb6:all"}) != []
    safe = registry._quant_safe
    assert safe("rgb6", "rgb6") and safe("u8", "rgb6") and safe("u16:all", "rgb6") and safe("u16sqrt", "rgb6sqrt")
    assert not safe("rgb6", "u8") and not safe("rgb6sqrt", "rgb6") and not safe("u8sqrt", "rgb6") \
        and not safe("rgb6", None) and not safe("u8:col", "rgb6")


def test_one_code_per_byte_compresses_better_than_packed_codes():
    """The measurement behind «one code per byte» (the design's «packed» is not what its own budget measured): gzip -9
    of the toy's images (96² and 48², sharp and blurred) is smaller with one 6-bit code per byte than with four codes
    packed into three bytes."""
    sim = _viz()["simulation"](headless.resolve(_viz(), "bench", {"f_mm": 50.0}), 1, lambda *a: None)

    def pack(codes):
        v = codes.ravel().astype(np.uint32)
        v = np.concatenate([v, np.zeros((-len(v)) % 4, np.uint32)]).reshape(-1, 4)
        w = v[:, 0] | (v[:, 1] << 6) | (v[:, 2] << 12) | (v[:, 3] << 18)
        return np.stack([w & 255, (w >> 8) & 255, (w >> 16) & 255], -1).astype(np.uint8)

    one = packed = 0
    for z in sim.axis_values():  # the strip's bytes, what the budget counts (a near-empty image of ~100 B can go either way)
        codes = headless.quantize_image(sim.image(z)[0], "rgb6").codes
        a, b = (len(gzip.compress(x.tobytes(), 9)) for x in (codes, pack(codes)))
        one, packed = one + a, packed + b
    assert one < 0.9 * packed, (one, packed)
