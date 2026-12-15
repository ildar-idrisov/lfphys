# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r01's bench, worlds and screens (RB1 design ``lfphys/sources/explore_RB1_2026-12-14_design.md`` §1; README.md of
this folder).

Fast (always, a tiny geometry): the registry's checks; a run branched from the run without flux at its switch is the
run made from t = 0, bit for bit; a family of runs ends at one time with every check ✓, its static run gives the
static shift and its run without flux is symmetric; the family's run switched at the passage gives the same F and V/V0
as the world of one run in time (two ways through the same computation); the schedules that change before the packet
is prepared are refused; a branch never starts after its switch (W-13); the run in time runs on the CPU on every
server, priced at the CPU's rate (W-8), and its common end counts its companion (W-10); the real interferometers' closed
forms (a ramp centred on the passage gives F = 1/2, a switch long before or after gives 1 or 0, the literal readings
their own values); the speeds of D-R01's table; the «Real interferometers» curves of all 12 set-ups and switches
against the exact closed form by parts, and the screen's largest differences against an independent dense search of
the closed forms that resolves the emission, the passage and the detection (review R-W, W-1, W-5: 161 uniform delays
had reported 2.5×10⁻⁴ where the difference is the whole static shift).

With ``LFVIZ_R01_ATLAS=<a recordings folder>`` (a private build of ``site/record.py --world r01_ab_switch_2d``, or CI's
record job): the files of the keys this code expects (``index.json`` and ``sitelib.planned_world``; a missing or stale
one fails, review R-W, W-4); every built atlas's points end with every check ✓; the «Switch time» points against the
README's numbers; the Watch recordings' captions against the recordings' own results."""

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
from lfviz.errors import Refusal

V = "r01_ab_switch_2d"
VIZ = registry.load(V)
MOD = __import__("r01_ab_switch_2d.viz", fromlist=["Simulation"])
B = __import__("r01_ab_switch_2d.engine.bench", fromlist=["Family"])
ATL = {a["id"]: a for a in registry.atlases_of(VIZ)}
ATLAS_DIR = os.environ.get("LFVIZ_R01_ATLAS")
#: a tiny geometry (seconds a run): d = 4λ, L = 8λ, the packet 2.5λ × 2λ
TINY = {"a": 1.5, "d": 4.0, "w": 1.0, "L": 8.0, "sigma_x": 2.5, "sigma_z": 2.0, "lead": 2.5}
LI = __import__("lfphys.theories.approx.ab_line_integral", fromlist=["shift"])
S = __import__("lfphys.core.quantum.schrodinger_nd", fromlist=["switch"])


def checks_of(msgs):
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


def tiny_geo(**kw):
    p = {**TINY, **kw}
    return B.Geometry(p["a"], p["d"], p["w"], p["L"], p["sigma_x"], p["sigma_z"], 0.2, edge=0.2, lead=p["lead"])


# --- the registry ---------------------------------------------------------------------------------------------------
def test_the_world_passes_the_registry():
    assert registry.check(VIZ) == []
    assert VIZ["status"] == "hypothesis" and VIZ["audience"] == "research" and VIZ["prior_art"]
    assert set(ATL) == {"switch", "ramp", "real"}
    assert [s["kind"] for s in VIZ["screens"]] == ["watch", "explore", "explore", "explore"]
    # no lab work for a research world (design §1.7), and no slider with off-grid values: every control a select
    assert all(c.get("labels") for s in VIZ["screens"] if s["kind"] == "explore" for c in s["controls"])


# --- the bench -------------------------------------------------------------------------------------------------------
def test_a_branched_run_is_the_run_from_the_start_bit_for_bit():
    """make_branches: the run switched at t_s starts from the no-flux run's state at the last step boundary before t_s;
    it equals the same run made from t = 0 (the zero flux takes the free kinetic factor, as the static operator)."""
    geo = tiny_geo()
    bench = B.Bench(geo, geo.h, B.DT_E0 / B.E0)
    p = B.schedule("switch", 0.5, geo, ts_dv=0.3)
    base = B.Member("none", bench, S.constant(0.0))
    (br,) = B.make_branches(base, [("sw", p, "sw")])
    assert br.branched_at > 50
    full = B.Member("full", bench, p)
    n = br.branched_at + 120
    while full.op.n < n:
        full.step()
    while br.op.n < n:
        br.step()
    assert full.op.t == br.op.t
    assert np.array_equal(full.psi, br.psi)
    assert np.array_equal(full.P, br.P)
    assert sorted(full.bins) == sorted(br.bins) and all(np.array_equal(full.bins[k], br.bins[k]) for k in full.bins)
    assert np.array_equal(full.op.absorbed(), br.op.absorbed())


def test_a_branch_never_starts_after_its_switch():
    """W-13: the branch is the last step boundary strictly before the first knot (the step ending at a switch takes its
    current with the flux after it), also for a knot a sliver below or exactly at a boundary."""
    dt = B.DT_E0 / B.E0
    for n in (1, 7, 329, 4000):
        for k in (n * dt, n * dt * (1 - 1e-13), n * dt - 1e-10 * dt, (n + 0.5) * dt, n * dt * (1 + 1e-12)):
            p = S.switch(k, 0.0, 0.25)
            m = B.branch_step(p, dt)
            assert m * dt < k and (m + 1) * dt >= k, (n, k / dt, m)
    assert B.branch_step(S.constant(0.25), dt) == 0 and B.branch_step(S.switch(-1.0, 0.0, 1.0), dt) == 0


def test_a_schedule_before_the_preparation_is_refused():
    geo = tiny_geo()
    t_early = -(geo.t_pass + 0.5 * geo.d / B.V0_SPEED) * B.V0_SPEED / geo.d  # ts_dv: 0.5 d/v before t = 0
    with pytest.raises(Refusal):
        B.check_schedule(B.schedule("switch", 0.25, geo, ts_dv=t_early))
    B.check_schedule(B.schedule("switch", 0.25, geo, ts_dv=-1.0))
    params, errors = VIZ["schema"].resolve("before", {**TINY, "lead": 0.0, "ts_dv": -6.0})
    assert not errors
    with pytest.raises(Refusal):
        MOD.Simulation.check_params(params)
    params, _ = VIZ["schema"].resolve("switch_family", {**TINY, "s1": 0.0})
    with pytest.raises(Refusal):
        MOD.Simulation.check_params(params)


@pytest.fixture(scope="module")
def quick_family():
    params, errors = VIZ["schema"].resolve("switch_family", {**TINY, "family": "quick"})
    assert not errors
    msgs = []
    sim = MOD.Simulation(params, 1, lambda m, b=None: msgs.append((m, b)))
    h, _ = sim.header()
    sim.after_header()
    frames = []
    for z in sim.axis_values():
        sim.advance(z)
        frames.append(sim.frame()[0])
    return sim, h, frames, msgs


def test_a_family_ends_at_one_time_with_every_check(quick_family):
    sim, h, frames, msgs = quick_family
    assert_checks_pass(msgs)
    fam = sim.fam
    ends = {r.name: r.t for r in fam.runs.values()}
    assert all(abs(t - fam.end["t_end"]) <= fam.runs[n].dt * (1 + 1e-9) for n, t in ends.items()), ends
    assert [f["meas"]["ts_dv"] for f in frames] == list(B.QUICK_SWITCHES_DV)
    res = sim.res
    assert abs(res["members"]["static"]["F"] - 1.0) < 1e-2
    # the switch's position: F falls through the passage; the line integral does the same within its departure
    F = [f["meas"]["F"] for f in frames]
    assert F[0] > F[1] > F[2] and 0.3 < F[1] < 0.7
    assert all(abs(f["meas"]["F"] - f["meas"]["F_li"]) < 0.05 for f in frames)
    fam_msg = [m for m, _ in msgs if m["type"] == "family"][0]
    assert fam_msg["F"] == [pytest.approx(x, abs=2e-6) for x in F]


def test_the_run_and_the_family_compute_the_same_switch(quick_family):
    """The world of one run in time (r12's bench with its reference runs) and the family's run switched at the
    passage are two ways through one computation: the same F and V/V0 (their common ends differ by a few steps)."""
    sim, _h, frames, _msgs = quick_family
    params, errors = VIZ["schema"].resolve("at_passage", {**TINY, "n_bohm": 100, "n_tracks": 10})
    assert not errors
    msgs = []
    run = MOD.Simulation(params, 1, lambda m, b=None: msgs.append(m))
    run.header()
    run.after_header()
    t = 0.0
    while not run.done:
        t += 20 * run.pair * run.tunit
        run.advance(t)
    res = [m for m in msgs if m.get("type") == "r01_result"][-1]
    assert_checks_pass(msgs)
    k = list(B.QUICK_SWITCHES_DV).index(0.0)
    assert res["F"] == pytest.approx(frames[k]["meas"]["F"], abs=1e-4)
    assert res["V_rel"] == pytest.approx(frames[k]["meas"]["V"], abs=1e-4)
    # W-10: the common end's leftover counts the companion, whose F is the error shown
    assert {"run", "comp", "none", "static", "none_c"} <= set(res["leftover"]) and max(res["leftover"].values()) < 1e-4
    # W-8: every run of it on the CPU, priced at the CPU's rate; an operator the backend put on a GPU is rebuilt on the
    # CPU (r12 calls the guard right after it has built the run's operator, before the companion and the packet)
    assert run.prop.device == run.comp.device == "cpu" and all(m.op.device == "cpu" for m in run.refs.values())
    V12 = MOD.V12
    pairs = run.t_end_est / run.pair
    r = (run.geo.h / run._companion_step()) ** 2
    want = pairs * (run.g.size * (2 + r + 2 + 2 + r) * V12.RATES["cpu"][0] + 100 * V12.RATES["cpu"][1])
    assert run.cost_estimate() == pytest.approx(want, rel=1e-12)

    class OnGpu:  # what r12's constructor holds when the backend chose a GPU (no GPU is needed for the test)
        device, drive = "gpu", run.prop.drive
    run.prop = OnGpu()
    run._cost_guard()
    assert run.prop.device == "cpu" and run.prop.drive is OnGpu.drive and run.prop.choice.reason == MOD.CPU_WHY


# --- real interferometers: closed forms -----------------------------------------------------------------------------
def test_real_interferometers_closed_forms():
    st = B.real_setup("biprism")
    assert st["v"] == pytest.approx(1.121e8, rel=1e-3) and st["half"] == pytest.approx(1.338e-13, rel=1e-3)
    # D-R01's r01_scales.txt: 600 eV at 1.452e7 m/s; Bach et al.'s published d = 272 nm (D-R01: arXiv v1's 280 nm)
    bach = B.real_setup("bach")
    assert bach["v"] == pytest.approx(1.452e7, rel=1e-3) and bach["half"] == pytest.approx(272e-9 / (2 * 1.452e7), rel=1e-3)
    c = B.real_curves("biprism", "coil")
    rise = c["rise"]
    # a ramp centred on the passage: the line integral gives 1/2 (symmetric)
    p = S.ramp(st["t_p"] - 0.5 * rise, rise, 0.0, 1.0)
    assert LI.shift_straight(p, st["t_p"], st["d"], st["v"], 1.0) == pytest.approx(0.5, abs=1e-9)
    # the curves (the paths from the source to the detector, the emission at 0): a switch complete before the emission
    # is a static flux, F = 1 exactly; one that starts after the detection does nothing, F = 0 exactly
    assert c["li"][0] == pytest.approx(1.0, abs=1e-12) and c["li"][-1] == pytest.approx(0.0, abs=1e-12)
    # the line integral follows the ramp's value at the passage (rise >> d/2v): F(delay) = 1 - clip((t_p - t0)/rise)
    t0 = c["delays"]
    ramp_at_tp = np.clip((st["t_p"] - t0) / rise, 0.0, 1.0)
    assert np.max(np.abs(c["li"] - ramp_at_tp)) < 1e-4
    # the literal readings: the flux at detection and at emission are the ramp's values then
    assert np.allclose(c["readings"]["detection"], np.clip((st["t_d"] - t0) / rise, 0, 1), atol=1e-12)
    assert np.allclose(c["readings"]["emission"], np.clip((0.0 - t0) / rise, 0, 1), atol=1e-12)


def _readings_closed(rise, t_d, t0):
    """The four literal readings of a linear ramp 0 → 1 over [t0, t0 + rise] (emission at 0, detection at t_d), in
    closed form (as the engine defines them: «no change» the static flux the particle starts in)."""
    def anti(t):  # the integral of the ramp from -inf to t
        if t <= t0:
            return 0.0
        if t <= t0 + rise:
            return (t - t0) ** 2 / (2 * rise)
        return rise / 2 + (t - t0 - rise)
    return {"no_change": 1.0 if t0 + rise <= 0 else 0.0, "emission": min(1.0, max(0.0, -t0 / rise)),
            "detection": min(1.0, max(0.0, (t_d - t0) / rise)), "flight_average": (anti(t_d) - anti(0.0)) / t_d}


@pytest.fixture(scope="module")
def real_combos():
    return MOD.real_combos()


def test_real_curves_against_the_closed_form_and_an_independent_search(real_combos):
    """W-1, W-5: every drawn curve equals the exact closed form by parts (``bench.li_closed``) at every drawn delay, the
    delays cover the flight and every corner of a reading, and the screen's largest differences of F (the frames'
    readouts) equal those of an independent search of the closed forms — uniform over the flight, dense about the
    emission, the passage and the detection, geometric in the Lorentzian's tail after each — to 2×10⁻³ (the search's
    own resolution). The point projection with the 3 ps switch: the line integral and «no change» / «emission» differ
    by the whole static shift (161 uniform delays had reported 2.5×10⁻⁴)."""
    sim = object.__new__(MOD.RealSimulation)  # its frames, without the scaled family beside them
    sim.combos = real_combos
    assert [sid for _r, sid, _sw, _c in real_combos][:2] == ["biprism", "point"]  # ordered by rise ÷ d/2v
    for k, (ratio, sid, sw, c) in enumerate(real_combos):
        st, rise = c["setup"], c["rise"]
        D = c["delays"]
        cl = np.array([B.li_closed(st, rise, t0) for t0 in D])
        assert np.max(np.abs(cl - c["li"])) < 1e-6, (sid, sw)
        assert D[0] < -rise and D[-1] > st["t_d"] and np.all(np.diff(D) > 0)
        assert c["li"][0] == pytest.approx(1.0, abs=1e-12) and c["li"][-1] == pytest.approx(0.0, abs=1e-12)
        for kink in (-rise, 0.0, st["t_p"], st["t_d"] - rise, st["t_d"]):
            assert np.any(D == kink), (sid, sw, kink)
        lo, hi = D[0], D[-1]
        parts = [np.linspace(lo, hi, 4001), np.array([-rise, -rise * (1 - 1e-9), 0.0])]
        for e in (0.0, st["t_p"], st["t_d"]):
            parts.append(np.linspace(e - rise - 50 * st["half"], e + 50 * st["half"], 3001))
            parts.append(e + np.geomspace(0.1 * st["half"], hi - lo, 300))
        g = np.unique(np.concatenate(parts))
        g = g[(g >= lo) & (g <= hi)]
        F = np.array([B.li_closed(st, rise, t0) for t0 in g])
        R = [_readings_closed(rise, st["t_d"], t0) for t0 in g]
        sim.k = k
        meas = sim.frame()[0]["meas"]
        for name in LI.READINGS:
            sup = float(np.max(np.abs(F - np.array([r[name] for r in R]))))
            assert c["gaps"][name] == pytest.approx(sup, abs=2e-3), (sid, sw, name, c["gaps"][name], sup)
            assert meas[f"gap_{name}"] == pytest.approx(c["gaps"][name], rel=1e-3)
        assert meas["lg_ratio"] == pytest.approx(math.log10(ratio), rel=1e-8)
    pt = [c for _r, sid, sw, c in real_combos if (sid, sw) == ("point", "pulse")][0]["gaps"]
    assert pt["no_change"] > 0.999 and pt["emission"] > 0.999 and pt["flight_average"] > 0.99


def test_real_segments_resolve_every_event(real_combos):
    """W-1: a window about each event (merged where the stretch between them would be shorter than a window), a
    compressed stretch only between two windows; the pulse rows keep the emission, the passage and the detection apart."""
    for _r, sid, sw, c in real_combos:
        segs, st = c["segments"], c["setup"]
        assert segs[0][2] == segs[-1][2] == "window" and all(a < b for a, b, *_ in segs)
        assert all(segs[i][1] == segs[i + 1][0] for i in range(len(segs) - 1))
        assert [k for _a, _b, k, _e in segs] == ["window", "stretch"] * (len(segs) // 2) + ["window"]
        events = [e for *_, ev in segs for e in ev]
        assert events == list(B.REAL_EVENTS)
        for (a, b, kind, ev) in segs:
            for name, t in zip(B.REAL_EVENTS, (0.0, st["t_p"], st["t_d"])):
                if name in ev:
                    assert a < t - c["rise"] and t < b
        if sw == "pulse":
            assert sum(1 for s in segs if s[2] == "window") == 3, sid


# --- with a built atlas ----------------------------------------------------------------------------------------------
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
    """The build's index and the keys this code expects (W-4: the files of those keys, not the last name in glob order;
    a key missing from the build fails the test, it does not skip)."""
    idx = json.loads((Path(ATLAS_DIR) / V / "index.json").read_text(encoding="utf-8"))
    plan = _sitelib().planned_world(V)
    want = _sitelib().expected(plan)
    have_r = {r["id"]: r for r in idx.get("recordings") or []}
    have_a = {a["id"]: a for a in idx.get("atlases") or []}
    stale = [rid for rid, key in want["recordings"].items() if (have_r.get(rid) or {}).get("key") != key] + \
        [aid for aid, key in want["atlases"].items() if (have_a.get(aid) or {}).get("key") != key]
    assert not stale, f"the build at {ATLAS_DIR} has no current file of {stale} (code {want['code_hash']})"
    return {"recordings": have_r, "atlases": have_a}


def _points(built, atlas_id):
    folder = Path(ATLAS_DIR) / V
    man_file = folder / built["atlases"][atlas_id]["file"]
    man = json.loads(man_file.read_text(encoding="utf-8"))
    return man, [(i, [protocol.peek_meta(m) for m in _read(man_file.parent / p[0])]) for i, p in enumerate(man["points"])
                 if p]


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R01_ATLAS=<recordings folder of a private build>")
@pytest.mark.parametrize("atlas_id", ["switch", "ramp", "real"])
def test_built_atlases_end_with_every_check(built, atlas_id):
    man, pts = _points(built, atlas_id)
    assert len(pts) == len(man["points"])
    for _i, msgs in pts:
        assert_checks_pass(msgs)
        assert [m for m in msgs if m.get("type") == "family"]


#: the README's numbers (the full build of 2026-12-15): «Switch time», σz = 5λ, Φ₁ = Φ₀/4 and Φ₀, at the passage
README_SWITCH = {("5", "0.25"): {"F": 0.4899, "V": 0.9265}, ("5", "1"): {"F": 0.5247, "V": 0.1423},
                 ("10", "0.25"): {"F": 0.4839, "V": 0.8703}, ("2.5", "0.25"): {"F": 0.4992, "V": 0.9647}}


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R01_ATLAS=<recordings folder of a private build>")
def test_built_switch_atlas_against_the_readme(built):
    man, pts = _points(built, "switch")
    vals = [c["values"] for c in man["controls"]]
    for (sz, s1), want in README_SWITCH.items():
        i = vals[0].index(sz) * len(vals[1]) + vals[1].index(s1)
        fam = [m for m in dict(pts)[i] if m.get("type") == "family"][0]
        k = list(B.SWITCHES_DV).index(0.0)
        assert fam["F"][k] == pytest.approx(want["F"], abs=2e-4), (sz, s1)
        assert fam["V"][k] == pytest.approx(want["V"], abs=2e-4), (sz, s1)


def _caption_args(rec):
    return [c["text"].get("a", {}) for c in rec["captions"]]


@pytest.mark.skipif(not ATLAS_DIR, reason="LFVIZ_R01_ATLAS=<recordings folder of a private build>")
@pytest.mark.parametrize("rid", ["quantum_switched", "after", "before"])
def test_built_recording_captions(built, rid):
    """Every number of a Watch caption is the recording's own result (rounded as the caption shows it)."""
    msgs = [protocol.peek_meta(m) for m in _read(Path(ATLAS_DIR) / V / built["recordings"][rid]["file"])]
    assert_checks_pass(msgs)
    res = [m for m in msgs if m.get("type") == "r01_result"]
    assert res, "the recording ends before its result"
    res = res[-1]
    spec = {r["id"]: r for r in VIZ["recordings"]}[rid]
    fs = res.get("F_static")
    got = {"f": res["F"], "v": res["V_rel"], "fl": res["F_li"], "vl": res["V_li"],
           "fs": None if fs is None else (fs + 0.5) % 1.0 - 0.5}  # a whole quantum: F ≡ 0 (mod 1)
    for args in _caption_args(spec):
        for k, v in args.items():
            if got.get(k) is not None:
                digits = 3 if rid != "quantum_switched" else 2
                assert round(got[k], digits) == pytest.approx(v, abs=0.6 * 10 ** -digits), (rid, k, got[k], v)
