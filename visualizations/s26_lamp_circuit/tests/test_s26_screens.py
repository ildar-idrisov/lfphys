# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S26's screens (EX3 electricity design §3.2, §7; RULES.md §10): every grid point of every atlas builds with every check
✓ (or for information) and stops at its stop time, or is refused for the reason the world gives; the bench is a bench
(a task sheet, no questions, the teacher's variants on the grid); every way of the bench gives its stated outcome on
the built atlas (the readings as the instruments make them, fitted by ``lfphys.tools.stats.linear_fit``, the fit the
player mirrors); the outcomes do not depend on the seed (the seed only places the drawn electrons: seeds 2–4); the
Watch's captions against the recording.

The built atlas is read from ``LFVIZ_RECORDINGS`` (or ``visualizations/recordings``) when it is there with the key the
code under test would build (``site/record.py --world s26_lamp_circuit``); otherwise the points the ways need are
computed by the atlas's own runner (``headless.run_spec``, as ``site/atlas.py`` runs them), which gives the same
numbers, and the every-point test computes all 635 points (about half an hour)."""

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
import sitelib  # noqa: E402

from lfphys.tools.stats import linear_fit  # noqa: E402
from lfviz import headless, registry  # noqa: E402
from s26_lamp_circuit import viz as VZ  # noqa: E402
from s26_lamp_circuit.engine import bench as B  # noqa: E402

V = "s26_lamp_circuit"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def _clock(spec):
    return {"frame_dt": spec["frame_dt"]} if spec.get("frame_dt") else {"fps": spec["fps"], "speed": spec.get("speed")}


# --- the bench and its task sheet ------------------------------------------------------------------------------------
def test_the_bench_is_a_bench_with_a_task_sheet():
    viz = registry.load(V)
    assert not registry.check(viz) and not registry.check_screens(viz)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"] and ws["record_rows"] == 24
    assert ws["record_rows"] == len(VZ.STEPS[0]["controls"][0]["values"])
    for v in ws["variants"]:
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    # the grade-8 variant's voltages are on part 1's grid
    us = VZ.STEPS[0]["controls"][0]["values"]
    assert all(u in us for u in (0.5, 1.0, 1.5, 4.5))
    # the stop is the time the procedure names
    assert VZ.LAB_END == 6.0 and "(6 s)" in ws["procedure"][0].msgid
    assert "at 6 s" in ws["variants"][0]["text"]["procedure"][0].msgid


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


def _last(aid, **values):
    msgs = _point(aid, values)
    assert not isinstance(msgs, str), msgs
    return [m for m in msgs if m.get("type") == "frame"][-1]["meas"]


def _at(aid, t, **values):
    msgs = _point(aid, values)
    return next(m for m in msgs if m.get("type") == "frame" and abs(m["t"] - t) < 1e-9)["meas"]


def _events(aid, **values):
    return [(m.get("kind"), m.get("t")) for m in _point(aid, values) if m.get("type") == "event"]


def _refused_part1(v):
    """Part 1's set-ups the world refuses: the ammeter's mA input across the element, where its display reads OL to the
    end (1.25–2.5 V: the current through it is between 600 mA and the fuse curve's 1.235 A, or its fuse clears later
    than 6 s), with the voltmeter not in series (in series it passes 0.35 µA)."""
    return v["amm"] == "across_mA" and v["vm"] != "series" and 1.25 <= v["U"] <= 2.5


@pytest.mark.parametrize("aid", sorted(SPECS))
def test_every_grid_point_builds_with_every_check_ok_and_stops_by_its_rule(aid):
    """Every point of every atlas (Explore 40, part 1 576 with 24 refused, part 2 6, part 3 5): no check failed (the
    power balance, the energy balance, the inrush against the bench's resistances solved on their own, the steady
    filament or Ohm's law once settled), it ends at its stop time; the refusals are exactly the set-ups whose ammeter
    reads OL to the end."""
    spec = SPECS[aid]
    stop = spec["stop"]["world_s"]
    n_ok = n_ref = 0
    for values in _grid(spec):
        msgs = _point(aid, values)
        if isinstance(msgs, str):
            assert aid == "lab.iu" and _refused_part1(values), (values, msgs)
            assert "reads OL from the start to the end" in msgs
            n_ref += 1
            continue
        assert not (aid == "lab.iu" and _refused_part1(values)), values
        checks = {}
        for m in msgs:
            if m.get("type") == "check":
                checks[m["id"]] = m
        bad = [c["id"] for c in checks.values()
               if not c.get("info") and (c.get("ok") is False or (c.get("ok") is None and abs(c["rel"]) > c["tol"]))]
        assert not bad and {"tellegen", "energy", "inrush"} <= set(checks), (values, bad, sorted(checks))
        frames = [m for m in msgs if m.get("type") == "frame"]
        assert frames[-1]["t"] == pytest.approx(stop, abs=1e-9), values
        n_ok += 1
    assert n_ref == (24 if aid == "lab.iu" else 0) and n_ok == len(_grid(spec)) - n_ref


# --- the ways of the bench, on the built atlas -------------------------------------------------------------------------
P1 = "lab.iu"


def _p1(U, elem="lamp", amm="series_mA", vm="lamp"):
    return _last(P1, U=U, elem=elem, amm=amm, vm=vm)


def _fit(xs, ys, sx, sy, model):
    f = linear_fit(np.asarray(xs, float), np.asarray(ys, float), np.asarray(sx, float), np.asarray(sy, float), model)
    return f, f["chi2"] / f["dof"]


def test_way_1_the_lamps_I_of_U_bends():
    """[right] Voltmeter across the lamp, the ammeter's mA input in series, both read at 6 s: R = U/I rises from 3.33 Ω
    (0.25 V on the supply) through 6.89 Ω (1 V) to 12.67 Ω (3.5 V) and 16.3 Ω (6 V); the line through the origin misses
    the points by far (χ²/ν ≈ 8600 with the manual's accuracies as the errors), a parabola less badly (χ²/ν ≈ 170): the
    filament runs from 794 K to 2932 K."""
    us = SPECS[P1]["controls"][0]["values"]
    pts = [_p1(u) for u in us]
    R = [p["U_V"] / p["I_A"] for p in pts]
    assert R[0] == pytest.approx(3.33, abs=0.01) and R[3] == pytest.approx(6.89, abs=0.01)
    assert R[13] == pytest.approx(12.67, abs=0.01) and R[-1] == pytest.approx(16.30, abs=0.01)
    assert all(b > a for a, b in zip(R, R[1:]))
    x, y = [p["U_V"] for p in pts], [p["I_A"] for p in pts]
    sx, sy = [p["U_V_err"] for p in pts], [p["I_A_err"] for p in pts]
    _f0, c0 = _fit(x, y, sx, sy, "line0")
    _fq, cq = _fit(x, y, sx, sy, "quadratic")
    assert c0 > 5000 and 100 < cq < 300 and cq < c0 / 20
    assert pts[0]["T_L1"] == pytest.approx(794.1, abs=0.5) and pts[-1]["T_L1"] == pytest.approx(2932.2, abs=0.5)


def test_way_2_the_resistor_is_a_line_through_the_origin():
    """[right] The same with the 15 Ω resistor: the line through the origin has the slope 0.066663 ± 0.000043 A/V, the
    computed 1/15 Ω + 1/10 MΩ = 0.0666668 A/V within its error; χ²/ν 0.005 (the manual's accuracies are bounds, not
    standard errors: the points scatter far less than them)."""
    us = SPECS[P1]["controls"][0]["values"]
    pts = [_p1(u, elem="resistor") for u in us]
    f, c = _fit([p["U_V"] for p in pts], [p["I_A"] for p in pts], [p["U_V_err"] for p in pts],
                [p["I_A_err"] for p in pts], "line0")
    g, s = f["params"][-1], f["sigma"][-1]
    ref = VZ.Simulation.lab_reference("iu", {}, {}, "g_resistor")["value"]
    assert ref == pytest.approx(1 / 15 + 1e-7, rel=1e-12)
    assert abs(g - ref) < 2 * s and s == pytest.approx(4.3e-5, rel=0.05) and c < 0.02


def test_way_3_the_display_lags_the_inrush_and_peak_min_max_catches_it():
    """[wrong, then right] Part 3 at 3.5 V (A input): read at 10 ms the ammeter shows 0.129 A while 0.501 A flows (and
    the voltmeter 0.512 V while the lamp has 3.47 V): the displays follow in about 0.1 s; at 2 ms 0.053 A against
    1.10 A. Peak MIN MAX holds 2.79 ± 0.10 A, the largest 250 µs mean; the true first current is the supply's 3.00 A
    limit, held for less than 250 µs."""
    m10 = _at("lab.above", 0.01, U=3.5)
    assert m10["I_A"] == pytest.approx(0.129, abs=1e-9) and m10["I"] == pytest.approx(0.501, abs=0.001)
    assert m10["U_V"] == pytest.approx(0.512, abs=0.001) and m10["U_el"] == pytest.approx(3.467, abs=0.001)
    m2 = _at("lab.above", 0.002, U=3.5)
    assert m2["I_A"] == pytest.approx(0.053, abs=1e-9) and m2["I"] == pytest.approx(1.103, abs=0.001)
    assert m10["I_pk"] == pytest.approx(2.792, abs=1e-9) and m10["I_pk_err"] == pytest.approx(0.1)
    assert m10["I_peak"] == pytest.approx(3.0, rel=1e-9) and m10["t_peak"] == pytest.approx(1e-6)


def test_way_4_the_ammeter_across_the_lamp():
    """[wrong] The ammeter across the lamp. A input: it takes the supply's limit (2.965 A of 3.000 A), the lamp gets
    0.089 V and 35 mA (637 K, dark). mA input: its display reads OL, and its 0.44 A fuse clears at 77 ms (3.5 V), 0.46 s
    (3 V), 1.88 s (2.75 V), after which it reads 0 and the lamp lights normally; between 1.25 and 2.5 V the current
    through it (0.8–1.2 A) does not clear the fuse within 6 s (the sheet gives no clearing time below 1.235 A) and the
    display reads OL to the end (the set-up refused with that text); at 1 V it shows 0.5424 A, above its 400 mA range.
    [error in earlier] (review EX3-circuits S2) the refusal said the fuse «clears never … carries [1.235 A]
    indefinitely»: the sheet's curve only ends there."""
    a = _p1(3.5, amm="across_A")
    assert a["I_A"] == pytest.approx(2.965, abs=1e-9) and a["I"] == pytest.approx(3.0, rel=1e-6)
    assert a["U_V"] == pytest.approx(0.0889, abs=1e-9) and a["T_L1"] == pytest.approx(637.0, abs=1.0)
    for u, t in ((3.5, 0.0773), (3.0, 0.4631), (2.75, 1.8826)):
        ev = [x for x in _events(P1, U=u, elem="lamp", amm="across_mA", vm="lamp") if x[0] == "fuse"]
        assert len(ev) == 1 and ev[0][1] == pytest.approx(t, abs=1e-4), (u, ev)
        m = _p1(u, amm="across_mA")
        assert m["I_A"] == 0.0 and m["U_V"] == pytest.approx(u, rel=0.01)
    assert _p1(1.0, amm="across_mA")["I_A"] == pytest.approx(0.5424, abs=1e-9)
    txt = _point(P1, {"U": 1.5, "elem": "lamp", "amm": "across_mA", "vm": "lamp"})
    assert isinstance(txt, str) and "0.814 A flows through it" in txt and "the sheet does not give" in txt
    assert "1.235 A (293 s)" in txt and "indefinitely" not in txt


def test_way_5_the_voltmeter_across_the_lamp_and_the_ammeter():
    """[wrong] With the mA input in series the voltmeter across the lamp and the ammeter reads 3.491 V while the lamp
    has 3.057 V: the ammeter's 1.8 Ω burden takes 0.434 V (12.4 %), and R = U/I comes out 14.47 Ω instead of 12.67 Ω.
    With the A input in series (0.03 Ω) the lamp itself gets 3.483 V and 0.2590 A (2496 K) instead of 3.057 V and
    0.2412 A (2378 K): the mA input's burden changes the circuit it measures."""
    w = _p1(3.5, vm="lamp_ammeter")
    assert w["U_V"] == pytest.approx(3.491, abs=1e-9) and w["U_el"] == pytest.approx(3.0574, abs=1e-4)
    assert w["U_V"] / w["I_A"] == pytest.approx(14.47, abs=0.01)
    r = _p1(3.5)
    assert r["U_V"] / r["I_A"] == pytest.approx(12.67, abs=0.01)
    a = _p1(3.5, amm="series_A")
    assert a["U_V"] == pytest.approx(3.483, abs=1e-9) and a["I_A"] == pytest.approx(0.259, abs=1e-9)
    assert a["T_L1"] == pytest.approx(2495.5, abs=0.5) and r["T_L1"] == pytest.approx(2378.0, abs=0.5)


def test_way_6_the_voltmeter_in_series():
    """[wrong] The voltmeter in series (in place of the ammeter or beside it): it reads the supply's 3.500 V, the ammeter
    0.00000 A (0.35 µA through 10 MΩ), the filament stays at 293.15 K (dark)."""
    for amm in ("series_mA", "series_A", "across_A"):
        m = _p1(3.5, amm=amm, vm="series")
        assert m["U_V"] == pytest.approx(3.5, abs=1e-9) and m["I_A"] == 0.0
        assert m["T_L1"] == pytest.approx(293.15, abs=1e-3) and m["I"] == pytest.approx(3.5e-7, rel=1e-3)


def test_way_7_the_ohmmeters_cold_resistance_predicts_a_wrong_current():
    """[wrong] Part 2: the ohmmeter reads the cold lamp 1.0 ± 0.2 Ω (the resistor 15.0 ± 0.23 Ω); in operation at
    3.5 V the lamp has 3.057 V and 0.2412 A, R = 12.67 Ω; I = U / R_ohmmeter predicts 3.06 A, 12.7 times the current
    that flows; for the resistor the two agree (15.0 Ω, 0.208 A)."""
    m = _last("lab.cold_hot", elem="lamp", U=3.5)
    assert m["R_ohm"] == pytest.approx(1.0) and m["R_ohm_err"] == pytest.approx(0.202, abs=1e-3)
    assert m["U_V"] / m["I_A"] == pytest.approx(12.67, abs=0.01)
    assert m["U_V"] / m["R_ohm"] == pytest.approx(3.06, abs=0.01) and m["U_V"] / m["R_ohm"] / m["I_A"] == pytest.approx(12.7, abs=0.05)
    r = _last("lab.cold_hot", elem="resistor", U=3.5)
    assert r["R_ohm"] == pytest.approx(15.0) and r["U_V"] / r["I_A"] == pytest.approx(15.0, abs=0.01)


def test_way_8_power_grows_faster_than_U_slower_than_U_squared():
    """[right] P = U·I from part 1's table: 0.7930 W at 3.5 V on the supply (3.057 V on the lamp); between the lamp's
    3 V and 4 V settings P ∝ U^1.56 (between 1 and 2, as R rises with U)."""
    a, b = _p1(3.0), _p1(4.0)
    pa, pb = a["U_V"] * a["I_A"], b["U_V"] * b["I_A"]
    n = math.log(pb / pa) / math.log(b["U_V"] / a["U_V"])
    assert 1.5 < n < 1.62
    m = _p1(3.5)
    assert m["U_V"] * m["I_A"] == pytest.approx(0.7373, abs=5e-4)


def test_way_9_twelve_volts_burn_the_lamp_out():
    """[wrong] Part 3 at 12 V (15 V range, 2 A limit): the filament reaches 3695 K and opens at 15.80 ms; the
    ammeter's display decays to 0.011 A at 0.2 s, the voltmeter's rises to 11.51 V (the whole supply); at 9 V it
    survives (3517 K at 40 ms, 13.9 times the rated light)."""
    ev = [x for x in _events("lab.above", U=12.0) if x[0] == "burnt"]
    assert len(ev) == 1 and ev[0][1] == pytest.approx(15.80e-3, abs=5e-6)
    m = _last("lab.above", U=12.0)
    assert m["I_A"] == pytest.approx(0.011, abs=1e-9) and m["U_V"] == pytest.approx(11.51, abs=1e-9)
    assert not [x for x in _events("lab.above", U=9.0) if x[0] == "burnt"]


def test_way_10_at_a_quarter_volt_the_lamp_settles_in_seconds():
    """[wrong, then right] At 0.25 V the filament warms slowly (its thermal time 0.55 s at 794 K): the ammeter reads
    80.0 mA at 0.2 s, 60.8 mA at 1 s, 51.0 mA at 2 s and 48.4 mA at 6 s; a reading taken «once the display stops
    moving» at 1 s is 26 % high."""
    seq = [_at(P1, t, U=0.25, elem="lamp", amm="series_mA", vm="lamp")["I_A"] for t in (0.2, 1.0, 2.0, 6.0)]
    assert seq == pytest.approx([0.0800, 0.0608, 0.05104, 0.04843], abs=1e-9)


@pytest.mark.parametrize("seed", [2, 3, 4])
def test_the_outcomes_do_not_depend_on_the_seed(seed):
    """The bench has no random draw in its physics: the seed only places the electrons drawn in the window. Seeds 2–4
    give every measurable of the ways' points exactly as seed 1."""
    for aid, values in ((P1, {"U": 3.5, "elem": "lamp", "amm": "across_mA", "vm": "lamp"}),
                        ("lab.above", {"U": 12.0}), ("lab.cold_hot", {"elem": "lamp", "U": 3.5})):
        a = [m["meas"] for m in _point(aid, values) if m.get("type") == "frame"]
        b = [m["meas"] for m in _run(aid, values, seed=seed) if m.get("type") == "frame"]
        assert a == b


# --- the Watch's captions -----------------------------------------------------------------------------------------------
def _recording(rid):
    rec = next(r for r in VZ.VIZ["recordings"] if r["id"] == rid)
    msgs = []
    headless.run_spec(V, rec["preset"], {}, rec["seed"], {"fps": rec["fps"], "speed": rec["speed"]},
                      {"world_s": rec["seconds"] * rec["speed"]}, emit=lambda m, b=None: msgs.append((m, b or {})))
    return msgs


def test_the_warmup_captions_are_the_recordings_numbers():
    """The captions of «warmup»: the cold filament 0.96 Ω, 1/14 of its hot resistance; the current at the supply's
    3.00 A limit (3.4 A would flow without it, 13.1 times the rated 0.26 A); at 10 ms the ammeter shows 0.129 A while
    0.50 A flows; the current within 10 % of its steady value from 42 ms; at the end 0.259 A and 2496 K."""
    c = VZ.WARMUP
    msgs = _recording("warmup")
    fr = [m for m, _b in msgs if m.get("type") == "frame"]
    rows = np.concatenate([np.asarray(b["s"]).reshape(-1, 5) for m, b in msgs if m.get("type") == "samples"])
    f = B.Bench(B.Setup(U=3.5, element="lamp", ammeter="series", input="A", voltmeter="lamp")).filaments["L1"].describe()
    assert round(f["R_cold"], 2) == c["r"] and round(f["ratio"]) == c["x"]
    assert round(fr[-1]["meas"]["I_peak"], 2) == c["i"]
    b = B.Bench(B.Setup(U=3.5, element="lamp", ammeter="series", input="A", voltmeter="lamp"))
    r_lamp = f["R_cold"] * 1e7 / (f["R_cold"] + 1e7)  # the cold filament with the voltmeter across it
    j = 3.5 / (b.supply.r_out(3.5) + 2 * b.r_lead + 0.03 + r_lamp)  # without the supply's limit
    assert round(j, 1) == c["j"] and round(j / 0.26, 1) == c["n"]
    m10 = next(m["meas"] for m in fr if abs(m["t"] - 0.01) < 1e-9)
    assert round(m10["I_A"], 3) == c["a"] and round(m10["I"], 2) == c["b"]
    I, t = rows[:, 1].astype(float), rows[:, 0].astype(float)
    i_end = fr[-1]["meas"]["I"]
    k = np.nonzero(np.abs(I / i_end - 1.0) > 0.1)[0][-1]
    assert round(t[k + 1] * 1e3) == c["t"]
    assert round(i_end, 3) == c["i_s"] and round(fr[-1]["meas"]["T_L1"]) == c["T"]
    # each caption no later than what it describes: the jump (at once), 10 ms (played 0.4 s), the settling
    rec = next(r for r in VZ.VIZ["recordings"] if r["id"] == "warmup")
    caps = [cp["at"] for cp in rec["captions"]]
    assert caps[1] <= 0.01 / rec["speed"] and caps[3] <= c["t"] * 1e-3 / rec["speed"] + 3.0


def test_the_drift_captions_are_the_recordings_numbers():
    """The captions of «drift»: the electrons drift at 38.4 µm/s and move 2.3 mm in the minute (the charge through the
    lead over n e A)."""
    c = VZ.DRIFT
    fr = [m for m, _b in _recording("drift") if m.get("type") == "frame"]
    assert round(abs(fr[-1]["meas"]["v_d"]), 1) == c["v"]
    assert round(abs(fr[-1]["wire"]["shift_um"]) / 1e3, 1) == c["d"]
