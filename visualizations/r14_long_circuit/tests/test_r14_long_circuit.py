# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r14's physics and screens (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md``
§5, with the engine steps' corrections; README.md of this folder).

Fast (always): the registry's checks of the world; Lenz's two points as ``site/atlas.py`` runs them (every check ✓, the
stop rule, the paper's recursion and its measured 1.5 V reproduced, the line theory's level against the recursion
written here independently); short histories (to 1 µs and to 0.5 s) against closed forms that the world does not use:
the lossless line's current V(t)/(R_s + R + 2Z₀) before the first reflection, Kirchhoff's RL loop
(V/R)(1 − e^(−tR/L)), the line theory's DC limit and the thin wires' start at the gap's light time.

Slow (``LFVIZ_R14_SLOW=1``): the light-second copper loop with the lamp, 1 ns to 10⁴ s, every check ✓ and the E-W
step's numbers (``.../ex3/ew/numbers.md``) reproduced by the world; the field run (53 ns, the engine's FDTD), every
check ✓ and the Watch captions' numbers against it. With ``LFVIZ_R14_ATLAS=<a recordings folder>`` (a private build of
``site/record.py --world r14_long_circuit``) every built point of the circuit and geometry atlases is decoded and its
checks and numbers asserted, and the captions against the built recording."""

from __future__ import annotations

import gzip
import json
import math
import os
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


# --- slow: the whole copper history and the field run ------------------------------------------------------------------
@pytest.mark.skipif(not SLOW, reason="LFVIZ_R14_SLOW=1: about 10 min of one CPU and 1 GB")
def test_copper_lamp_whole_history_reproduces_the_engine_step():
    h, frames, msgs = run_world("copper")
    assert_checks_pass(msgs)
    s = [m for m in msgs if m.get("type") == "sample"]
    t = np.array([m["t"] for m in s])
    il = np.array([m["v"]["i_lamp"] for m in s])
    ratio = np.array([m["v"]["ratio"] for m in s])
    assert il[np.argmin(abs(t - 1e-8))] == pytest.approx(1.877, abs=0.005)       # E-W: 1.88 mA at 10 ns
    assert il[np.argmin(abs(t - 1e-7))] == pytest.approx(3.634, abs=0.005)       # 3.63 mA at 100 ns
    k = int(np.argmax(il))
    assert il[k] == pytest.approx(4.84, abs=0.01) and 5e-6 < t[k] < 3e-5         # peak 4.84 mA near 13 µs
    m = (t > 1e-6) & (t < 1e-3)
    assert ratio[m].max() == pytest.approx(0.715, abs=0.005)
    m = (t > 1e-4) & (t < 1e-1)
    assert ratio[m].min() == pytest.approx(0.50, abs=0.01)
    assert il[-1] * 1e3 == pytest.approx(3.647, abs=1e-3)                         # DC 3.647 µA
    assert s[-1]["v"]["e_lamp"] == pytest.approx(0.2946, rel=0.01)                 # 2.95e-7 J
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


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R14_ATLAS=<recordings folder of a private build>")
def test_built_recording_captions():
    folder = Path(ATLAS_DIR) / V
    rec = sorted(folder.glob("field.*.lfrec.gz"))
    assert rec, "no field recording"
    msgs = [protocol.decode(m)[0] for m in _read(rec[-1])]
    assert_checks_pass(msgs)
    samples = [m for m in msgs if m.get("type") == "sample"]
    assert_captions_match(field_numbers(samples, checks_of(msgs)))
