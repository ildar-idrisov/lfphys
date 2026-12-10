# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S24's bench (``engine/bench.py``) against second methods and closed forms (RULES.md §2 rule 7): the supply's current
against a nodal solve of the bench as resistors written beside the engine; the ohmmeter's value against the network it
sees and against the wire with its two leads; a warm wire's temperature against its steady energy balance; the
rheostat's sections; the PR02's refusal where its sheet ends; the micrometer's band; the screens' frames on the
bench's samples."""

import math

import numpy as np
import pytest

from lfphys.core import data as D
from lfphys.theories.models import instruments_electric as M
from lfphys.theories.models import resistance_wire as RW
from s24_ohms_law.engine import bench as B

SETUPS = [
    dict(element="r20", U=3.0, input="mA", span=2.0),
    dict(element="r100", U=6.0, ammeter="across", input="A", span=2.0),
    dict(element="r47", U=2.0, voltmeter="series", input="mA", span=2.0),
    dict(element="c05", U=1.0, ohmmeter=True, span=10.0),
    dict(element="brass", U=3.0, span=10.0),
    dict(element="pair_s", U=2.0, voltmeter="element_ammeter", input="mA", span=5.0),
    dict(element="pair_p", U=1.0, span=5.0),
    dict(bench="rheostat", connection="series", x=0.3, load="r47", span=2.0),
    dict(bench="rheostat", connection="divider", x=0.6, load="r10", span=2.0),
    dict(bench="rheostat", connection="ends", x=0.0, load="r10", span=2.0),
]


@pytest.mark.parametrize("kw", SETUPS, ids=[str(i) for i in range(len(SETUPS))])
def test_the_supply_current_against_the_bench_solved_as_resistors(kw):
    b = B.Bench(B.Setup(**kw))
    ks = [b.index_at(b.t_on + 1e-6), b.index_at(b.t_on + 1.0), b.t.size - 1]
    for k in ks:
        ref = B.resistive_solve(b, k)
        assert abs(b.supply_current(k) - ref["I"]) <= 1e-5 * max(abs(ref["I"]), 1e-6), (k, b.supply_current(k), ref["I"])
        for n in ("a", "b"):
            assert abs(b.volt(n, k) - ref["v"][n]) <= 1e-5 * b.s.supply_U + 1e-9


def test_the_ohmmeter_sees_the_wire_and_its_two_leads():
    """Part 2: the 87V's 600 Ω range through 0.5 m + 0.5 m of 0.5 mm² copper on the 1.0 mm constantan wire: its value is
    the network's (the wire, the leads, the voltmeter's 10 MΩ across) to 10⁻⁶ and the wire's R20 + 2 R_lead to 10⁻⁵ (the
    voltmeter changes it by 7·10⁻⁸); the display rounds it to 0.7 Ω (without the leads it would read 0.6)."""
    b = B.Bench(B.Setup(element="c10", U=1.0, ohmmeter=True, span=2.0))
    k = b.index_at(0.5)
    r = b.ohm_reading(k)
    assert abs(r.value / B.resistance_seen(b, k, "o1", "o2") - 1.0) < 1e-6
    closed = RW.wire_3b("constantan_1_0").R20 + 2.0 * D.copper_wire_resistance(0.5, 0.5e-6, 20.0)
    assert abs(r.value / closed - 1.0) < 1e-5
    assert r.text == "0.7" and abs(r.err_high - (0.002 * r.value + 0.2)) < 1e-12
    assert M.Multimeter().read_ohms(RW.wire_3b("constantan_1_0").R20 * 1e-3, 1e-3).text == "0.6"
    # held after the switch closes: the reading of the last sample before it
    assert b.ohm_reading(b.t.size - 1).value == b.ohm_reading(b.index_at(B.T_OHM - 0.05)).value


def test_a_warm_wire_reaches_its_steady_state():
    """The brass wire on the supply's 3 A limit for 120 s (15 of its thermal times): its temperature is the root of its
    energy balance at its own current (the engine's ``steady``) to 10⁻⁴ K."""
    b = B.Bench(B.Setup(element="brass", U=3.0, span=120.0))
    k = b.t.size - 1
    assert b.current_limited(k)
    w = b.wires["W1"]
    st = w.steady(I=b.element_current(k))
    tau = w.time_constant(st["T"], I=st["I"])
    assert 120.0 > 12 * tau
    assert abs(float(b.T["W1"][k]) - st["T"]) < 1e-3
    assert abs(st["R"] / w.R20 - 1.0 - 0.0740) < 5e-4      # brass's +7.4 % at 3 A, 63.6 °C


def test_the_rheostat_sections_and_its_two_fixed_ends():
    """By its two fixed ends the slider changes nothing (the current the same at every position to the solver's
    rounding); by end A and the slider the circuit's resistance is x·100 Ω + the load + the rest; a divider's load
    voltage at x = 1 is zero."""
    ends = [B.Bench(B.Setup(bench="rheostat", connection="ends", x=x, load="r10", span=1.0)) for x in (0.0, 0.5, 1.0)]
    ii = [e.element_current(e.t.size - 1) for e in ends]
    assert max(ii) - min(ii) < 1e-12 * max(ii)
    for x in (0.0, 0.4, 1.0):
        b = B.Bench(B.Setup(bench="rheostat", connection="series", x=x, load="r10", span=1.0))
        k = b.t.size - 1
        rest = 2 * b.r_lead + b.meter.d["burden"]["mA"] + b.supply.r_out(B.U_RHEO)
        r_load = b.resistors["R1"].state(b.element_voltage(k))["R"]
        # the voltmeter's 10 MΩ across the load
        r_load = r_load * 10e6 / (r_load + 10e6)
        assert abs(b.supply_current(k) - B.U_RHEO / (100.0 * x + r_load + rest)) < 1e-6 * b.supply_current(k)
    d = B.Bench(B.Setup(bench="rheostat", connection="divider", x=1.0, load="r10", span=1.0))
    assert abs(d.element_voltage(d.t.size - 1)) < 1e-9


def test_a_pr02_beyond_its_sheet_refuses_the_set_up_with_the_engines_text():
    """The 10 Ω PR02 on 6 V through the A input takes 3.5 W: its film would pass the sheet's 250 °C at once (refused);
    on 5.5 V (2.98 W, the film at 243 °C) it runs, above its rated power and hot-spot limit (events)."""
    with pytest.raises(B.BenchRefused) as exc:
        B.Bench(B.Setup(element="r10", U=6.0, span=2.0))
    assert "250" in str(exc.value.text)
    b = B.Bench(B.Setup(element="r10", U=5.5, span=2.0))
    kinds = {e["kind"] for e in b.events}
    assert {"over_P", "over_hot_spot", "over_U"} <= kinds
    assert 240.0 < b.element_temperature(b.t.size - 1) < 250.0


def test_the_micrometer_reads_the_nominal_diameter_within_its_band():
    for el in B.WIRES:
        b = B.Bench(B.Setup(element=el, U=0.5, span=0.5))
        r = b.micrometer()
        d = B.wire_geometry(el)["d"]
        assert abs(r.shown - d) < 1e-12 and r.err_high == pytest.approx(7e-6) and abs(r.value - d) <= r.err_high


@pytest.mark.parametrize("t_on, span, dt", [(0.0, 30.0, 0.3), (0.0, 2.0, 0.2), (B.T_OHM, 30.0, 1.0), (0.0, 4.0, 0.1),
                                            (0.0, 30.0, 0.3)])
def test_every_frame_of_the_screens_falls_on_a_sample(t_on, span, dt):
    ts = B.sample_times(t_on, t_on + span)
    frames = np.arange(0, int(round((t_on + span) / dt)) + 1) * dt
    for f in frames:
        assert np.min(np.abs(ts - f)) < 1e-9, f


def test_the_elements_resistance_at_20_C():
    assert B.r20_of("r47") == 47.0
    r07 = RW.wire_3b("constantan_0_7").R20
    assert B.r20_of("pair_s") == 2 * r07 and B.r20_of("pair_p") == r07 / 2
    assert abs(RW.wire_3b("constantan_1_0").R20 - 0.49e-6 / (math.pi * 0.25e-6)) < 1e-12


def test_a_cleared_fuse_is_the_engines_open_fuse_in_the_second_method():
    """Brass on 3 V, the voltmeter across the wire and the ammeter, the mA input: the fuse clears (about 11 s), and the
    resistive network with the cleared fuse at the engine's r_open = 10¹² Ω gives the run's 0.3 µA supply current to
    2·10⁻⁷ at the end (the solver's own tolerance at that current; the check's 10⁻⁵ now passes with a margin of 50).
    [error in earlier] (review R-S4a R3) the second method took the cleared fuse as ∞: 9.86·10⁻⁶ apart against the
    10⁻⁵ tolerance, reproduced here."""
    b = B.Bench(B.Setup(element="brass", U=3.0, voltmeter="element_ammeter", input="mA", ohmmeter=True, span=30.0))
    assert any(e["kind"] == "blown" for e in b.events)
    k = b.t.size - 1
    ref = B.resistive_solve(b, k)["I"]
    assert abs(b.supply_current(k) / ref - 1.0) < 1e-6
    am = next(e for e in b.parts if e.name == "AM")
    am.r_open, keep = 1e300, am.r_open                  # the earlier second method: a cleared fuse open (∞)
    old = B.resistive_solve(b, k)["I"]
    am.r_open = keep
    assert 9.8e-6 < abs(b.supply_current(k) / old - 1.0) < 9.9e-6


R1_ELEMENTS = ("r10", "r47", "c035", "c05", "c07", "c10", "brass", "pair_s", "pair_p")


@pytest.mark.parametrize("element", R1_ELEMENTS)
@pytest.mark.parametrize("ammeter", ("series", "across"))
def test_the_voltmeter_in_series_with_the_ohmmeter_runs_or_is_refused_with_its_reason(element, ammeter):
    """The schema offers the voltmeter in series together with the ohmmeter on the cold element (no atlas holds the
    pair; a live run can). With the switch open the node between the switch and the voltmeter hangs on the voltmeter
    alone, carrying only the rounding of the ohmmeter-driven node beside it. Since the engine's per-node DC balance floor
    (|Σi| ≤ 10⁻⁶·Σ|i| + iabstol; review R-S4a D4, applied by W27) each of the 18 set-ups of the review's c05 (9 elements ×
    the ammeter in series or across, 1 V) runs, and the ohmmeter reads the network it sees (with the ammeter across, the
    ammeter's burden lies beside the element: 0.1 Ω on the A input). A set-up the engine could not start would be refused
    with its text (``Bench`` turns ``circuit.no_dc`` into a refusal); none is. [error in earlier] (review R-S4a R1) all 18
    raised an uncaught ``RuntimeError circuit.no_dc``."""
    s = B.Setup(element=element, U=1.0, ammeter=ammeter, input="A", voltmeter="series", ohmmeter=True, span=0.5)
    b = B.Bench(s)
    kh = b.index_at(B.T_OHM - 0.05)
    r = b.ohm_reading(kh)
    assert abs(r.value / B.resistance_seen(b, kh, "o1", "o2") - 1.0) < 1e-6
    k = b.t.size - 1
    assert abs(b.supply_current(k) - B.resistive_solve(b, k)["I"]) <= 1e-5 * max(abs(b.supply_current(k)), 1e-6)
