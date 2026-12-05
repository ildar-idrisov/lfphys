# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u45's screens (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §4.1, §7):
the registry's checks; the bench's parts against their data sheets (the synchronous rectifier's diode and C_oss, the
output choke's DC-bias curve, the driver's edges); the waveforms the bench drives with; Lab part 1's four set-ups
against the module's printed values (computed here: each point takes seconds); and, on the built atlases and the
Watch recording (the private build named by ``U45_RECORDINGS``, the folder ``site/record.py --out`` wrote), every
point's checks and every way of the bench with its outcome as ``WAYS`` states it (the PSFB's and the inverter's points
take minutes each, so they are read from the atlas the build computed with this code, never recomputed here)."""

from __future__ import annotations

import gzip
import json
import math
import os
from pathlib import Path

import numpy as np
import pytest
from lfviz import headless, registry

from lfphys.theories.models import circuit_devices as CD

V = "u45_power_electronics"
VIZ = registry.load(V)
SCREENS = {s["id"]: s for s in VIZ["screens"]}
ATL = {a["id"]: a for a in registry.atlases_of(VIZ)}
P = __import__("u45_power_electronics.engine.parts", fromlist=["SR"])
X = __import__("u45_power_electronics.engine.xfmr", fromlist=["Bench"])
F = __import__("u45_power_electronics.engine.psfb", fromlist=["Bench"])
MOD = __import__("u45_power_electronics.viz", fromlist=["Simulation"])
REC = os.environ.get("U45_RECORDINGS")


def test_the_registry_takes_the_world_and_its_atlases_are_the_designs_less_what_is_stated():
    assert registry.check_screens(VIZ) == []
    n = {a: int(np.prod([len(c["values"]) for c in s["controls"]])) for a, s in ATL.items()}
    assert n == {"transformer": 72, "inverter": 8, "soft": 21, "lab.inductances": 4}


# --- the parts against their data -----------------------------------------------------------------------------------
def test_the_synchronous_rectifiers_body_diode_meets_its_data_sheet():
    """BSC026N08NS5: «VSD … 0.85 V VGS=0V,IF=50A,Tj=25°C»; the fit to Diagram 12 (one device) within 1 %."""
    d = CD.Diode(CD.DiodeModel(IS=P.BSC026_DIODE["IS"], N=P.BSC026_DIODE["N"], RS=P.BSC026_DIODE["RS"],
                               TNOM=298.15), 298.15)
    assert d.forward_voltage(50.0) == pytest.approx(0.85, rel=0.01)
    # four in parallel carry four times the current at the same voltage
    d4 = CD.Diode(CD.DiodeModel(IS=4 * P.BSC026_DIODE["IS"], N=P.BSC026_DIODE["N"], RS=P.BSC026_DIODE["RS"] / 4,
                                TNOM=298.15), 298.15)
    assert d4.forward_voltage(200.0) == pytest.approx(d.forward_voltage(50.0), rel=1e-9)


def test_the_synchronous_rectifiers_output_charge_meets_its_data_sheet():
    """«Qoss 88 nC VDD=40V», «Coss 840 pF VGS=0V,VDS=40V»: the digitised Diagram 11 within 1 %."""
    c = CD.PiecewiseExpCapacitance([v for v, _ in P.BSC026_COSS], [x * 1e-12 for _, x in P.BSC026_COSS])
    assert c.charge(40.0) == pytest.approx(P.BSC026["Qoss_40"], rel=0.01)
    assert c.C(40.0) == pytest.approx(P.BSC026["Coss_40"], rel=0.01)


def test_the_output_choke_by_its_cores_dc_bias_curve():
    """6 turns on the 58930A2: 36 × 157 nH at no load (AN201709 Fig. 22: «Inductance (no load): 5.65 µH»); the
    printed 80 % at 34.2 A·T/cm and 50 % at 66.0 A·T/cm (Le 63.5 mm) within 5 % of the drawn curve; at full load
    3.09 µH, a third more than AN201709's «Inductance (full load): 2.05 µH» (the finding); F(Φ) inverts Φ(F) (the
    flux for a current, ``flux_of_current``, interpolates the table linearly: it serves only the steady state's first
    guess, so the round trip holds to 10⁻⁴)."""
    core = P.PowderCore()
    assert core.inductance(0.0) == pytest.approx(5.65e-6, rel=0.002)
    le_cm = P.CHOKE["le"] * 100
    assert core.inductance(34.2 * le_cm / 6) / core.inductance(0.0) == pytest.approx(0.80, abs=0.04)
    assert core.inductance(66.0 * le_cm / 6) / core.inductance(0.0) == pytest.approx(0.50, abs=0.05)
    assert core.inductance(67.0) == pytest.approx(3.09e-6, rel=0.01)
    assert core.inductance(67.0) / P.CHOKE["an_full_load"] - 1 > 0.3
    for i in (0.5, 10.0, 67.0, 85.0, -40.0):
        F_, dF = core.mmf(core.flux_of_current(i))
        assert F_ == pytest.approx(6 * i, rel=1e-4)
        assert 1.0 / dF == pytest.approx(core.inductance(i) / 36, rel=0.02)
    # a diverged Newton iterate (NaN) gives NaN, which the solver reads as no convergence, not an IndexError (EX3 step I;
    # the engine's E5 fix for PiecewiseExpCapacitance)
    assert all(math.isnan(x) for x in core.mmf(math.nan)) and all(math.isnan(x) for x in core._F(math.inf))


def test_the_waveforms_jumps_and_ramps_land_where_they_are_declared():
    lv = P.Levels(1e-5, [(0.0, 400.0), (5e-6, -400.0)])
    t = 0.0
    for k in range(400):
        nb = lv.next_break(t)
        assert nb > t
        assert lv.value(nb, left=True) != lv.value(nb)
        t = nb
    r = P.Ramps(1e-5, [(1e-6, 12.0), (4e-6, 0.0)])
    assert r.value(1e-6) == 0.0 and r.value(1e-6 + P.DRIVER["t_rise"] / 0.8 + 1e-12) == 12.0
    assert r.value(1e-6 + P.DRIVER["t_rise"] / 0.4) == 12.0
    assert r.value(1e-6 + P.DRIVER["t_rise"] / 1.6) == pytest.approx(6.0)
    assert r.corners(0.0, 1e-5) == pytest.approx([1e-6, 1e-6 + P.DRIVER["t_rise"] / 0.8, 4e-6,
                                                 4e-6 + P.DRIVER["t_fall"] / 0.8])


def test_the_gate_path_is_22_ohm_on_and_2_ohm_off():
    g = P.GatePath("RG", "x", "g", 22.0, 2.2)
    i_on, _ = g._i(5.0)
    i_off, _ = g._i(-5.0)
    assert i_on == pytest.approx(5.0 / 22.0, rel=1e-5)
    assert i_off == pytest.approx(-5.0 / 22.0 - 5.0 / 2.2, rel=1e-5)


def test_the_inverters_gate_time_constants_from_the_sheet_and_the_schematic():
    INV = __import__("u45_power_electronics.engine.inverter", fromlist=["Bench"])
    m = CD.DEVICES["ipa60r280cfd7"]["make"](25.0)
    ton, toff = INV.gate_taus(m)
    assert ton == pytest.approx((2.7 + 22.0 + 11.0) * 807e-12)
    assert toff == pytest.approx((2.7 + 1.0 / (1 / 22.0 + 1 / 2.2) + 11.0) * 807e-12)


# --- Lab part 1, computed here ----------------------------------------------------------------------------------------
def run_point(atlas_id: str, values: dict):
    spec = ATL[atlas_id]
    params = {**spec["fixed"], **registry.expand_values(spec["controls"], values)}
    msgs = []
    out = headless.run_spec(V, spec["preset"], params, spec["seed"], {"axis": True}, spec["stop"], None,
                            lambda m, b=None: msgs.append((m, b)), end_reason="atlas")
    return out, [m for m, _b in msgs if m["type"] == "frame"], msgs


def _L_uH(meas):
    """Lab part 1's formula columns as the step writes them (lfviz.expr's grammar): L = Z·sin φ/(2πf), µH."""
    z = meas["v_w"] / (meas["v_s"] / 10.0)
    return z * math.sin(math.radians(0.036 * meas["delay"])) / (2 * math.pi * 0.1)


@pytest.fixture(scope="module")
def lcr():
    out = {}
    for side in ("primary", "secondary"):
        for other in ("open", "short"):
            o, fr, _ = run_point("lab.inductances", {"side_c": side, "other_c": other})
            assert not o.failed_at and not o.errors and all(v == "ok" for v in o.checks.values()), o
            out[(side, other)] = fr[-1]["meas"]
    return out


#: Lab part 1's ways and their outcomes on these points (W45's numbers; the module's printed values beside them)
LCR_WAYS = {
    ("primary", "open"): (2100.0, 0.01),       # µH: L_m + L_lk = 2.1 mH (the magnetising inductance as printed)
    ("primary", "short"): (4.3, 0.05),         # µH: the leakage, 4.3 µH (the secondary's DCR reflected adds R, not L)
    ("secondary", "open"): (2100.0 / 121, 0.02),   # µH: the whole secondary, 2 turns of 22: L_m/11² (not the leakage)
}


def test_lab_part_1_ways(lcr):
    for key, (want, rel) in LCR_WAYS.items():
        assert _L_uH(lcr[key]) == pytest.approx(want, rel=rel), key
    # from the secondary with the primary shorted: 0.04 µH (4.3 µH / 11²) is 0.5 mV across the winding, below the
    # scope's resolution; the reading is noise, not the leakage
    assert abs(_L_uH(lcr[("secondary", "short")])) < 0.5
    # the ohmmeter at DC reads the DCR (280 mΩ at most) on its 0.1 Ω resolution: «0.3»
    assert lcr[("primary", "open")]["r_ohm"] == pytest.approx(0.3)


# --- the built atlases (U45_RECORDINGS) -------------------------------------------------------------------------------
def _atlas(atlas_id):
    """The built atlas: (its manifest, {grid values: the point's messages}) from the private build ``U45_RECORDINGS``;
    a refused point maps to None."""
    root = Path(REC) / V
    index = json.loads((root / "index.json").read_text())
    entry = next(e for e in index["atlases"] if e["id"] == atlas_id)
    folder = root / "atlas" / atlas_id
    man = json.loads((folder / Path(entry["file"]).name).read_text())
    pool = headless.read_pool_file((folder / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    grid = [c["values"] for c in man["controls"]]
    import itertools
    pts = {}
    for k, combo in enumerate(itertools.product(*grid)):
        p = man["points"][k]
        pts[combo] = None if not p or not p[0] else headless.read_stream((folder / p[0]).read_bytes(), pool=pool)
    return man, pts


def _frames(msgs):
    return [m for m, _b in msgs if m["type"] == "frame"]


def _checks(msgs):
    return [m for m, _b in msgs if m["type"] == "check"]


needs_build = pytest.mark.skipif(not REC, reason="U45_RECORDINGS (a private build of this world) is not set")


@needs_build
@pytest.mark.parametrize("atlas_id", ["transformer", "inverter", "soft", "lab.inductances"])
def test_every_built_point_has_every_check_passed_and_every_position(atlas_id):
    man, pts = _atlas(atlas_id)
    n_pos = {"soft": 5, "lab.inductances": 9}.get(atlas_id, 37)
    built = 0
    for combo, msgs in pts.items():
        if msgs is None:
            continue
        built += 1
        fr = _frames(msgs)
        assert len(fr) == n_pos, (combo, len(fr))
        bad = [c for c in _checks(msgs) if c.get("ok") is False or (c.get("ok") is None and not c.get("info")
               and c.get("rel") is not None and c.get("tol") is not None and abs(c["rel"]) > c["tol"])]
        assert not bad, (combo, bad[:2])
    assert built >= {"transformer": 40, "inverter": 8, "soft": 20, "lab.inductances": 4}[atlas_id]


def _meas_at(msgs, key, z):
    """A measurable of the frame at position z (the axis's own value)."""
    for m in _frames(msgs):
        if abs(float(m["t"]) - z) < 1e-9 * max(1.0, abs(z)):
            return m["meas"].get(key)
    raise KeyError(z)


@pytest.fixture(scope="module")
def soft():
    return _atlas("soft")[1] if REC else None


@pytest.fixture(scope="module")
def inverter():
    return _atlas("inverter")[1] if REC else None


@pytest.fixture(scope="module")
def transformer():
    return _atlas("transformer")[1] if REC else None


SOFT = (0.01 * 400.0)     # V: a turn-on at most 1 % of the bus above zero is soft (the world's own VZVS)


def _vds(soft, load, bridge, leg, dead):
    return _meas_at(soft[(load, bridge)], "vds_lead" if leg == "lead" else "vds_lag", dead)


def _threshold(soft, bridge, leg, dead):
    """The lowest load of the grid from which every larger load turns on softly (None: none)."""
    loads = [10, 24, 40, 58, 75, 89, 100]
    ok = [abs(_vds(soft, L, bridge, leg, dead)) <= SOFT for L in loads]
    for k in range(len(loads)):
        if all(ok[k:]):
            return loads[k]
    return None


@needs_build
def test_way_2_1_the_board_as_built_at_200_ns_against_an201709(soft):
    """Right way: CFD7 with 21 µH at 200 ns. The lagging leg turns on softly from WAYS['lag_200'] % (AN201709:
    «around 24% of full load»); the leading leg from WAYS['lead_200'] % ([finding]: AN201709 measured «around 89%»)."""
    assert _threshold(soft, "cfd7_lr", "lag", 200.0) == WAYS["lag_200"]
    assert _threshold(soft, "cfd7_lr", "lead", 200.0) == WAYS["lead_200"]


@needs_build
def test_way_2_1b_other_dead_times_and_the_p7(soft):
    """The rows of README's table read off the axis: CFD7 at 300 ns (the leading leg only from WAYS['lead_300'] %),
    the P7 at 200 ns (WAYS['p7_200'])."""
    assert _threshold(soft, "cfd7_lr", "lead", 300.0) == WAYS["lead_300"]
    assert (_threshold(soft, "p7_lr", "lead", 200.0), _threshold(soft, "p7_lr", "lag", 200.0)) == WAYS["p7_200"]


@needs_build
def test_way_2_2_a_dead_time_too_short_switches_hard_at_every_load(soft):
    for L in (10, 24, 40, 58, 75, 89, 100):
        assert _vds(soft, L, "cfd7_lr", "lead", 50.0) > 300.0
        assert _vds(soft, L, "cfd7_lr", "lag", 50.0) > WAYS["lag_50_min"]


@needs_build
def test_way_2_3_a_dead_time_too_long_lets_the_leading_leg_swing_back(soft):
    """At 400 ns the leading leg's resonance has passed its valley: B turns on near the bus again at the loads where
    200 ns was soft, after its body diode conducted (a charge it must then recover)."""
    for L in WAYS["swing_back_loads"]:
        assert _vds(soft, L, "cfd7_lr", "lead", 400.0) > 300.0
        assert abs(_vds(soft, L, "cfd7_lr", "lead", 200.0)) <= SOFT
    assert _meas_at(soft[(89, "cfd7_lr")], "qrr_lead", 400.0) > 10.0


@needs_build
def test_way_2_4_without_the_resonant_inductor_the_leading_leg_never_switches_softly(soft):
    """The leakage alone (4.3 µH): the leading leg turns on above WAYS['none_lead_min'] V at every load and dead time
    (below full load it stays above 377 V; the full-load point gives 14.7 V at 100 ns, the valley of its swing: W45's
    build 4 and the engine after step I-E; W45's final build refused it when the transient failed in a transition
    window, fixed in the engine by step I-E, so a refusal is no longer expected)."""
    refused = [L for L in (10, 24, 40, 58, 75, 89, 100) if soft[(L, "cfd7_none")] is None]
    assert refused == WAYS["none_refused"], refused   # none since step I-E's engine fix (W45's final build: [100])
    for L in (10, 24, 40, 58, 75, 89, 100):
        if L in refused:
            continue
        for d in (50.0, 100.0, 200.0, 300.0, 400.0):
            assert _vds(soft, L, "cfd7_none", "lead", d) > WAYS["none_lead_min"]
            if L < 100:
                assert _vds(soft, L, "cfd7_none", "lead", d) > 300.0


@needs_build
def test_way_2_5_the_energy_estimates_beside_the_bench(soft):
    """The drawer's estimates: Q_oss·V for two CFD7 (39.8 µJ) gives 1.78 A in the primary, 39 A at the output (58 %);
    2·E_oss (a linear C_oss) 0.56 A, 12.4 A (19 %): the design's numbers, beside the bench's thresholds."""
    for msgs in [soft[(100, "cfd7_lr")]]:
        c = next(m for m in _checks(msgs) if m["id"] == "zvs_energy")
        assert c["value"] == pytest.approx(1.774, rel=0.01)


@needs_build
def test_way_2_6_a_1x_probe_misreads_the_turn_on_loss(soft):
    """Where B turns on hard (50 ns), ∫v·i with V_DS through a 1X probe (6 MHz) differs from the 10X (60 MHz) by more
    than WAYS['probe_ratio'] at every load."""
    for L in (10, 40, 100):
        e1 = _meas_at(soft[(L, "cfd7_lr")], "e_lead_1x", 50.0)
        e10 = _meas_at(soft[(L, "cfd7_lr")], "e_lead_10x", 50.0)
        assert e1 / e10 > WAYS["probe_ratio"]


@needs_build
def test_way_3_dead_time_and_the_fundamental(inverter):
    """The fundamental against the dead time: the line's slope against −(8/π)·V·f_sw·|H| (closed form) within
    WAYS['slope_rel'], for both modulations; at zero dead time no current through both switches of a leg above
    WAYS['through_max'] A (this gate network turns off faster than it turns on: no shoot-through)."""
    ref = MOD.Simulation.lab_reference("deadtime", {}, {}, "slope")["value"]
    for mod in ("bipolar", "unipolar"):
        xs = np.array([0.0, 0.1, 0.3, 1.0])
        ys = np.array([_meas_at(inverter[(mod, d * 1000.0)], "v1_amp", 0.0) for d in xs])
        k = np.polyfit(xs, ys, 1)[0]
        assert k == pytest.approx(ref, rel=WAYS["slope_rel"]), (mod, k, ref)
        assert _meas_at(inverter[(mod, 0.0)], "i_through", 0.0) < WAYS["through_max"]


@needs_build
def test_transformer_ways(transformer):
    """The module on the bridge's square below 100 kHz and the ETD 39 there are refused with their volt-seconds; the
    ETD 39 at 100 kHz holds B̂ ≈ 180 mT (Faraday: 400 V·5 µs/(2·44·125 mm²) = 182 mT) with a core loss of a few watts;
    the generator's 50 Ω keeps even 10 V at 50 Hz far from saturation."""
    for f in ("50hz", "1khz", "10khz"):
        for sec in ("open", "r1", "short"):
            assert transformer[("module", f, "square", sec)] is None
            assert transformer[("etd39", f, "square", sec)] is None
    b = _meas_at(transformer[("etd39", "100khz", "square", "open")], "b_peak", 0.0)
    assert b == pytest.approx(400 * 5e-6 / (2 * 44 * 125e-6) * 1e3, rel=0.02)
    assert 1.0 < _meas_at(transformer[("etd39", "100khz", "square", "open")], "p_core", 0.0) < 20.0
    assert _meas_at(transformer[("etd39", "50hz", "sine10", "open")], "b_peak", 0.0) < 491.0
    # the module's secondary shorted on the square: only the leakage limits the current (kilowatts in the windings)
    assert _meas_at(transformer[("module", "100khz", "square", "short")], "p_cu", 0.0) > 1000.0


#: the ways' outcomes on the built atlas (W45's build; README «The ways of the bench»)
WAYS = {"lag_200": 24, "lead_200": 58, "lag_50_min": 50.0, "swing_back_loads": (58, 89), "probe_ratio": 1.5,
        "none_lead_min": 10.0, "none_refused": [], "lead_300": 89, "p7_200": (58, 40),
        "slope_rel": 0.15, "through_max": 1.0}
