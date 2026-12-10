# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S27's bench against closed forms and second methods (EX4 design §4.3; step W27): the bench's resistances, the run
against the cell's linear network solved by the matrix exponential, the reviewed numbers of the fresh E91 (review
R-E4a C1, C2), the supply's regulation and current limit, the rested start, the meters' readings, the solver's
balances on the heaviest set-ups. Seconds of CPU."""

import math

import numpy as np
import pytest

from lfphys.core import data as D
from lfphys.theories.models import cell as CE
from lfphys.theories.models import instruments_electric as M
from s27_emf_internal_resistance.engine import bench as B


def _bench(**kw):
    b = B.Bench(B.Setup(**kw))
    b.run_all()
    return b


def test_the_bench_resistances_by_hand():
    """The leads (0.5 m of 0.5 mm² copper at 20 °C), the ammeter's burden, the rheostat's section and both
    voltmeters' 10 MΩ, reduced by the bench's own nodal solve, against the series–parallel formula written here."""
    r_lead = D.copper_wire_resistance(0.5, 0.5e-6, 20.0)
    assert r_lead == pytest.approx(0.017241, rel=1e-4)
    par = lambda a, b: a * b / (a + b)  # noqa: E731
    for load, R in (("r10", 10.0), ("r05", 0.5), ("short", 0.0)):
        for inp, ra in (("A", 0.03), ("mA", 1.8)):
            b = B.Bench(B.Setup(load=load, input=inp, vm="cell"))
            assert b.external_resistance() == pytest.approx(par(1e7, r_lead + ra + R + r_lead), rel=1e-12)
            b2 = B.Bench(B.Setup(load=load, input=inp, vm="cell_am"))
            assert b2.external_resistance() == pytest.approx(r_lead + ra + par(1e7, R + r_lead), rel=1e-12)


@pytest.mark.parametrize("src,load,T", [("fresh", "r10", 21.0), ("fresh", "short", 21.0), ("half", "r1", 21.0),
                                        ("art", "r5", 21.0), ("fresh", "r1", -20.0), ("half", "short", -20.0),
                                        ("half", "r05", 40.0), ("supply", "r1", 21.0), ("supply", "short", 21.0)])
def test_the_run_against_the_linear_network(src, load, T):
    """The source's current at 1 µs, 1 ms, 0.1 s and 1 s after the closing against the cell's linear network about
    its rested state solved exactly by the matrix exponential (``Bench.linear_state``): within 10⁻⁸ at 1 µs, and later
    within twice the largest relative change of the cell's resistances with the charge drawn (the term it freezes)."""
    b = _bench(source=src, load=load, T_C=T)
    for t in (1e-6, 1e-3, 0.1, 1.0):
        k = b.index_at(t)
        assert b.t[k] == pytest.approx(t, abs=1e-15)
        tol = 1e-8 if t == 1e-6 else 2.0 * b.dR_dQ_effect(t) + 1e-6
        assert abs(b.source_current(k) / b.linear_current(t) - 1.0) <= tol, (t, b.source_current(k))


def test_the_fresh_cell_on_10_ohm_and_its_open_circuit():
    """Review R-E4a C1: the fresh E91 at 21 °C has E(0) = 1.6145 V and on 10 Ω alone reads 1.6004 V at 1 ms and
    1.5845 V at 1 s (a loop of the cell and a 10 Ω resistor, computed here); on this bench the leads and the ammeter add
    0.064 Ω, the current is smaller and the terminals read 0.2 mV higher: 1.5847 V at 1 s."""
    from lfphys.theories.approx import circuits as K
    c = K.Circuit()
    c.add(CE.cell_element(CE.e91("fresh"), "E", "p", "0"), K.Resistor("R", "p", "0", 10.0))
    tr = c.transient(1.0, start="dc", reltol=1e-8)
    a = tr.advance(1e-3)
    assert float(np.asarray(a["v"]["p"])[-1]) == pytest.approx(1.6004, abs=1e-4)
    a = tr.advance(1.0)
    assert float(np.asarray(a["v"]["p"])[-1]) == pytest.approx(1.5845, abs=1e-4)
    b = _bench(source="fresh", load="r10")
    assert b.open_circuit() == pytest.approx(1.61446, abs=2e-6)
    assert b.terminal_voltage(b.index_at(1.0)) == pytest.approx(1.5847, abs=1e-4)


def test_the_start_is_the_rested_cell():
    """The run starts from its DC operating point with the switch open, the rested cell (review R-E4a C2): before the
    closing the cell's branches and its charge drawn are 0 and the terminals carry E(Q₀) less the voltmeter's 0.16 µA
    through R0."""
    for src in ("fresh", "half"):
        b = B.Bench(B.Setup(source=src, load="r1"))
        k = b.index_at(0.0)
        st = b.cell_states(k)
        assert st["dq"] == pytest.approx(0.0, abs=1e-9) and max(abs(v) for v in st["v"]) < 1e-9
        E = CE.e91(src).open_circuit_voltage()
        assert b.open_circuit() == pytest.approx(E - b.cell.resistances(b.cell.Q0)[0][0] * E / 1e7, abs=1e-9)


def test_the_supply_holds_its_voltage_then_its_current():
    """The E3610A at 1.5 V: on 1 Ω the terminals sag by its output resistance alone ((0.01 % · 1.5 V + 2 mV)/3 A =
    0.717 mΩ); shorted through the ammeter it sits at its 3 A limit and its terminals carry 3 A times the loop."""
    b = _bench(source="supply", load="r1")
    k = b.index_at(1.0)
    r_out = (1e-4 * 1.5 + 2e-3) / 3.0
    assert (1.5 - b.terminal_voltage(k)) / b.source_current(k) == pytest.approx(r_out, rel=1e-6)
    s = _bench(source="supply", load="short")
    k = s.index_at(1.0)
    assert s.source_current(k) == pytest.approx(3.0, rel=1e-9) and s.limit_time() is not None
    assert s.terminal_voltage(k) == pytest.approx(3.0 * s.external_resistance(), rel=1e-6)


def test_the_meters_read_with_the_manuals_accuracy():
    """The voltmeter's display at 1 s (its one pole settled to e⁻¹⁶) reads the terminals' voltage on its 6 V range,
    ±(0.05 % + 1 count); the A input's 6 A range ±(0.2 % + 4 counts); the mA input above 600.0 mA reads OL."""
    b = _bench(source="fresh", load="r1")
    k = b.index_at(1.0)
    rv, ra = b.reading("VM", k), b.reading("AM", k)
    assert rv.shown == pytest.approx(round(b.terminal_voltage(k), 3), abs=1.1e-3)
    assert rv.err_high == pytest.approx(5e-4 * rv.value + 1e-3, rel=1e-9)
    assert ra.err_high == pytest.approx(2e-3 * ra.value + 4e-3, rel=1e-9)
    m = _bench(source="fresh", load="short", input="mA")
    assert m.reading("AM", m.index_at(1.0)).shown is None and 0.6 < m.source_current(m.index_at(1.0)) < 1.235


@pytest.mark.parametrize("src", ["fresh", "half", "art", "supply"])
def test_the_solvers_balances_on_the_heaviest_set_ups(src):
    """Tellegen's sum and the energy ledger (the chemical energy drawn against the heat and the stored energy) within
    their tolerances on the short circuit and on 0.5 Ω, at −20 °C and at 40 °C."""
    for load in ("short", "r05"):
        for T in (-20.0, 40.0):
            b = _bench(source=src, load=load, T_C=T)
            assert b.tr.tellegen <= 1e-9
            assert b.tr.energy()["relative"] <= B.ENERGY_TOL


def test_the_moments_and_their_landing():
    """The screens' moments: 0 and 1-2-5 from 1 ms to 50 s, then 60 s; every one a sample of the run (no
    interpolation), the frame at 0 the state just before the closing."""
    assert B.T_POS[:4] == [0.0, 0.001, 0.002, 0.005] and B.T_POS[-2:] == [50.0, 60.0] and len(B.T_POS) == 17
    b = _bench(source="fresh", load="r1")
    for z in B.T_POS:
        k = b.index_at(z)
        assert b.t[k] == pytest.approx(z, abs=1e-15)
    assert abs(b.source_current(b.index_at(0.0))) < 1e-6


def test_the_display_follows_one_pole():
    """The ammeter's display after the closing against the one pole's closed form for the run's current: within the
    current's own change over the time constant (the display filters a falling current)."""
    b = _bench(source="art", load="r10")
    tau = M.Multimeter("fluke_87v").response_tau("dc")
    assert tau == pytest.approx(0.1 / math.log(5.0))
    for t in (0.01, 0.05, 0.2):
        k = b.index_at(t)
        i = b.source_current(k)
        assert float(b.disp["AM"].y[k]) == pytest.approx(i * (1 - math.exp(-t / tau)), rel=2e-3)
    np.testing.assert_allclose(float(b.disp["VM"].y[b.index_at(0.0)]), b.open_circuit(), rtol=1e-8)


@pytest.mark.parametrize("kw", [dict(source="art", load="r2", vm="cell_am"), dict(source="art", load="short",
                                                                                 vm="cell_am", input="mA"),
                                dict(source="half", load="r1", T_C=-20.0), dict(source="fresh", load="r1", t_open=20.0)])
def test_the_dc_start_is_the_rest_start(kw, monkeypatch):
    """Review R-S4a D4: with the engine's per-node floor the DC start runs on every set-up, the artificial cell with the
    voltmeter across the source and the ammeter included ([error in earlier]: it was refused, and the world started
    from rest), and gives the same run as a start from rest to the last bit (the cell's DC point holds its branches and
    its charge at rest; the supply is algebraic; the fuses start undamaged)."""
    runs = {}
    for start in ("dc", "zero"):
        monkeypatch.setattr(B, "START", start)
        runs[start] = _bench(**kw)
    a, z = runs["dc"], runs["zero"]
    assert np.array_equal(a.t, z.t)
    for k in a.v:
        assert np.array_equal(a.v[k], z.v[k]), k
    for k in a.i:
        assert np.array_equal(a.i[k], z.i[k]), k


def test_the_rheostats_rating_and_safety_note_crossings():
    """Review R-S4a P3: the fresh cell on 0.5 Ω at 21 °C passes the rheostat's safety note (0.95 A) and its rating
    (2.2 A) at the closing; it falls back below the rating after about 0.36 s and stays above the note for the minute;
    the half cell on 1 Ω at −20 °C (at most 0.894 A) crosses neither."""
    b = _bench(source="fresh", load="r05")
    cr = b.rheostat_crossings((0.95, 2.2))
    assert [(round(t, 6), lev, way) for t, lev, way in cr if t == 0.0] == [(0.0, 0.95, "up"), (0.0, 2.2, "up")]
    down = [t for t, lev, way in cr if lev == 2.2 and way == "down"]
    assert len(down) == 1 and 0.3 < down[0] < 0.4
    k = b.index_at(down[0])
    assert abs(b.i["RL.a"][k]) >= 2.2 >= abs(b.i["RL.a"][k + 1])
    assert not [c for c in cr if c[1] == 0.95 and c[2] == "down"]
    assert _bench(source="half", load="r1", T_C=-20.0).rheostat_crossings((0.95, 2.2)) == []
