# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r14's physics and screens (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md``
§5, with the engine steps' corrections; README.md of this folder).

Fast (always): the registry's checks of the world; Lenz's two points as ``site/atlas.py`` runs them (every check ✓, the
stop rule, the paper's recursion and its measured 1.5 V reproduced, the line theory's level against the recursion
written here independently); short histories (to 1 µs and to 0.5 s) against closed forms that the world does not use:
the lossless line's current V(t)/(R_s + R + 2Z₀) before the first reflection, Kirchhoff's RL loop
(V/R)(1 − e^(−tR/L)), the line theory's DC limit and the thin wires' start at the gap's light time.

Also fast: the README's table from 10 ns to 1 s by the world's own run (every printed digit, the extremes), and the
energy integral exact for power laws (review EX3-lines T1, W6).

Slow (``LFVIZ_R14_SLOW=1``): the light-second copper loop with the lamp, 1 ns to 10⁴ s, every check ✓ and the README's
table to 10⁴ s, the lamp's energy and warming; the field run (53 ns, the engine's FDTD), every check ✓ (Poynting's
theorem on the box round the lamp, the causality and the grid's precursor among them) and the Watch captions' numbers
against it. With ``LFVIZ_R14_ATLAS=<a recordings folder>`` (a private build of ``site/record.py --world
r14_long_circuit``, or CI's record job) the files of the keys this code expects (``index.json`` and
``sitelib.planned_world``; a missing or stale one fails, as r01's: review R-W, W-4, ``STATUS.md`` V57 (i)): the circuit
atlas's copper-and-lamp point is decoded and the same README numbers asserted, and the captions against the built
recording."""

from __future__ import annotations

import gzip
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from lfviz import headless, protocol, registry

V = "r14_long_circuit"
VIZ = registry.load(V)
MOD = __import__("r14_long_circuit.viz", fromlist=["Simulation"])
BENCH = __import__("r14_long_circuit.engine.bench", fromlist=["History"])
ATL = {a["id"]: a for a in registry.atlases_of(VIZ)}
C0 = 299792458.0
ETA0 = 376.730313412
SLOW = os.environ.get("LFVIZ_R14_SLOW") == "1"
ATLAS_DIR = os.environ.get("LFVIZ_R14_ATLAS")


def run_point(atlas_id: str, values: dict):
    """One atlas point as ``site/atlas.py`` runs it: (outcome, frames, messages)."""
    spec = ATL[atlas_id]
    params = {**spec["fixed"], **registry.expand_values(spec["controls"], values)}
    clock = {"axis": True} if spec.get("axis") else {"frame_dt": spec["frame_dt"]}
    msgs = []
    out = headless.run_spec(V, spec["preset"], params, spec["seed"], clock, spec["stop"], None,
                            lambda m, b=None: msgs.append((m, b)), end_reason="atlas")
    return out, [m for m, _b in msgs if m["type"] == "frame"], msgs


def run_world(preset: str, values: dict | None = None, times=None):
    """A world advanced through ``times`` (its axis or given): (header, frames, messages)."""
    params, errors = VIZ["schema"].resolve(preset, values or {})
    assert not errors, errors
    msgs = []
    sim = MOD.Simulation(params, 1, lambda m, b=None: msgs.append(m))
    h, _ = sim.header()
    sim.after_header()
    frames = []
    for z in (sim.axis_values() if times is None else times):
        sim.advance(z)
        frames.append(sim.frame()[0])
    return h, frames, msgs


def checks_of(msgs):
    """The latest version of every check."""
    out = {}
    for m in msgs:
        m = m[0] if isinstance(m, tuple) else m
        if m.get("type") == "check":
            out[m["id"]] = m
    return out


def assert_checks_pass(msgs):
    for cid, c in checks_of(msgs).items():
        if c.get("info"):
            continue
        ok = c.get("ok")
        if ok is None:
            ok = c.get("rel") is not None and c.get("tol") is not None and abs(c["rel"]) <= c["tol"]
        assert ok, (cid, c["value"], c.get("ref"), str(c["label"]))


# --- the registry ---------------------------------------------------------------------------------------------------
def test_the_world_passes_the_registry():
    assert registry.check(VIZ) == []
    assert VIZ["status"] == "hypothesis" and VIZ["audience"] == "research"
    assert set(ATL) == {"circuit", "geometry", "lenz"}


# --- Lenz's bench ---------------------------------------------------------------------------------------------------
def lenz_recursion_here(Z, R, U, N):
    """The paper's Appendix C written out again here (not the world's copy): the load's voltage per interval."""
    ul, ur = Z / (2 * Z + R) * U, (Z + R) / (2 * Z + R) * U - U
    r, tt = R / (R + 2 * Z), 2 * Z / (2 * Z + R)
    out = [U + ur - ul]
    for _ in range(N - 1):
        ul, ur = -r * ul - tt * ur, -r * ur - tt * ul
        out.append(U + ur - ul)
    return out


@pytest.mark.parametrize("r", ["150", "30"])
def test_lenz_points(r):
    out, frames, msgs = run_point("lenz", {"lenz_r": r})
    assert out.check_counts()["failed"] == 0 and not out.errors and not out.failed_at
    assert_checks_pass(msgs)
    samples = [m for m, _b in msgs if m["type"] == "sample"]
    v = np.array([s["v"]["v_load"] for s in samples])
    t = np.array([s["t"] for s in samples])
    ref = lenz_recursion_here(50.0, float(r), 2.5, 10)
    k = np.floor(t / 88e-9).astype(int)
    assert np.max(np.abs(v - np.array([ref[j] for j in k]))) < 1e-8      # the samples carry 9 digits
    if r == "150":
        assert v[k == 0][0] == pytest.approx(1.5, abs=1e-12)       # «from 0 to 1.5 V»
        assert v[k == 1][0] == pytest.approx(2.7, abs=1e-12)       # the overshoot the paper's theory has
        assert abs(v[-1] - 2.5) < 2e-3                             # «approximately 2.5 V»
    else:
        assert np.allclose([v[k == j][0] for j in range(5)], [0.576923, 1.464497, 1.942421, 2.199765, 2.338335],
                           atol=1e-6)
    assert frames[-1]["t"] >= 880e-9 - 1e-15


# --- short histories against closed forms -----------------------------------------------------------------------------
def test_lossless_matched_load_before_the_round_trip():
    """Abbott's R = 2Z₀ on lossless wires to 0.5 s: the line theory is V(t)/(R + 2Z₀) = V/(4Z₀) («half of the applied
    voltage»), the lumped loop (V/R)(1 − e^(−tR/L)) with L = 2ℓ(µ₀/π)acosh(D/2a), and the thin wires start at the gap's
    light time and stay below the line theory."""
    h, frames, msgs = run_world("abbott_matched", {"t_end": 0.5})
    assert_checks_pass(msgs)
    D, a, Vs = 1.0, 1e-3, 12.0
    z0 = ETA0 / math.pi * math.acosh(D / (2 * a))
    R = 2 * z0
    assert h["bench"]["R"] == pytest.approx(R, rel=1e-12)
    samples = {m["k"]: m for m in msgs if m.get("type") == "sample"}
    t = np.array([samples[k]["t"] for k in sorted(samples)])
    tl = np.array([samples[k]["v"]["i_tl"] for k in sorted(samples)]) * 1e-3
    late = t > 1e-8
    assert np.max(np.abs(tl[late] / (Vs / (R + 2 * z0)) - 1)) < 1e-6
    Lw = 2 * (C0 / 2) * 4e-7 * math.acosh(D / (2 * a)) * (1.25663706212e-6 / (4e-7 * math.pi))
    lump = np.array([samples[k]["v"]["i_lumped"] for k in sorted(samples)]) * 1e-3
    ref = Vs / R * (1 - np.exp(-t * R / Lw))
    sel = t > 1e-3
    assert np.max(np.abs(lump[sel] / ref[sel] - 1)) < 1e-4
    lamp = np.array([samples[k]["v"].get("i_lamp", np.nan) for k in sorted(samples)])
    first = t[np.nonzero(lamp > 1e-3 * tl.max() * 1e3)[0][0]]
    assert 1.0 / C0 < first < 1.6 / C0 * 1.5          # after the gap's light time (1 m/c = 3.34 ns)
    assert np.all(lamp[t > 1e-8] < tl[t > 1e-8] * 1e3)


def test_copper_lamp_first_microsecond():
    """The copper loop with the cold lamp to 1 µs: E-W's fractions of the line theory (0.26 at 10 ns, 0.50 at 100 ns),
    the line theory V/(R + 2Z_c) with Z_c ≈ Z₀ at these times (the skin effect a few per mille), and the lamp cold."""
    h, frames, msgs = run_world("copper", {"t_end": 1e-6})
    assert_checks_pass(msgs)
    s = {round(m["t"], 15): m["v"] for m in msgs if m.get("type") == "sample"}
    ts = sorted(s)
    r10 = s[min(ts, key=lambda x: abs(x - 1e-8))]["ratio"]
    r100 = s[min(ts, key=lambda x: abs(x - 1e-7))]["ratio"]
    assert r10 == pytest.approx(0.260, abs=0.002) and r100 == pytest.approx(0.504, abs=0.002)
    z0 = ETA0 / math.pi * math.acosh(1.0 / 2e-3)
    tl = s[min(ts, key=lambda x: abs(x - 1e-7))]["i_tl"] * 1e-3
    assert tl == pytest.approx(12.0 / (h["bench"]["R"] + 2 * z0), rel=5e-3)


# --- the README's table (review EX3-lines T1: its numbers were asserted only by opt-in tests) ----------------------------
#: README.md «What the runs give», copper 1 mm 1 m apart with the lamp: (time s, lamp mA, line theory mA, lamp ÷ line
#: theory, common mA) as printed; each is asserted to half a unit of its last printed digit (with 10 % more)
README_TABLE = [
    (1e-8, "1.878", "7.228", "0.260", "5.359"),
    (1e-7, "3.634", "7.213", "0.504", "3.583"),
    (1.3335e-5, "4.844", "6.932", "0.699", "2.090"),
    (5.6234e-5, "4.577", "6.399", "0.715", "1.824"),
    (2.3714e-3, "0.6792", "1.374", "0.494", "0.6952"),
    (1.0, "0.03775", "0.06484", "0.582", "0.02710"),
    (100.0, "0.004933", "0.006484", "0.761", "0.001552"),
    (316.23, "0.003906", "0.003962", "0.986", "0.000055"),
    (1e4, "0.003647", "0.003647", "1.000", None),
]
#: the lamp's energy over 10⁴ s (µJ) and its warming bound (mK) as printed (README, STATUS V55 (a))
README_ENERGY = ("0.2929", "2.461")


def _half_unit(text: str) -> float:
    """Half a unit of the last printed digit of ``text`` (with 10 % margin)."""
    dec = len(text.split(".")[1]) if "." in text else 0
    return 0.55 * 10.0 ** -dec


def assert_readme_table(samples, t_last: float):
    """Every row of ``README_TABLE`` up to ``t_last`` against the samples (the nearest computed time), and the extremes
    the README names: the largest lamp current at 13.3 µs, the largest ratio at 56.2 µs, the least at 2.37 ms."""
    t = np.array([m["t"] for m in samples])
    v = {k: np.array([m["v"].get(k, np.nan) for m in samples], float) for k in ("i_lamp", "i_tl", "ratio", "i_comm")}
    for row in README_TABLE:
        if row[0] > t_last * (1 + 1e-9):
            continue
        k = int(np.argmin(np.abs(np.log(t / row[0]))))
        assert abs(t[k] / row[0] - 1) < 1e-3
        for key, text in zip(("i_lamp", "i_tl", "ratio", "i_comm"), row[1:]):
            if text is not None:
                assert v[key][k] == pytest.approx(float(text), abs=_half_unit(text)), (row[0], key, v[key][k])
    sel = t <= 1.0
    assert t[sel][np.argmax(v["i_lamp"][sel])] == pytest.approx(1.3335e-5, rel=1e-3)
    sel = (t > 1e-6) & (t < 1e-3)
    assert t[sel][np.argmax(v["ratio"][sel])] == pytest.approx(5.6234e-5, rel=1e-3)
    sel = (t > 1e-4) & (t < 1e-1)
    assert t[sel][np.argmin(v["ratio"][sel])] == pytest.approx(2.3714e-3, rel=1e-3)


def test_copper_lamp_to_one_second_reproduces_the_readme_table():
    """The README's table from 10 ns to 1 s (the infinite wires' spectral solution, the line theory, Kirchhoff; about
    15 s of one CPU): every printed digit and the extremes (review EX3-lines T1)."""
    h, frames, msgs = run_world("copper", {"t_end": 1.0})
    assert_checks_pass(msgs)
    assert_readme_table([m for m in msgs if m.get("type") == "sample"], 1.0)


def test_the_energy_integral_is_exact_for_power_laws():
    """[error in earlier] (review EX3-lines W6) The lamp's energy was the trapezoid in ln t of p·t on the history's grid
    of 8 times per decade: (r + 1) ln r/(2(r − 1)) = 1.00689 of a constant's integral, and the copper loop's energy over
    10⁴ s, three quarters of it the DC tail, came out 0.58 % high (0.2946 µJ for 0.2929). ``power_law_integral`` takes
    p between two samples as the power law through them: exact for a constant and any power of t (the RC line's
    i²R ∝ 1/t), and on that grid within 1e-3 for p = 1/(1 + t), which turns from a constant to 1/t (measured 3.7e-4)."""
    t = 10.0 ** (np.arange(-72, 33) / 8.0)
    pli = BENCH.power_law_integral
    assert pli(np.full(t.size, 3.0), t)[-1] == pytest.approx(3.0 * (t[-1] - t[0]), rel=1e-13)
    assert pli(2.0 / t, t)[-1] == pytest.approx(2.0 * math.log(t[-1] / t[0]), rel=1e-13)
    assert pli(t ** -0.5, t)[-1] == pytest.approx(2.0 * (t[-1] ** 0.5 - t[0] ** 0.5), rel=1e-13)
    assert pli(t ** 1.7, t)[5] == pytest.approx((t[5] ** 2.7 - t[0] ** 2.7) / 2.7, rel=1e-13)
    p = 1.0 / (1.0 + t)                                # a corner at t = 1: ∫ = ln((1 + t)/(1 + t₀))
    assert pli(p, t)[-1] == pytest.approx(math.log((1 + t[-1]) / (1 + t[0])), rel=1e-3)
    lt = np.log(t)                                     # the old rule, for the record: 0.69 % high on a constant
    trap = np.sum(0.5 * (3.0 * t[1:] + 3.0 * t[:-1]) * np.diff(lt))
    assert trap / (3.0 * (t[-1] - t[0])) == pytest.approx(1.006894, abs=1e-6)


# --- slow: the whole copper history and the field run ------------------------------------------------------------------
@pytest.mark.skipif(not SLOW, reason="LFVIZ_R14_SLOW=1: about 25 min of one CPU and 1 GB")
def test_copper_lamp_whole_history_reproduces_the_readme():
    h, frames, msgs = run_world("copper")
    assert_checks_pass(msgs)
    s = [m for m in msgs if m.get("type") == "sample"]
    assert_history_readme(s)


def assert_history_readme(s):
    """The README's table to 10⁴ s, the energy, the warming bound and «within 1 % only from about 420 s»."""
    assert_readme_table(s, 1e4)
    t = np.array([m["t"] for m in s])
    ratio = np.array([m["v"]["ratio"] for m in s])
    assert s[-1]["v"]["e_lamp"] == pytest.approx(float(README_ENERGY[0]), abs=_half_unit(README_ENERGY[0]))
    assert s[-1]["v"]["dT_lamp"] == pytest.approx(float(README_ENERGY[1]), abs=_half_unit(README_ENERGY[1]))
    within = t[np.nonzero(np.abs(ratio - 1) > 0.01)[0][-1] + 1]
    assert 300 < within < 600                                                      # within 1 % only from ~420 s


def field_numbers(samples, checks):
    """The numbers the Watch captions quote, from the field run's samples and its hand-over check."""
    t = np.array([s["t"] for s in samples])
    il = np.array([s["v"]["i_lamp"] for s in samples])
    tem = np.array([s["v"]["i_tem"] for s in samples])
    top2 = np.array([s["v"]["i_top2"] for s in samples])
    start = t[np.nonzero(il > 1e-3 * tem.max())[0][0]]
    top2_start = t[np.nonzero(np.abs(top2) > 1e-3 * tem.max())[0][0]]
    tw = np.array([s["v"]["i_tw"] for s in samples])
    cu = np.array([s["v"]["i_cu"] for s in samples])
    return {"start_ns": start * 1e9, "top2_ns": top2_start * 1e9, "end_ratio": il[-1] / tem[-1],
            "end_mA": il[-1], "tem_mA": tem[-1], "t_end_ns": t[-1] * 1e9, "handover_pct": 100 * checks["handover"]["value"],
            "copper_pct": 100 * (1 - cu[-1] / tw[-1])}


def caption_numbers():
    """Every number a caption quotes, by its argument name."""
    out = {}
    for c in MOD.FIELD_CAPTIONS:
        out.update({k: v for k, v in c["text"].get("a", {}).items() if isinstance(v, (int, float))})
    return out


def assert_captions_match(nums):
    cap = caption_numbers()
    assert set(cap) >= {"start", "top2", "h", "cu", "ma", "pct", "tem"}
    if "start" in cap:
        assert cap["start"] == pytest.approx(nums["start_ns"], abs=0.05)
    if "top2" in cap:
        assert cap["top2"] == pytest.approx(nums["top2_ns"], abs=0.2)
    if "pct" in cap:
        assert cap["pct"] == pytest.approx(100 * nums["end_ratio"], abs=0.5)
    if "ma" in cap:
        assert cap["ma"] == pytest.approx(nums["end_mA"], abs=0.01)
    if "tem" in cap:
        assert cap["tem"] == pytest.approx(nums["tem_mA"], abs=0.01)
    assert cap["h"] == pytest.approx(nums["handover_pct"], abs=0.01)
    assert cap["cu"] == pytest.approx(nums["copper_pct"], abs=0.01)
    assert nums["t_end_ns"] == pytest.approx(53.2, abs=0.25)      # «At 53 ns»: the recording ends at 53.04 ns, the run at 53.37


@pytest.mark.skipif(not SLOW, reason="LFVIZ_R14_SLOW=1: the field run, 2 million cells for 53 ns")
def test_field_run_and_the_captions():
    h, frames, msgs = run_world("field", times=[k * 0.4 / C0 for k in range(1, 41)])
    assert_checks_pass(msgs)
    samples = [m for m in msgs if m.get("type") == "sample"]
    assert_captions_match(field_numbers(samples, checks_of(msgs)))


# --- the built atlases and recording (a private build) ------------------------------------------------------------------
def _read(path: Path):
    data = gzip.decompress(path.read_bytes())
    return [m for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


def _sitelib():
    """``site/sitelib.py`` (the keys this code expects: ``planned_world``), loaded by its path as the framework's tests do."""
    if "lfsite_sitelib" in sys.modules:
        return sys.modules["lfsite_sitelib"]
    spec = importlib.util.spec_from_file_location("lfsite_sitelib", registry.ROOT / "site" / "sitelib.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def built():
    """The build's index and the keys this code expects (the files of those keys, not the last name in glob order; a
    key missing from the build fails the test, it does not skip: review R-W, W-4)."""
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    plan = _sitelib().planned_world(V)
    want = _sitelib().expected(plan)
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R14_ATLAS=<recordings folder of a private build>")
def test_built_history_atlas_reproduces_the_readme(built):
    """The circuit atlas's first point (copper, the lamp) as built: every check and the README's table, energy and
    warming (review EX3-lines T1: run after the record step, CI's record job runs it with LFVIZ_R14_ATLAS=<its
    recordings>)."""
    man_file = Path(ATLAS_DIR) / V / built["atlases"]["circuit"]["file"]
    folder = man_file.parent
    man = json.loads(man_file.read_text(encoding="utf-8"))
    names = [c["param"] for c in man["controls"]]
    first = [c["values"][0] for c in man["controls"]]
    assert names == ["wire_kind", "load_kind"] and first == ["copper", "lamp"]
    msgs = [protocol.decode(m)[0] for m in _read(folder / man["points"][0][0])]
    assert_checks_pass(msgs)
    samples = [m for m in msgs if m.get("type") == "sample"] or \
        [{"t": m["ts"], "v": m["meas"]} for m in msgs if m.get("type") == "frame" and "ts" in m]   # samples dropped
    assert_history_readme(samples)


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R14_ATLAS=<recordings folder of a private build>")
def test_built_recording_captions(built):
    msgs = [protocol.decode(m)[0] for m in _read(Path(ATLAS_DIR) / V / built["recordings"]["field"]["file"])]
    assert_checks_pass(msgs)
    samples = [m for m in msgs if m.get("type") == "sample"]
    assert_captions_match(field_numbers(samples, checks_of(msgs)))
