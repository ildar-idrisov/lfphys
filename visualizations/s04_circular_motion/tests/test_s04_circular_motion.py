# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S04's bench, worlds and screens (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.3; README.md of
this folder).

Fast (always): the registry's checks; the bench is a bench (a task sheet, no questions, the teacher's variants on the
grid; the laws are data the world computes); the run in segments of whole turns is the run in one segment (the past is
never recomputed); the same pendulum without air drag keeps its circle (one turn against the closed form 2π/φ̇); the
cut flight lands on the line of its velocity and agrees with its second method; a few points of every screen built
as the atlas builds them, every check ✓ and the stop by its rule; the light gate (a vertical beam through the ball's
start position, review R-AB4a S-1) against its closed forms on drag-free circles and on the spiral; the bench's ways on
those points (the pivot's height above the paper taken for h; 20 turns of the light ball; the gate's first period; the
period depending on h only; the gate's kept period after the ball has left its beam); the Watch captions' numbers
against runs of their presets; the README's numbers (the bands, the lab's slope and its range, the stopwatch's way, the
history bound, the Earth's estimate, the ball's height above the paper).

With ``LFVIZ_S04_ATLAS=<a recordings folder>`` (a private build of ``site/record.py --world s04_circular_motion``, or CI's
record job): the files of the keys this code expects (``index.json`` against ``sitelib.planned_world``; a missing or stale
one fails); every built point ends with every check ✓ and by its stop rule; every way of the bench on the built atlases
(the light gate's fresh, kept and missing periods); Explore's two forces at every frame (S-3); the checks' ranges the
README quotes; the dynamometer part on the conical pendulum's atlas; the Watch captions against the recordings' own
results."""

from __future__ import annotations

import gzip
import itertools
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
import sitelib  # noqa: E402

from lfphys.core.mechanics import Medium  # noqa: E402
from lfviz import headless, registry  # noqa: E402
from s04_circular_motion import viz as VZ  # noqa: E402
from s04_circular_motion.engine import bench as B  # noqa: E402

V = "s04_circular_motion"
VIZ = registry.load(V)
SPECS = {s["id"]: s for s in registry.atlases_of(VIZ)}
ATLAS_DIR = os.environ.get("LFVIZ_S04_ATLAS")
BUILT = pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_S04_ATLAS=<recordings folder of a private build>")


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def _run(aid, values):
    spec = SPECS[aid]
    msgs = []
    oc = headless.run_spec(V, spec["preset"], A.params_of(spec, values), spec["seed"], A.clock_of(spec), spec["stop"],
                           emit=lambda m, b=None: msgs.append(m), end_reason="atlas")
    return oc, msgs


def _checks(msgs):
    out = {}
    for m in msgs:
        if m.get("type") == "check":
            out[m["id"]] = m
    return out


def _events(msgs, kind):
    return [m for m in msgs if m.get("type") == "event" and m.get("kind") == kind]


def _frame_from(msgs, t):
    """The first frame at or after the world time t (the student's cursor at an event)."""
    return next(m for m in msgs if m.get("type") == "frame" and m["t"] >= t - 1e-12)


def _assert_point(msgs, spec):
    c = _checks(msgs)
    failed = [k for k, m in c.items() if m.get("ok") is False
              or (m.get("ok") is None and not m.get("info") and m.get("rel") is not None
                  and abs(m["rel"]) > m.get("tol", 1e-9))]
    assert not failed, [(k, c[k].get("value"), c[k].get("ref")) for k in failed]
    frames = [m for m in msgs if m.get("type") == "frame"]
    stop = spec["stop"]
    if "world_s" in stop:
        assert frames[-1]["t"] == pytest.approx(stop["world_s"], abs=1e-9)
    else:
        ev = _events(msgs, stop["event"])
        assert ev, f"the stop event {stop['event']} was not reached"
        assert frames[-1]["t"] >= ev[0]["t"] + stop["after_s"] - 1e-9


# --- the registry, the task sheet ---------------------------------------------------------------------------------------
def test_the_world_passes_the_registry_and_its_bench_is_a_bench():
    assert registry.check(VIZ) == [] and not registry.check_screens(VIZ)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"]
    for v in ws["variants"]:  # computed in the atlases: every preselected value on its step's grid
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    # the task sheet's numbers are the bench's
    b0, b1 = ws["bench"][0].msgid, ws["bench"][1].msgid
    assert "67.4 g" in b0 and "6.0 g" in b0 and "0.10–0.25 m" in b0 and "10 mm" in b0
    assert f"{B.ball('steel').mass * 1e3:.1f}" == "67.4" and f"{B.ball('wood').mass * 1e3:.1f}" == "6.0"
    assert f"g = {B.G:.4f} m/s²" in b1 and VZ.G_TEXT == f"{B.G:.4f}" and B.GAP == 0.010
    rs = next(c for c in VZ.STEPS[0]["controls"] if c.get("param") == "r_m")["values"]
    assert (rs[0], rs[-1]) == (0.1, 0.25)
    # nothing judged: the laws are data the world computes
    for st in VZ.STEPS:
        refs = [VZ.Simulation.lab_reference(st["id"], {}, {}, law["reference"]) for law in st["laws"]]
        assert all(r["kind"] in ("closed form", "engine") and 0.99 < r["value"] <= 1.0 for r in refs)
        # «Computed for this bench» lists them one under another: each says which it is (AB3's merge review C2)
        assert len({json.dumps(r["label"]) for r in refs}) == len(refs)


def test_the_lab_s_computed_slope_is_the_readme_s():
    """README §1 (review R-AB4a S-5): «Computed for this bench» over the lab's grid: the light gate's first period on 15
    of the 16 set-ups, the slope 0.99967, the set-ups' own ratios 0.99089–0.99977; the dynamometer's 1 − ρ_air/ρ_ball."""
    st = VZ.STEPS[0]
    vals = {c.get("param") or c["id"]: c["values"] for c in st["controls"]}
    vals.update({k: v for c in st["controls"] for k, v in (c.get("sets") or {}).items()})
    ref = VZ.Simulation.lab_reference("force", {}, vals, "slope_bench")
    a = ref["how"].args
    assert (a["n"], a["N"]) == (15, 16)
    assert f"{ref['value']:.5f}" == "0.99967" and (f"{a['a']:.5f}", f"{a['b']:.5f}") == ("0.99089", "0.99977")
    d = VZ.Simulation.lab_reference("dyn", {}, {}, "pull_slope")["how"].args
    assert (f"{d['s']:.5f}", f"{d['w']:.5f}") == ("0.99985", "0.99828")


def test_the_refusals():
    from lfviz.errors import Refusal
    base = dict(SCHEMA_DEFAULTS)
    for bad in ({"r_m": 0.2, "r_rel": 0.4}, {"r_m": 0.0, "r_rel": 0.0}, {"r_m": 0.46, "r_rel": 0.0},
                {"r_m": 0.01, "r_rel": 0.0}):
        with pytest.raises(Refusal):
            VZ.Simulation.check_params({**base, **bad})


SCHEMA_DEFAULTS = VZ.SCHEMA.resolve("bench", {})[0]


# --- the engine's bench ---------------------------------------------------------------------------------------------------
def test_segments_of_whole_turns_are_the_run_in_one_segment():
    """A run made of short segments (each started from the last pass of the gate) gives the run of one long segment:
    the same laps, positions and the same work of the drags, within the integration's tolerance."""
    one = B.Spiral("steel", 0.5, 0.2)
    many = B.Spiral("steel", 0.5, 0.2, first_s=4.0)
    many.seg_s = 4.0
    laps1, lapsm = one.laps_until(20.0), many.laps_until(20.0)
    assert len(laps1) == len(lapsm) >= 14 and len(many.segs) >= 5
    assert np.max(np.abs(np.array(laps1) - np.array(lapsm))) < 1e-9
    for t in (3.0, 9.5, 17.25, 20.0):
        a, b = one.state(t), many.state(t)
        assert np.max(np.abs(a["r"] - b["r"])) < 1e-9 * 0.5 and np.max(np.abs(a["W"] - b["W"])) < 1e-12
    s = many.samples(-1.0, 20.0)
    assert s["t"].size == 1201 and many.residual(s) < VZ.TOL_LEDGER
    k = len(many.segs)
    many.ensure(20.0), many.state(12.0)
    assert len(many.segs) == k  # nothing recomputed when asked again


def test_the_drag_free_circle_is_kept_and_the_closed_forms_hold():
    for kind, l, r in (("steel", 0.5, 0.2), ("wood", 1.0, 0.25), ("steel", 0.3, 0.18)):
        p = B.pendulum(kind, l, drag=False)
        th = math.degrees(math.asin(r / l))
        sw = p.conical(radius=r, t_end=3.2 * p.conical_period(th))
        laps = sw.events["lap"]
        assert len(laps) == 3
        assert laps[0]["t"] == pytest.approx(p.conical_period(th), rel=1e-9)
        assert all(abs(x["radius"] - r) < 1e-9 * l for x in laps)
        # the point ball in vacuum: 2π√(h/g) and m g L/h (the engine's own closed forms, at a tiny ball)
    tiny = B.O.Pendulum(B.O.Bob.sphere(1e-4, 7850.0), 0.5, g=B.G)
    h = math.sqrt(0.5 ** 2 - 0.2 ** 2)
    assert tiny.conical_period(math.degrees(math.asin(0.4))) == pytest.approx(2 * math.pi * math.sqrt(h / B.G), rel=1e-7)


def test_the_cut_flight_keeps_the_plane_of_its_velocity_and_agrees_with_its_second_method():
    for kind, r, mark in (("steel", 0.2, 90), ("wood", 0.1, 270), ("steel", 0.1, 0)):
        sp = B.Spiral(kind, 0.5, r, first_s=1.3 * B.pendulum(kind, 0.5, drag=False).conical_period(
            math.degrees(math.asin(r / 0.5))))
        c = B.Cut(sp, mark)
        assert sp.azimuth(c.t_cut) == pytest.approx(mark, abs=1e-7) or (mark == 0 and sp.azimuth(c.t_cut) > 359.9999999)
        res, sm = c.results, c.second_method
        assert res["off_line"] < 1e-12
        assert res["T"] == pytest.approx(sm["T"], rel=1e-9) and res["flown"] == pytest.approx(sm["L"], rel=1e-9)
        assert c.flight.energy_balance() < 1e-9
        # the start at the drag-free circle's speed sways about the spiral: a light ball by up to 0.2°
        assert abs(res["angle_radius"] - 90.0) < 0.3 and abs(res["v_vs_tangent"]) < 0.3
        assert c.r_land[2] == pytest.approx(-B.paper_depth(0.5) + B.ball(kind).radius, abs=1e-12)


# --- the light gate (review R-AB4a S-1) --------------------------------------------------------------------------------
class _Circle:
    """A stand-in for ``bench.Spiral`` (what ``bench.Gate`` reads of it): the drag-free pendulum on its own circle of
    radius ``r`` (the engine's conical motion, exact without drag), the gate set for a start at ``r0``."""

    def __init__(self, kind, l, r, r0):
        self.p = B.pendulum(kind, l, drag=False)
        self.l, self.r0 = l, r0
        th = math.degrees(math.asin(r / l))
        self.T_c = self.p.conical_period(th)
        self.sw = self.p.conical(radius=r, t_end=3.3 * self.T_c)
        self.e0, self.rate = self.sw.e0, 2 * math.pi / self.T_c

    def state(self, t):
        return self.sw.state(t)

    def laps_until(self, t):
        return [x["t"] for x in self.sw.events["lap"] if x["t"] <= t + 1e-12]


def test_the_light_gate_against_its_closed_forms():
    """On a drag-free circle through the beam (r = r₀) the sphere first touches the vertical beam when the centre is
    2·asin(r_b / 2r₀) short of it: the edge leads the pass by that angle over φ̇, and the timer's period is the turn; on a
    circle r₀ − Δ the edge's angle is acos((r² + r₀² − r_b²) / 2rr₀) while Δ < r_b, and a circle 12.8 mm inside the beam
    is never seen (the timer shows nothing: one interruption at most, none here)."""
    rb = B.DIAMETER / 2
    for kind, l, r0 in (("steel", 0.5, 0.2), ("wood", 1.0, 0.1)):
        for dr in (0.0, 0.008):
            c = _Circle(kind, l, r0 - dr, r0)
            g = B.Gate(c)
            ps = g.passes_until(3.2 * c.T_c)
            r = r0 - dr
            lead = math.acos((r * r + r0 * r0 - rb * rb) / (2 * r * r0)) / c.rate
            if dr == 0.0:
                assert lead == pytest.approx(2 * math.asin(rb / (2 * r0)) / c.rate, rel=1e-12)
            assert len(ps) == 3 and all(x["hit"] for x in ps)
            for x in ps:
                assert x["t_lap"] - x["t"] == pytest.approx(lead, abs=1e-9 * c.T_c)
                assert x["d_min"] == pytest.approx(dr, abs=1e-9)
            assert [x["T"] for x in ps[1:]] == pytest.approx([c.T_c, c.T_c], rel=1e-9) and ps[0]["T"] is None
            assert g.reading(ps[1]["t"] - 1e-6)[0] is None and g.reading(ps[1]["t"] + 1e-6)[0] == ps[1]["T"]
        c = _Circle(kind, l, r0 - 0.0128, r0)
        g = B.Gate(c)
        assert not any(x["hit"] for x in g.passes_until(3.2 * c.T_c)) and g.reading(3.2 * c.T_c) == (None, None)


def test_the_light_gate_on_the_spiral():
    """On the air's spiral the edge leads the pass by about √(r_b² − d²) / v (d the centre's least distance from the beam,
    the path nearly straight there); the steel ball (0.5 m, r = 0.20 m) stays in the
    beam for 20 turns and the gate's periods are its turns within 0.2 ms; the wooden ball leaves it at its fourth pass,
    and the timer keeps the third turn's period (a «missed» pass changes nothing it shows)."""
    rb = B.DIAMETER / 2
    for kind, first_miss in (("steel", None), ("wood", 4)):
        sp = B.Spiral(kind, 0.5, 0.2)
        g = B.Gate(sp)
        laps = sp.laps_until(sp.lap(21))
        ps = g.passes_until(laps[-1])
        miss = [x["k"] for x in ps if not x["hit"]]
        assert (miss[0] if miss else None) == first_miss
        v = float(np.linalg.norm(sp.state(laps[0])["v"]))
        assert laps[0] - ps[0]["t"] == pytest.approx(math.sqrt(rb ** 2 - ps[0]["d_min"] ** 2) / v, rel=0.01)
        for x in ps[1:]:
            if x["hit"] and x["turns"] == 1:
                assert abs(x["T"] - (laps[x["k"] - 1] - laps[x["k"] - 2])) < (2e-4 if kind == "steel" else 5e-3)
        if first_miss:
            kept = ps[first_miss - 2]
            assert g.reading(laps[-1])[0] == kept["T"] and g.reading(laps[-1])[1]["k"] == first_miss - 1


# --- a few points of every screen, built as the atlas builds them ----------------------------------------------------------
QUICK = {"cone": [{"l_m": 0.5, "r_rel": 0.4, "ball": "steel"}, {"l_m": 1.0, "r_rel": 0.6, "ball": "wood"}],
         "cut": [{"r_m": 0.2, "mark_deg": 90, "ball": "steel"}, {"r_m": 0.1, "mark_deg": 0, "ball": "wood"}],
         "lab.force": [{"l_m": 0.5, "r_m": 0.2, "ball": "steel", "n_turns": 1},
                       {"l_m": 0.5, "r_m": 0.2, "ball": "wood", "n_turns": 20},
                       {"l_m": 0.5, "r_m": 0.2, "ball": "steel", "n_turns": 20}]}
_CACHE: dict = {}


def _point(aid, values):
    key = (aid, tuple(sorted(values.items())))
    if key not in _CACHE:
        _CACHE[key] = _run(aid, values)[1]
    return _CACHE[key]


@pytest.mark.parametrize("aid", sorted(QUICK))
def test_quick_points_end_with_every_check_and_by_their_rule(aid):
    for values in QUICK[aid]:
        _assert_point(_point(aid, values), SPECS[aid])


# --- the ways of the bench (README §2), as the instruments read them ------------------------------------------------------
def _read(x, division):
    return division * round(x / division)


def _row(msgs, n):
    """Lab part 1's readings at the frame of the «timed» event (the student's cursor there): r, H, h to their mm, m to its
    0.01 g; the stopwatch stopped at the n-th pass exactly (no reaction); the light gate to its ms at the first frame at or
    after it where the gate shows a period (its first period is the second turn), with h read there too (``Fg``, ``Fhg``;
    None when the gate shows none to the point's end), and its state then: «fresh» (its last event an interruption),
    «kept» (the ball has passed clear of the beam since: the timer keeps an older period) or «none»."""
    te = _events(msgs, "timed")[0]["t"]
    f = _frame_from(msgs, te)["meas"]
    r, H, h = _read(f["r0"], 1e-3), _read(f["H"], 1e-3), _read(f["h"], 1e-3)
    m, Ts = _read(f["m_kg"], 1e-5), _read(te, 0.01) / n
    g = float(VZ.G_TEXT)
    out = {"Fs": m * 4 * math.pi ** 2 * r / Ts ** 2, "Fh": m * g * r / h, "FH": m * g * r / H,
           "Fh0": m * g * r / _read(f["h0"], 1e-3), "f": f, "Fg": None, "Fhg": None, "gate": "none", "fg": None}
    fg = next((m_ for m_ in msgs if m_.get("type") == "frame" and m_["t"] >= te - 1e-12
               and m_["meas"].get("T_gate") is not None), None)
    if fg is not None:
        gm = fg["meas"]
        Tg = _read(gm["T_gate"], 1e-3)
        out.update(Fg=m * 4 * math.pi ** 2 * r / Tg ** 2, Fhg=m * g * r / _read(gm["h"], 1e-3), fg=gm,
                   FHg=m * g * r / _read(gm["H"], 1e-3))
        last = [e for e in _events(msgs, "gate") if e["t"] <= fg["t"] + 1e-9][-1]
        out["gate"] = "fresh" if last["data"]["hit"] else "kept"
    return out


def test_way_the_pivot_above_the_paper_taken_for_h():
    """Way 1: H (to the paper) in place of h: the hanging ball clears the paper by 10 mm, so H − h is the ball's height
    above the paper (64 mm on the 0.5 m thread at r = 0.20 m): m·g·r/H is 12 % below m·4π²r/T²."""
    w = _row(_point("lab.force", {"l_m": 0.5, "r_m": 0.2, "ball": "steel", "n_turns": 1}), 1)
    assert w["gate"] == "fresh" and round(w["FHg"] / w["Fg"] - 1, 3) == -0.123
    assert abs(w["Fhg"] / w["Fg"] - 1) < 2e-3
    # N-4: the ball's centre circles 64 mm above the paper (its bottom 52 mm)
    f = w["f"]
    assert round(1e3 * (f["H"] - f["h0"])) == 64 and round(1e3 * (f["H"] - f["h0"] - 0.0127)) == 52


def test_way_twenty_turns_of_the_light_ball():
    """Way 2: 20 turns timed with the light ball: its circle shrinks by 28 %, the cone deepens, and m·4π²r₀/T̄² lies
    2.8 % below m·g·r₀/h₀ (1.6 % above m·g·r₀/h with h read at the end); the steel ball's 20 turns stay within 0.7 %."""
    wood = _row(_point("lab.force", {"l_m": 0.5, "r_m": 0.2, "ball": "wood", "n_turns": 20}), 20)
    steel = _row(_point("lab.force", {"l_m": 0.5, "r_m": 0.2, "ball": "steel", "n_turns": 20}), 20)
    assert -0.032 < wood["Fs"] / wood["Fh0"] - 1 < -0.024 and 0.010 < wood["Fs"] / wood["Fh"] - 1 < 0.020
    assert abs(steel["Fs"] / steel["Fh0"] - 1) < 0.005 and abs(steel["Fs"] / steel["Fh"] - 1) < 0.004
    assert wood["f"]["r"] / 0.2 - 1 == pytest.approx(-0.2798, abs=2e-3)


def test_way_the_light_gate_s_first_period_and_the_period_depends_on_h_only():
    """Way 4 (the right one): r and h at the ball's centre and the light gate's first period (the second turn): within
    0.05 % for the steel ball; after 20 turns the gate's last period with the paper circle's r and the h of then still
    agrees (T depends on h only), while the radius has shrunk. Way 7: the wooden ball leaves the beam at its fourth pass;
    after 20 turns the timer still shows the third turn's period, 2.8 % off."""
    w1 = _row(_point("lab.force", {"l_m": 0.5, "r_m": 0.2, "ball": "steel", "n_turns": 1}), 1)
    w20 = _row(_point("lab.force", {"l_m": 0.5, "r_m": 0.2, "ball": "steel", "n_turns": 20}), 20)
    assert w1["gate"] == w20["gate"] == "fresh"
    for w, tol in ((w1, 5e-4), (w20, 1e-3)):
        exact = (4 * math.pi ** 2 / w["fg"]["T_gate"] ** 2) / (B.G / w["fg"]["h"])
        assert abs(exact - 1) < tol and abs(w["Fg"] / w["Fhg"] - 1) < 2e-3
    assert w20["f"]["r"] < 0.195
    wood = _point("lab.force", {"l_m": 0.5, "r_m": 0.2, "ball": "wood", "n_turns": 20})
    w = _row(wood, 20)
    gates = _events(wood, "gate")
    assert [e["data"]["k"] for e in gates if not e["data"]["hit"]][0] == 4 and w["gate"] == "kept"
    assert w["fg"]["T_gate"] == pytest.approx([e for e in gates if e["data"]["k"] == 3][0]["data"]["T"], rel=1e-6)
    assert 0.02 < w["Fg"] / w["Fhg"] - 1 < 0.035


def test_the_readouts_compare_the_two_forces():
    """Explore's readout m·4π²r/T² of the last turn against m·g·r/h (README §1, review R-AB4a S-3): on the quick points
    within 0.13 % (steel) and 1.2 % (wood) at every frame after the first turn, 0.1 % and 0.33 % at the end."""
    for values in QUICK["cone"]:
        fr = [m["meas"] for m in _point("cone", values) if m.get("type") == "frame" and m["meas"].get("F_turn")]
        rel = [abs(x["F_turn"] / x["F_cone"] - 1) for x in fr]
        steel = values["ball"] == "steel"
        assert max(rel) < (1.3e-3 if steel else 1.2e-2) and rel[-1] < (1e-3 if steel else 3.3e-3)


def test_the_readme_s_stated_values_on_a_quick_point():
    """README §5 and §2 (review R-AB4a S-5): the history force's bound over the first 10 turns on the 0.5 m thread at
    r = 0.20 m (steel) 1.07 times the drags' loss; the Earth's rotation Ω·sin φ / φ̇ = 1.3·10⁻⁵ (an estimate); way 5 from
    the stopwatch's 0.1 s: one turn T ±7.4 %, the force ±15 % (±10 % on the 1 m thread), ten turns ±1.5 %."""
    c = _checks(_point("cone", {"l_m": 0.5, "r_rel": 0.4, "ball": "steel"}))
    assert f"{c['circle.history']['value']:.2f}" == "1.07" and "10 turns" in c["circle.history"]["note"].msgid
    om = 7.292115e-5 * math.sin(math.radians(55.75))
    assert c["circle.earth"]["value"] == pytest.approx(om * B.pendulum("steel", 0.5, drag=False).conical_period(
        math.degrees(math.asin(0.4))) / (2 * math.pi), rel=1e-5)
    assert f"{c['circle.earth']['value']:.1e}" == "1.3e-05"
    err = VZ.INSTRUMENTS["stopwatch"]["error"]
    assert err == 0.1
    T05 = B.pendulum("steel", 0.5, drag=False).conical_period(math.degrees(math.asin(0.4)))
    T10 = B.pendulum("steel", 1.0, drag=False).conical_period(math.degrees(math.asin(0.2)))
    assert (round(T05, 2), round(100 * err / T05, 1), round(200 * err / T05)) == (1.36, 7.4, 15)
    assert round(200 * err / T10) == 10 and round(200 * err / (10 * T05), 1) == 1.5


def test_the_dynamometer_reads_the_pull_and_the_tension():
    """Way 3: held horizontally the dynamometer reads (m − m_air)·g·r/h (0.2885 N for the steel ball at 0.5 m and
    r = 0.20 m); tied into the thread it reads the tension, 0.72 N: 2.5 times as much."""
    f = [m for m in _point("cone", {"l_m": 0.5, "r_rel": 0.4, "ball": "steel"}) if m.get("type") == "frame"][20]["meas"]
    rho = Medium.air(B.AIR_T_C).rho
    assert f["F_hold"] == pytest.approx(f["m_kg"] * B.G * f["r0"] / f["h0"] * (1 - rho / 7850.0), rel=1e-6)
    assert round(f["F_hold"], 4) == 0.2885 and 0.71 < f["tension"] < 0.73


# --- the Watch captions against runs of their presets ------------------------------------------------------------------------
def _caption_args(rid):
    spec = {r["id"]: r for r in VIZ["recordings"]}[rid]
    return [c["text"].args for c in spec["captions"]]


def _turns(kind):
    sp = B.Spiral(kind, 0.5, 0.2, first_s=22 * 1.05 * B.pendulum(kind, 0.5, drag=False).conical_period(
        math.degrees(math.asin(0.4))))
    laps = sp.laps_until(40.0)
    st = sp.state(laps[19])
    v0, v1 = (float(np.linalg.norm(sp.state(x)["v"])) for x in (0.0, laps[0]))
    return {"T1": laps[0], "r20": math.hypot(*st["r"][:2]), "share": st["W"][1] / (st["W"][0] + st["W"][1]),
            "t20": laps[19], "dv1": 100.0 * (v1 / v0 - 1.0)}


def test_the_watch_captions_are_the_runs_numbers():
    s, w = _turns("steel"), _turns("wood")
    a = _caption_args("turns")
    assert a[1]["T"] == round(s["T1"], 4) and a[3]["r"] == round(s["r20"], 4)
    assert a[3]["d"] == round(100 * (s["r20"] / 0.2 - 1), 2) and a[3]["s"] == round(100 * s["share"])
    b = _caption_args("wood")
    assert b[2]["r"] == round(w["r20"], 3) and b[2]["d"] == round(100 * (w["r20"] / 0.2 - 1), 1)
    assert b[0]["m"] == round(B.ball("wood").mass * 1e3, 1)
    # review R-AB4a E-1: the same force, eleven times the share of speed: the first turn's loss of speed of each ball
    assert (b[1]["w"], b[1]["s"]) == (round(w["dv1"], 1), round(s["dv1"], 2))
    assert round(w["dv1"] / s["dv1"]) == 11 and round(B.ball("steel").mass / B.ball("wood").mass) == 11
    caps = {r["id"]: r for r in VIZ["recordings"]}
    assert caps["turns"]["captions"][3]["at"] > s["t20"] and caps["wood"]["captions"][2]["at"] > w["t20"]
    sp = B.Spiral("steel", 0.5, 0.2, first_s=1.3 * B.pendulum("steel", 0.5, drag=False).conical_period(
        math.degrees(math.asin(0.4))))
    c = B.Cut(sp, 90)
    x = _caption_args("cut")[1]
    assert x["d"] == round(100 * c.results["flown"], 1) and x["a"] == round(c.results["angle_radius"], 2)
    assert caps["cut"]["captions"][1]["at"] * caps["cut"]["speed"] > c.t_land


def test_the_readmes_bands():
    """The README's bands: the thread's diameter (0.2–0.5 mm) and the wooden ball's density (600–900 kg/m³), the radius
    after 20 turns on the 0.5 m thread from r = 0.20 m."""
    def r20(kind, **kw):
        return B.pendulum(kind, 0.5, **kw).conical(radius=0.2, t_end=30.0).events["lap"][19]["radius"] / 0.2 - 1
    assert r20("steel", thread_d=0.2e-3) == pytest.approx(-0.03041, abs=2e-5)
    assert r20("steel", thread_d=0.5e-3) == pytest.approx(-0.03551, abs=2e-5)
    assert r20("wood", density=600.0) == pytest.approx(-0.3137, abs=2e-4)
    assert r20("wood", density=900.0) == pytest.approx(-0.2305, abs=2e-4)


# --- with a built atlas ----------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built():
    """The build's index and the keys this code expects (a key missing from the build fails the test, it does not
    skip)."""
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    want = sitelib.expected(sitelib.planned_world(V))
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


def _built_points(built, aid):
    folder = Path(ATLAS_DIR) / V
    mf = folder / built["atlases"][aid]["file"]
    man = json.loads(mf.read_text(encoding="utf-8"))
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    out = {}
    for i, p in enumerate(man["points"]):
        if p and p[0]:
            out[i] = [m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
    return man, out


@BUILT
@pytest.mark.parametrize("aid", ["cone", "cut", "lab.force"])
def test_built_atlases_end_with_every_check_and_by_their_rule(built, aid):
    man, pts = _built_points(built, aid)
    grid = _grid(SPECS[aid])
    assert len(man["points"]) == len(grid) and len(pts) == len(grid)  # none refused
    for i, msgs in pts.items():
        _assert_point(msgs, SPECS[aid])


@BUILT
def test_built_ways_of_the_bench(built):
    """Every way of README §2 on the built atlas of part 1 (all 48 set-ups), the light gate read as a student reads it
    (its first period at or after the turns timed): way 1, H for h, 2.4–17 % low where the gate's period is fresh (12.3 %
    on the default set-up); way 4, the fresh gate with r and h at the ball's centre within 0.05 % (steel) and 0.9 %
    (wood) on its first period, 0.1 % for the steel ball after 20 turns (7 of its 8 set-ups); way 2, 20 turns of the
    light ball 0.4–5 % low against h₀, the steel ball's within 0.7 %; way 7, the gate after the ball has left its beam:
    31 fresh, 14 kept and 3 missing periods at the turns timed, the kept ones −1.7 … +6.5 % off m·g·r/h."""
    _man, pts = _built_points(built, "lab.force")
    grid = _grid(SPECS["lab.force"])
    rows = []
    for i, values in enumerate(grid):
        n = values["n_turns"]
        w = _row(pts[i], n)
        w.update(values)
        rows.append(w)
        steel = values["ball"] == "steel"
        if w["gate"] == "fresh":
            exact = (4 * math.pi ** 2 / w["fg"]["T_gate"] ** 2) / (B.G / w["fg"]["h"]) - 1
            w["exact"] = exact
            assert abs(exact) < (1e-3 if steel else 9.5e-3), values
            assert -0.175 < w["FHg"] / w["Fg"] - 1 < -0.02, values
        if n == 20 and not steel:
            assert -0.055 < w["Fs"] / w["Fh0"] - 1 < -0.003, values
        if n == 20 and steel:
            assert abs(w["Fs"] / w["Fh0"] - 1) < 0.007, values
    states = [w["gate"] for w in rows]
    assert (states.count("fresh"), states.count("kept"), states.count("none")) == (31, 14, 3)
    assert {(w["l_m"], w["r_m"], w["ball"]) for w in rows if w["gate"] == "none"} == {(1.0, 0.25, "wood")}
    kept = [100 * (w["Fg"] / w["Fhg"] - 1) for w in rows if w["gate"] == "kept"]
    assert (round(min(kept), 1), round(max(kept), 1)) == (-1.7, 6.5)
    fresh = [w for w in rows if w["gate"] == "fresh"]
    way1 = [100 * (w["FHg"] / w["Fg"] - 1) for w in fresh]
    assert (round(min(way1)), round(max(way1), 1)) == (-17, -2.4)
    st1 = [abs(w["exact"]) for w in fresh if w["ball"] == "steel" and w["n_turns"] == 1]
    wd1 = [abs(w["exact"]) for w in fresh if w["ball"] == "wood" and w["n_turns"] == 1]
    st20 = [abs(w["exact"]) for w in fresh if w["ball"] == "steel" and w["n_turns"] == 20]
    assert len(st1) == 8 and max(st1) < 5e-4 and len(wd1) == 7 and round(100 * max(wd1), 1) == 0.9
    assert len(st20) == 7 and max(st20) < 1e-3
    # the default set-up's readings, as README §2 quotes them
    d = _row(pts[grid.index({"l_m": 0.5, "r_m": 0.2, "ball": "steel", "n_turns": 1})], 1)
    assert round(d["FHg"] / d["Fg"] - 1, 3) == -0.123


@BUILT
def test_built_cone_readouts_and_the_gate(built):
    """Explore «Conical pendulum» on its built atlas (review R-AB4a S-3): m·4π²r/T² against m·g·r/h at every frame after
    the first turn within 0.122 % (steel) and 1.147 % (wood), at the last frame within 0.093 % and 0.320 % (README:
    «0.12 % and 1.2 % … 0.09 % and 0.32 % at the end»); within the 30 s the wooden ball leaves the light gate's beam after
    0–12 turns on 8 of its 9 set-ups, the steel ball after 4–20 turns on 3 of 9."""
    _man, pts = _built_points(built, "cone")
    worst = {"steel": [0.0, 0.0], "wood": [0.0, 0.0]}
    left = {"steel": [], "wood": []}
    for i, values in enumerate(_grid(SPECS["cone"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame" and m["meas"].get("F_turn")]
        rel = [abs(x["F_turn"] / x["F_cone"] - 1) for x in fr]
        b = values["ball"]
        worst[b] = [max(worst[b][0], max(rel)), max(worst[b][1], rel[-1])]
        miss = [e["data"]["k"] for e in _events(pts[i], "gate") if not e["data"]["hit"]]
        if miss:
            left[b].append(miss[0] - 1)
    assert [f"{100 * x:.2f}" for x in worst["steel"]] == ["0.12", "0.09"]
    assert [f"{100 * x:.2f}" for x in worst["wood"]] == ["1.15", "0.32"]
    assert len(left["wood"]) == 8 and (min(left["wood"]), max(left["wood"])) == (0, 12)
    assert len(left["steel"]) == 3 and (min(left["steel"]), max(left["steel"])) == (4, 20)


@BUILT
def test_built_checks_are_the_readme_s(built):
    """README §4 and §5 (review R-AB4a S-5): over every built point the drag-free turn within 3.3·10⁻¹² of 2π/φ̇, the
    energy balance within 2.3·10⁻¹⁰, the history force's bound 0.4–2.9 times the drags' loss, the cut's landing on its
    velocity's line within 10⁻¹⁷ m-scale (3.4·10⁻¹⁷ m), its second method within 10⁻¹²."""
    agg = {}
    for aid in ("cone", "lab.force", "cut"):
        _man, pts = _built_points(built, aid)
        for msgs in pts.values():
            for m in msgs:
                if m.get("type") == "check":
                    v = m.get("rel") if m.get("rel") is not None else m.get("value")
                    agg.setdefault(m["id"], []).append(v)
    assert max(abs(x) for x in agg["circle.free_turn"]) < 3.3e-12
    assert max(agg["circle.ledger"]) < 2.3e-10 * 1.01
    h = agg["circle.history"]
    assert (round(min(h), 1), round(max(h), 1)) == (0.4, 2.9)
    assert max(agg["cut.line"]) < 3.5e-17 and max(abs(x) for x in agg["cut.T"] + agg["cut.L"]) < 1e-12


@BUILT
def test_built_dynamometer_part_on_the_cone_atlas(built):
    """Part 2 on Explore «Conical pendulum»'s atlas: the pull against m·g·r/h on the slope 1 − ρ_air/ρ_ball, the thread's
    tension 1/cos θ times the weight's share (more than the pull at every set-up)."""
    _man, pts = _built_points(built, "cone")
    rho = Medium.air(B.AIR_T_C).rho
    for i, values in enumerate(_grid(SPECS["cone"])):
        f = [m for m in pts[i] if m.get("type") == "frame"][-1]["meas"]
        dens = B.DENSITY[values["ball"]]
        assert f["F_hold"] == pytest.approx(f["m_kg"] * B.G * f["r0"] / f["h0"] * (1 - rho / dens), rel=2e-6)
        assert f["tension"] > f["F_hold"]  # the tension's horizontal part is the force the circle needs


@BUILT
@pytest.mark.parametrize("rid", ["turns", "wood", "cut"])
def test_built_recording_captions(built, rid):
    """Every number of a Watch caption is the recording's own result (as the caption rounds it)."""
    from lfviz import protocol
    data = gzip.decompress((Path(ATLAS_DIR) / V / built["recordings"][rid]["file"]).read_bytes())
    msgs = [protocol.peek_meta(m) for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]
    args = _caption_args(rid)
    if rid in ("turns", "wood"):
        laps = _events(msgs, "lap")
        losses = [m for m in msgs if m.get("type") == "check" and m.get("id") == "circle.losses"]
        r20 = laps[19]["data"]["r"]
        if rid == "turns":
            assert args[1]["T"] == round(laps[0]["data"]["T"], 4) and args[3]["r"] == round(r20, 4)
            assert args[3]["d"] == round(100 * (r20 / 0.2 - 1), 2)
            note = [m for m in losses if abs(m["t"] - laps[19]["t"]) < 1e-9][0]["note"]["a"]
            assert args[3]["s"] == round(note["s"])
        else:
            assert args[2]["r"] == round(r20, 3) and args[2]["d"] == round(100 * (r20 / 0.2 - 1), 1)
    else:
        first = _events(msgs, "landing")[0]["data"]
        assert args[1]["d"] == round(100 * first["flown"], 1) and args[1]["a"] == round(first["angle"], 2)
        assert len(_events(msgs, "landing")) == 4
