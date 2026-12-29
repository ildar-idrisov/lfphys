# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u45's screens (EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §4.1, §7):
the registry's checks; the bench's parts against their data sheets (the synchronous rectifier's diode and C_oss, the
output choke's DC-bias curve, the driver's edges); the waveforms the bench drives with; Lab part 1's four set-ups
against the module's printed values (computed here: each point takes seconds); and, on the built atlases and the
Watch recording (the build named by ``U45_RECORDINGS``: the folder ``site/record.py --out`` wrote, or CI's ``rec/``,
whose build job runs every test with «built» in its name on it), every point's checks and every way of the bench with
its outcome as ``WAYS`` states it (the PSFB's and the inverter's points take minutes each, so they are read from the
atlas the build computed with this code, never recomputed here)."""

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


def test_the_clamp_diodes_meet_their_data_sheet():
    """STTH3R06U (AN201709's D2, D3; ST DS3697 Rev 4): the fit against the digitised Figure 2 (25 °C maximum) within
    0.13 V over 0.1–10 A and Table 3's «1.7» V at 3 A within 0.07 V; Figure 11's junction capacitance within 7 % below
    10 V and 1.5 % from 10 to 600 V; the reverse current at most the printed 3 µA; the recovery charge at Figure 6's test point
    × Figure 8's 25 °C ratio (review 2026-12-06 U1)."""
    d = P.clamp_diode()
    s = P.STTH3R06
    for v, i in P.STTH3R06_VF25:
        if i <= 10.5:
            assert d.forward_voltage(i) == pytest.approx(v, abs=0.13)
    assert d.forward_voltage(3.0) == pytest.approx(s["Vf_3A_max"], abs=0.07)
    m = d.model
    for v, c in P.STTH3R06_CJ:
        cj = m.CJO / (1 + v / m.VJ) ** m.M
        assert cj == pytest.approx(c * 1e-12, rel=0.07 if v < 10 else 0.015), v
    assert m.IS <= s["IR_25"]
    q = d.recovery(s["Qrr_IF"], s["Qrr_didt"])["Qrr"]
    assert q == pytest.approx(s["Qrr_125"] * s["Qrr_ratio_25"], rel=0.01)


def test_the_converter_is_wired_as_an201709_fig84():
    """The primary from the leading leg's midpoint a to the clamp node r, the resonant inductor from r to the lagging
    leg's midpoint c, D2 from r to the bus and D3 from ground to r; without the resonant inductor r is c (review
    2026-12-06 U1: the bench of 7eaa6d6 had no clamps and the inductor merged into the leakage)."""
    b = F.Bench(F.Setup(0.4, 200e-9), 3.5e-6)
    el = {e.name: e for e in b.c.elements}
    assert {"LR", "D2", "D3"} <= set(el)
    assert el["TX"].nodes[:2] == ("a", "r") and el["LR"].nodes == ("r", "c")
    assert el["D2"].nodes == ("r", "bus") and el["D3"].nodes == ("0", "r")
    assert el["LR"].L == pytest.approx(21e-6)
    assert b.tx.Ls[0] == pytest.approx(4.3e-6)          # the leakage alone: L_r is its own element, with its own node
    assert b.clamp_node == "r"
    b0 = F.Bench(F.Setup(0.4, 200e-9, "cfd7", False), 3.5e-6)
    assert "LR" not in {e.name for e in b0.c.elements} and b0.clamp_node == "c"
    nl = MOD.psfb_netlist(True)
    assert nl["TX"][:2] == ["a", "r"] and nl["LR"] == ["r", "c"] and nl["D2"] == ["r", "bus"] and nl["D3"] == ["0", "r"]
    nl0 = MOD.psfb_netlist(False)
    assert "LR" not in nl0 and nl0["TX"][:2] == ["a", "c"] and nl0["D2"] == ["c", "bus"]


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


def test_a_dead_time_of_0_shoots_through_at_the_device_level():
    """Lab part 3's commutation at the device level (the engine's MOSFET with its gate charge and Miller plateau behind
    AN201709's gate network; review 2026-12-06 U4): at a dead time of 0 both channels of the leg conduct at once (the
    reviewer's leg at +6 A: 17.3 A and 133 nC here), at 100 ns none; the switch level, whose gate is an RC with no Miller
    plateau, showed 0.024 A [error in earlier]. Some 10 s each."""
    INV = __import__("u45_power_electronics.engine.inverter", fromlist=["device_commutation"])
    r0 = INV.device_commutation(0.0, 6.0)
    assert r0["i_through"] > 10.0 and r0["q_through"] > 50e-9
    assert r0["e_through"] == pytest.approx(400.0 * r0["q_through"], rel=0.05)
    assert r0["tellegen"] < 1e-4
    r1 = INV.device_commutation(100e-9, 6.0)
    assert r1["i_through"] < 1e-3


#: the inverter by a second solver with the same device laws, SDIRK4: (modulation, dead time ns): V₁ (V), the THD to the
#: 40th harmonic (%); m_a 0.9. Computed at rtol 10⁻⁸ by a transcription into C (not kept) of ``lfphys/sources/
#: explore_u45_inverter_2026-12-28/inverter_reference.py``; the script itself at 10⁻⁶ (its .txt) gives V₁ within 1 mV
#: and the THD within 0.2 %
INVERTER_REF = {("bipolar", 0.0): (358.20746, 0.012106), ("bipolar", 100.0): (357.24016, 0.100930),
                ("bipolar", 300.0): (355.26847, 0.296836), ("bipolar", 1000.0): (348.44990, 1.025858),
                ("unipolar", 0.0): (358.22356, 0.014584), ("unipolar", 100.0): (357.28021, 0.073739),
                ("unipolar", 300.0): (355.27074, 0.340686), ("unipolar", 1000.0): (348.24035, 1.398788)}


@pytest.mark.parametrize("dead, start, end", [
    (100e-9, (399.947195024, 400.052804155, -45.2908319048, 0.222826900149),
     (399.8407692, 400.1592302, -22.9276892, 0.6718147)),
    (300e-9, (399.954533998, 400.045465196, -44.4211342017, 0.191861079742),
     (399.8591612, 400.1408382, -23.2719574, 0.5942288))])
def test_the_inverters_commutations_beside_the_sines_zero_against_a_second_solver(dead, start, end):
    """[error in earlier] (STATUS V61 (cl)) Two switching periods of the unipolar bridge, −0.3 to −0.1 ms: the filter's
    current is only 0.1 to 0.7 A, a midpoint swings slowly after a turn-off, and the engine left a leg's commutation
    unsolved there (up to 12 µs × 400 V lost at one; the filter then rang into the period shown). From the
    second solver's state at −0.3 ms (v_a, v_c, the filter's voltage, its current) the bench ends on that solver's state
    at −0.1 ms, and every step of the run balances. Some 5 s each."""
    INV = __import__("u45_power_electronics.engine.inverter", fromlist=["Bench"])
    b = INV.Bench("unipolar", 0.9, dead, 1e4)
    n, x = b.c.node, np.array(b.initial())
    x[n("bus")], x[n("a")], x[n("c")], x[n("LF.i")] = 400.0, start[0], start[1], start[3]
    x[n("o")] = start[1] + start[2]
    tr = b.c.transient(-1e-4, t0=-3e-4, start=x, reltol=MOD.RELTOL_INV, error_norm="states",
                       t_points=P.merge_times(b.corners(-3e-4, -1e-4), [-1e-4]))
    tr.run()
    assert tr.tellegen_excess < MOD.TELLEGEN_INV, tr.tellegen_excess
    got = tr.x[n("a")], tr.x[n("c")], tr.x[n("o")] - tr.x[n("c")], tr.x[n("LF.i")]
    assert got == pytest.approx(end, rel=1e-3), got


SLOW = os.environ.get("LFVIZ_U45_SLOW") == "1"


def _ss_40(clamps: bool):
    """The bench's steady state at 40 % load, 200 ns, sampled every nanosecond of each half period's first 1.5 µs."""
    old = F.CLAMPS
    F.CLAMPS = clamps
    try:
        T_ = F.PERIOD
        g = list(np.round(np.arange(1, 1501) * 1e-9, 15))
        tp = lambda sh: g + [round(T_ / 2 + x, 15) for x in g] + [sh % T_, (sh + T_ / 2) % T_]
        return F.steady_state(F.Setup(0.40, 200e-9, "cfd7", True), t_points=tp)
    finally:
        F.CLAMPS = old


@pytest.mark.skipif(not SLOW, reason="LFVIZ_U45_SLOW=1: two steady states of the converter, about 10 min of one CPU")
def test_the_clamps_hold_the_rectifiers_within_their_rating_and_the_leading_turn_off_is_symmetric():
    """Review 2026-12-06 U1, on the transition's own quantities: without the clamp diodes (the bench of 7eaa6d6) the off
    rectifier's drain rings to 127–141 V (80 V part); with them it stays below 80 V, the clamps conduct, and the leading
    leg's two turn-off currents (A's at T/2, B's at T: after the freewheeling interval, the secondary shorted by both
    rectifiers) are opposite within 5 % and near 0.8 A (0.77–0.91 A over reltol 10⁻³…10⁻⁵, step limits and sampling
    grids: the response's scripts u1_*). The lagging leg's turn-off carries the secondary's ringing and is not asserted here (V55)."""
    T_ = F.PERIOD
    def facts(ss):
        ch = ss["chunk"]
        t = np.asarray(ch["t"])
        ip = np.asarray(ch["i"]["TX"])[:, 0]
        vs = max(float(np.max(ch["v"]["s1"])), float(np.max(ch["v"]["s2"])))
        return t, ip, vs
    old = _ss_40(False)
    assert facts(old)[2] > 100.0
    new = _ss_40(True)
    assert new["converged"]
    t, ip, vs = facts(new)
    assert vs < P.BSC026["V_DS"]
    def anode(a):                                  # a diode's current into its anode (its first pin)
        a = np.asarray(a)
        return a[:, 0] if a.ndim == 2 else a
    assert max(float(np.max(anode(new["chunk"]["i"][d]))) for d in ("D2", "D3")) > 0.1
    iA = float(ip[int(np.argmin(np.abs(t - T_ / 2)))])
    iB = float(ip[-1])
    assert abs(iA + iB) <= 0.05 * max(abs(iA), abs(iB))
    assert 0.70 < iA < 0.95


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
    """The built atlas: (its manifest, {grid values: the point's messages}) from the build ``U45_RECORDINGS``;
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


needs_build = pytest.mark.skipif(not REC, reason="U45_RECORDINGS (a build of this world) is not set")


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
    assert built >= {"transformer": 40, "inverter": 8, "soft": 21, "lab.inductances": 4}[atlas_id]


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


ZVS = MOD.ZVS_CUT          # V: soft when V_DS ≤ this where the gate crosses V_GS(th) (AN201709: no Miller plateau)
LEGS = {"lead": ("vth_lead", "vth_lead2"), "lag": ("vth_lag", "vth_lag2")}


def _vth(soft, load, bridge, key, dead):
    return _meas_at(soft[(load, bridge)], key, dead)


def _soft(soft, load, bridge, leg, dead, cut=None):
    """A leg turns on softly when both its transitions do: V_DS ≤ cut where each gate crosses V_GS(th)."""
    cut = ZVS if cut is None else cut
    return all(_vth(soft, load, bridge, k, dead) <= cut for k in LEGS[leg])


def _threshold(soft, bridge, leg, dead, cut=None, key=None):
    """The lowest load of the grid from which every larger load turns on softly (None: none); ``key``: one reading
    instead of the leg's two (the old criterion, V_DS at the gate's command, reads «vds_lead»/«vds_lag»)."""
    loads = [10, 24, 40, 58, 75, 89, 100]
    if key is None:
        ok = [_soft(soft, L, bridge, leg, dead, cut) for L in loads]
    else:
        ok = [abs(_vth(soft, L, bridge, key, dead)) <= cut for L in loads]
    for k in range(len(loads)):
        if all(ok[k:]):
            return loads[k]
    return None


def _holds(want, soft, bridge, leg, dead, cut=None, key=None):
    """The built threshold is ``want``, as far as a build can say. [error in earlier] The thresholds were asserted to
    the letter, on a private build only: the readings carry the phase of the secondary's ringing, which another
    processor's rounding moves (STATUS V55 (y)), and on the site's own build of 2026-12-28 two of them were one load
    of the grid higher (0.22 V left instead of −0.6 V; 10.7 V instead of 9.2 V at the 10 V cut). So ``want`` has to
    lie between the thresholds at a cut 0.3 V + 10 % higher and as much lower."""
    cut = ZVS if cut is None else cut
    d = 0.3 + 0.1 * cut
    lo, hi = (_threshold(soft, bridge, leg, dead, cut=c, key=key) for c in (cut + d, cut - d))
    rank = lambda load: math.inf if load is None else load
    return rank(lo) <= rank(want) <= rank(hi)


@needs_build
def test_way_2_1_the_board_as_built_at_200_ns_against_an201709(soft):
    """Right way: CFD7 with 21 µH at 200 ns, by AN201709's criterion (no Miller plateau: V_DS ≤ 0 where each gate
    crosses V_GS(th), both transitions of the leg). The leading leg turns on softly from WAYS['lead_200'] % (AN201709:
    «around 89%»), the lagging leg from WAYS['lag_200'] % (AN201709: «around 24%»; its turn-off carries the
    secondary's ringing: STATUS V55 (y))."""
    assert _holds(WAYS["lead_200"], soft, "cfd7_lr", "lead", 200.0)
    assert _holds(WAYS["lag_200"], soft, "cfd7_lr", "lag", 200.0)


@needs_build
def test_way_2_1a_the_built_threshold_depends_on_the_criterion(soft):
    """The leading leg's threshold at 200 ns when a drain voltage left at the threshold crossing is allowed (4 V, 10 V),
    and by the criterion of 7eaa6d6 (V_DS ≤ 4 V at the gate's command [error in earlier], one transition): README's
    table «the criterion»."""
    for cut, want in WAYS["lead_200_by_cut"].items():
        assert _holds(want, soft, "cfd7_lr", "lead", 200.0, cut=cut), cut
    assert _holds(WAYS["lead_200_old"], soft, "cfd7_lr", "lead", 200.0, cut=4.0, key="vds_lead")


@needs_build
def test_way_2_1b_other_dead_times_and_the_p7_as_built(soft):
    """The rows of README's table read off the axis: CFD7 at 100 and 300 ns, the P7 at 200 ns."""
    assert _holds(WAYS["lead_100"], soft, "cfd7_lr", "lead", 100.0)
    assert _holds(WAYS["lead_300"], soft, "cfd7_lr", "lead", 300.0)
    for leg, want in zip(("lead", "lag"), WAYS["p7_200"]):
        assert _holds(want, soft, "p7_lr", leg, 200.0), leg


@needs_build
def test_way_2_2_a_dead_time_too_short_leaves_the_built_leading_leg_hard(soft):
    """At 50 ns the leading leg's drain is still above WAYS['lead_50_min'] V where its gate crosses V_GS(th), at every
    load (the lagging leg, whose current is larger, may finish its swing within the gate's own delay)."""
    for L in (10, 24, 40, 58, 75, 89, 100):
        assert _vth(soft, L, "cfd7_lr", "vth_lead", 50.0) > WAYS["lead_50_min"]


@needs_build
def test_way_2_3_a_dead_time_too_long_lets_the_built_leading_leg_swing_back(soft):
    """At 400 ns the leading leg's resonance has passed its valley: B turns on near the bus again where 200 ns was
    soft."""
    for L in WAYS["swing_back_loads"]:
        assert _vth(soft, L, "cfd7_lr", "vth_lead", 400.0) > 300.0
        assert _soft(soft, L, "cfd7_lr", "lead", 200.0)


@needs_build
def test_way_2_4_without_the_resonant_inductor_the_built_leading_leg_never_switches_softly(soft):
    """The leakage alone (4.3 µH; the clamps across the lagging leg): the leading leg is never soft at any load and dead
    time (WAYS['none_lead_soft']: the (load, dead time) pairs where it is); no load is refused (full load was, until the
    engine's restart was corrected: STATUS V61 (cl))."""
    refused = [L for L in (10, 24, 40, 58, 75, 89, 100) if soft[(L, "cfd7_none")] is None]
    assert refused == WAYS["none_refused"], refused
    pairs = [(L, d) for L in (10, 24, 40, 58, 75, 89, 100) if L not in refused
             for d in (50.0, 100.0, 200.0, 300.0, 400.0) if _soft(soft, L, "cfd7_none", "lead", d)]
    assert pairs == WAYS["none_lead_soft"], pairs


@needs_build
def test_every_built_soft_point_is_periodic_and_states_its_rectifiers_peak(soft):
    """Every state's periodicity within psfb.FAST_TOL (review 2026-12-06 U1) at WAYS['fast_periodic_min'] or more of the
    built «Soft switching» points. The ringing of the others does not settle; which ones, the processor's rounding
    decides (three builds of 2026-12-28 and 29 had seven, seven and five, four of them the same), so each states it by its
    check «periodic_full», no state off by more than its own size [error in earlier: two such points were listed here,
    those of one computer]. Every point states the off rectifier's peak against its 80 V rating, with an event where it
    is above."""
    settled = 0
    for (L, bridge), msgs in soft.items():
        if msgs is None:
            continue
        c = {m["id"]: m for m in _checks(msgs)}
        assert c["periodic_full"]["value"] < 1.0, (L, bridge, c["periodic_full"]["value"])
        settled += c["periodic_full"]["value"] <= F.FAST_TOL
        over = c["sr_peak"]["value"] > P.BSC026["V_DS"]
        events = [m for m, _b in msgs if m["type"] == "event" and m.get("kind") == "rating"]
        assert bool(events) == over, (L, bridge)
    assert settled >= WAYS["fast_periodic_min"], settled


@needs_build
def test_way_2_5_the_energy_estimates_beside_the_built_bench(soft):
    """The drawer's estimates: Q_oss·V for two CFD7 (39.8 µJ) gives 1.78 A in the primary, 39 A at the output (58 %);
    2·E_oss (a linear C_oss) 0.56 A, 12.4 A (19 %): the design's numbers, beside the bench's thresholds."""
    for msgs in [soft[(100, "cfd7_lr")]]:
        c = next(m for m in _checks(msgs) if m["id"] == "zvs_energy")
        assert c["value"] == pytest.approx(1.774, rel=0.01)


@needs_build
def test_way_2_6_a_1x_probe_misreads_the_built_turn_on_loss(soft):
    """Where B turns on hard (50 ns), ∫v·i with V_DS through a 1X probe (6 MHz) differs from the 10X (60 MHz) by more
    than WAYS['probe_ratio'] at every load."""
    for L in (10, 40, 100):
        e1 = _meas_at(soft[(L, "cfd7_lr")], "e_lead_1x", 50.0)
        e10 = _meas_at(soft[(L, "cfd7_lr")], "e_lead_10x", 50.0)
        assert e1 / e10 > WAYS["probe_ratio"], (L, e1 / e10)


@needs_build
def test_way_3_dead_time_and_the_built_fundamental(inverter):
    """The fundamental against the dead time: the line's slope against −(8/π)·V·f_sw·|H| (closed form) within
    WAYS['slope_rel'], for both modulations; at zero dead time the device-level commutation shoots through, more than
    WAYS['through_min'] A through both switches of a leg, and at 0.1 µs and more below 0.05 A (review 2026-12-06 U4; the
    switch level's «no shoot-through» was its gate model's [error in earlier])."""
    ref = MOD.Simulation.lab_reference("deadtime", {}, {}, "slope")["value"]
    for mod in ("bipolar", "unipolar"):
        xs = np.array([0.0, 0.1, 0.3, 1.0])
        ys = np.array([_meas_at(inverter[(mod, d * 1000.0)], "v1_amp", 0.0) for d in xs])
        k = np.polyfit(xs, ys, 1)[0]
        assert k == pytest.approx(ref, rel=WAYS["slope_rel"]), (mod, k, ref)
        assert _meas_at(inverter[(mod, 0.0)], "i_through", 0.0) > WAYS["through_min"]
        for d in (100.0, 300.0, 1000.0):
            assert _meas_at(inverter[(mod, d)], "i_through", 0.0) < 0.05   # 11 mA at −6 A and 0.1 µs: no shoot-through


@needs_build
def test_way_3_the_built_harmonics_against_a_second_solver(inverter):
    """[error in earlier] (STATUS V61 (cl)) the THD shown was up to 13 times too large (unipolar, 100 ns: 0.99 % for
    0.074 %), and no check read it. Every point's fundamental and THD against ``INVERTER_REF`` within
    WAYS['v1_rel'] and WAYS['thd_rel']."""
    for key, (v1, thd) in INVERTER_REF.items():
        assert _meas_at(inverter[key], "v1_amp", 0.0) == pytest.approx(v1, rel=WAYS["v1_rel"]), key
        assert _meas_at(inverter[key], "thd", 0.0) == pytest.approx(thd, rel=WAYS["thd_rel"]), key


@needs_build
def test_the_built_transformers_ways(transformer):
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
WAYS = {"lead_200": 89, "lag_200": 40, "lead_200_by_cut": {4.0: 75, 10.0: 58, 40.0: 40}, "lead_200_old": 75,
        "lead_100": 89, "lead_300": None, "p7_200": (89, 58), "lead_50_min": 10.0, "swing_back_loads": (89, 100),
        "probe_ratio": 1.4, "none_refused": [], "none_lead_soft": [], "fast_periodic_min": 11,
        "slope_rel": 0.06, "through_min": 10.0, "v1_rel": 1e-3, "thd_rel": 0.05}
