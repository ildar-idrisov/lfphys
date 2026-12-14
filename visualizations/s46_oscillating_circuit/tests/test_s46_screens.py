# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S46's screens (EX4 design §3; RULES.md §10): the bench is a bench (a task sheet, no questions, the teacher's
variants on the grid); every way of the design's §3.3 (way 6 replaced, the numbers the world's) gives its stated
outcome on the built atlas, read as the instruments read it; every grid point builds with every check ✓; the Watch's
captions against the recordings.

The built atlas is read from ``LFVIZ_RECORDINGS`` (or ``visualizations/recordings``) when it is there with the key the
code under test would build (``site/record.py --world s46_oscillating_circuit``); otherwise the points a way needs are
computed by the atlas's own runner (``headless.run_spec``), which gives the same numbers. The linear benches' ways run by
default (seconds); the ways on the iron core, the every-point test and the captions need a built atlas or
``LFVIZ_S46_SLOW=1`` (about 3 h of one CPU for every point)."""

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

from lfphys.tools.stats import linear_fit  # noqa: E402
from lfviz import headless, registry  # noqa: E402
from s46_oscillating_circuit import viz as VZ  # noqa: E402
from s46_oscillating_circuit.engine import kit  # noqa: E402

V = "s46_oscillating_circuit"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
SLOW = os.environ.get("LFVIZ_S46_SLOW") == "1"


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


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
        out[i] = ([(m, b) for m, b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
                  if p and p[0] else None)
    return out


_CACHE: dict = {}


def _built(aid):
    if aid not in _CACHE:
        _CACHE[aid] = _built_messages(aid)
    return _CACHE[aid]


def _run(aid, values):
    spec = SPECS[aid]
    msgs = []
    headless.run_spec(V, spec["preset"], A.params_of(spec, values), spec["seed"], A.clock_of(spec), spec["stop"],
                      emit=lambda m, b=None: msgs.append((m, b or {})), end_reason="atlas")
    return msgs


def _point(aid, **values):
    key = (aid, tuple(sorted(values.items())))
    if key not in _CACHE:
        built = _built(aid)
        if built is not None:
            i = next(j for j, g in enumerate(_grid(SPECS[aid])) if g == values)
            _CACHE[key] = built[i]
        else:
            _CACHE[key] = _run(aid, values)
    return _CACHE[key]


def _frames(aid, **values):
    return [m for m, _b in _point(aid, **values) if m.get("type") == "frame"]


def _iron(aid):
    if _built(aid) is None and not SLOW:
        pytest.skip("a way on the iron core: needs the built atlas or LFVIZ_S46_SLOW=1")


# --- the bench and its task sheet ------------------------------------------------------------------------------------
def test_the_bench_is_a_bench_with_a_task_sheet():
    viz = registry.load(V)
    assert not registry.check(viz) and not registry.check_screens(viz)
    ws = VZ.WORKSHEET
    assert not {"questions", "teacher", "grading", "equipment"} & set(ws)
    assert ws["goal"] and ws["bench"] and ws["procedure"] and ws["record"] and ws["record_rows"] >= 6
    for v in ws["variants"]:
        for sid, vals in v.get("values", {}).items():
            st = next(s for s in VZ.STEPS if s["id"] == sid)
            for k, x in vals.items():
                assert x in next(c for c in st["controls"] if (c.get("param") or c.get("id")) == k)["values"]
    # the grids of the design's §3.2–§3.3 (the series resistor 0 or 47 Ω, the design's 10 Ω left out for the CPU budget;
    # Lab part 1 as an axis over its 15 frequencies, with a fifth voltmeter place)
    assert {a: len(_grid(SPECS[a])) for a in SPECS} == {"explore": 72, "resonance": 48, "transformer": 120,
                                                       "line": 24, "lab.rlc": 40, "lab.period": 28,
                                                       "lab.ratio": 96, "lab.currents": 24}


# --- every grid point --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("aid", sorted(SPECS))
def test_every_grid_point_builds_with_every_check_ok(aid):
    if _built(aid) is None and not SLOW:
        pytest.skip("every point: needs the built atlas or LFVIZ_S46_SLOW=1")
    for values in _grid(SPECS[aid]):
        msgs = _point(aid, **values)
        if isinstance(msgs, str) or msgs is None:
            continue
        bad = [m["id"] for m, _b in msgs if m.get("type") == "check" and not m.get("info")
               and m.get("ok") is False]
        assert not bad, (aid, values, bad)
        assert [m for m, _b in msgs if m.get("type") == "frame"], (aid, values)


# --- part 1: alternating current in a series RLC circuit (air coil 562 15, linear: computed by default) -------------
P1 = "lab.rlc"


def _p1(cap="1.0", res="10.0", vmp="all", clp="return"):
    return _frames(P1, cap=cap, res=res, vmp=vmp, clp=clp)


def _at(frames, f):
    return min(frames, key=lambda fr: abs(fr["meas"]["f"] - f))["meas"]


def test_way_1_the_rms_voltages_do_not_add():
    """[wrong] Adding the voltmeter's readings across R, the coil and C to get the one across all three: near the
    resonance (the frequency of the largest current, C 1 µF, R 10 Ω) the sum is several times the voltage across all
    three — rms voltages are phasors' lengths and add with their phases."""
    fr = _p1()
    f_res = max(fr, key=lambda x: x["meas"].get("I_am") or 0)["meas"]["f"]
    parts = [_at(_p1(vmp=p), f_res)["U_vm"] for p in ("R", "coil", "C")]
    whole = _at(_p1(vmp="all"), f_res)["U_vm"]
    assert sum(parts) > 5 * whole, (parts, whole, f_res)


def test_way_2_the_coils_voltage_leads_by_less_than_90_degrees():
    """[right, with care] The coil's phase from three voltmeter readings (across R, the coil, R and the coil) by the law
    of cosines, at 200 Hz with 47 Ω: cos φ = (U_RL² − U_R² − U_L²)/(2 U_R U_L) is clearly above 0 (φ about 78°, the coil's
    9.5 Ω beside its 45 Ω of reactance), beyond the meters' accuracy; at resonance the same readings cannot tell φ from
    90° (the error is larger than the effect)."""
    def cphi(f, res):
        g = {p: _at(_p1(res=res, vmp=p), f) for p in ("R", "coil", "RL")}
        u = {p: g[p]["U_vm"] for p in g}
        e = {p: g[p]["U_vm_err"] for p in g}
        c = (u["RL"] ** 2 - u["R"] ** 2 - u["coil"] ** 2) / (2 * u["R"] * u["coil"])
        # first-order propagation of the three meters' accuracies
        d = {"RL": u["RL"] / (u["R"] * u["coil"]),
             "R": (-u["R"] / (u["R"] * u["coil"])) - c / u["R"],
             "coil": (-u["coil"] / (u["R"] * u["coil"])) - c / u["coil"]}
        s = math.sqrt(sum((d[p] * e[p]) ** 2 for p in d))
        return c, s
    c, s = cphi(200.0, "47.0")
    assert c > 3 * s and 70 < math.degrees(math.acos(c)) < 85, (c, s)


def test_way_3_the_largest_U_C_comes_before_the_resonance():
    """[wrong] Reading the resonance as the largest U_C («Resonance», the air coil, 1 µF, no resistor, 10 Vpp): U_C peaks
    a few per cent below the frequency of the largest current, because U_C = I/(ωC) and the loop's Q (with the
    generator's 50 Ω) is about 3."""
    fr = _frames("resonance", cl="562_15", cr="none", cap="1.0", res="0.0", amp="10.0")
    fI = max(fr, key=lambda x: x["meas"]["I"])["meas"]["f"]
    fC = max(fr, key=lambda x: x["meas"]["U_C"])["meas"]["f"]
    assert fC < fI and 0.95 < fC / fI < 0.99, (fC, fI)


def test_way_4_the_generator_is_part_of_the_loop():
    """[wrong] Taking the generator's displayed amplitude as the circuit's: at the resonance its terminal voltage dips
    (its 50 Ω carries the largest current), and the loop's Q from the half-power band (f₀/Δf) is 3.14, not the
    coil's ωL/R of about 20."""
    fr = _frames("resonance", cl="562_15", cr="none", cap="1.0", res="0.0", amp="10.0")
    m = [x["meas"] for x in fr]
    k = int(np.argmax([x["I"] for x in m]))
    assert m[k]["U_g"] < 0.75 * m[0]["U_g"] and m[k]["U_g"] < 0.75 * m[-1]["U_g"]
    # the loop's Q from the exact half-power band (the closed form between the grid's frequencies; review R-S4b P3)
    from s46_oscillating_circuit.engine import bench as B
    band = B.half_power_band("562_15", 1e-6, 0.0, 10.0)
    assert band["f1"] < m[k]["f"] < band["f2"] and abs(m[k]["f"] / band["f0"] - 1) < 0.02
    c = kit.COILS["562_15"]
    assert band["Q"] == pytest.approx(3.14, abs=0.01) and 2 * math.pi * band["f0"] * c["L_air"] / c["R"] > 15
    # the grid's I² interpolated linearly at the band's edges agrees within the grid's step (3.5 %)
    f = np.array([x["f"] for x in m]); i2 = np.array([x["I"] for x in m]) ** 2
    h = i2.max() / 2
    j1 = int(np.flatnonzero(i2 >= h)[0]); j2 = int(np.flatnonzero(i2 >= h)[-1])
    e1 = f[j1 - 1] + (h - i2[j1 - 1]) * (f[j1] - f[j1 - 1]) / (i2[j1] - i2[j1 - 1])
    e2 = f[j2] + (h - i2[j2]) * (f[j2 + 1] - f[j2]) / (i2[j2 + 1] - i2[j2])
    assert f[k] / (e2 - e1) == pytest.approx(band["Q"], rel=0.035)


def test_way_5_the_scopes_clip_at_the_coils_far_end():
    """[wrong] CH2's reference clip on the coil's far end: the generator's and the scope's returns are both earthed, so
    the capacitor is shorted through the mains earth — the current and every reading change; the voltmeter across C
    reads almost nothing."""
    f_res = 838.0
    a, b = _at(_p1(vmp="C", clp="return"), f_res), _at(_p1(vmp="C", clp="far"), f_res)
    assert abs(b["I"] / a["I"] - 1) > 0.3 and (b.get("U_vm") or 0) < 0.02 * a["U_vm"]


def test_way_6_the_ammeter_beyond_its_band():
    """[wrong] Reading the current above 2 kHz with the 87V: its AC amperes are specified from 45 Hz to 2 kHz, so the
    reading carries no specified accuracy (a note, not an invented error). Replaces the design's way 6 («60 V specified
    to 2.5 kHz»: wrong, E-M4). The 0.1 µF set-up's frequencies reach 3 kHz (its resonance 2.65 kHz); the 1 µF
    set-up's stop at 2 kHz, every reading specified (review R-S4b, the browser check of 2026-12-09)."""
    assert all(x["meas"].get("I_am_err") is not None for x in _p1())
    fr = _p1(cap="0.1")
    hi = [x for x in fr if x["meas"]["f"] > 2000.0]
    assert hi and all("I_am_err" not in x["meas"] for x in hi)
    assert all("2000" in json.dumps(x.get("meas_note", {}).get("I_am")) for x in hi)
    lo = [x for x in fr if x["meas"]["f"] <= 2000.0 and x["meas"].get("I_am")]
    assert any("I_am_err" in x["meas"] for x in lo)


# --- part 2: the period of free oscillations ---------------------------------------------------------------------------
P2 = "lab.period"


def test_way_7_the_period_against_root_C():
    """[right on the air coil, wrong on the iron] Δt between the first two peaks against √C: on the air coil a line
    through the origin whose slope is 2π√L with the printed 36 mH (within its fit's error and 1 %); on the iron no line,
    and the period depends on which peaks the cursors are on and on the charge."""
    xs, ys, sy = [], [], []
    for c in VZ.C_ALL:
        m = _frames(P2, cap=str(c), cr="none", chg="10.0")[0]["meas"]
        xs.append(math.sqrt(m["C_mark"])); ys.append(m["dt"]); sy.append(m["dt_err"])
    f = linear_fit(np.array(xs), np.array(ys), np.zeros(len(xs)), np.array(sy), "line0")
    ref = 2 * math.pi * math.sqrt(kit.COILS["562_15"]["L_air"]) * 1e-3
    assert f["params"][-1] == pytest.approx(ref, rel=0.01)


def test_way_7_on_the_iron():
    """On the closed core (10 µF, charged to 10 V) the period over five periods shortens along the ring by more than the
    cursors' resolution (one record point over five periods), and it differs between the two charges."""
    _iron(P2)
    fr = _frames(P2, cap="10.0", cr="closed", chg="10.0")
    t5 = [x["meas"]["dt5"] / 5 for x in fr]
    res = fr[0]["meas"]["dt_err"] / 5
    assert t5[0] - t5[-1] > 3 * res, (t5[0], t5[-1], res)
    fr2 = _frames(P2, cap="10.0", cr="closed", chg="2.0")
    assert abs(fr2[0]["meas"]["dt5"] / 5 - t5[0]) > 2 * res


# --- part 3: a transformer's ratio ---------------------------------------------------------------------------------
P3 = "lab.ratio"


def _p3(pri="562_13", sec="562_13", ld="open", v1p="coil"):
    return _frames(P3, pri=pri, sec=sec, ld=ld, v1p=v1p)[-1]["meas"]


def test_way_8_the_ratio_under_load():
    """[wrong] Expecting U₂/U₁ = N₂/N₁ under load: 250 : 250 reads about 0.97 open, 0.65 at 10 Ω and 0.10 at 1 Ω; 250 :
    1000 at 100 Ω about 1.96 instead of 4 — the leakage reactance first (X_σ ≈ 5 Ω per 250-turn side at 50 Hz against
    a 10 Ω load), the windings' resistance second (the design's 0.893 / 0.455 / 3.36 had no leakage)."""
    _iron(P3)
    k = lambda m: m["U2_vm"] / m["U1_vm"]  # noqa: E731
    assert 0.95 < k(_p3()) < 0.99
    assert 0.60 < k(_p3(ld="r10")) < 0.70
    assert 0.08 < k(_p3(ld="r1")) < 0.12
    assert 1.8 < k(_p3(sec="562_15", ld="r100")) < 2.1


def test_way_9_the_fifty_turn_primary():
    """[wrong] The 50-turn coil as the primary on the school's supply: its no-load current is about the supply's rated
    1.11 A, the core near 0.46 T; with the core's path length not printed, 0.41 m gives less, 0.56 m more (review R-E4b
    L1: the way's outcome carries that dependence)."""
    _iron("transformer")
    msgs = _point("transformer", pri="562_18", sec="562_13", yoke=True, ld="open")
    m = [x for x, _b in msgs if x.get("type") == "frame"][-1]["meas"]
    ch = {x["id"]: x for x, _b in msgs if x.get("type") == "check"}
    assert 0.9 < m["I1"] < 1.3 and 0.4 < m["B_hat"] < 0.55
    assert ch["le_41"]["value"] < m["I1"] < ch["le_56"]["value"]


def test_way_10_the_primarys_voltage_at_the_supply():
    """[neutral on this bench] U₁ read at the supply's sockets instead of the coil's, at the largest current (1 Ω): the
    two leads' 2 × 17 mΩ drop only their in-phase part of the current's 0.03 V from the rms value (the primary's
    current lags its voltage by its leakage), so the two readings differ by a count or two — far inside the meters'
    accuracy (±0.09 V): the design's «higher by the leads' drop» is not measurable with 0.5 m leads."""
    _iron(P3)
    a, b = _p3(ld="r1", v1p="coil"), _p3(ld="r1", v1p="supply")
    assert 0 <= b["U1_vm"] - a["U1_vm"] <= 2 * kit.lead() * a["I1"] + 0.011
    assert b["U1_vm"] - a["U1_vm"] < a["U1_vm_err"]


def test_way_11_the_step_up_transformer_open():
    """[safety] 250 : 1000 open: about 40 V rms on the secondary from the 9 V supply."""
    _iron(P3)
    m = _p3(sec="562_15")
    assert 38.0 < m["U2_vm"] < 45.0


# --- the Watch's captions ------------------------------------------------------------------------------------------
def test_the_captions_numbers_are_the_runs():
    """WATCH's numbers against the benches the recordings run (the free ring, the iron ring, the transformer)."""
    if not SLOW and _built("explore") is None:
        pytest.skip("the captions: LFVIZ_S46_SLOW=1 or a build")
    from s46_oscillating_circuit.engine import bench as B
    r = B.Ring("562_15", "none", 1e-6, 0.0, 5.0)
    sm = r.second_method()
    W = VZ.WATCH
    assert round(1.0 / sm["T_ref"], 1) == pytest.approx(W["free"]["f"], abs=0.11)
    assert round(sm["Q"], 1) == pytest.approx(W["free"]["Q"], abs=0.11)
    for ld in ("open", "r10", "r1"):
        x = B.Transformer("562_13", "562_13", True, ld).summary()
        assert round(x["ratio"], 3) == pytest.approx(W["transformer"][ld], abs=0.0011)
