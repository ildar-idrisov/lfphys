# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u46's screens (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §4.2, §7): every
point of every atlas builds with every check ✓ (or information) and gives a frame at every position of its axis; the
bench's computed values (``lab_reference``) and the engine's numbers against an independent computation (CODATA by
hand); the tagged electrons' bookkeeping (the histogram and the law, the mean of N > 10⁶ composed from the kept
electrons and the others, the consistency of a path) against the law it was drawn from over many seeds; every way of
the bench (part 1 on Explore's points, part 2 on its own) with its outcome on the atlas's own points (the same seeded
runs ``site/atlas.py`` packs) and, where stochastic, on seeds 2–4, read as Lab work reads (``lab.js reading``: the
division, the declared error or the run's σ), the formula columns by ``lfviz.expr`` and the fits by
``lfphys.tools.stats.linear_fit`` (the contract of ``fit.js``); the Watch story's captions against the recording.

``WAYS`` and ``HALL_WAYS`` hold each way's outcome as the seeded atlas gives it (the numbers W46 reports)."""

from __future__ import annotations

import itertools
import math

import numpy as np
import pytest
from lfviz import expr, headless, registry

from lfphys.theories.models import free_electrons as FE
from lfphys.tools.stats import linear_fit

V = "u46_electrons_in_wire"
VIZ = registry.load(V)
SCREENS = {s["id"]: s for s in VIZ["screens"]}
LAB = SCREENS["lab"]
STEPS = {s["id"]: s for s in LAB["steps"]}
INSTR = LAB["instruments"]
ATL = {a["id"]: a for a in registry.atlases_of(VIZ)}
MOD = __import__("u46_electrons_in_wire.viz", fromlist=["Simulation"])
WIRE = __import__("u46_electrons_in_wire.engine.wire", fromlist=["TaggedElectrons"])
E = 1.602176634e-19
N_A = 6.02214076e23
N_CU = 8890.0 * N_A / (63.546 * 1.00000000105e-3)     # NBS HB100 density, CIAAW A_r, M_u of CODATA 2022


def _key(c):
    return registry.control_key(c)


def run_point(atlas_id: str, values: dict, seed=None):
    """One atlas point as ``site/atlas.py`` runs it: (outcome, frames, messages)."""
    spec = ATL[atlas_id]
    params = {**spec["fixed"], **registry.expand_values(spec["controls"], values)}
    clock = {"axis": True} if spec.get("axis") else {"frame_dt": spec["frame_dt"]}
    msgs = []
    out = headless.run_spec(V, spec["preset"], params, spec["seed"] if seed is None else seed, clock, spec["stop"],
                            None, lambda m, b=None: msgs.append((m, b)), end_reason="atlas")
    return out, [m for m, _b in msgs if m["type"] == "frame"], msgs


@pytest.fixture(scope="module")
def atlas():
    """Every point of every atlas: {atlas id: {values tuple: (outcome, frames, messages)}}."""
    out = {}
    for aid, spec in ATL.items():
        keys = [_key(c) for c in spec["controls"]]
        pts = {}
        for combo in itertools.product(*[c["values"] for c in spec["controls"]]):
            pts[combo] = run_point(aid, dict(zip(keys, combo)))
        out[aid] = pts
    return out


# --- Lab work's readings, as lab.js makes them --------------------------------------------------------------------
def _decimals(d):
    s = repr(float(d))
    if "e-" in s:
        m, e = s.split("e-")
        return int(e) + (len(m.split(".")[1]) if "." in m and m.split(".")[1] != "0" else 0)
    return len(s.split(".")[1]) if "." in s and s.split(".")[1] != "0" else 0


def reading(iid, meas):
    """``lab.js reading``: division × round(value / division) with the declared error (half a division by default),
    or the run's σ for a readout with ``sigma``."""
    ins = INSTR[iid]
    v = meas.get(ins["reads"])
    if v is None:
        return None
    d = float(ins["division"])
    r = round(round(v / d) * d, min(15, _decimals(d)))
    if ins.get("sigma"):
        return (r, float(meas[ins["sigma"]]))
    return (r, float(ins.get("error", d / 2)))


def row(step_id, meas):
    """A table row: every column of the step (instruments, then formulas in order), {id: (v, σ) or None}."""
    out = {}
    for c in STEPS[step_id]["columns"]:
        if "from" in c:
            out[c["id"]] = reading(c["from"], meas)
        else:
            try:
                v, s, _t1, _t2 = expr.evaluate(c["expr"], {k: x for k, x in out.items() if x is not None})
                out[c["id"]] = (v, s)
            except expr.Undefined as e:
                out[c["id"]] = None
                out[c["id"] + "_why"] = str(e)
    return out


def frame_at(frames, t):
    return next(f for f in frames if abs(f["t"] - t) <= 1e-12 * max(1.0, abs(t)))


def drift_meas(atlas, current, area, tagged, t, seed=None):
    vals = {"current": current, "area_mm2": area, "tagged": tagged}
    if seed is None:
        frames = atlas["explore"][(current, area, tagged)][1]
    else:
        frames = run_point("explore", vals, seed)[1]
    return frame_at(frames, t)["meas"]


def fit(rows, xcol, ycol, model="line0"):
    xs = np.array([r[xcol][0] for r in rows]); sx = np.array([r[xcol][1] for r in rows])
    ys = np.array([r[ycol][0] for r in rows]); sy = np.array([r[ycol][1] for r in rows])
    return linear_fit(xs, ys, sx, sy, model)


# --- the registry and the grid --------------------------------------------------------------------------------------
def test_the_screens_are_the_registry_s_and_the_grid_is_the_design_s():
    assert registry.check(VIZ) == []
    ex = ATL["explore"]
    assert [len(c["values"]) for c in ex["controls"]] == [3, 3, 6]          # 54 points × 31 times (design: 216 × 1)
    assert ex["axis"]["measurable"] == "t_s"
    assert {1e-6, 1.0, 60.0, 3600.0} <= set(MOD.TIMES) and len(MOD.TIMES) == 31
    assert list(MOD.TIMES) == sorted(MOD.TIMES)
    hall = ATL["lab.hall"]
    assert [len(c["values"]) for c in hall["controls"]] == [5, 2]            # 10 points × 13 fields (design: 30)
    assert len(MOD.FIELDS) == 13 and MOD.FIELDS[0] == 0.0 and abs(MOD.FIELDS[-1] - 0.3) < 1e-12


def test_every_point_builds_with_its_checks_and_a_frame_at_every_position(atlas):
    for aid, pts in atlas.items():
        n_pos = len(MOD.TIMES) if aid == "explore" else len(MOD.FIELDS)
        for combo, (out, frames, _m) in pts.items():
            assert not out.errors, (aid, combo, out.errors)
            assert len(frames) == n_pos, (aid, combo, len(frames))
            bad = {k: v for k, v in out.checks.items() if v not in ("ok", "info")}
            assert not bad, (aid, combo, bad)
            for f in frames:                                               # every instrument of the steps reads
                for st in STEPS.values():
                    if (st.get("atlas") or f"lab.{st['id']}") != aid and not (aid == "explore" and st.get("atlas") == "explore"):
                        continue
                    for iid in st["instruments"]:
                        assert reading(iid, f["meas"]) is not None, (aid, combo, iid, f["t"])


# --- the engine's numbers and the bench's computed values ----------------------------------------------------------
def test_the_engine_s_copper_against_codata_by_hand_and_the_design_s_numbers():
    nums = FE.wire_numbers(WIRE.copper(20.0), 1.0, 1e-6)
    assert nums["n"] == pytest.approx(N_CU, rel=1e-12)
    assert nums["n"] == pytest.approx(8.425e28, rel=1e-4)
    assert abs(nums["v_d"]) * 1e3 == pytest.approx(0.0741, rel=1e-3)             # mm/s at 1 A in 1 mm²
    assert nums["v_F"] == pytest.approx(1.570e6, rel=1e-3)
    assert nums["tau"] == pytest.approx(2.443e-14, rel=1e-3)
    assert nums["mean_free_path"] == pytest.approx(38.4e-9, rel=2e-3)
    assert nums["D"] == pytest.approx(0.0201, rel=2e-3)
    hb = 1.054571817e-34
    me = 9.1093837139e-31
    assert nums["v_F"] == pytest.approx(hb * (3 * math.pi ** 2 * N_CU) ** (1 / 3) / me, rel=1e-9)
    assert nums["tau"] == pytest.approx(me / (N_CU * E * E * 1.7241379e-8), rel=1e-6)
    # the copper of the world is core.data's at 20 °C (and the IEC coefficient elsewhere)
    assert WIRE.copper(30.0).resistivity == pytest.approx(100 / 58 * 1e-8 * (1 + 0.00393 * 10), rel=1e-12)


def test_the_bench_s_computed_values():
    r = MOD.Simulation.lab_reference("drift", {}, {}, "inv_nq")
    assert r["value"] == pytest.approx(-1e12 / (N_CU * E), rel=1e-9) and r["value"] == pytest.approx(-74.08, rel=1e-3)
    r = MOD.Simulation.lab_reference("hall", {}, {}, "slope_measured")
    assert r["value"] == pytest.approx(-55.4, rel=1e-12)
    r = MOD.Simulation.lab_reference("hall", {}, {}, "slope_free")
    assert r["value"] == pytest.approx(-1e12 / (N_CU * E), rel=1e-9)
    with pytest.raises(ValueError):
        MOD.Simulation.lab_reference("hall", {}, {}, "nothing")


def test_phywe_s_coefficient_from_its_own_slope():
    """PHYWE's U_H against I at B = 0.25 T: slope 0.770·10⁻⁶ V/A, d = 18 µm → R_H = b·d/B = 5.544·10⁻¹¹ m³/C, the
    value it prints (−0.554·10⁻¹⁰); its U_H against B slope as printed (0.0384·10⁻⁶ m²/s at 10 A) gives b·d/I = 6.9·10⁻¹⁴,
    which cannot be its printed −0.576·10⁻¹⁰ (not used)."""
    assert 0.770e-6 * 18e-6 / 0.25 == pytest.approx(-WIRE.HALL_PHYWE["R_H"], rel=1e-3)
    assert 0.0384e-6 * 18e-6 / 10.0 == pytest.approx(6.9e-14, rel=1e-2)


# --- the tagged electrons' bookkeeping -----------------------------------------------------------------------------
def _nums():
    return FE.wire_numbers(WIRE.copper(20.0), 1.0, 1e-6)


def test_the_mean_of_many_composed_of_the_kept_and_the_others_has_its_law():
    """N = 10¹⁰ (10⁶ kept, the others' mean drawn from its law) over two steps, 400 seeds: (⟨x⟩ − v_d t)/√(var/N) is
    standard normal (mean within 4/√400, variance within 4·√(2/400))."""
    nums = _nums()
    z = []
    for s in range(400):
        tg = WIRE.TaggedElectrons(1e10, nums, np.random.default_rng([7, s]))
        tg.M = 2000                                   # fewer kept, the same composition (the test's speed)
        tg.kept = np.zeros(tg.M)
        tg.rest = tg.N - tg.M
        tg.step(0.5)
        tg.step(1.0)
        z.append((tg.mean - nums["v_d"] * 1.0) / tg.mean_sd)
    z = np.array(z)
    assert abs(z.mean()) < 4 / math.sqrt(400)
    assert abs(z.var(ddof=1) - 1.0) < 4 * math.sqrt(2 / 400)


def test_a_path_s_steps_add_up_to_the_law_at_its_time():
    """The kept electrons' displacement after 31 steps against the engine's exact variance at the last time: within
    the relative Σ τ/Δt of the composition and the sample's own error."""
    nums = _nums()
    tg = WIRE.TaggedElectrons(1e5, nums, np.random.default_rng(3))
    for t in MOD.TIMES:
        tg.step(t)
    exact = FE.displacement_moments(MOD.TIMES[-1], nums["tau"], nums["v_F"], nums["v_d"])["var_parallel"]
    assert tg.var == pytest.approx(exact, rel=1e-9)
    assert np.var(tg.kept) == pytest.approx(exact, rel=5 * math.sqrt(2 / 1e5))


def test_the_histogram_and_its_law_count_the_same_electrons(atlas):
    for combo in [(1.0, 1.0, "1e10"), (10.0, 0.5, "1"), (0.1, 2.5, "1e4")]:
        out, frames, msgs = atlas["explore"][combo]
        packs = [(m, b) for m, b in msgs if m["type"] == "frame"]
        for m, b in packs:
            kept = min(float(combo[2]), WIRE.KEEP)
            assert b["hist"].sum() + m["outside"] == pytest.approx(kept, abs=0.5)
            assert b["law"].sum() <= kept * (1 + 1e-6)
            assert b["law"].sum() >= kept * (1 - 1e-4)          # the window holds ±4.5σ: 7·10⁻⁶ outside
            assert ("ticks" in b) == (float(combo[2]) <= WIRE.TICKS_MAX)
        means = [m for m, _b in msgs if m["type"] == "mean"]
        assert [m["t"] for m in means] == list(MOD.TIMES)


# --- the ways of part 1 (design §4.2), on the built atlas and on seeds 2–4 -----------------------------------------
def n_of(atlas, current, area, tagged, t, seed=None):
    r = row("drift", drift_meas(atlas, current, area, tagged, t, seed))
    return r


SEEDS = [None, 2, 3, 4]


def test_way_1_many_electrons_for_a_second_give_n_within_a_few_per_cent(atlas):
    for s in SEEDS:
        m = drift_meas(atlas, 1.0, 1.0, "1e10", 1.0, s)
        assert m["x_mean_sd"] / abs(m["drift_mm"]) == pytest.approx(0.027, rel=0.01)   # σ 2.0 µm against 74 µm
        n, sn = row("drift", m)["n"]
        assert abs(n - 8.425) < 4 * sn and sn / n < 0.035, (s, n, sn)


def test_way_2_1e8_for_a_minute(atlas):
    for s in SEEDS:
        m = drift_meas(atlas, 1.0, 1.0, "1e8", 60.0, s)
        assert m["x_mean_sd"] / abs(m["drift_mm"]) == pytest.approx(0.035, rel=0.01)   # σ 155 µm against 4.45 mm
        n, sn = row("drift", m)["n"]
        assert abs(n - 8.425) < 4 * sn and sn / n < 0.045, (s, n, sn)


def test_way_3_1e6_for_a_second_the_drift_is_below_the_noise(atlas):
    for s in SEEDS:
        m = drift_meas(atlas, 1.0, 1.0, "1e6", 1.0, s)
        assert m["x_mean_sd"] == pytest.approx(0.2004, rel=1e-3)          # mm, against a drift of 74 µm
        assert m["ratio"] < 0.4
        r = row("drift", m)
        assert r["n"] is None or r["n"][1] > 0.3 * abs(r["n"][0])         # n's own error ≥ 30 %: anything follows


def test_way_4_one_electron(atlas):
    signs = set()
    for s in SEEDS + [5, 6, 7, 8]:
        m = drift_meas(atlas, 1.0, 1.0, "1", 1.0, s)
        assert m["x_mean_sd"] == pytest.approx(200.4, rel=1e-3)           # mm: ±0.2 m
        assert abs(m["x_mean"]) < 5 * m["x_mean_sd"]
        signs.add(m["x_mean"] > 0)
    assert signs == {True, False}                                          # of either sign


def test_way_5_the_diameter_for_the_radius_and_way_6_the_fermi_speed_for_the_drift(atlas):
    for s in SEEDS:
        r = n_of(atlas, 1.0, 1.0, "1e10", 1.0, s)
        assert r["nr"][0] / r["n"][0] == pytest.approx(0.25, rel=1e-12)
        ratio = r["n"][0] / r["nF"][0]
        assert ratio == pytest.approx(1.570e6 / 7.408e-5, rel=0.1)          # v_F/|v_d|: n 2.1·10¹⁰ times too small
        assert 1.8e10 < ratio < 2.5e10


def test_way_7_the_fit_over_long_times_is_limited_by_the_micrometer(atlas):
    """10¹⁰ electrons at 1 h, all nine wires and currents, ⟨x⟩ against I·t/A through the origin: n to the micrometer's
    rounding of the diameter (0.80, 1.13 and 1.78 mm), its error from the declared ±0.005 mm."""
    for s in SEEDS:
        rows = [row("drift", drift_meas(atlas, i, a, "1e10", 3600.0, s)) for i in (0.1, 1.0, 10.0)
                for a in (0.5, 1.0, 2.5)]
        f = fit(rows, "qA", "x")
        slope, ss = f["params"][-1], f["sigma_unscaled"][-1]
        n = -1.0 / (0.001602176634 * slope)
        sn = n * ss / abs(slope)
        assert abs(n - 8.425) < 3 * sn and sn / n < 0.01, (s, n, sn)


def test_way_8_a_microsecond_is_noise_even_with_1e10(atlas):
    for s in SEEDS:
        m = drift_meas(atlas, 1.0, 1.0, "1e10", 1e-6, s)
        assert m["ratio"] < 0.05 and m["x_mean_sd"] == pytest.approx(2.004e-6, rel=1e-3)


# --- the ways of part 2 (deterministic: the same on every seed) ---------------------------------------------------
def hall_rows(atlas, coef, seed=None):
    rows = []
    for i in (1.0, 2.5, 5.0, 7.5, 10.0):
        frames = atlas["lab.hall"][(i, coef)][1] if seed is None else run_point("lab.hall", {"current": i, "coef": coef}, seed)[1]
        for f in frames:
            rows.append((i, f["t"], row("hall", f["meas"])))
    return rows


def test_hall_way_1_the_measured_coefficient_n_is_1_34_times_the_atoms(atlas):
    for s in [None, 2]:
        rows = [r for _i, _b, r in hall_rows(atlas, "measured", s)]
        f = fit(rows, "X", "U")
        slope = f["params"][-1]
        n = -1.0 / (0.001602176634 * slope)
        assert slope == pytest.approx(-55.4, rel=2e-3)
        assert n == pytest.approx(11.27, rel=2e-3) and n / 8.425 == pytest.approx(1.337, rel=3e-3)


def test_hall_way_2_one_reading_at_phywe_s_set_up(atlas):
    r = next(r for i, b, r in hall_rows(atlas, "measured") if i == 10.0 and abs(b - 0.25) < 1e-9)
    assert r["U"][0] == pytest.approx(-7.69, abs=0.006)                   # µV: R_H·I·B/d
    assert r["n"][0] == pytest.approx(11.27, rel=2e-3) and r["n"][1] / r["n"][0] < 0.005


def test_hall_way_3_the_free_electron_coefficient_gives_back_its_own_n(atlas):
    rows = [r for _i, _b, r in hall_rows(atlas, "free")]
    f = fit(rows, "X", "U")
    n = -1.0 / (0.001602176634 * f["params"][-1])
    assert n == pytest.approx(8.425, rel=2e-3)


def test_hall_way_4_the_weakest_signal_and_way_5_no_field(atlas):
    rows = hall_rows(atlas, "measured")
    r = next(r for i, b, r in rows if i == 1.0 and abs(b - 0.025) < 1e-9)
    assert r["U"][0] == pytest.approx(-0.077, abs=0.0015)
    rel = r["n"][1] / r["n"][0]
    assert 0.015 < rel < 0.04                                             # the teslameter's half division is 2 % of B
    r0 = next(r for i, b, r in rows if i == 10.0 and b == 0.0)
    assert r0["U"][0] == 0.0 and r0["n"] is None and "division_by_zero" in r0["n_why"]


# --- Watch: the captions' numbers against the recording -------------------------------------------------------------
@pytest.fixture(scope="module")
def story():
    rec = next(r for r in VIZ["recordings"] if r["id"] == "story")
    msgs = []
    headless.run_spec(V, rec["preset"], {}, rec["seed"], {"fps": rec["fps"], "speed": rec.get("speed")},
                      {"seconds": rec["seconds"]}, rec.get("script") or [], lambda m, b=None: msgs.append((m, b)),
                      captions=rec.get("captions") or [])
    return msgs


def test_the_story_s_captions_against_the_recording(story):
    frames = [m for m, _b in story if m["type"] == "frame" and "x_mean" in m.get("meas", {})]
    caps = [m for m, _b in story if m["type"] == "caption"]
    assert len(caps) == 5

    def at(t):
        return min(frames, key=lambda f: abs(math.log(f["t"] / t)))["meas"]
    m = at(1e-6)                                    # «about 0.2 mm», «74 pm»
    assert m["spread_mm"] == pytest.approx(0.2, rel=0.02) and abs(m["drift_mm"]) * 1e9 == pytest.approx(74, rel=0.02)
    m = at(1.0)                                     # «74 µm», «0.2 m», «only 20 µm»
    assert abs(m["drift_mm"]) * 1e3 == pytest.approx(74, rel=0.02) and m["spread_mm"] == pytest.approx(200, rel=0.02)
    assert m["x_mean_sd"] * 1e3 == pytest.approx(20, rel=0.02) and m["ratio"] > 3
    last = frames[-1]
    assert last["t"] == pytest.approx(1200.0, rel=1e-3)                    # «twenty minutes»
    assert abs(last["meas"]["drift_mm"]) == pytest.approx(89, rel=0.01)
    assert last["meas"]["x_mean_sd"] == pytest.approx(0.70, rel=0.02)
    assert last["meas"]["spread_mm"] / 1e3 == pytest.approx(7.0, rel=0.02)
    nums = _nums()
    assert nums["v_F"] / 1e3 == pytest.approx(1570, rel=1e-3) and nums["tau"] * 1e15 == pytest.approx(24, rel=0.03)
