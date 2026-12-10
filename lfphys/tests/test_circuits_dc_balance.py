# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The DC operating point's balance test (``theories.approx.circuits.Circuit._dc_balanced``) with its per-node floor at
the solver's absolute current tolerance (review R-S4a D4, 2026-12-10): |Σi| ≤ DC_BALANCE Σ|i| + iabstol at every node
that two or more elements meet.

* EX3's floating bridge (s32): Newton's spurious states at ~10¹¹ V are still refused and the operating point found;
* the review's weak node (c03 (d)): a 1 TΩ : 1 TΩ divider beside a 3 A load, its node moved 0.01 V or 2.5 V off its
  solution, is still refused (a floor scaled by the circuit's largest term would accept it);
* S27's case: an E91 behind a 4.7 Ω resistor, the switch open, the voltmeter across the source and the ammeter — the
  resistor's node carries only its rounding current — now has a DC point, the rested cell's open-circuit voltage;
* S24's case: a voltmeter in series behind an open switch while an ohmmeter drives the element — the switch's node hangs
  on the voltmeter alone — now has a DC point, and the ohmmeter reads the element.
"""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import cell as CE
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import circuit_parts as CP
from lfphys.theories.models import instruments_electric as M

IABSTOL = 1e-15     # A: dc()'s default absolute current tolerance, the floor


def _spy(monkeypatch, log):
    orig = K.Circuit._dc_balanced

    def spy(self, x, t, left, iabstol=0.0):
        ok = orig(self, x, t, left, iabstol)
        log.append((float(np.max(np.abs(x))), ok, iabstol))
        return ok
    monkeypatch.setattr(K.Circuit, "_dc_balanced", spy)


def test_the_floating_bridge_is_still_refused_then_found(monkeypatch):
    """EX3's bridge on a floating E3610A (``test_circuit_devices.test_dc_of_a_bridge_on_a_floating_supply``, its first
    parametrisation): Newton's first state lies near 10¹¹ V with its nodes unbalanced at the order of their currents,
    and it is refused with the floor too; the homotopy's point is accepted and is a few volts. Which states Newton
    visits depends on the machine's floating point: on GitHub's runner (2026-12-10, run 48486120352) its first state
    was already the operating point, so the far state is asserted refused only where it occurs, and the guard against
    accepting a far state is the last state's size [error in earlier: the test assumed the path]."""
    log = []
    _spy(monkeypatch, log)
    sup = M.LabSupply("agilent_e3610a", "15V")
    cap = CD.electrolytic("UPW1J470MPD", 100.0)
    scope, mm = M.Oscilloscope("tek_tds2002b", "tek_p2220"), M.Multimeter("fluke_87v")
    parts = sup.elements("PS", "a", "b", v_set=9.0, i_limit=2.0)
    parts += [CD.as_element(CD.Diode(CD.D1N4007, 300.15), n, an, ca)
              for n, an, ca in (("D1", "a", "p"), ("D2", "b", "p"), ("D3", "0", "a"), ("D4", "0", "b"))]
    parts += [K.Capacitor("C1", "p", "0", cap["C"], esr=cap["esr"], r_leak=cap["r_leak"]), K.Resistor("RL", "p", "0", 1e3)]
    parts += scope.probe("P1", "a", "0", attenuation=10) + scope.probe("P2", "p", "0", attenuation=10)
    parts += mm.voltmeter("VM1", "a", "b") + mm.voltmeter("VM2", "p", "0")
    ckt = K.Circuit()
    ckt.add(*parts)
    op = ckt.dc()
    assert log and all(floor == IABSTOL for _, _, floor in log), log
    assert all(not ok for big, ok, _ in log if big > 1e10), log
    assert log[-1][1] and max(abs(op["v"][n]) for n in ("a", "b", "p")) < 20.0


def _weak_node():
    ckt = K.Circuit()
    ckt.add(K.VSource("V", "p", "0", K.DC(10.0)), K.Resistor("RL", "p", "0", 10.0 / 3.0),
            K.Resistor("R1", "p", "m", 1e12), K.Resistor("R2", "m", "0", 1e12))
    return ckt


@pytest.mark.parametrize("off", [0.01, 2.5])
def test_a_node_held_by_terohms_beside_a_3_A_load_is_still_tested(off):
    """The review's c03 (d): 10 V, a 3 A load and a 1 TΩ : 1 TΩ divider. Its solution (m at 5 V, 5 pA) balances; the
    same state with m moved 0.01 V or 2.5 V off is refused (its node's imbalance, 10⁻¹⁴ or 2.5·10⁻¹² A, exceeds 10⁻⁶ of
    the node's 10⁻¹¹ A plus the 10⁻¹⁵ A floor), where a floor scaled by the circuit's largest term (3 A, the branch
    row's volts) would have accepted it."""
    ckt = _weak_node()
    op = ckt.dc()
    assert op["v"]["m"] == pytest.approx(5.0, rel=1e-9)
    x = np.array(op["x"], float)
    assert ckt._dc_balanced(x, 0.0, False, IABSTOL)
    x[ckt.node("m")] += off
    assert not ckt._dc_balanced(x, 0.0, False, IABSTOL)


def _artificial_cell(vm_at):
    """S27's bench with the switch open: an E91 (fresh, 21 °C) between q and 0, a PR02 4.7 Ω from q to p, the switch
    (an ideal open contact on the first lead) p → a, the 87V's A input a → b, 2 Ω of a rheostat b → c, the second lead
    c → 0, the voltmeter across ``vm_at`` and 0."""
    cu = D_COPPER()
    m = M.Multimeter("fluke_87v")
    parts = [CE.cell_element(CE.e91("fresh"), "E", "q", "0"), CP.PR02Resistor(4.7).element("RS", "q", "p"),
             K.Switch("S", "p", "a", r_on=0.01724, r_off=math.inf, schedule=[(0.0, True)], closed=False)]
    parts += m.ammeter("AM", "a", "b", terminal="A")
    parts += [CP.Rheostat("RL", "b", "c", "x", "phywe_06112_03", x=2.0 / 33.0), K.Wire("W2", "c", "0", **cu)]
    parts += m.voltmeter("VM", vm_at, "0", capacitance=False)
    ckt = K.Circuit()
    ckt.add(*parts)
    return ckt


def D_COPPER():
    from lfphys.core import data as D
    c = D.COPPER_IACS
    return dict(length=0.5, area=0.5e-6, resistivity=c["rho20"], alpha=c["alpha20"], t_ref_K=293.15,
                temperature_K=293.15)


def test_s27s_artificial_cell_has_a_dc_point():
    """With the voltmeter across the source and the ammeter (on b) the resistor's node p carries only the resistor's
    rounding current (about 2·10⁻¹⁷ A) and the open switch's 0: without the floor the node reads |i| ≤ 10⁻⁶ |i| and every
    state is refused (``circuit.no_dc``); with it the DC point is the rested cell's open-circuit voltage at p and q, and
    a transient started from it equals one started from rest point for point."""
    ckt = _artificial_cell("b")
    op = ckt.dc(-1e-3, left=True)
    E0 = CE.e91("fresh").open_circuit_voltage()
    assert op["v"]["p"] == pytest.approx(E0, abs=1e-12) and op["v"]["q"] == pytest.approx(E0, abs=1e-12)
    assert abs(op["i"]["RS"]) < IABSTOL
    runs = {}
    for start in ("dc", "zero"):
        c = _artificial_cell("b")
        tr = c.transient(1.0, t0=-1e-3, start=start, reltol=1e-7, iabstol=1e-15)
        ch = tr.run()
        runs[start] = (np.asarray(ch["t"]), {k: np.asarray(v) for k, v in ch["v"].items()})
    assert np.array_equal(runs["dc"][0], runs["zero"][0])
    for k in runs["dc"][1]:
        assert np.max(np.abs(runs["dc"][1][k] - runs["zero"][1][k])) <= 1e-12, k


def test_s24s_voltmeter_in_series_beside_an_ohmmeter():
    """S24's bench with the voltmeter in series and the ohmmeter on, before the switch closes: the supply (3 V) and an
    open switch, then the voltmeter in series (its node n hangs on the voltmeter alone, which carries the rounding of
    the ohmmeter-driven node a), the element (2.5 Ω), the return lead; the 87V's ohmmeter (600 Ω range, 1 mA) on the
    element through a closed contact. Without the floor ``circuit.no_dc``; with it the ohmmeter's own reading of the
    element is 2.5 Ω to its resolution."""
    m = M.Multimeter("fluke_87v")
    ckt = _s24_bench()
    try:
        op = ckt.dc(-1e-3, left=True)
    except RuntimeError as e:   # a refusal must carry its code and reason
        assert code_of(e) == "circuit.no_dc" and "no DC operating point" in str(e)
        pytest.fail("S24's set-up is refused although the floor admits it")
    i_out = -op["i"]["OM"]
    r = m.read_ohms(op["v"]["o"] - op["v"]["b"], i_out, range=600.0)
    assert i_out == pytest.approx(1e-3, rel=1e-6) and r.shown == pytest.approx(2.5, abs=0.11)


def _s24_bench():
    m = M.Multimeter("fluke_87v")
    sup = M.LabSupply("agilent_e3610a", "8V")
    parts = sup.elements("PS", "p", "0", v_set=3.0, i_limit=3.0)
    parts += [K.Switch("S", "p", "n", r_on=0.01724, r_off=math.inf, schedule=[(0.0, True)], closed=False)]
    parts += m.voltmeter("VM", "n", "a", capacitance=False)
    parts += [K.Resistor("RX", "a", "b", 2.5), K.Wire("W2", "b", "0", **D_COPPER())]
    parts += m.ohmmeter("OM", "o", "b", range=600.0)
    parts += [K.Switch("SO", "o", "a", r_on=1e-6, r_off=1e12, schedule=[(0.0, False)], closed=True)]
    ckt = K.Circuit()
    ckt.add(*parts)
    return ckt


@pytest.mark.parametrize("case", ["s27", "s24"])
def test_without_the_floor_both_cases_were_refused(monkeypatch, case):
    """The cause, kept as a test: with the floor removed (the balance test as it was before review R-S4a D4) both
    set-ups are refused with ``circuit.no_dc`` and its reason; with it both have their DC point."""
    orig = K.Circuit._dc_balanced
    make = (lambda: _artificial_cell("b")) if case == "s27" else _s24_bench
    monkeypatch.setattr(K.Circuit, "_dc_balanced", lambda self, x, t, left, iabstol=0.0: orig(self, x, t, left, 0.0))
    with pytest.raises(RuntimeError) as e:
        make().dc(-1e-3, left=True)
    assert code_of(e.value) == "circuit.no_dc" and "no DC operating point" in str(e.value)
    monkeypatch.setattr(K.Circuit, "_dc_balanced", orig)
    assert make().dc(-1e-3, left=True)["method"] in ("newton", "gmin", "source")
