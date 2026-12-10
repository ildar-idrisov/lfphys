# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S27's screens (EX4 design §4.3; RULES.md §10): the bench is a bench (a task sheet, no questions, the teacher's
variants on the grid); every way of the design's §4.3 (the numbers the world's) gives its stated outcome on the atlas,
read as the instruments read it; every grid point builds with every check ✓; the Watch's captions against the bench.

The built atlas is read from ``LFVIZ_RECORDINGS`` (or ``visualizations/recordings``) when it is there with the key the
code under test would build (``site/record.py --world s27_emf_internal_resistance``); otherwise the points a way needs
are computed by the atlas's own runner (``headless.run_spec``), which gives the same numbers (about a second a point).
The every-point test needs the built atlas or ``LFVIZ_S27_SLOW=1`` (about 4 min of one CPU)."""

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

from lfphys.theories.models import cell as CE  # noqa: E402
from lfphys.tools.stats import linear_fit  # noqa: E402
from lfviz import headless, registry  # noqa: E402
from s27_emf_internal_resistance import viz as VZ  # noqa: E402
from s27_emf_internal_resistance.engine import bench as B  # noqa: E402

V = "s27_emf_internal_resistance"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
SLOW = os.environ.get("LFVIZ_S27_SLOW") == "1"
R1 = CE.e91("fresh").effective_resistance(1.0)            # 0.18856 Ω: the fresh cell's r at 1 s (closed form)
E0 = CE.e91("fresh").open_circuit_voltage()                # 1.61446 V
R_LEAD = B.lead_resistance()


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


def _frame(aid, t, **values):
    """The frame at the moment t (s after the closing)."""
    fr = [m for m, _b in _point(aid, **values) if m.get("type") == "frame"]
    return min(fr, key=lambda m: abs(m["meas"]["t_s"] - t))


LOADS = [ld for ld in B.LOADS if ld != "short"]


def _ui(ld, vmp="cell", inp="A", src="fresh"):
    return dict(ld=ld, vmp=vmp, inp=inp, src=src)


def _line(t=1.0, vmp="cell", inp="A", src="fresh", loads=LOADS):
    """York's line through the voltmeter's and the ammeter's readings at t (the manual's accuracies as errors), over
    the loads whose rows the bench gives (a noted null — «OL» — gives none). Returns (E, σE, slope, σslope, n, refused)."""
    xs, ys, ex, ey, refused = [], [], [], [], []
    for ld in loads:
        m = _frame("lab.ui", t, **_ui(ld, vmp, inp, src))
        mm = m["meas"]
        if mm.get("I_A") is None or mm.get("U_V") is None:
            refused.append((ld, {k: str(v) for k, v in (m.get("meas_note") or {}).items()}))
            continue
        xs.append(mm["I_A"]); ys.append(mm["U_V"]); ex.append(mm["I_A_err"]); ey.append(mm["U_V_err"])
    f = linear_fit(np.array(xs), np.array(ys), np.array(ex), np.array(ey), "line")
    return float(f["params"][0]), float(f["sigma"][0]), float(f["params"][1]), float(f["sigma"][1]), len(xs), refused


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
    # the design's §4.3 grids: Explore 4 sources × 7 loads × 4 temperatures; part 1 7 loads × 2 voltmeters × 2 inputs × 3
    # sources; part 2 3 sources × 2 inputs
    assert {a: len(_grid(SPECS[a])) for a in SPECS} == {"explore": 112, "lab.ui": 84, "lab.short": 6}


def test_the_default_path_reads_inside_the_specification():
    """Every set-up of part 1's first control (the load) with the other controls at their defaults gives a row at
    every moment (the browser check measures them), and so does part 2's first control (the source)."""
    for ld in B.LOADS:
        for m in [x for x, _b in _point("lab.ui", **_ui(ld)) if x.get("type") == "frame"]:
            assert m["meas"].get("I_A") is not None and m["meas"].get("U_V") is not None, (ld, m["meas"]["t_s"])
    for src in ("fresh", "art", "supply"):
        m = _frame("lab.short", 60.0, src=src, inp="A")["meas"]
        assert all(m.get(k) is not None for k in ("E_V", "U_V", "I_A")), src


# --- every grid point --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("aid", sorted(SPECS))
def test_every_grid_point_builds_with_every_check_ok(aid):
    grid = _grid(SPECS[aid])
    if _built(aid) is None and not SLOW:
        grid = [grid[0], grid[len(grid) // 2], grid[-1]]      # a sample; every point with LFVIZ_S27_SLOW=1 or a build
    for values in grid:
        msgs = _point(aid, **values)
        assert msgs is not None, (aid, values)
        bad = [m["id"] for m, _b in msgs if m.get("type") == "check" and not m.get("info") and m.get("ok") is False]
        assert not bad, (aid, values, bad)
        fr = [m for m, _b in msgs if m.get("type") == "frame"]
        assert [m["meas"]["t_s"] for m in fr] == B.T_POS, (aid, values)


# --- part 1: EMF and internal resistance from U(I) --------------------------------------------------------------------
def test_way_1_the_line_at_one_second():
    """[right] The voltmeter across the cell, the A input, every reading 1 s after the closing: the line's intercept
    is the cell's EMF and its slope −r(1 s) of its fitted network (0.1886 Ω), each within two of its errors."""
    E, sE, a, sa, n, refused = _line()
    assert n == 6 and not refused
    assert abs(E - E0) < 2 * sE and abs(a + R1) < 2 * sa, (E, sE, a, sa)


def test_way_2_the_voltmeter_across_the_cell_and_the_ammeter():
    """[wrong] The voltmeter across the cell and the ammeter: the slope takes the ammeter's burden and the first lead
    too, −(r + 0.03 Ω + 0.017 Ω) = −0.236 Ω (+25 %); on the mA input −(r + 1.8 Ω + 0.017 Ω) = −2.006 Ω (+963 %), and at
    0.5 Ω its display reads OL (0.64 A beyond its 600.0 mA): no row (the design's +14 % and +841 % took r as 0.214 Ω
    and left out the lead)."""
    E, sE, a, sa, n, _ = _line(vmp="cell_am")
    assert abs(a + R1 + 0.03 + R_LEAD) < 2 * sa and -a / R1 - 1 > 0.2, (a, sa)
    E, sE, a, sa, n, refused = _line(vmp="cell_am", inp="mA")
    assert abs(a + R1 + 1.8 + R_LEAD) < 3 * sa, (a, sa)
    assert [r[0] for r in refused] == ["r05"] and "OL" in refused[0][1]["I_A"]


def test_way_3_readings_taken_late():
    """[wrong] Readings taken 60 s after each closing: the slope is steeper by about a quarter (−0.238 Ω) — the
    polarisation has grown and the charge drawn has lowered the EMF itself, most on the heaviest loads; the line's
    intercept is not below E (the design's guess): the bend of U(I) puts it 6 mV above, within 1.5 of its errors."""
    E1, sE1, a1, sa1, _, _ = _line(1.0)
    E60, sE60, a60, sa60, _, _ = _line(60.0)
    assert a60 < a1 - 3 * np.hypot(sa1, sa60) and 1.2 < a60 / a1 < 1.35, (a1, a60)
    assert E60 > E0 - sE60 and E60 - E0 < 2 * sE60, (E60, sE60)


def test_way_9_readings_taken_too_early():
    """[wrong] Readings 10 ms after the closing: the meters' displays (one pole, 80 % in 100 ms) have not followed —
    the ammeter reads 0.024 A on 10 Ω where 0.159 A flows; both displays lag alike, so the line still gives a slope,
    that of r 10 ms after the closing blurred by the displays' lag (−0.10 Ω), not the 1 s value."""
    m = _frame("lab.ui", 0.01, **_ui("r10"))["meas"]
    assert m["I_A"] < 0.2 * m["I"]
    E, sE, a, sa, _, _ = _line(0.01)
    assert -0.12 < a < -0.08 and abs(a + R1) > 10 * sa, (a, sa)


def test_way_10_the_a_input_on_small_currents():
    """[right, with care] The artificial cell (r ≈ 4.9 Ω) takes 0.08–0.3 A: the A input reads them to ±4 mA (its 6 A
    range's 4 counts), the mA input to ±0.5 mA, so its slope is several times better known; both agree with
    −(r(1 s) + 4.7 Ω) within their errors (the mA input's 1.8 Ω is outside the voltmeter's span)."""
    _, _, aA, saA, _, _ = _line(src="art")
    _, _, am, sam, _, _ = _line(src="art", inp="mA")
    assert sam < saA / 3
    assert abs(aA + R1 + 4.7) < 2 * saA and abs(am + R1 + 4.7) < 2 * sam, (aA, saA, am, sam)


def test_way_6_the_lab_supply_as_the_source():
    """[wrong] The lab supply as «the source»: a flat line (its output resistance, 0.72 mΩ, inside the meters'
    errors), then at the short its 3 A limit holds the current — E/I = 0.5 Ω is the setting over the current limit,
    not a resistance of anything in the loop (the loop has 0.064 Ω). [error in earlier] (review R-S4a P2) «E/I = 0.5 Ω
    is the loop's»."""
    E, sE, a, sa, _, _ = _line(src="supply")
    assert abs(E - 1.5) < 2 * sE and abs(a) < 2 * sa + 1e-3, (E, a, sa)
    m = _frame("lab.short", 1.0, src="supply", inp="A")["meas"]
    assert m["I_A"] == pytest.approx(3.0, abs=0.011) and m["E_V"] / m["I_A"] == pytest.approx(0.5, abs=0.003)
    loop = B.Bench(B.Setup(source="supply", load="short")).external_resistance()
    assert loop == pytest.approx(2 * R_LEAD + 0.03, rel=1e-6)          # 0.0645 Ω: E/I is not the loop's


# --- part 2: the short circuit -----------------------------------------------------------------------------------------
def test_way_4_the_short_through_the_a_input():
    """[wrong] r = E/I with the short through the A input, read at 1 s: 6.33 A, 0.255 Ω (+35 % on r(1 s)) — the
    ammeter and the leads are in the loop; and the current falls while it is read (5.6 A at 60 s). The voltmeter still
    on the terminals gives (E − U)/I = 0.190 Ω, r(1 s) within its errors (the design's 5.34 A and 0.278 Ω took r as
    0.214 Ω)."""
    m1 = _frame("lab.short", 1.0, src="fresh", inp="A")["meas"]
    m60 = _frame("lab.short", 60.0, src="fresh", inp="A")["meas"]
    r1 = m1["E_V"] / m1["I_A"]
    assert 6.2 < m1["I_A"] < 6.45 and 1.3 < r1 / R1 < 1.4
    assert m60["I_A"] < 0.92 * m1["I_A"]
    r2 = (m1["E_V"] - m1["U_V"]) / m1["I_A"]
    s2 = r2 * np.sqrt(((m1["E_V_err"] ** 2 + m1["U_V_err"] ** 2) / (m1["E_V"] - m1["U_V"]) ** 2)
                      + (m1["I_A_err"] / m1["I_A"]) ** 2)
    assert abs(r2 - R1) < 2 * s2, (r2, s2)


def test_way_5_the_short_through_the_ma_input():
    """[wrong] The same short through the mA input: the display reads OL (0.80 A through 1.8 Ω, beyond its 600.0 mA),
    no row; its 0.44 A fuse does not clear, since 0.80 A lies below its curve's 1.235 A (an assumption the drawer
    states)."""
    msgs = _point("lab.short", src="fresh", inp="mA")
    fr = [m for m, _b in msgs if m.get("type") == "frame"]
    m = min(fr, key=lambda x: abs(x["meas"]["t_s"] - 1.0))
    assert m["meas"].get("I_A") is None and "OL" in str(m["meas_note"]["I_A"])
    assert 0.75 < m["meas"]["I"] < 0.85
    assert not [x for x, _b in msgs if x.get("type") == "event" and x.get("kind") == "fuse"]


# --- Explore: the cold cell and the power ----------------------------------------------------------------------------
def test_way_7_a_cold_cell():
    """[right] The cell at −20 °C: (E − U)/I 1 s after the closing on 1 Ω is about 0.56 Ω, three times its 0.19 Ω at
    21 °C (the bulletin's fig. 2 and the handbook's cold discharges); its EMF unchanged (no published dependence)."""
    cold = _frame("explore", 1.0, src="fresh", ld="r1", T_C=-20.0)["meas"]
    room = _frame("explore", 1.0, src="fresh", ld="r1", T_C=21.0)["meas"]
    assert 0.53 < cold["r"] < 0.59 and 2.7 < cold["r"] / room["r"] < 3.2 and cold["E"] == room["E"]


def test_way_8_the_largest_power():
    """[right] P(R): the artificial cell gives its largest power to the load near its own internal resistance (5 Ω of
    the grid, r + 4.7 Ω + the ammeter and the leads ≈ 4.95 Ω); the fresh cell's would be at about 0.25 Ω, below the
    rheostat's smallest setting, so its power only grows down to 0.5 Ω."""
    P = {ld: _frame("explore", 1.0, src="art", ld=ld, T_C=21.0)["meas"]["P"] for ld in LOADS}
    assert max(P, key=P.get) == "r5", P
    Pf = [_frame("explore", 1.0, src="fresh", ld=ld, T_C=21.0)["meas"]["P"] for ld in LOADS]
    assert all(b > a for a, b in zip(Pf, Pf[1:])), Pf


def test_the_half_discharged_cell():
    """[right] The half-discharged cell (rested): a lower EMF (1.349 V) and a larger r at 1 s (0.32 Ω) than the fresh
    one, from the handbook's discharge curves."""
    m = _frame("explore", 1.0, src="half", ld="r1", T_C=21.0)["meas"]
    assert m["E"] == pytest.approx(1.3493, abs=2e-4) and 0.31 < m["r"] < 0.34


# --- the Watch's captions ------------------------------------------------------------------------------------------------
def test_the_captions_numbers_are_the_runs():
    """WATCH's numbers against the benches the recording runs: the fresh cell on 1 Ω (the switch opened at 20 s), the
    supply on 1 Ω and shorted."""
    W = VZ.WATCH
    b = B.Bench(B.Setup(source="fresh", load="r1", t_open=20.0))
    b.run_all(B.T_POS + [21.0])
    assert round(b.open_circuit(), 3) == W["E"]
    k = b.index_at(1e-6)
    assert round(b.terminal_voltage(k), 3) == W["U0"] and round(b.source_current(k), 2) == W["I0"]
    assert round(b.cell.describe()["R0"], 3) == W["R0"]
    k1 = b.index_at(1.0)
    assert round(b.terminal_voltage(k1), 3) == W["U1"]
    assert round((b.open_circuit() - b.terminal_voltage(k1)) / b.source_current(k1), 2) == W["r1"]
    assert round(b.terminal_voltage(b.index_at(20.0)), 3) == W["U20"]
    assert round(b.terminal_voltage(b.index_at(21.0)), 3) == W["Ur"]
    s = B.Bench(B.Setup(source="supply", load="r1"))
    k = s.index_at(0.1)
    assert round(s.terminal_voltage(k), 3) == W["Us"] and round(s.supply.r_out(1.5) * 1e3, 2) == W["ro"]
    sh = B.Bench(B.Setup(source="supply", load="short"))
    assert round(sh.terminal_voltage(sh.index_at(0.1)), 3) == W["Uk"]


# --- review R-S4a ----------------------------------------------------------------------------------------------------
def test_no_rounding_current_is_drawn():
    """[error in earlier] (review R-S4a V1) Lab part 1, the artificial cell with the voltmeter across the source and the
    ammeter, the moment 0 (the switch open): the resistor's rounding current (2.4·10⁻¹⁷ A, the only current at its node)
    made the schematic's Kirchhoff test say the drawing does not match. A current below the solver's absolute current
    tolerance (10⁻¹⁵ A) is now sent as 0; every frame's current is 0 or at least 10⁻¹⁵ A."""
    for ld in ("r2", "short"):
        fr = [m for m, _b in _point("lab.ui", **_ui(ld, vmp="cell_am", src="art")) if m.get("type") == "frame"]
        assert fr[0]["circuit"]["i"]["RS"] == 0.0
        assert all(x == 0.0 or abs(x) >= B.IABSTOL for m in fr for x in m["circuit"]["i"].values() if x is not None)


def test_the_rheostat_over_its_rating_is_an_event():
    """Review R-S4a P3: on Lab part 1's fresh cell and 0.5 Ω the run marks the rheostat's current above PHYWE's safety
    note and above its rating at the closing, and back below the rating after about 0.36 s; on 10 Ω no such event."""
    ev = [m for m, _b in _point("lab.ui", **_ui("r05")) if m.get("type") == "event" and m["kind"].startswith("rheostat")]
    got = [(m["kind"], m["name"], round(m["t"], 2)) for m in ev]
    assert ("rheostat_safety", "up", 0.0) in got and ("rheostat_rating", "up", 0.0) in got
    assert [g for g in got if g[0] == "rheostat_rating" and g[1] == "down" and 0.3 <= g[2] <= 0.4]
    assert not [m for m, _b in _point("lab.ui", **_ui("r10")) if m.get("type") == "event"
                and m["kind"].startswith("rheostat")]


def test_the_watch_ends_on_settled_meters():
    """[error in earlier] (review R-S4a W1) The Watch's two supply worlds ran 0.15 s of the bench, and its last frame
    showed the meters still moving (0.31 V, 2.72 A against 0.193 V and 3 A). They now run 0.6 s (the recording's speed
    0.2 for 3 played seconds), about ten of the displays' time constants: the meters read the caption's values."""
    rec = next(r for r in VZ.VIZ["recordings"] if r["id"] == "story")
    sp = [c for c in rec["script"] if c["cmd"] == "speed" and c["at"] >= 17.8]
    assert all(c["args"]["value"] * (rec["seconds"] - c["at"] if c["at"] == 20.8 else 3.0) >= 0.5 for c in sp)
    for load, U in (("r1", VZ.WATCH["Us"]), ("short", VZ.WATCH["Uk"])):
        b = B.Bench(B.Setup(source="supply", load=load))
        k = b.index_at(0.6)
        assert round(b.reading("VM", k).shown, 3) == pytest.approx(U, abs=1.1e-3)
        assert b.reading("AM", k).shown == pytest.approx(b.source_current(k), abs=0.0011)
