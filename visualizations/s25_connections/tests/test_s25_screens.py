# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S25's screens (EX4 design §4.2, §7; RULES.md §10): every grid point of every atlas builds with every check ✓ (or for
information) and stops at its stop time, or is refused for the reason the world gives (a meter's place the connection
has not); the bench is a bench (a task sheet, no questions, the teacher's variants on the grid); every way of the bench
gives its stated outcome on the built atlas (the readings as the instruments make them, fitted by
``lfphys.tools.stats.linear_fit``, the fit the player mirrors); the outcomes do not depend on the seed (the bench has no
random draw: seeds 2–4); the Watch's captions against the recording.

The built atlas is read from ``LFVIZ_RECORDINGS`` (or ``visualizations/recordings``) when it is there with the key the
code under test would build (``site/record.py --world s25_connections``); otherwise the points the ways need are
computed by the atlas's own runner (``headless.run_spec``, as ``site/atlas.py`` runs them), which gives the same
numbers, and the every-point test computes all 1431 points (about ten minutes of one core)."""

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

from lfphys.tools.stats import linear_fit  # noqa: E402
from lfviz import headless, registry  # noqa: E402
from s25_connections import viz as VZ  # noqa: E402
from s25_connections.engine import bench as B  # noqa: E402

V = "s25_connections"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
SLOW = os.environ.get("LFVIZ_S25_SLOW") == "1"


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def _clock(spec):
    return {"frame_dt": spec["frame_dt"]} if spec.get("frame_dt") else {"fps": spec["fps"], "speed": spec.get("speed")}


def _setup(aid, values) -> B.Setup:
    spec = SPECS[aid]
    p = dict(VZ.SCHEMA.presets[spec["preset"]]["params"])
    p.update(spec["fixed"])
    p.update(registry.expand_values(spec["controls"], values))
    return B.Setup.of(p)


# --- the bench and its task sheet ------------------------------------------------------------------------------------
def test_the_bench_is_a_bench_with_a_task_sheet():
    viz = registry.load(V)
    assert not registry.check(viz) and not registry.check_screens(viz)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"] and ws["record_rows"] == 20
    for v in ws["variants"]:
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    # the grade-8 variant's voltages (3, 6 and 9 V; 3 V) are on the grids; the stop is the time the procedure names
    assert {3.0, 6.0, 9.0} <= set(VZ.STEPS[0]["controls"][0]["values"]) and 3.0 in VZ.STEPS[1]["controls"][0]["values"]
    assert VZ.LAB_END == 1.0 and "(1 s)" in ws["procedure"][0].msgid
    # every step's default path reads inside the meters' specification (the shared browser check measures it)
    for st in VZ.STEPS:
        aid = f"lab.{st['id']}"
        base = {c.get("id") or c["param"]: c["default"] for c in st["controls"]}
        lc = st["controls"][0]
        for u in lc["values"]:
            m = _last(aid, **{**base, lc["param"]: u})
            for inst in st["instruments"]:
                src = VZ.INSTRUMENTS[inst]["reads"]
                if not src.startswith("control:"):
                    assert m.get(src) is not None, (aid, u, inst)


# --- every grid point ------------------------------------------------------------------------------------------------
def _built_messages(aid):
    """{point index: its messages} of the built atlas when it is here with the key the code would build; else None."""
    try:
        want = next(a["key"] for a in sitelib.planned_world(V)["atlases"] if a["id"] == aid)
        idx = json.loads((REC / V / "index.json").read_text(encoding="utf-8"))
        entry = next(a for a in idx["atlases"] if a["id"] == aid)
        if entry["key"] != want:
            return None
        mf = REC / V / entry["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
    except (OSError, ValueError, StopIteration, KeyError):
        return None
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    out = {}
    for i, p in enumerate(man["points"]):
        if p and p[0]:
            out[i] = [m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
        else:
            out[i] = None  # refused
    return out


_CACHE: dict = {}


def _run(aid, values, seed=None):
    spec = SPECS[aid]
    msgs = []
    try:
        headless.run_spec(V, spec["preset"], {**spec["fixed"], **registry.expand_values(spec["controls"], values)},
                          spec["seed"] if seed is None else seed,
                          _clock(spec), spec["stop"], emit=lambda m, b=None: msgs.append(m), end_reason="atlas")
    except headless.PointRefused as e:
        return str(e)
    return msgs


def _point(aid, values):
    """The messages of one point (the built atlas's when it is here), or the refusal's text."""
    key = (aid, tuple(sorted(values.items())))
    if key in _CACHE:
        return _CACHE[key]
    if aid not in _CACHE:
        _CACHE[aid] = _built_messages(aid)
    built = _CACHE[aid]
    if built is not None:
        grid = _grid(SPECS[aid])
        i = next(j for j, g in enumerate(grid) if g == values)
        out = built[i] if built[i] is not None else _run(aid, values)  # a refused point's text from the world
    else:
        out = _run(aid, values)
    _CACHE[key] = out
    return out


def _frames(aid, **values):
    msgs = _point(aid, values)
    assert not isinstance(msgs, str), msgs
    return [m for m in msgs if m.get("type") == "frame"]


def _last(aid, **values):
    return _frames(aid, **values)[-1]["meas"]


def _note(aid, **values):
    return _frames(aid, **values)[-1].get("meas_note") or {}


def _at(aid, t, **values):
    return next(m for m in _frames(aid, **values) if abs(m["t"] - t) < 1e-9)["meas"]


def _built(aid):
    if aid not in _CACHE:
        _CACHE[aid] = _built_messages(aid)
    return _CACHE[aid] is not None


@pytest.mark.parametrize("aid", sorted(SPECS))
def test_every_grid_point_builds_with_every_check_ok_and_stops_by_its_rule(aid):
    """Every point of every atlas (Explore 675 at 3 V, of which 279 refused: a meter's place the connection has not;
    part 1 54, part 2 162, part 3 540, none refused): no check failed (the solver's power and energy balances, the
    supply's, every resistor's and the meters' values against the rules of series and parallel connection), it ends at
    its stop time; the refusals are exactly the places a connection has not."""
    if not (_built(aid) or SLOW):
        pytest.skip("no built atlas with the current key (site/record.py --world s25_connections), "
                    "and LFVIZ_S25_SLOW=1 not set")
    spec = SPECS[aid]
    stop = spec["stop"]["world_s"]
    n_ok = n_ref = 0
    for values in _grid(spec):
        msgs = _point(aid, values)
        refused = B.place_refusal(_setup(aid, values)) is not None
        if isinstance(msgs, str):
            assert refused, (values, msgs)
            n_ref += 1
            continue
        assert not refused, values
        checks = {}
        for m in msgs:
            if m.get("type") == "check":
                checks[m["id"]] = m
        bad = [c["id"] for c in checks.values()
               if not c.get("info") and (c.get("ok") is False or (c.get("ok") is None and abs(c["rel"]) > c["tol"]))]
        assert not bad and {"tellegen", "energy", "I"} <= set(checks), (values, bad, sorted(checks))
        frames = [m for m in msgs if m.get("type") == "frame"]
        assert frames[-1]["t"] == pytest.approx(stop, abs=1e-9), values
        n_ok += 1
    assert n_ref == {"explore": 279}.get(aid, 0) and n_ok == len(_grid(spec)) - n_ref


# --- the ways of the bench, on the built atlas -------------------------------------------------------------------------
def _p1(U, vm, rs="low"):
    return _last("lab.series", U=U, vm=vm, rs=rs)


def _p2(U, am, inp="mA", rs="low"):
    return _last("lab.parallel", U=U, am=am, inp=inp, rs=rs)


def _p3(U, vm, am, inp="mA", rs="low"):
    return _last("lab.mixed", U=U, vm=vm, am=am, inp=inp, rs=rs)


def _sum(*ms, key):
    """A sum of readings and its error (the manual's accuracies, bounds, added)."""
    return sum(m[key] for m in ms), sum(m[f"{key}_err"] for m in ms)


def _fit(xs, ys, sx, sy, model):
    f = linear_fit(np.asarray(xs, float), np.asarray(ys, float), np.asarray(sx, float), np.asarray(sy, float), model)
    return f["params"][-1], f["sigma"][-1]


def test_way_1_in_series_the_voltages_add():
    """[right] 10 Ω and 20 Ω in series on 6 V, the voltmeter moved: U₁ 1.998 ± 0.002 V, U₂ 3.995 ± 0.003 V, their sum
    5.993 V and across both 5.993 ± 0.004 V; at 3 and 9 V the sum differs by 1–2 mV, inside the readings' errors. The
    supply's 6 V less 7 mV: the two copper leads' and the supply's own drop. The line through the origin of U across
    R1 against the supply's setting has the slope the rules of connection give within its error."""
    a, b, c = _p1(6.0, "R1"), _p1(6.0, "R2"), _p1(6.0, "all")
    assert (a["U_V"], b["U_V"], c["U_V"]) == (1.998, 3.995, 5.993)
    for U in (3.0, 6.0, 9.0):
        s, e = _sum(_p1(U, "R1"), _p1(U, "R2"), key="U_V")
        w = _p1(U, "all")
        assert abs(s - w["U_V"]) <= e + w["U_V_err"] and abs(s - w["U_V"]) <= 0.002 + 1e-9, U
    us = SPECS["lab.series"]["controls"][0]["values"]
    pts = [_p1(u, "R1") for u in us]
    g, sg = _fit(us, [p["U_V"] for p in pts], [0.0] * len(us), [p["U_V_err"] for p in pts], "line0")
    ref = VZ.Simulation.lab_reference("series", {}, {"U": us}, "k_low")["value"]
    assert abs(g - ref) < 2 * sg and ref == pytest.approx(10 / 30.0350, rel=1e-4)


def test_way_2_the_voltmeters_10_megohms_on_1_megohm():
    """[wrong] The same with two 1 MΩ resistors: U₁ = U₂ = 2.857 V and across both 6.000 V at 6 V, the sum 5.714 V
    (−4.77 %; −4.73 % … −4.77 % at 3, 6 and 9 V, far beyond the errors): the voltmeter's 10 MΩ across one resistor
    makes it 0.909 MΩ; with 100 and 200 kΩ −0.65 … −0.67 %. Without the meters each would have 3.000 V: the readout's
    reference «without the meters»."""
    a, b, c = _p1(6.0, "R1", "high"), _p1(6.0, "R2", "high"), _p1(6.0, "all", "high")
    assert (a["U_V"], b["U_V"], c["U_V"]) == (2.857, 2.857, 6.0)
    assert a["U_V0"] == pytest.approx(3.0, abs=1e-6)
    for U in (3.0, 6.0, 9.0):
        s, e = _sum(_p1(U, "R1", "high"), _p1(U, "R2", "high"), key="U_V")
        w = _p1(U, "all", "high")
        assert -0.0478 < s / w["U_V"] - 1 < -0.0472 and abs(s - w["U_V"]) > 10 * (e + w["U_V_err"])
        sm = _p1(U, "R1", "mid")["U_V"] + _p1(U, "R2", "mid")["U_V"]
        assert -0.0068 < sm / _p1(U, "all", "mid")["U_V"] - 1 < -0.0064
    k = VZ.Simulation.lab_reference("series", {}, {"U": SPECS["lab.series"]["controls"][0]["values"]}, "k_high")
    assert k["value"] == pytest.approx(10 / 21, rel=1e-6)


def test_way_3_one_ammeter_moved_between_the_branches():
    """[wrong] 10 Ω ∥ 20 Ω on 3 V, the ammeter's mA input moved: in the main line 0.3529 A, in the branches 0.2530
    and 0.1369 A, together 0.3899 A, 10.5 % more (the design's 10.51 % without the voltmeter): its 1.8 Ω is a third
    resistor wherever it stands. The voltmeter across the pair reads 2.352 V with it in the main line, 2.986 V with it
    in a branch: the 0.64 V it takes. R = U / I for the branch of R1 reads 11.80 Ω (R1 and the burden)."""
    m, r1, r2 = _p2(3.0, "main"), _p2(3.0, "R1"), _p2(3.0, "R2")
    assert (m["I_A"], r1["I_A"], r2["I_A"]) == (0.3529, 0.253, 0.1369)
    assert (r1["I_A"] + r2["I_A"]) / m["I_A"] - 1 == pytest.approx(0.1048, abs=2e-4)
    assert (m["U_V"], r1["U_V"]) == (2.352, 2.986) and r1["U_V"] / r1["I_A"] == pytest.approx(11.80, abs=0.01)
    assert _p2(0.5, "R1")["I_A"] + _p2(0.5, "R2")["I_A"] > 1.10 * _p2(0.5, "main")["I_A"]


def test_way_4_the_A_input_keeps_the_rule_within_its_accuracy():
    """[right] The same with the A input (0.03 Ω): 0.446 A in the main line, 0.298 + 0.149 = 0.447 A in the branches
    (+0.2 %, inside ±0.009 A of the three readings); the voltmeter 2.971–2.984 V. Its 1 mA resolution keeps three
    digits."""
    m, r1, r2 = _p2(3.0, "main", "A"), _p2(3.0, "R1", "A"), _p2(3.0, "R2", "A")
    assert (m["I_A"], r1["I_A"], r2["I_A"]) == (0.446, 0.298, 0.149)
    s, e = _sum(r1, r2, key="I_A")
    assert abs(s - m["I_A"]) < e + m["I_A_err"]


def test_way_5_the_uA_input_on_ten_ohms():
    """[wrong] The µA input (100 Ω) on the 10 Ω pair: from 1 V on its display reads OL (28 mA through it at 3 V, beyond
    6000 µA; the 0.44 A fuse holds): «Measure» says why and records nothing; at 0.5 V it reads 4.686 mA in the main
    line, against 58.81 mA on the mA input and 74 mA on the A input — the 100 Ω burden is ten times the load."""
    for am in ("main", "R1", "R2"):
        for U in (1.0, 3.0):
            assert _p2(U, am, "uA").get("I_A") is None and "OL" in str(_note("lab.parallel", U=U, am=am, inp="uA",
                                                                              rs="low")["I_A"])
    assert _p2(0.5, "main", "uA")["I_A"] == pytest.approx(4.686e-3, abs=1e-9)
    assert _p2(0.5, "main")["I_A"] == pytest.approx(0.05881, abs=1e-9) and _p2(0.5, "main", "A")["I_A"] == 0.074


def test_way_6_the_mA_and_A_inputs_on_kilo_and_megohms():
    """[wrong] 100 kΩ ∥ 200 kΩ on 3 V: the mA input reads 0.05, 0.03 and 0.01 mA (± 0.04 mA), the A input 0.000 A: the
    currents, 45 µA, lie below their resolution; the µA input reads 45.2, 30.0 and 15.0 µA (±0.5 µA): I₁ + I₂ within
    0.5 % of I, inside the errors."""
    assert [_p2(3.0, am, "mA", "mid")["I_A"] for am in ("main", "R1", "R2")] == [5e-05, 3e-05, 1e-05]
    assert all(_p2(3.0, am, "A", "mid")["I_A"] == 0.0 for am in ("main", "R1", "R2"))
    m, r1, r2 = (_p2(3.0, am, "uA", "mid") for am in ("main", "R1", "R2"))
    assert (m["I_A"], r1["I_A"], r2["I_A"]) == (4.52e-05, 3e-05, 1.5e-05)
    s, e = _sum(r1, r2, key="I_A")
    assert abs(s - m["I_A"]) < e + m["I_A_err"]


def test_way_7_the_voltmeters_current_in_the_main_line():
    """[wrong] 1 MΩ ∥ 1 MΩ on 3 V, the µA input, the voltmeter across the pair: in the main line 6.3 µA, in the
    branches 3.0 + 3.0 µA: the main line also carries the voltmeter's 0.3 µA (10 MΩ beside 0.5 MΩ, +5 %), within the
    readings' ±1.2 µA but always on the same side."""
    m, r1, r2 = (_p2(3.0, am, "uA", "high") for am in ("main", "R1", "R2"))
    assert (m["I_A"], r1["I_A"], r2["I_A"]) == (6.3e-06, 3e-06, 3e-06)
    assert m["I_A0"] == pytest.approx(6.0e-6, rel=1e-3)


def test_way_8_read_before_the_display_settles():
    """[wrong] Read 0.1 s after the switch closes, the displays show 80 % of their values (one pole, 80 % in 100 ms):
    the voltmeter 1.882 V of 2.352 V, the ammeter 0.2823 A of 0.3529 A; at 0.05 s 55 %; at 0.5 s within two counts."""
    at = {t: _at("lab.parallel", t, U=3.0, am="main", inp="mA", rs="low") for t in (0.05, 0.1, 0.5, 1.0)}
    assert (at[0.1]["U_V"], at[0.1]["I_A"]) == (1.882, 0.2823)
    assert at[0.1]["U_V"] / at[1.0]["U_V"] == pytest.approx(0.80, abs=1e-3)
    assert at[0.05]["I_A"] / at[1.0]["I_A"] == pytest.approx(0.553, abs=1e-3)
    assert abs(at[0.5]["I_A"] - at[1.0]["I_A"]) <= 2e-4 + 1e-12


def test_way_9_the_mixed_connection_by_parts():
    """[right] R1 = 10 Ω in series with 20 Ω ∥ 47 Ω on 6 V: U / I of the whole 5.574 V / 0.2320 A = 24.03 Ω (mA input;
    A input 5.984 V / 0.249 A), R1 + R2·R3 / (R2 + R3) = 24.03 Ω; U₁ + U₂₃ = 2.320 + 3.255 = 5.575 V against 5.574 V;
    the branches 0.1644 + 0.0720 = 0.2364 A against 0.2320 A in the main line (+1.9 %: the mA input's 1.8 Ω beside
    20 and 47 Ω)."""
    w = _p3(6.0, "all", "main")
    assert (w["U_V"], w["I_A"]) == (5.574, 0.232) and w["U_V"] / w["I_A"] == pytest.approx(10 + 20 * 47 / 67, abs=0.01)
    assert (_p3(6.0, "R1", "main")["U_V"], _p3(6.0, "R2", "main")["U_V"]) == (2.32, 3.255)
    b2, b3 = _p3(6.0, "all", "R2")["I_A"], _p3(6.0, "all", "R3")["I_A"]
    assert (b2, b3) == (0.1644, 0.072) and (b2 + b3) / w["I_A"] - 1 == pytest.approx(0.019, abs=1e-3)
    a = _p3(6.0, "all", "main", "A")
    assert a["U_V"] / a["I_A"] == pytest.approx(24.03, abs=0.01)


def test_way_10_the_mixed_connection_of_megohms():
    """[wrong] The same with three 1 MΩ on 6 V: U₁ 3.871 V, U₂₃ 1.935 V, their sum 5.806 V against 6.000 V across the
    whole (−3.2 %): the voltmeter across R1 or across the pair changes the division it measures."""
    u1, u2, u = (_p3(6.0, v, "main", "uA", "high")["U_V"] for v in ("R1", "R2", "all"))
    assert (u1, u2, u) == (3.871, 1.935, 6.0) and (u1 + u2) / u - 1 == pytest.approx(-0.0323, abs=5e-4)


def test_the_resistors_film_limit_refuses_the_ten_ohm_pair_at_six_volts():
    """[neutral] Not on the grids (part 2 stops at 3 V): on a server, 10 Ω ∥ 20 Ω at 6 V is refused before it is
    computed — R1 would take 3.53 W (the A input in the main line) and its film reach 285 °C, beyond the sheet's 250 °C."""
    with pytest.raises(Exception) as e:
        VZ.Simulation.check_params({"U": 6.0, "topology": "parallel", "set": "low", "voltmeter": "all",
                                    "ammeter": "main", "input": "A"})
    assert "250 °C" in str(e.value) and "285 °C" in str(e.value) and "3.53 W" in str(e.value)


@pytest.mark.parametrize("seed", [2, 3, 4])
def test_the_outcomes_do_not_depend_on_the_seed(seed):
    """The bench has no random draw: seeds 2–4 give every frame of the ways' points exactly as seed 1."""
    for aid, values in (("lab.parallel", {"U": 3.0, "am": "main", "inp": "mA", "rs": "low"}),
                        ("lab.series", {"U": 6.0, "vm": "R1", "rs": "high"})):
        a = [m["meas"] for m in _point(aid, values) if m.get("type") == "frame"]
        b = [m["meas"] for m in _run(aid, values, seed=seed) if m.get("type") == "frame"]
        assert a == b


# --- the Watch's captions -----------------------------------------------------------------------------------------------
def test_the_story_captions_are_the_recordings_numbers():
    """The captions of «story», read 1 s after each switch closes (each caption with a reading at least 0.5 s of the world
    after its world's start: the displays settled to the last count): 10 Ω + 20 Ω on 6 V, 1.885, 3.769 and 5.654 V, 188.5 mA;
    1 MΩ + 1 MΩ: 2.857 + 2.857 = 5.714 V against 6.000 V (4.8 % less); 10 Ω ∥ 20 Ω on 3 V: 352.9 mA in the main line,
    253.0 + 136.9 = 389.9 mA in the branches (10.5 % more)."""
    rec = next(r for r in VZ.VIZ["recordings"] if r["id"] == "story")
    msgs = []
    headless.run_spec(V, rec["preset"], {}, rec["seed"], {"fps": rec["fps"], "speed": rec["speed"]},
                      {"world_s": rec["seconds"] * rec["speed"]}, emit=lambda m, b=None: msgs.append(m),
                      script=rec["script"])
    worlds, cur = [], None
    for m in msgs:
        if m.get("type") == "header":
            cur = []
            worlds.append(cur)
        elif m.get("type") == "frame" and cur is not None:
            cur.append(m)
    assert len(worlds) == len(VZ.STORY)
    at1 = [next(f["meas"] for f in w if abs(f["t"] - 1.0) < 1e-6) for w in worlds]
    W = VZ.WATCH
    assert (at1[0]["U_V"], at1[0]["I_A"] * 1e3, at1[1]["U_V"], at1[2]["U_V"]) == pytest.approx(
        (W["u1"], W["i"], W["u2"], W["u"]), abs=1e-9)
    assert W["s"] == pytest.approx(W["u1"] + W["u2"], abs=1e-9)
    assert (at1[3]["U_V"], at1[4]["U_V"], at1[5]["U_V"]) == pytest.approx((W["h1"], W["h2"], W["hu"]), abs=1e-9)
    assert W["hs"] == pytest.approx(W["h1"] + W["h2"]) and W["d"] == pytest.approx(100 * (1 - W["hs"] / W["hu"]), abs=5e-3)
    assert [at1[k]["I_A"] * 1e3 for k in (6, 7, 8)] == pytest.approx([W["im"], W["i1"], W["i2"]], abs=1e-9)
    assert W["is"] == pytest.approx(W["i1"] + W["i2"]) and W["p"] == pytest.approx(100 * (W["is"] / W["im"] - 1), abs=5e-3)
    starts = [at for at, _p in VZ.STORY]
    for c in rec["captions"]:
        if not c["text"].args:  # a caption without a reading (the first: the bench before the switch closes)
            continue
        k = max(j for j, s in enumerate(starts) if s <= c["at"])
        assert (c["at"] - starts[k]) * rec["speed"] >= 0.5, c["at"]
