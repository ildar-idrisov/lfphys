# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S11's bench and screens (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.4; RULES.md §10): the
flights against the design's computed numbers (K) and the engine's closed forms; the cannon's outcome per site (the
Earth's rotation moves the thresholds relative to the ground, which the design's grid had not counted); the bench is a
bench (a task sheet, no questions, the teacher's variants on the grid); every way of Lab work gives its stated outcome
as the instruments read it; every grid point of every atlas ends with every check ✓, and so do live set-ups outside
the grids (grazing landings and orbits, a nearly parabolic orbit; review R-a S11-3); the air's estimate at the speed
through the air (S11-1); Jupiter's flattening and the moons' own masses as the drawer and Lab work state them (S11-6,
S11-7); the Watch's captions are the recordings' own numbers.

Without a build, a point is computed by the atlas's own runner (``headless.run_spec``: 0.2–0.5 s a point; every point of
the four atlases about 80 s of one CPU). With ``LFVIZ_S11_ATLAS=<a recordings folder>`` (a private build of
``site/record.py --world s11_satellites``, or CI's) the tests named ``built`` read the build's files of the keys this code
expects (a key missing from the build fails, it does not skip): every point of every atlas, the ways and the captions."""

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
import atlas as A  # noqa: E402
import sitelib  # noqa: E402

from lfphys.core import data as D  # noqa: E402
from lfphys.core.constants import GM_EARTH  # noqa: E402
from lfphys.tools.stats import linear_fit  # noqa: E402
from lfviz import headless, protocol, registry  # noqa: E402
from s11_satellites import viz as VZ  # noqa: E402
from s11_satellites.engine.flight import MOUNTAIN, R_EARTH, R_MEAN, SIDEREAL_DAY, Flight  # noqa: E402

V = "s11_satellites"
ATLAS_DIR = os.environ.get("LFVIZ_S11_ATLAS")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}


def _grid(spec):
    keys = [c.get("param") or c["id"] for c in spec["controls"]]
    return [dict(zip(keys, v)) for v in itertools.product(*[c["values"] for c in spec["controls"]])]


# --- the flights against the design's computed numbers and the closed forms ---------------------------------------------
def test_the_cannon_at_the_pole_reproduces_the_design():
    """Design §2.4 (K), computed without the Earth's rotation: at the North Pole the ground does not move, so the
    rotating Earth's cannon flies the same conic (the arcs to the printed 10⁻⁴°; the landing's 642 and 2102 km)."""
    for v, arc in ((2.0, 0.7898), (4.0, 1.7721), (6.0, 3.5242), (7.0, 5.7718), (7.5, 9.1307), (7.8, 18.8830)):
        f = Flight("cannon", "pole", MOUNTAIN, 1e3 * v)
        assert f.kind == "lands"
        assert math.degrees(f.o["angle"]) == pytest.approx(arc, abs=1e-4), v
    assert Flight("cannon", "pole", MOUNTAIN, 7000.0).o["ground_range"] / 1e3 == pytest.approx(642.5, abs=0.05)
    assert Flight("cannon", "pole", MOUNTAIN, 7800.0).o["ground_range"] / 1e3 == pytest.approx(2102.0, abs=0.05)
    f = Flight("cannon", "pole", MOUNTAIN, 7899.0)   # just below the circular speed: the start is the apogee
    assert f.kind == "orbit" and not f.start_is_near and f.o["peri_height"] / 1e3 == pytest.approx(5.98, abs=0.005)
    assert Flight("cannon", "pole", MOUNTAIN, 11180.0).kind == "escape"
    # the first cosmic velocity at three radii (the drawer's way (2))
    from lfphys.theories.approx import newton as N
    assert N.circular_speed(R_EARTH, GM_EARTH) == pytest.approx(7905.37, abs=0.005)
    assert N.circular_speed(R_MEAN, GM_EARTH) == pytest.approx(7909.79, abs=0.005)
    assert N.circular_speed(R_EARTH + MOUNTAIN, GM_EARTH) == pytest.approx(7899.89, abs=0.005)


def test_real_satellites_against_the_design_and_the_published_periods():
    """ISS-like 92.97 min, Hubble-like 95.24 min, the geostationary height's period within 0.1 s of JPL's sidereal day,
    the Moon 27.2846 d with both GM (−0.136 % from NASA's 27.3217 d) and 27.4519 d with the Earth's alone (+0.477 %),
    Jupiter's moons within 0.05 % of NASA's periods (Kepler with JPL's a and NASA's T; JPL's «P» column, which by its
    numbers is the anomalistic period, is not used: core/data.py)."""
    assert Flight("iss").period / 60 == pytest.approx(92.97, abs=0.005)
    assert Flight("hubble").period / 60 == pytest.approx(95.24, abs=0.005)
    assert abs(Flight("geo").period - SIDEREAL_DAY) < 0.1
    m = Flight("moon")
    # JPL's GM of the Moon (4902.800 km³/s², DE440); NASA's sheet's 0.00490·10⁶ km³/s² gives the design's 27.2847 d
    assert m.period / 86400 == pytest.approx(27.2846, abs=5e-5)
    assert round(100 * (m.period / 86400 / D.MOON_NASA["revolution_period_d"] - 1), 3) == -0.136
    from lfphys.theories.approx import newton as N
    assert N.kepler_period(m.o["a"], GM_EARTH) / 86400 == pytest.approx(27.4519, abs=5e-5)
    for name in D.GALILEAN:
        f = Flight(name.lower())
        assert abs(f.period / 86400 / D.GALILEAN_NASA[name]["period_d"] - 1) < 5e-4, name


def test_the_earths_rotation_decides_the_outcome_per_site():
    """The same speed relative to the ground lands, orbits or escapes by the site: from the mountain the circular and
    the escape speed relative to the ground are √(GM/r) and √(2GM/r) less the ground's own Ω r eastward, plus it
    westward (circular 7.434 east, 7.900 at the pole, 8.366 km/s west; escape 10.71, 11.17, 11.64), each between two
    speeds of this world's grid (the design's grid was computed without the Earth's rotation)."""
    from lfphys.core.mechanics.earth_frame import OMEGA_EARTH
    from lfphys.theories.approx import newton as N
    r = R_EARTH + MOUNTAIN
    for sense, circ, esc in ((1, 7.434, 10.71), (0, 7.900, 11.17), (-1, 8.366, 11.64)):
        assert round((N.circular_speed(r, GM_EARTH) - sense * OMEGA_EARTH * r) / 1e3, 3) == circ
        assert round((N.escape_speed(r, GM_EARTH) - sense * OMEGA_EARTH * r) / 1e3, 2) == esc
    kind = {s: {v: Flight("cannon", s, MOUNTAIN, 1e3 * v).kind for v in VZ.SPEEDS} for s in ("pole", "east", "west")}
    assert (kind["east"][7.5], kind["pole"][7.5], kind["west"][7.5]) == ("orbit", "lands", "lands")
    assert (kind["east"][8.0], kind["pole"][8.0], kind["west"][8.0]) == ("orbit", "orbit", "lands")
    assert kind["west"][8.5] == "orbit"
    assert (kind["east"][11.0], kind["pole"][11.0], kind["west"][11.0]) == ("escape", "orbit", "orbit")
    assert (kind["pole"][11.5], kind["west"][11.5], kind["west"][12.0]) == ("escape", "orbit", "escape")
    # every threshold lies between two neighbouring speeds of the grid (the slider shows each change of outcome)
    for s in kind:
        seq = [kind[s][v] for v in VZ.SPEEDS]
        assert seq == sorted(seq, key=["lands", "orbit", "escape"].index), (s, seq)
    # a ball let go from the geostationary tower at the equator stays over it (the ground's view: within 1.3 km over
    # the day; the tower's 35 786 km is 0.03 km below the radius of one sidereal day, 42 164.17 km), and falls at the pole
    g = Flight("cannon", "east", 35786e3, 0.0)
    assert g.kind == "orbit" and g.t_over is None
    tower = np.array([0.0, (R_EARTH + 35786e3) / 1e3])
    assert np.max(np.hypot(*(g.GXY - tower).T)) == pytest.approx(1.30, abs=0.01)
    assert Flight("cannon", "pole", 35786e3, 0.0).kind == "lands"


def test_over_the_mountain_comes_later_eastward_and_earlier_westward():
    """At the equator the mountain moves east: an eastward orbit comes over it again later than its turn, a westward one
    earlier; at the pole the two are one (T)."""
    e, w, p = (Flight("cannon", s, MOUNTAIN, 8500.0) for s in ("east", "west", "pole"))
    assert e.t_over > e.period and w.t_over < w.period and p.t_over == p.period
    # the synodic rule of uniform turns, 1/T_over = 1/T − 1/T_day, holds for a nearly circular orbit (e = 0.017) to its
    # eccentricity's effect; on the ellipse above (e = 0.29) the ball comes over the mountain near its perigee, 4.7 %
    # before the rule's time
    c = Flight("cannon", "east", MOUNTAIN, 7500.0)
    assert c.t_over == pytest.approx(1.0 / (1.0 / c.period - 1.0 / SIDEREAL_DAY), rel=0.005)
    assert e.t_over / (1.0 / (1.0 / e.period - 1.0 / SIDEREAL_DAY)) - 1 == pytest.approx(-0.047, abs=0.002)


# --- the bench and its task sheet -------------------------------------------------------------------------------------
def test_the_bench_is_a_bench_with_a_task_sheet():
    viz = registry.load(V)
    assert not registry.check(viz) and not registry.check_screens(viz)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"]
    assert ws["record_rows"] >= max(len(c["values"]) for st in VZ.STEPS for c in st["controls"])
    for v in ws["variants"]:
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    for st in VZ.STEPS:  # nothing judged: the laws are data computed by the world
        for law in st.get("laws", []):
            ref = VZ.Simulation.lab_reference(st["id"], {}, {}, law["reference"])
            assert ref["kind"] in ("closed form", "engine") and ref["value"] > 0


def test_a_school_world_has_no_law_parameter():
    assert not [p for p in VZ.SCHEMA.params if getattr(p, "standard", None) is not None]


# --- the drawer's estimates and references ----------------------------------------------------------------------------
def _timeline_checks(params):
    p = {"what": "cannon", "site": "pole", "height_km": 8.848, "v_kms": 7.0}
    p.update(params)
    sim = VZ.Simulation(p, 1, lambda *a, **k: None)
    return {m["id"]: m for _t, _o, m in sim.timeline if m.get("type") == "check"}


def test_the_air_estimate_uses_the_speed_through_the_air():
    """The air turns with the ground, so the ball goes through it at its speed relative to the ground (review R-a
    S11-1: the speed about the centre was used, 5100 g east and 3990 g west at 7.6 km/s and 741 g for the ball at rest
    on the geostationary tower) [error in earlier]: east and west at 7.6 km/s the same load, ½ρC_dAv²/m computed here
    from the air's density (4526 g); at the pole 7.9 km/s 4891 g and half the speed in 0.165 s (the README); the
    tower's ball at rest relative to the air: no drag, the note gives the terminal speed instead."""
    from lfphys.core import data as Dd
    from s11_satellites.engine import flight as F
    rho = Dd.fluid_properties("air", 20.0, Dd.P_ATM)["rho"]
    d = (6.0 * F.BALL_KG / (math.pi * F.IRON_RHO)) ** (1.0 / 3.0)
    k = rho * F.AIR_CD * math.pi * d * d / 4.0 / (2.0 * F.BALL_KG)
    east, west = (_timeline_checks({"site": s, "v_kms": 7.6})["air"] for s in ("east", "west"))
    assert east["value"] == west["value"] == float(f"{k * 7600.0 ** 2 / 9.80665:.3g}") == 4530.0
    assert east["note"].args["v"] == pytest.approx(7.6, rel=1e-12)
    pole = _timeline_checks({"site": "pole", "v_kms": 7.9})["air"]
    assert round(pole["note"].args["a"]) == 4891 and round(pole["note"].args["t"], 3) == 0.165
    for s in ("east", "west"):
        tower = _timeline_checks({"site": s, "height_km": 35786.0, "v_kms": 0.0})["air"]
        assert tower["value"] == 0.0 and "terminal speed" in tower["note"].msgid
        assert tower["note"].args["vt"] == pytest.approx(math.sqrt(9.80665 / k), rel=1e-5)  # (shown to 6 digits)


#: live set-ups outside the atlases' grids that the schema admits (review R-a S11-3): a grazing orbit from the ground
#: (the perigee on the ground), a nearly parabolic one (e = 0.995, 153 days), grazing landings from 1 and 10 m at the
#: pole and the equator, the geostationary tower and a radial fall
LIVE = [{"height_km": 0.0, "v_kms": 7.9054}, {"height_km": 0.0, "v_kms": 11.0},
        {"site": "east", "height_km": 0.0, "v_kms": 10.7}, {"site": "west", "height_km": 0.0, "v_kms": 9.0},
        {"height_km": 0.001, "v_kms": 7.9053}, {"site": "east", "height_km": 0.001, "v_kms": 7.4401},
        {"site": "west", "height_km": 0.01, "v_kms": 8.37078}, {"site": "east", "height_km": 35786.0, "v_kms": 0.0},
        {"site": "west", "height_km": 8.848, "v_kms": 0.465746}]


@pytest.mark.parametrize("params", LIVE)
def test_live_set_ups_outside_the_grids_end_with_every_check(params):
    checks = _timeline_checks(params)
    assert {"second", "land_t"} & set(checks)
    for cid, m in checks.items():
        assert headless.check_state(m) in ("ok", "info"), (params, cid, m.get("value"), m.get("tol"))
    if "land_t" in checks and params.get("height_km", 8.848) < 0.1:  # a grazing landing: the tolerance widened
        assert checks["land_t"]["tol"] > VZ.TOL_LAND_T


def test_the_jupiter_moons_published_periods_with_jupiters_flattening():
    """The drawer's note of each Galilean moon (review R-a S11-6): the two-body orbit's +0.0435, +0.0238, +0.0047,
    +0.0068 % from NASA's period; with Jupiter's J₂ to first order (the engine's ``oblate_circular_period``) +0.0117,
    +0.0113, −0.0002, +0.0052 %; the semi-major axis printed to 100 km alone ±0.0178, ±0.0112, ±0.0070, ±0.0040 %."""
    want = {"io": (0.0435, 0.0117, 0.0178), "europa": (0.0238, 0.0113, 0.0112), "ganymede": (0.0047, -0.0002, 0.0070),
            "callisto": (0.0068, 0.0052, 0.0040)}
    for m, (x, y, z) in want.items():
        note = _timeline_checks({"what": m})["published"]["note"]
        assert (round(note.args["x"], 4), round(note.args["y"], 4), round(note.args["z"], 4)) == (x, y, z), m


def test_lab_part_3_states_the_moons_own_masses_against_the_clock():
    """«Computed for this bench» of part 3 (review R-a S11-7: «below the clock's division» was false for Ganymede and
    Callisto): 13–39 millionths; Io 0.4, Europa 0.4, Ganymede 2.8, Callisto 4.7 divisions of 0.0001 d; the line
    through the four moons gives Jupiter's GM +5.7·10⁻⁵ of itself."""
    how = VZ.lab_reference("jupiter", {}, {}, "kepler_d")["how"]
    a = how.args
    assert (round(a["p0"]), round(a["p1"])) == (13, 39) and a["dv"] == 1e-4
    assert [round(a[k], 1) for k in ("n0", "n1", "n2", "n3")] == [0.4, 0.4, 2.8, 4.7]
    assert a["q"] == pytest.approx(5.7e-5, abs=0.05e-5)


# --- the points ---------------------------------------------------------------------------------------------------------
def _run(aid, values):
    spec = SPECS[aid]
    msgs = []
    headless.run_spec(V, spec["preset"], A.params_of(spec, values), spec["seed"], A.clock_of(spec), spec["stop"],
                      emit=lambda m, b=None: msgs.append(m), end_reason="atlas")
    return msgs


def _read(path: Path):
    data = gzip.decompress(path.read_bytes())
    return [m for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


def assert_checks_pass(msgs):
    last = {}
    for m in msgs:
        if m.get("type") == "check":
            last[m["id"]] = m
    assert last, "no checks"
    for cid, m in last.items():
        st = headless.check_state(m)
        assert st in ("ok", "info"), (cid, m.get("value"), m.get("ref"), m.get("note"))


def _last_meas(msgs):
    fr = [m for m in msgs if m.get("type") == "frame"]
    return fr[-1]["meas"]


_CACHE: dict = {}


def _points(aid):
    """Every point of an atlas: {grid index: messages} — the built atlas's (with the expected key) or a headless run."""
    if aid in _CACHE:
        return _CACHE[aid]
    out = None
    if ATLAS_DIR:
        out = _built_points(_built_index(), aid)
    if out is None:
        out = {i: _run(aid, g) for i, g in enumerate(_grid(SPECS[aid]))}
    _CACHE[aid] = out
    return out


def test_explore_readouts_are_null_until_their_event_and_the_story_stops():
    msgs = _run("explore", {"where": "pole", "tower": "mountain", "v_kms": 8.5})
    frames = [m for m in msgs if m.get("type") == "frame"]
    ev = {m["kind"]: m["t"] for m in msgs if m.get("type") == "event"}
    assert {"launch", "nearest", "farthest", "turn", "over_site"} <= set(ev)
    for f in frames:
        meas = f["meas"]
        assert (meas["period"] is None) == (f["t"] < ev["turn"])
        assert (meas["h_far"] is None) == (f["t"] < ev["farthest"])
        assert meas["ecc"] is None or f["t"] >= ev["turn"]
    # the stop: the turn, then run_spec's frame a full step after the event's own (RULES §10), so at most two steps on
    step = frames[1]["t"] - frames[0]["t"]
    assert ev["turn"] < frames[-1]["t"] <= ev["turn"] + 2.0 * step * (1 + 1e-9)
    # a landing: the nulls that stay null say why, from the landing on (never before it)
    msgs = _run("explore", {"where": "west", "tower": "mountain", "v_kms": 7.0})
    frames = [m for m in msgs if m.get("type") == "frame"]
    t_land = next(m["t"] for m in msgs if m.get("type") == "event" and m["kind"] == "landing")
    for f in frames:
        notes = f.get("meas_note") or {}
        assert ("period" in notes) == (f["t"] >= t_land)
    assert frames[-1]["meas"]["range"] == pytest.approx(529.8, abs=0.05)


# --- the ways of Lab work (design §2.4; this world's own numbers) --------------------------------------------------------
def _readings(aid, step):
    """Each point's readings as Lab work's «Measure» takes them at the point's last frame: division × round(value /
    division) of every instrument of the step, by the control values."""
    inst = VZ.INSTRUMENTS
    rows = {}
    for i, g in enumerate(_grid(SPECS[aid])):
        meas = _last_meas(_points(aid)[i])
        row = {}
        for iid in step["instruments"]:
            d = inst[iid]["division"]
            row[iid] = d * round(meas[inst[iid]["reads"]] / d)
        rows[tuple(g.values())] = row
    return rows


def _fit0(x, y):
    fit = linear_fit(np.asarray(x, float), np.asarray(y, float), 0.0, 0.0, "line0")
    return float(fit["params"][-1])


def test_lab_kepler_ways():
    """Part 1: the star clock and a = (r_near + r_far)/2 put every orbit, from the pole and from the equator, on
    T² = (4π²/GM)·a³ (the slope within 2·10⁻⁴: the readings' divisions); the mountain clock at the equator gives a
    slope more than 15 % too high (the ground has moved on: the wrong clock); r_far³ in place of a³ gives a slope more
    than 20 % low; at the pole both clocks agree (the pole is on the axis)."""
    step = next(s for s in VZ.STEPS if s["id"] == "kepler")
    rows = _readings("lab.kepler", step)
    k0 = VZ.kepler_slope(GM_EARTH, "min")
    for site in ("pole", "east"):
        pts = [(r, v) for (s, v), r in rows.items() if s == site]
        a3 = [((r["r_near"] + r["r_far"]) / 2) ** 3 for r, _v in pts]
        T2 = [r["clock_turn"] ** 2 for r, _v in pts]
        assert _fit0(a3, T2) == pytest.approx(k0, rel=2e-4), site
        Tm2 = [r["clock_over"] ** 2 for r, _v in pts]
        km = _fit0(a3, Tm2)
        if site == "pole":
            assert km == pytest.approx(k0, rel=2e-4)
        else:
            assert km / k0 - 1 > 0.15   # the wrong clock: the mountain has moved east meanwhile
            ref = VZ.Simulation.lab_reference("kepler", {}, {"v_kms": VZ._LAB_SPEEDS}, "mountain_east")
            assert km == pytest.approx(ref["value"], rel=5e-4)
        r23 = [r["r_far"] ** 3 for r, _v in pts]
        kf = _fit0(r23, T2)
        assert kf / k0 - 1 < -0.2
        ref = VZ.Simulation.lab_reference("kepler", {}, {"v_kms": VZ._LAB_SPEEDS}, "far_only")
        if site == "pole":
            assert kf == pytest.approx(ref["value"], rel=5e-4)


def test_lab_real_satellites_ways():
    """Part 2: the three artificial satellites give 4π²/GM_E to the readings' divisions; the Moon's own mass puts its
    point 1.2 % below their line (way (1)); on a circle the speedometer reads 2πa/T, and the ISS-like orbit's speed is
    7.66 km/s, not «7.9» (way (2): the circular speed falls with the height)."""
    step = next(s for s in VZ.STEPS if s["id"] == "earth")
    rows = _readings("lab.earth", step)
    k0 = VZ.kepler_slope(GM_EARTH, "h")
    art = [rows[(w,)] for w in ("iss", "hubble", "geo")]
    a3 = [((r["r_near"] + r["r_far"]) / 2) ** 3 for r in art]
    assert _fit0(a3, [r["clock_turn_h"] ** 2 for r in art]) == pytest.approx(k0, rel=2e-4)
    moon = rows[("moon",)]
    km = moon["clock_turn_h"] ** 2 / ((moon["r_near"] + moon["r_far"]) / 2) ** 3
    assert km / k0 - 1 == pytest.approx(-D.SATELLITE_GM_JPL["Moon"][0] / (GM_EARTH + D.SATELLITE_GM_JPL["Moon"][0]),
                                        abs=2e-4)
    for r in art:
        a = (r["r_near"] + r["r_far"]) / 2
        assert 2 * math.pi * a * 1000 / (r["clock_turn_h"] * 3600) == pytest.approx(r["speedo"], abs=2e-3)
    assert rows[("iss",)]["speedo"] == pytest.approx(7.657, abs=1e-3)


def test_lab_jupiter_ways():
    """Part 3: Jupiter's four moons give 4π²/GM_J (JPL's JUP365) within 10⁻⁴ (the moons' own masses: 13–39 ppm)."""
    step = next(s for s in VZ.STEPS if s["id"] == "jupiter")
    rows = _readings("lab.jupiter", step)
    a3 = [((r["r_near_j"] + r["r_far_j"]) / 2) ** 3 for r in rows.values()]
    T2 = [r["clock_turn_d"] ** 2 for r in rows.values()]
    k = _fit0(a3, T2)
    gm = 4 * math.pi ** 2 * 1e27 / (k * 86400.0 ** 2)
    assert gm / D.PLANET_GM_JPL["Jupiter"][0] - 1 == pytest.approx(0.0, abs=1e-4)


# --- every point of every atlas -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("aid", ["explore", "lab.kepler", "lab.earth", "lab.jupiter"])
def test_every_point_ends_with_every_check(aid):
    pts = _points(aid)
    assert len(pts) == len(_grid(SPECS[aid]))
    for i, msgs in pts.items():
        assert msgs, (aid, i)
        assert_checks_pass(msgs)


# --- with a built atlas (LFVIZ_S11_ATLAS) --------------------------------------------------------------------------------
def _built_index():
    """The build's index and the keys this code expects (the files of those keys; a key missing fails)."""
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    want = sitelib.expected(sitelib.planned_world(V))
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


def _built_points(built, aid):
    mf = Path(ATLAS_DIR) / V / built["atlases"][aid]["file"]
    man = json.loads(mf.read_text(encoding="utf-8"))
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    out = {}
    for i, p in enumerate(man["points"]):
        assert p and p[0], (aid, i, "refused or missing")
        out[i] = [m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
    return out


@pytest.fixture(scope="module")
def built():
    return _built_index()


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_S11_ATLAS=<recordings folder of a private build>")
@pytest.mark.parametrize("aid", ["explore", "lab.kepler", "lab.earth", "lab.jupiter"])
def test_built_atlases_end_with_every_check(built, aid):
    pts = _built_points(built, aid)
    assert len(pts) == len(_grid(SPECS[aid]))
    for msgs in pts.values():
        assert_checks_pass(msgs)


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_S11_ATLAS=<recordings folder of a private build>")
def test_built_lab_ways(built):
    """The ways of Lab work on the build's own points (the tests above read them when the build is here)."""
    _CACHE.clear()
    test_lab_kepler_ways()
    test_lab_real_satellites_ways()
    test_lab_jupiter_ways()


def _caption_args(rec):
    return [(c["text"].msgid, dict(c["text"].args)) for c in rec["captions"]]


def _shown_as(msgid, key, got, want):
    """The run's value ``got`` written as the caption's placeholder writes it (its own format: .Nf to N decimals, g to
    6 significant digits) equals the caption's ``want``."""
    m = re.search(r"\{" + key + r":([^}]*)\}", msgid)
    spec = m.group(1) if m else ""
    if spec.endswith("f"):
        d = int(spec[1:-1] or 0)
        return round(got, d) == pytest.approx(want, abs=1e-9)
    return float(f"{got:.6g}") == pytest.approx(want, rel=1e-12)


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_S11_ATLAS=<recordings folder of a private build>")
@pytest.mark.parametrize("rid", ["cannon", "equator"])
def test_built_recording_captions(built, rid):
    """Every number of a Watch caption is the recording's own (each world's launch, landing, turn, farthest point and
    far event), written as the caption writes it."""
    msgs = [protocol.peek_meta(m) for m in _read(Path(ATLAS_DIR) / V / built["recordings"][rid]["file"])]
    worlds, cur = [], None
    for m in msgs:
        if m.get("type") == "header":
            cur = {"ev": {}, "checks": [], "params": m.get("params") or {}}
            worlds.append(cur)
        elif m.get("type") == "event" and cur is not None:
            cur["ev"][m["kind"]] = m
        elif m.get("type") == "check" and cur is not None:
            cur["checks"].append(m)
    for w in worlds:
        assert_checks_pass(w["checks"] + [{"type": "check", "id": "_", "info": True}])
    spec = next(r for r in VZ.VIZ["recordings"] if r["id"] == rid)
    caps = _caption_args(spec)
    assert len(worlds) == 1 + len([s for s in spec["script"] if s["cmd"] == "new_world"]) == len(caps)
    from lfphys.theories.approx import newton as N
    for w, (msgid, args) in zip(worlds, caps):
        ev, launch = w["ev"], w["ev"]["launch"]["data"]
        got = {}
        if "landing" in ev:
            got["L"] = ev["landing"]["data"]["range"] / 1e3
            got["t"] = ev["landing"]["data"]["t"]
        if "turn" in ev:
            got["T"] = ev["turn"]["data"]["period"] / (3600.0 if rid == "equator" else 60.0)
        if "farthest" in ev and ev["farthest"]["t"] > 0:
            got["h"] = ev["farthest"]["data"]["h"] / 1e3
        elif rid == "equator" or ev.get("farthest") is not None:
            got["h"] = w["params"].get("height_km")
        got["c"] = launch["v_c"] / 1e3
        got["vi"] = launch["v"] / 1e3
        got["g"] = launch["v_frame"]
        got["v"] = launch["v"] / 1e3 if "T" in args and rid == "equator" else w["params"].get("v_kms")
        if "far" in ev:
            got["e"] = N.escape_speed(R_EARTH + MOUNTAIN, GM_EARTH) / 1e3
        for k, want in args.items():
            assert k in got and got[k] is not None, (rid, k)
            assert _shown_as(msgid, k, got[k], want), (rid, msgid[:40], k, got[k], want)
