# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S25's bench (``engine/bench.py``; EX4 design §4.2): the rules of series and parallel connection (``closed_form``)
against an independent nodal solution of the same resistances (numpy.linalg.solve), the engine's transient against
both once settled, the meters' displays against their one-pole response, the places refused where a connection has
none, and the resistors' data sheet (a film above 250 °C refused)."""

import itertools
import math

import numpy as np
import pytest

from lfphys.theories.models import instruments_electric as M
from s25_connections import viz as VZ
from s25_connections.engine import bench as B

ALL = [B.Setup(3.0, t, s, v, a, i) for t, s, v, a, i in
       itertools.product(B.TOPOLOGIES, B.SETS, B.VM_PLACES, B.AM_PLACES, B.INPUTS)]
VALID = [s for s in ALL if B.place_refusal(s) is None]


def _nodal(s: B.Setup) -> dict:
    """The bench's DC state by nodal analysis of its resistances (the supply an EMF behind its output resistance; no
    current limit is reached at 3 V): node voltages and each part's current from its first node to its second."""
    d = M.INSTRUMENTS[B.METER]["data"]
    r = {"S": B.lead_resistance(), "W2": B.lead_resistance(), "AM": d["burden"][s.inp], "VM": d["R_in"]}
    r.update(s.values)
    parts = [p for p in B.layout(s) if p.kind != "supply"]
    nodes = sorted({x for p in parts for x in (p.a, p.b)} - {"0"})
    idx = {n: k for k, n in enumerate(nodes)}
    G = np.zeros((len(nodes), len(nodes)))
    rhs = np.zeros(len(nodes))
    for p in parts:
        g = 1.0 / r[p.name]
        for x, y in ((p.a, p.b), (p.b, p.a)):
            if x != "0":
                G[idx[x], idx[x]] += g
                if y != "0":
                    G[idx[x], idx[y]] -= g
    sup = M.LabSupply(B.SUPPLY, B.supply_range(s.U)[0])
    gs = 1.0 / sup.r_out(s.U)
    G[idx["p"], idx["p"]] += gs
    rhs[idx["p"]] += s.U * gs
    v = dict(zip(nodes, np.linalg.solve(G, rhs)))
    v["0"] = 0.0
    i = {p.name: (v[p.a] - v[p.b]) / r[p.name] for p in parts}
    i["PS"] = (s.U - v["p"]) * gs
    return {"v": v, "i": i}


def test_the_places_a_connection_has_not_are_refused():
    """A voltmeter across R3 without an R3, an ammeter in a branch a connection has not (none in series; R1's in the
    mixed connection is its main line): refused with the reason; 396 of the 675 set-ups at one voltage are valid."""
    for s in ALL:
        rs = B.RESISTORS[s.topology]
        bad = (s.vm in ("R1", "R2", "R3") and s.vm not in rs) or (s.am in ("R1", "R2", "R3")
                                                                    and s.am not in B.BRANCHES[s.topology])
        assert (B.place_refusal(s) is not None) == bad, s
    assert len(ALL) == 675 and len(VALID) == 396
    txt = str(B.place_refusal(B.Setup(3.0, "series", "low", "R1", "R1", "mA"))[0])
    assert "no branches" in txt


@pytest.mark.parametrize("s", VALID, ids=lambda s: f"{s.topology}-{s.set}-{s.vm}-{s.am}-{s.inp}")
def test_the_rules_of_connection_against_nodal_analysis(s):
    """``closed_form`` (the series and parallel rules) against the nodal solution: the supply's current, every
    resistor's current and the meters' places, to 10⁻¹⁰ (the voltmeter's voltage to 10⁻⁸: the nodal matrix joins 0.03 Ω and 17 mΩ to 1 MΩ and 10 MΩ, its condition number about 10⁹ costs digits that the rules' own formulas keep); without the meters the same place's value differs."""
    cf, nd = B.closed_form(s), _nodal(s)
    assert cf["I"] == pytest.approx(nd["i"]["PS"], rel=1e-10)
    for n in s.values:
        assert cf["I_R"][n] == pytest.approx(nd["i"][n], rel=1e-10)
    parts = {p.name: p for p in B.layout(s)}
    if "VM" in parts:
        assert cf["VM"] == pytest.approx(nd["v"][parts["VM"].a] - nd["v"][parts["VM"].b], rel=1e-8)
    if "AM" in parts:
        assert cf["AM"] == pytest.approx(nd["i"]["AM"], rel=1e-10)
    c0 = B.closed_form(s, meters=False)
    assert (c0["VM"] is None) == (s.vm == "none") and (c0["AM"] is None) == (s.am == "none")


SAMPLE = [s for s in VALID if s.inp != "uA" or s.set != "low"][::9]


@pytest.mark.parametrize("s", SAMPLE, ids=lambda s: f"{s.topology}-{s.set}-{s.vm}-{s.am}-{s.inp}")
def test_the_engine_settles_on_the_rules_of_connection(s):
    """The engine's transient (TR-BDF2, the meters' 100 pF, the resistors as the sheet's elements) 1 s after the switch
    closes against ``closed_form``: within 10⁻⁷ (the solver's error control); the supply's current before the switch
    closes is the voltmeter's nothing (the + lead is open)."""
    b = B.Bench(s, t_end=1.0)
    cf = B.closed_form(s)
    k = b.index_at(1.0)
    assert b.supply_current(k) == pytest.approx(cf["I"], rel=1e-7)
    for n in s.values:
        assert b.current(n, k) == pytest.approx(cf["I_R"][n], rel=1e-7)
    if "VM" in b.has:
        assert b.signal("VM", k) == pytest.approx(cf["VM"], rel=1e-7)
    if "AM" in b.has:
        assert b.signal("AM", k) == pytest.approx(cf["AM"], rel=1e-7)
    assert abs(b.supply_current(0)) < 1e-12


def test_the_display_follows_its_one_pole_response():
    """The voltmeter's display after the switch closes: 1 − exp(−t/τ) of its settled input, τ = 0.1 s / ln 5 (80 % in
    100 ms, the manual's response): 80.0 % at 0.1 s, 96.0 % at 0.2 s; the input itself settles in microseconds."""
    s = B.Setup(6.0, "series", "low", "R2", "none", "mA")
    b = B.Bench(s, t_end=1.0)
    tau = 0.1 / math.log(5.0)
    u = B.closed_form(s)["VM"]
    for t, f in ((0.1, 0.8), (0.2, 0.96)):
        k = b.index_at(t)
        assert b.display("VM", k) == pytest.approx(u * f, rel=2e-5)
        assert b.display("VM", k) == pytest.approx(u * (1 - math.exp(-t / tau)), rel=2e-5)
    assert b.signal("VM", b.index_at(1e-3)) == pytest.approx(u, rel=1e-9)


def test_the_resistors_data_sheet():
    """10 Ω ∥ 20 Ω: at 3 V R1 takes 0.883 W, its film at 86 °C; at 6 V it would take 3.6 W and reach 290 °C, above
    the 250 °C where the sheet ends: the set-up is refused; the ±5 % and ±250 ppm/K band at 0.883 W is −6.6 … +6.7 % (with ±1 %, before the review R-S4a X1, ±2.7 %)."""
    s = B.Setup(3.0, "parallel", "low", "all", "main", "A")
    b = B.Bench(s, t_end=1.0)
    st = b.sheet("R1", b.index_at(1.0))
    assert st["P"] == pytest.approx(0.8826, abs=2e-4) and st["T_film"] == pytest.approx(86.2, abs=0.1)
    lo, hi = st["band"]
    assert lo / 10 - 1 == pytest.approx(-0.0657, abs=5e-4) and hi / 10 - 1 == pytest.approx(0.0674, abs=5e-4)
    with pytest.raises(Exception) as e:
        VZ.Simulation.check_params({"U": 6.0, "topology": "parallel", "set": "low", "voltmeter": "all",
                                    "ammeter": "none", "input": "mA"})
    assert "250 °C" in str(e.value)
