# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S32's screens (EX3 electricity design §3.3, §7; RULES.md §10): every grid point of every atlas builds with every check
✓ and stops by its rule; the bench is a bench (a task sheet, no questions, the teacher's variants on the grid); every
way of the bench gives its stated outcome on the built atlas (the readings as the instruments make them, fitted by
``lfphys.tools.stats.linear_fit``, the fit the player mirrors); the outcomes do not depend on the seed (the benches
have no random draw: seeds 2–4 give the same frames); the Watch's captions against the recordings.

The built atlas is read from ``LFVIZ_RECORDINGS`` (or ``visualizations/recordings``) when it is there with the key the
code under test would build (``site/record.py --world s32_ac_filter``); otherwise the points the ways need are computed
by the atlas's own runner (``headless.run_spec``, as ``site/atlas.py`` runs them), which gives the same numbers, and
the every-point test computes all 186 points (about an hour on one core: the rectifiers' run-in)."""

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
from s32_ac_filter import viz as VZ  # noqa: E402
from s32_ac_filter.engine import bench as B  # noqa: E402

V = "s32_ac_filter"
REC = Path(os.environ.get("LFVIZ_RECORDINGS") or HERE.parents[2] / "recordings")
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}


def _grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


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
    # the grid sizes the design's §3.3 names (part 2 with the generator's setting and the coupling as slots too)
    assert [len(_grid(SPECS[a])) for a in ("explore", "lab.ripple", "lab.tau")] == [90, 24, 72]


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
        out[i] = ([(m, b) for m, b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
                  if p and p[0] else None)
    return out


_CACHE: dict = {}


def _run(aid, values, seed=None):
    spec = SPECS[aid]
    msgs = []
    headless.run_spec(V, spec["preset"], A.params_of(spec, values), spec["seed"] if seed is None else seed,
                      A.clock_of(spec), spec["stop"], emit=lambda m, b=None: msgs.append((m, b or {})),
                      end_reason="atlas")
    return msgs


def _point(aid, values):
    key = (aid, tuple(sorted(values.items())))
    if key in _CACHE:
        return _CACHE[key]
    if aid not in _CACHE:
        _CACHE[aid] = _built_messages(aid)
    built = _CACHE[aid]
    if built is not None:
        i = next(j for j, g in enumerate(_grid(SPECS[aid])) if g == values)
        out = built[i]
    else:
        out = _run(aid, values)
    _CACHE[key] = out
    return out


def _frames(aid, **values):
    return [m for m, _b in _point(aid, values) if m.get("type") == "frame"]


def _last(aid, **values):
    return _frames(aid, **values)[-1]["meas"]


@pytest.mark.parametrize("aid", sorted(SPECS))
def test_every_grid_point_builds_with_every_check_ok_and_stops_by_its_rule(aid):
    """Every point: no check failed (the power balance, the energy balance, the period closing on itself, the slow
    states steady, the second method where the set-up has one), the last frame at the stop (the rectifier: 0.1 s; the
    RC bench: one period, ten nominal R·C, less the step between frames: the next rising edge is not shown)."""
    spec = SPECS[aid]
    for values in _grid(spec):
        msgs = _point(aid, values)
        checks = {m["id"]: m for m, _b in msgs if m.get("type") == "check"}
        bad = [c["id"] for c in checks.values()
               if not c.get("info") and (c.get("ok") is False or (c.get("ok") is None and abs(c["rel"]) > c["tol"]))]
        assert not bad and {"tellegen", "energy", "periodic"} <= set(checks), (values, bad, sorted(checks))
        frames = [m for m, _b in msgs if m.get("type") == "frame"]
        if aid == "lab.tau":
            tau = {"10k": 1e4, "100k": 1e5, "1M": 1e6}[values["res"]] * values["C_rc"] * 1e-6
            assert frames[-1]["t"] == pytest.approx(10 * tau - tau / 25, rel=1e-9) and len(frames) == 250, values
        else:
            assert frames[-1]["t"] == pytest.approx(0.1, abs=1e-9), values


# --- the ways of part 1 «Peak, rms and ripple», on the built atlas -------------------------------------------------------
P1 = "lab.ripple"


def _p1(C, mm="87v", cpl2="dc"):
    return _frames(P1, C_uF=C, mm=mm, cpl2=cpl2)


def test_way_1_the_transformers_peak_is_not_its_rms_times_root_two_under_load():
    """[right, with a finding] Multimeter 1 reads the transformer's 10.87 V rms (its nameplate says 9 V: at this light
    load it gives more); CH1's largest reading over the frames is 14.95 V at 470 µF, 1.375 times the rms: the charging
    pulses flatten the positive crest; the lowest, −15.39 V, is 1.416 times it (the negative crest, −15.42 V, falls
    between the frames 0.8 ms apart; 1.418 is the √2 of a sine)."""
    fr = _p1(470)
    m = fr[-1]["meas"]
    v1 = [f["meas"]["V1"] for f in fr]
    assert m["U_src"] == pytest.approx(10.87, abs=1e-9)
    assert max(v1) == pytest.approx(14.947, abs=0.002) and min(v1) == pytest.approx(-15.387, abs=0.002)
    assert max(v1) / m["U_src"] == pytest.approx(1.375, abs=0.002)
    assert -min(v1) / m["U_src"] == pytest.approx(1.416, abs=0.002)
    assert fr[-1]["meas"]["src_max"] == pytest.approx(14.947, abs=0.001)


def test_way_2_the_output_is_not_nine_volts():
    """[wrong] Expecting the nameplate's 9 V (an rms value) at the output: multimeter 2 (DC) reads 13.94 V at 470 µF,
    55 % more; the output follows the crest less the diode's drop and half the ripple, not the rms."""
    m = _p1(470)[-1]["meas"]
    assert m["U_dc"] == pytest.approx(13.94, abs=1e-9)
    assert m["U_dc"] / 9.0 == pytest.approx(1.55, abs=0.01)


def test_way_3_the_closed_form_ripple_over_estimates():
    """[wrong] The ripple from the closed form (V_peak − 0.7 V)/(R f C) with CH1's crest read over the frames: at
    100 µF 3.03 V against the scope's Pk-Pk 2.47 V (23 % high): the capacitor recharges over part of each period, not
    at its peak alone."""
    fr = _p1(100)
    v1 = max(f["meas"]["V1"] for f in fr)
    pp = fr[-1]["meas"]["Vpp2"]
    cf = (v1 - 0.7) / (1000 * 50 * 100e-6)
    assert pp == pytest.approx(2.466, abs=0.002) and cf == pytest.approx(3.032, abs=0.002)
    assert cf / pp == pytest.approx(1.23, abs=0.01)


def test_way_4_the_dc_range_shows_the_mean_only():
    """[wrong] Reading the ripple on the multimeter's DC range: it shows the mean whatever the ripple — 13.10 V at 47 µF
    (ripple 4.90 V) and 14.01 V at 220 µF (1.12 V) — and its error is the manual's with the rejection's residue."""
    a, b = _p1(47)[-1]["meas"], _p1(220)[-1]["meas"]
    assert a["U_dc"] == pytest.approx(13.10, abs=1e-9) and b["U_dc"] == pytest.approx(14.01, abs=1e-9)
    assert a["Vpp2"] == pytest.approx(4.90, abs=0.01) and b["Vpp2"] == pytest.approx(1.124, abs=0.002)


def test_way_5_an_average_responding_meter_on_the_ripple():
    """[wrong] The 83V on the ripple (not a sine): 0.1507 V against the 87V's 0.1562 V at 470 µF (3.5 % low), 0.705
    against 0.731 V at 100 µF; on the transformer (nearly a sine) the two agree within their errors (10.88 and 10.87 V)."""
    for C, a87, a83 in ((470, 0.1562, 0.1507), (100, 0.731, 0.705)):
        m87, m83 = _p1(C, mm="87v")[-1]["meas"], _p1(C, mm="83v")[-1]["meas"]
        assert m87["U_ac"] == pytest.approx(a87, abs=1e-9) and m83["U_ac"] == pytest.approx(a83, abs=1e-9)
    m87, m83 = _p1(470, mm="87v")[-1]["meas"], _p1(470, mm="83v")[-1]["meas"]
    assert abs(m87["U_src"] - m83["U_src"]) <= m87["U_src_err"]


def test_way_6_the_ripple_against_one_over_c():
    """[right] The scope's Pk-Pk against 1/C (six capacitors, AC coupling): a line through the origin fits within the
    scope's errors; its slope is the lab reference (the engine's); the closed form's slope is larger."""
    cs = SPECS[P1]["controls"][0]["values"]
    pts = [_p1(c, cpl2="ac")[-1]["meas"] for c in cs]
    x = np.array([1000.0 / c for c in cs])  # 1/C in 1/mF, as the step's column
    y = np.array([p["Vpp2"] for p in pts])
    sy = np.array([p["Vpp2_err"] for p in pts])
    f = linear_fit(x, y, np.zeros_like(x), sy, "line0")
    ref = VZ.Simulation.lab_reference("ripple", {}, {"C_uF": cs}, "ripple_slope")["value"]
    assert abs(f["params"][-1] - ref) < 3 * f["sigma"][-1]
    assert f["chi2"] / f["dof"] < 1.0


def test_way_7_ac_coupling_shows_the_ripple_alone():
    """[right] CH2 on AC coupling (1 Hz with the 10X probe): the trace is centred on 0 V and its Pk-Pk equals the DC
    coupling's within 0.1 % (a 1 Hz high-pass barely touches 50 Hz); on DC coupling at 5 V/div the 0.53 V ripple is a
    tenth of a division."""
    d, a = _p1(470, cpl2="dc"), _p1(470, cpl2="ac")
    assert a[-1]["meas"]["Vpp2"] == pytest.approx(d[-1]["meas"]["Vpp2"], rel=1e-3)
    v2 = [f["meas"]["V2"] for f in a]
    assert abs(max(v2) + min(v2)) < 0.1 and max(v2) < 0.4
    assert d[-1]["meas"]["Vpp2"] / VZ.SCOPE_RECT["CH2_dc"]["perDiv"] == pytest.approx(0.105, abs=0.005)


# --- the ways of part 2 «The time constant» ------------------------------------------------------------------------------
P2 = "lab.tau"


RES = {10e3: "10k", 100e3: "100k", 1e6: "1M"}


def _t63(R, C, prb="x10", afg="highz", cpl="dc", level=None):
    """The moment a student reads: the first frame at which CH2 reaches 63 % of the way from its value at the edge to
    its value at the end of the rise (or to ``level`` volts), and the CH2 values."""
    fr = _frames(P2, res=RES[R], C_rc=C, prb=prb, afg=afg, cpl=cpl)
    tau = R * C * 1e-6
    v = [f["meas"]["V2"] for f in fr]
    t = [f["meas"]["t_s"] for f in fr]
    k5 = next(k for k, tt in enumerate(t) if tt >= 5 * tau - 1e-12 * tau) - 1
    v0, vf = v[0], v[k5]
    lv = v0 + 0.632 * (vf - v0) if level is None else level
    k = next((k for k in range(k5 + 1) if v[k] >= lv), None)
    return (None if k is None else t[k] / tau), v0, vf, fr


def test_way_8_tau_from_63_percent_of_the_final_value():
    """[right] 10X probes, the generator at High Z, DC coupling: the 63 % moment is R·C at every R and C to the step
    between the frames (0.04 R·C), except at 1 MΩ, where the probe's 10 MΩ makes it 0.92 R·C (closed form 0.909)."""
    for R in VZ.R_VALUES:
        for C in VZ.C_RC_VALUES:
            q, _v0, vf, fr = _t63(R, C)
            want = 0.92 if R == 1e6 else 1.0
            assert q == pytest.approx(want, abs=1e-9), (R, C, q)
            assert "tau_th" not in fr[-1]["meas"]           # review EX3-circuits S3: no closed form on the bench
            tau = VZ.rc_bench(B.RCSetup(R, C, "x10", "highz", "dc")).thevenin()["tau"]
            assert tau / (R * C * 1e-6) == pytest.approx(0.909 if R == 1e6 else 1.0, abs=0.012)


def test_way_9_sixty_three_percent_of_the_set_voltage():
    """[wrong] 63 % of the generator's 5 V instead of the final value: at 1 MΩ (final 4.53 V) the moment is 1.08 R·C
    against 0.92; at 10 kΩ (final 4.96 V) it still reads 1.00."""
    q, _v0, vf, _fr = _t63(1e6, 0.1, level=0.632 * 5.0)
    assert q == pytest.approx(1.08, abs=1e-9) and vf == pytest.approx(4.526, abs=0.002)
    q, _v0, vf, _fr = _t63(10e3, 0.1, level=0.632 * 5.0)
    assert q == pytest.approx(1.0, abs=1e-9)


def test_way_10_a_1x_probe_on_1_megaohm():
    """[wrong] A 1X probe (1 MΩ) on the 1 MΩ circuit: the final value is half (2.50 V) and the 63 % moment 0.52 R·C
    (Thevenin: 0.5 MΩ; closed form 0.5005); with the 10X probe 4.53 V and 0.92."""
    q, _v0, vf, fr = _t63(1e6, 0.1, prb="x1")
    assert vf == pytest.approx(2.4996, abs=0.001) and q == pytest.approx(0.52, abs=1e-9)
    assert VZ.rc_bench(B.RCSetup(1e6, 0.1, "x1", "highz", "dc")).thevenin()["tau"] / 0.1 == pytest.approx(0.5005, abs=1e-3)


def test_way_11_the_generators_50_ohm_setting():
    """[wrong] The generator left at its «50 Ω» load setting drives the high-impedance circuit with twice the shown
    5 V: the final value is 9.92 V; 63 % of the shown 5 V is reached at 0.40 R·C; τ itself is unchanged (1.00)."""
    q, _v0, vf, _fr = _t63(10e3, 0.1, afg="50")
    assert vf == pytest.approx(9.92, abs=0.01) and q == pytest.approx(1.0, abs=1e-9)
    q, _v0, _vf, _fr = _t63(10e3, 0.1, afg="50", level=0.632 * 5.0)
    assert q == pytest.approx(0.40, abs=1e-9)


def test_way_12_ac_coupling_on_a_slow_signal():
    """[wrong] The scope on AC coupling with a 1 Hz square wave (1 MΩ, 0.1 µF): the coupling's 1 Hz high-pass takes the
    flat tops away — CH2 ends the rise at 0.41 V, the 63 % moment comes at 0.12 R·C; at 10 kΩ and 0.1 µF (100 Hz) the
    same coupling changes nothing that the student reads (1.00)."""
    q, _v0, vf, _fr = _t63(1e6, 0.1, cpl="ac")
    assert vf == pytest.approx(0.405, abs=0.002) and q == pytest.approx(0.12, abs=1e-9)
    q, _v0, _vf, _fr = _t63(10e3, 0.1, cpl="ac")
    assert q == pytest.approx(1.0, abs=1e-9)


def test_way_13_the_probe_setting_mismatch():
    """[neutral] 10X probes read with the scope left at 1X: every voltage a tenth (CH2's final 0.496 V), the 63 % moment
    unchanged (1.00 R·C): a ratio does not see a scale."""
    q, _v0, vf, _fr = _t63(10e3, 0.1, prb="x10_set1")
    assert vf == pytest.approx(0.4961, abs=0.0005) and q == pytest.approx(1.0, abs=1e-9)


def test_way_14_the_generators_50_ohm_output_is_below_the_benchs_resolution():
    """[neutral] The generator's own 50 Ω beside 10 kΩ lengthens τ by 0.42 % (closed form, with the probe's 10 MΩ):
    a tenth of the step between the frames."""
    assert VZ.rc_bench(B.RCSetup(10e3, 0.1, "x10", "highz", "dc")).thevenin()["tau"] / 1e-3 == pytest.approx(1.0042, abs=2e-4)


@pytest.mark.parametrize("seed", [2, 3, 4])
def test_the_outcomes_do_not_depend_on_the_seed(seed):
    """The benches have no random draw: seeds 2–4 give every frame of the ways' points exactly as seed 1."""
    for aid, values in ((P1, {"C_uF": 470, "mm": "83v", "cpl2": "ac"}),
                        (P2, {"res": "1M", "C_rc": 0.1, "prb": "x1", "afg": "highz", "cpl": "dc"})):
        a = [m["meas"] for m, _b in _point(aid, values) if m.get("type") == "frame"]
        b = [m["meas"] for m, _b in _run(aid, values, seed=seed) if m.get("type") == "frame"]
        assert a == b


# --- the Watch's captions -----------------------------------------------------------------------------------------------
def _recording(rid):
    rec = next(r for r in VZ.VIZ["recordings"] if r["id"] == rid)
    msgs = []
    headless.run_spec(V, rec["preset"], {}, rec["seed"], {"fps": rec["fps"], "speed": rec["speed"]},
                      {"world_s": rec["seconds"] * rec["speed"]}, emit=lambda m, b=None: msgs.append(m))
    return msgs


@pytest.mark.parametrize("rid", ["lamp_ac", "half_wave", "smoothed"])
def test_the_captions_are_the_recordings_numbers(rid):
    """Each caption's numbers against the recording's steady state (the statistics of the shown period, which the
    header and every frame carry): the rms or mean voltage, the filament's coolest and hottest temperature, its mean
    light over the rated and its flicker, the diodes' peak current and the ripple."""
    c = VZ.WATCH[rid]
    msgs = _recording(rid)
    st = next(m for m in msgs if m.get("type") == "header")["bench"]["stats"]
    m = [x for x in msgs if x.get("type") == "frame"][-1]["meas"]
    assert round(st["T_min"]) == c["Tmin"] and round(st["T_max"]) == c["Tmax"]
    assert round(100 * m["light"]) == c["L"] and round(100 * m["light_mod"]) == c["m"]
    assert round(m["src_rms"] if rid == "lamp_ac" else m["out_mean"], 2) == c["U"]
    if rid == "smoothed":
        assert round(m["out_pp"], 2) == c["pp"] and round(m["d_peak"], 2) == c["ipk"]
