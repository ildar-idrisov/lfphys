# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S24's screens (EX4 design §4.1; RULES.md §10): the bench is a bench (a task sheet, no questions, the teacher's
variants on the grid); every way of the bench (the design's §4.1 table with the world's own numbers, and the ways the
world added) gives its stated outcome, read as the instruments read it; every grid point builds with every check ✓;
the Watch's captions are the runs' numbers.

The built atlas is read from ``LFVIZ_RECORDINGS`` (or ``visualizations/recordings``) when it is there with the key the
code under test would build (``site/record.py --world s24_ohms_law``); otherwise a way's points are computed by the
atlas's own runner (``headless.run_spec``), which gives the same numbers (a point costs 0.1–3 s). The every-point test
needs a built atlas or ``LFVIZ_S24_SLOW=1`` (about 25 min of one CPU)."""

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
import atlas as A  # noqa: E402
import sitelib  # noqa: E402

from lfphys.tools.stats import linear_fit  # noqa: E402
from lfviz import headless, registry  # noqa: E402
from s24_ohms_law import viz as VZ  # noqa: E402
from s24_ohms_law.engine import bench as B  # noqa: E402

V = "s24_ohms_law"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
SLOW = os.environ.get("LFVIZ_S24_SLOW") == "1"


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


# --- the bench and its task sheet ------------------------------------------------------------------------------------
def test_the_bench_is_a_bench_with_a_task_sheet():
    viz = registry.load(V)
    assert not registry.check(viz) and not registry.check_screens(viz)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"]
    assert ws["record_rows"] >= max(len(c["values"]) for c in VZ.STEPS[2]["controls"])
    for v in ws["variants"]:
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    # nothing judged: the laws are data computed by the world, no «check against the law»
    for st in VZ.STEPS:
        for law in st.get("laws", []):
            ref = VZ.Simulation.lab_reference(st["id"], {}, {}, law["reference"])
            assert ref["kind"] in ("closed form", "engine") and ref["value"] > 0


# --- every grid point ------------------------------------------------------------------------------------------------
def _built_messages(aid):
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
        out[i] = ([m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
                  if p and p[0] else None)
    return out


_CACHE: dict = {}


def _run(aid, values):
    spec = SPECS[aid]
    msgs = []
    try:
        headless.run_spec(V, spec["preset"], A.params_of(spec, values), spec["seed"], A.clock_of(spec), spec["stop"],
                          emit=lambda m, b=None: msgs.append(m), end_reason="atlas")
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
        i = next(j for j, g in enumerate(_grid(SPECS[aid])) if g == values)
        out = built[i] if built[i] is not None else _run(aid, values)
    else:
        out = _run(aid, values)
    _CACHE[key] = out
    return out


def _frames(aid, **values):
    msgs = _point(aid, values)
    assert not isinstance(msgs, str), msgs
    return [m for m in msgs if m.get("type") == "frame"]


def _last(aid, **values):
    return _frames(aid, **values)[-1]


def _at(aid, t, **values):
    return next(m for m in _frames(aid, **values) if abs(m["t"] - t) < 1e-9)


def _events(aid, **values):
    return [(m.get("kind"), m.get("t")) for m in _point(aid, values) if m.get("type") == "event"]


def _checks(msgs):
    out = {}
    for m in msgs:
        if m.get("type") == "check":
            out[m["id"]] = m
    return out


def _refused(aid, v):
    """The set-ups the world refuses: a 10 Ω PR02 whose film would pass the sheet's 250 °C — on 6 V through the A
    input or straight on the supply (the ammeter across it on its A input leaves it almost nothing; on the mA input the
    fuse clears and the resistor takes the supply)."""
    if aid == "explore":
        return v["elem"] == "r10" and v["U"] == 6.0
    if aid == "lab.iu":
        return v["res"] == "r10" and v["U"] == 6.0 and v["amm"] in ("series_A", "across_mA") and v["vm"] != "series"
    return False


@pytest.mark.skipif(not SLOW and _built_messages("lab.iu") is None, reason="needs the built atlas or LFVIZ_S24_SLOW=1")
@pytest.mark.parametrize("aid", sorted(SPECS))
def test_every_grid_point_builds_with_every_check_ok_and_stops_by_its_rule(aid):
    spec = SPECS[aid]
    stop = spec["stop"]["world_s"]
    n_ok = n_ref = 0
    for values in _grid(spec):
        msgs = _point(aid, values)
        if isinstance(msgs, str):
            assert _refused(aid, values), (values, msgs)
            assert "250 °C" in msgs
            n_ref += 1
            continue
        assert not _refused(aid, values), values
        checks = _checks(msgs)
        bad = [c["id"] for c in checks.values() if headless.check_state(c) == "failed"]
        assert not bad and {"tellegen", "energy", "cold", "resistive"} <= set(checks), (values, bad, sorted(checks))
        frames = [m for m in msgs if m.get("type") == "frame"]
        assert frames[-1]["t"] == pytest.approx(stop, abs=1e-9), values
        n_ok += 1
    assert n_ok == len(_grid(spec)) - n_ref


# --- the ways of the bench ------------------------------------------------------------------------------------------------
P1, P2, P3 = "lab.iu", "lab.wire", "lab.rheostat"


def _w(wire, U=1.0, vm="element", inp="A"):
    return _last(P2, wire=wire, U=U, vm=vm, inp=inp)["meas"]


def test_way_1_the_voltmeter_across_the_wire_and_the_ammeter():
    """U/I with the voltmeter across the wire and the ammeter is the wire's resistance plus the ammeter's burden, read at
    the step's end, 30 s after the switch: on the 1.0 mm constantan wire +4.8 % with the A input (0.03 Ω), +289 % with the
    mA input (1.8 Ω); on the warm brass (47.5 °C on the A input) +8.4 % and +529 %. [error in earlier] (review R-S4a P7)
    this named the design's cold +8.8 % and +530 % for brass; at 1 s the run gives +8.7 % and +530 %. With the mA input
    the current is smaller too (its burden is in the circuit)."""
    out = {}
    for wire in ("c10", "brass"):
        for inp in ("A", "mA"):
            m = _w(wire, vm="element_ammeter", inp=inp)
            r_true = m["R_el"]
            out[(wire, inp)] = m["U_V"] / m["I_A"] / r_true - 1.0
    assert out[("c10", "A")] == pytest.approx(0.03 / 0.624, abs=0.006)
    assert out[("c10", "mA")] == pytest.approx(1.8 / 0.624, rel=0.01)
    assert out[("brass", "A")] == pytest.approx(0.03 / 0.345, abs=0.01)
    assert out[("brass", "mA")] == pytest.approx(1.8 / 0.34, rel=0.02)
    assert _w("c10", inp="mA", vm="element_ammeter")["I_A"] < 0.5 * _w("c10")["I_A"]


def test_way_2_the_voltmeter_across_the_wire_only():
    """U/I of the readings with the voltmeter across the wire alone: the wire's resistance within the meters' own
    errors (the voltmeter's 10 MΩ adds 6·10⁻⁸)."""
    for wire in B.WIRES:
        m = _w(wire)
        r = m["U_V"] / m["I_A"]
        rel = (m["U_V_err"] / m["U_V"] + m["I_A_err"] / m["I_A"])
        assert abs(r / m["R_el"] - 1.0) <= rel, (wire, r, m["R_el"], rel)


def test_way_3_the_ohmmeter_on_the_thick_wire():
    """The ohmmeter (600 Ω range, 0.1 Ω resolution, ±(0.2 % + 2 counts)) on the 1.0 mm wire through the two copper leads
    reads 0.7 ± 0.2 Ω, while U/I gives 0.624 Ω: the leads' 0.034 Ω move the display a digit, inside its accuracy."""
    m = _w("c10")
    assert m["R_ohm"] == 0.7 and m["R_ohm_err"] == pytest.approx(0.2014, abs=1e-3)
    assert abs(m["U_V"] / m["I_A"] - 0.624) < 0.01
    assert _w("brass")["R_ohm"] == 0.4 and _w("c035")["R_ohm"] == 5.1


def test_way_4_the_diameter_taken_for_the_radius():
    """ρ = R·A/l with A = π·d²/4 gives constantan's 0.49 Ω·mm²/m (ISOTAN's nominal); with πd² (the diameter taken for
    the radius) four times that; brass 0.067 Ω·mm²/m (1/15 MS/m)."""
    for wire, rho in (("c05", 0.49), ("c035", 0.49), ("pair_p", 0.49), ("pair_s", 0.49), ("brass", 0.0667)):
        m = _w(wire, U=0.5)
        R = m["U_V"] / m["I_A"]
        S = m["n_w"] * np.pi * m["d_mm"] ** 2 / 4
        r1 = R * S / m["l_m"]
        assert r1 == pytest.approx(rho, rel=0.02), (wire, r1)
        assert R * m["n_w"] * np.pi * m["d_mm"] ** 2 / m["l_m"] == pytest.approx(4 * r1, rel=1e-12)


def test_way_5_the_brass_wire_read_late():
    """Brass on the supply's 3 A limit (2 or 3 V): U/I read at 1 s and at 30 s differ by 6.4 %, 7.2 % above its 20 °C
    resistance at 30 s (63 °C): not «constant physical conditions»; constantan's changes by less than 0.02 %."""
    for U in (2.0, 3.0):
        f = _frames(P2, wire="brass", U=U, vm="element", inp="A")
        m1 = next(x["meas"] for x in f if abs(x["meas"].get("t_s", -1) - 1.0) < 1e-9)
        m30 = f[-1]["meas"]
        assert m1["I_A"] == pytest.approx(3.0, abs=0.01) and m30["I_A"] == pytest.approx(3.0, abs=0.01)
        g = (m30["U_V"] / m30["I_A"]) / (m1["U_V"] / m1["I_A"]) - 1.0
        assert 0.055 < g < 0.07, g
        assert 0.065 < m30["R_el"] / m30["R20"] - 1.0 < 0.08
        assert 55.0 < m30["T_el"] < 70.0
    f = _frames(P2, wire="c10", U=3.0, vm="element", inp="A")
    assert abs(f[-1]["meas"]["R_el"] / f[2]["meas"]["R_el"] - 1.0) < 2e-4


def test_way_6_the_thin_constantan_wire_at_2_A():
    """The 0.35 mm constantan wire on the 15 V range's 2 A limit (Watch «warm»): it reaches 250 °C in 30 s (ISOTAN's
    temperature-coefficient band is stated only to 105 °C, its curve to 300 °C), its resistance changes by −0.25 %."""
    b = VZ.bench_of(B.Setup(element="c035", U=12.0, span=30.0))
    k = b.t.size - 1
    assert b.current_limited(k) and b.i_limit == 2.0
    assert round(b.element_temperature(k)) == VZ.WATCH["warm"]["Th"]
    r = b.element_voltage(k) / b.element_current(k) / B.r20_of("c035") - 1.0
    assert round(100 * r, 2) == VZ.WATCH["warm"]["dRh"]


def test_way_7_the_rheostat_by_its_two_fixed_ends():
    """By its two fixed ends the slider changes nothing: the same current at every position (0.0358 A with 10 Ω); by
    end A and the slider it runs from 0.338 A to 0.0358 A; the divider brings the load's voltage from 3.37 V to 0."""
    ends = {_last(P3, x=x, conn="ends", ld="r10")["meas"]["I_A"] for x in VZ._X}
    assert ends == {0.03577}
    ser = [_last(P3, x=x, conn="series", ld="r10")["meas"]["I_A"] for x in VZ._X]
    assert ser[0] == pytest.approx(0.338, abs=1e-3) and ser[-1] == pytest.approx(0.0358, abs=1e-4)
    assert all(a > b for a, b in zip(ser, ser[1:]))
    div = [_last(P3, x=x, conn="divider", ld="r10")["meas"]["U_V"] for x in VZ._X]
    assert div[0] == pytest.approx(3.37, abs=0.01) and div[-1] == 0.0


def test_way_8_the_ammeter_across_the_resistor():
    """The ammeter across the resistor: on its A input it shorts it, the supply holds its 3 A limit and the ammeter
    reads it (the resistor keeps 1 %); on its mA input (1.8 Ω) the current through it is the supply's over 1.8 Ω: its
    0.44 A fuse clears (from 1 V) in milliseconds to seconds by its curve, then the resistor takes the supply."""
    m = _last(P1, res="r20", U=3.0, amm="across_A", vm="element")["meas"]
    assert m["I_A"] == pytest.approx(2.99, abs=0.01) and m["U_V"] < 0.1
    assert ("limit", pytest.approx(0.0, abs=1e-3)) in [(k, t) for k, t in _events(P1, res="r20", U=3.0, amm="across_A",
                                                                                     vm="element")]
    ev = dict(_events(P1, res="r20", U=6.0, amm="across_mA", vm="element"))
    assert "fuse" in ev and ev["fuse"] < 0.05
    m = _last(P1, res="r20", U=6.0, amm="across_mA", vm="element")["meas"]
    assert m["I_A"] == 0.0 and m["U_V"] == pytest.approx(5.99, abs=0.01)
    assert "fuse" not in dict(_events(P1, res="r20", U=0.5, amm="across_mA", vm="element"))


def test_way_9_the_marked_value_and_its_band():
    """The resistor is computed at its marked value; the drawer shows what a real PR02 may be at the run's power: at
    10 Ω and 4 V (1.6 W through the mA input's 1.8 Ω: 1.15 W, the film at 106 °C) ±5 % and ±2.2 %."""
    msgs = _point(P1, {"res": "r10", "U": 4.0, "amm": "series_mA", "vm": "element"})
    d = _checks(msgs)["drift"]
    assert d["value"] == 10.0 and d.get("info")
    m = _last(P1, res="r10", U=4.0, amm="series_mA", vm="element")["meas"]
    assert m["U_V"] / m["I_A"] == pytest.approx(10.0, abs=0.04)


def test_way_10_a_2_W_resistor_above_its_rating():
    """The 10 Ω PR02 on 5 V (2.5 W): above its rated power and its voltage limit √(2 W · 10 Ω) = 4.47 V (events); on
    5.5 V its film passes the sheet's hot-spot limit of 220 °C; on 6 V it would pass the film's maximum of 250 °C: that
    set-up is refused, with the engine's text."""
    assert {"over_P", "over_U"} <= {k for k, _t in _events(P1, res="r10", U=5.0, amm="series_A", vm="element")}
    assert "over_hot_spot" in {k for k, _t in _events(P1, res="r10", U=5.5, amm="series_A", vm="element")}
    txt = _point(P1, {"res": "r10", "U": 6.0, "amm": "series_A", "vm": "element"})
    assert isinstance(txt, str) and "250 °C" in txt
    assert not isinstance(_point(P1, {"res": "r20", "U": 6.0, "amm": "series_A", "vm": "element"}), str)


def test_way_11_the_mA_input_on_large_currents():
    """The mA input in series: below 0.44 A it reads with its burden in the circuit (the 1.0 mm wire on 1 V: 0.407 A
    instead of 1.45 A); the brass wire on 2 V drives 0.92 A, more than its display holds (600.0 mA): «OL», a reading with
    no number, to the step's end — the 0.44 A fuse's sheet gives no clearing time below 1.235 A (its curve ends there at
    293 s), so it cannot clear within the 31 s; the row is refused with that reason. [error in earlier] (review R-S4a P7)
    this said «until its fuse clears»."""
    assert _w("c10", inp="mA")["I_A"] == pytest.approx(0.407, abs=0.002)
    fr = _frames(P2, wire="brass", U=2.0, vm="element", inp="mA")
    notes = [f.get("meas_note", {}).get("I_A") for f in fr]
    ev = dict(_events(P2, wire="brass", U=2.0, vm="element", inp="mA"))
    assert notes[-1] and "fuse" not in ev and "I_A" not in fr[-1]["meas"]


def test_way_12_the_supplys_current_limit():
    """Brass on 2 V: the supply reaches its 3 A limit and holds the current; the voltage across the wire is then set by
    the wire (1.03–1.09 V), not by the supply's setting."""
    assert "limit" in dict(_events(P2, wire="brass", U=2.0, vm="element", inp="A"))
    m = _w("brass", U=2.0)
    assert m["I_A"] == pytest.approx(3.0, abs=0.01) and 1.0 < m["U_V"] < 1.12


def test_way_13_the_voltmeter_in_series():
    """The voltmeter in series passes 0.6 µA: it reads the supply's voltage, the ammeter nothing."""
    m = _last(P1, res="r47", U=4.0, amm="series_mA", vm="series")["meas"]
    assert m["U_V"] == pytest.approx(4.0, abs=0.002) and m["I_A"] == 0.0


def test_part_1_U_against_I_is_a_line_with_the_resistors_slope():
    """Part 1 with the meters placed right: a line through the origin of U against I has the resistor's U/I = R ∥ 10 MΩ
    within its error (the readings' own errors)."""
    for res in ("r20", "r47", "r100"):
        us, ii, eu, ei = [], [], [], []
        for U in VZ._U_EXPLORE:
            m = _last(P1, res=res, U=U, amm="series_mA", vm="element")["meas"]
            us.append(m["U_V"]); ii.append(m["I_A"]); eu.append(m["U_V_err"]); ei.append(m["I_A_err"])
        f = linear_fit(np.array(ii), np.array(us), np.array(ei), np.array(eu), "line0")
        ref = VZ.Simulation.lab_reference("iu", {}, {}, res)["value"]
        assert abs(f["params"][-1] - ref) < 3 * f["sigma"][-1] + 1e-9, (res, f["params"], ref)


def test_part_2_R_against_l_over_A_for_constantan():
    """R against l/A over the constantan wires (cold, 1 s, 0.5 V): a line through the origin of slope 0.49 Ω·mm²/m."""
    xs, ys = [], []
    for wire in ("c035", "c05", "c07", "c10", "pair_s", "pair_p"):
        f = _frames(P2, wire=wire, U=0.5, vm="element", inp="A")
        m = next(x["meas"] for x in f if abs(x["meas"].get("t_s", -1) - 1.0) < 1e-9)
        xs.append(m["l_m"] / (m["n_w"] * np.pi * m["d_mm"] ** 2 / 4)); ys.append(m["U_V"] / m["I_A"])
    k = float(np.dot(xs, ys) / np.dot(xs, xs))
    assert k == pytest.approx(VZ.Simulation.lab_reference("wire", {}, {}, "rho_c")["value"], rel=0.01)


def test_every_lab_step_measures_on_the_paths_the_browser_check_takes():
    """``tests/browser/demo_screens.mjs`` measures each step's first control over its grid with the other controls at
    their defaults, then the first set-up control at its first other value: every such row has a value in each of the
    step's instruments (no refused row there)."""
    for st in VZ.STEPS:
        aid = f"lab.{st['id']}"
        ctl = st["controls"]
        dflt = {(c.get("id") or c["param"]): c["default"] for c in ctl}
        first = ctl[0].get("id") or ctl[0]["param"]
        paths = [{**dflt, first: v} for v in ctl[0]["values"]]
        other = ctl[1].get("id") or ctl[1]["param"]
        v1 = next(v for v in ctl[1]["values"] if v != dflt[other])
        paths.append({**dflt, first: ctl[0]["values"][-1], other: v1})
        reads = [VZ.INSTRUMENTS[i]["reads"] for i in st["instruments"]]
        for p in paths:
            m = _last(aid, **p)["meas"]
            for r in reads:
                if r.startswith("control:"):
                    continue
                assert m.get(r) is not None, (aid, p, r)


# --- the Watch's captions are the runs' numbers ---------------------------------------------------------------------------
def _reading_at(element, U, t):
    b = VZ.bench_of(B.Setup(element=element, U=U, span=30.0 if t > 4 else 4.0))
    k = b.index_at(t)
    return b, k, b.reading("VM", k), b.reading("AM", k)


def test_the_watch_captions_are_the_runs_numbers():
    w = VZ.WATCH
    for U, key in ((1.0, "I1"), (2.0, "I2"), (4.0, "I4"), (6.0, "I6")):
        _b, _k, rv, ra = _reading_at("c05", U, 2.9)
        assert ra.shown == pytest.approx(w["ohm"][key], abs=1e-9), (U, ra.shown)
    assert round(rv.shown / ra.shown, 2) == w["ohm"]["R"]          # the 6 V caption's U/I
    b, k, _rv, ra = _reading_at("brass", 1.0, 1.0)
    assert ra.shown == pytest.approx(w["warm"]["I0"], abs=1e-9)
    b, k, _rv, ra = _reading_at("brass", 1.0, 30.0)
    assert ra.shown == pytest.approx(w["warm"]["I30"], abs=1e-9)
    assert round(b.element_temperature(k), 1) == w["warm"]["T30"]
    r30 = b.element_voltage(k) / b.element_current(k)
    k1 = b.index_at(1.0)
    assert round(100 * (r30 / (b.element_voltage(k1) / b.element_current(k1)) - 1.0), 1) == w["warm"]["dR"]
    for el, key in (("c07", "R1"), ("pair_s", "Rs"), ("pair_p", "Rp")):
        _b, _k, rv, ra = _reading_at(el, 1.0, 2.9)
        assert round(rv.shown / ra.shown, 2) == w["pair"][key], (el, rv.shown / ra.shown)


def test_a_solvers_residue_is_drawn_as_no_current():
    """Part 2 with the switch open: the return lead carries only the solver's residue (10⁻¹⁵ to 10⁻¹³ A beside the
    ohmmeter's 7.3 V, under its floor of 9·10⁻¹³ A); the frame draws it as 0, while the lifted ohmmeter's lead later
    carries its 7 pA. [error in earlier] (review R-S4a V3) «0.00266 pA» was drawn with an arrow."""
    for wire in B.WIRES:
        f0 = _frames(P2, wire=wire, U=1.0, vm="element", inp="A")
        assert f0[0]["circuit"]["i"]["LR"] == 0.0, wire
        assert abs(f0[-1]["circuit"]["i"]["SO"]) > 1e-12, wire
