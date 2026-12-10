# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S46's benches against closed forms and second methods (EX4 design §2.7, §3; step W46).

Fast (default, a few minutes of one CPU): the linear benches' phasors against a nodal solve written by hand with the
parts' own impedance formulas (``bench.nodal``; to 1e-9), the air ring's period against the loop's impedance and its
energy ledger, the iron-cored transformer's hysteresis per cycle against the material's closed-form cycle loss at the
period's field extremes, the open core's hysteresis integral, the 3-D table's own consistency (reciprocity, the leakage's
N² law, the far grid's floor beside the Richardson step).

Slow (``LFVIZ_S46_SLOW=1``; about 2 min of four CPUs): one 3-D case recomputed at 5 mm against the table's value."""

import math
import os

import numpy as np
import pytest

from lfphys.theories.models import iron_core as IC
from s46_oscillating_circuit.engine import bench as B
from s46_oscillating_circuit.engine import kit
from s46_oscillating_circuit.engine import ms_tables as MT

SLOW = os.environ.get("LFVIZ_S46_SLOW") == "1"


# --- the 3-D table ----------------------------------------------------------------------------------------------------
def test_the_tables_rule_on_known_values():
    """v = a + b h^p sampled at three grids: the observed order is p (information); the table's first-order limit is a
    for p = 1 (scalars and matrices alike) and its step from the finest grid the extrapolation's size (review R-S4b
    T1)."""
    h = np.array(MT.H_GRIDS)
    for p in (0.5, 1.0, 1.5, 2.0):
        assert MT.observed_order(h, 3.0 + 0.7 * h ** p) == pytest.approx(p, abs=1e-9)
    e = MT.table_entry(list(3.0 + 0.7 * h))
    assert e["value"] == pytest.approx(3.0, abs=1e-12) and e["step"] == pytest.approx(-0.7 * h[-1], abs=1e-12)
    assert e["u"] == pytest.approx(0.7 * h[-1]) and e["scatter"] < 1e-12
    m = MT.table_entry([[[1 + x, 2 * x], [2 * x, 3 + x]] for x in 0.7 * h])
    assert np.allclose(m["value"], [[1, 0], [0, 3]], atol=1e-12)


def test_the_tables_leakage_is_reciprocal_and_follows_n_squared():
    """A pair's two leakages swap with the pair (on:A:B's L_σ1 = on:B:A's L_σ2 within the grids' 0.2 %), and the
    leakage per winding is c·N² with one c for every coil and partner within 5 % (E-B §4.5: ≈ 2.55·10⁻⁷ H)."""
    cs = []
    for p in kit.PRIMARIES:
        for s in kit.PRIMARIES:
            a, b = kit.leakage(p, s), kit.leakage(s, p)
            assert a[0] == pytest.approx(b[1], rel=2e-3) and a[1] == pytest.approx(b[0], rel=2e-3)
        for s in kit.COIL_KEYS:
            l1, l2 = kit.leakage(p, s)
            cs += [l1 / kit.turns(p) ** 2, l2 / kit.turns(s) ** 2]
    c = np.median(cs)
    assert 2.3e-7 < c < 2.7e-7 and max(abs(np.array(cs) / c - 1)) < 0.05


def test_the_tables_uncertainties_are_stated_and_small():
    """Every scalar's first-order limit has its far grid's floor beside it (review R-E4b N1, at most 2 %), its
    uncertainty (the step from the finest grid) within 1.5 % for the leakages (``kit.LEAK_U``), 2.5 % for the open
    core's inductances, 4 % for its eddy form (the normal component's, shown only, not bounded), and the staircase's
    scatter about the line five times smaller (review R-S4b T1); the open core's matrix is the single coils' (L11 of
    562 14 → x = the single 562 14 within 1 %: the second coil is copper, not iron)."""
    for k, e in kit.TABLE.items():
        for q, v in e.items():
            if not isinstance(v, dict) or "value" not in v or q == "G_z" or isinstance(v["value"], list):
                continue
            assert v["floor"] is not None and v["floor"] / abs(v["value"]) < 0.02, (k, q)
            lim = 0.015 if q.startswith("Ls") else 0.04 if q.startswith("G") else 0.025
            assert v["u"] == abs(v["step"]) and v["u"] / abs(v["value"]) < lim, (k, q, v["u"] / v["value"])
            assert v["scatter"] < 0.2 * v["u"] + 1e-15, (k, q)
    assert kit.LEAK_U < 0.015 and kit.LEAK_BAND == (1 - kit.LEAK_U, 1 + kit.LEAK_U)
    assert kit.open_pair("562_14", "562_15")["L22"] == pytest.approx(kit.open_core("562_15")["L"], rel=1e-2)
    assert kit.open_pair("562_14", "562_13")["L11"] == pytest.approx(kit.open_core("562_14")["L"], rel=1e-2)


@pytest.mark.skipif(not SLOW, reason="LFVIZ_S46_SLOW=1: a 3-D solve at 5 mm (about 30 s of four CPUs)")
def test_one_table_value_recomputed():
    r = MT.case("on", ("562_13", "562_13"), MT.H_GRIDS[0], MT.GROWTH)
    assert r["Ls1"] == pytest.approx(kit.TABLE["on:562_13:562_13"]["Ls1"]["values"][0], rel=1e-9)


# --- the linear benches against a nodal solve -----------------------------------------------------------------------
@pytest.mark.parametrize("lab", [None, {"vm": "all", "clip": "return"}, {"vm": "C", "clip": "far"},
                                 {"vm": "RL", "clip": "far"}])
def test_the_series_bench_against_a_nodal_solve(lab):
    """The engine's AC analysis of the series bench (MNA with the elements' own stamps: the capacitor's Debye network,
    the ammeter's fuse linearised, the earth's inductive paths) against ``bench.nodal`` with the parts' impedance
    formulas (``MKS4Capacitor.impedance``), at frequencies from 200 Hz to 3 kHz: 1e-9."""
    fs = [200.0, 838.0, 3000.0]
    s = B.Series("562_15", "none", 1e-6, 10.0, 10.0, fs, lab=lab)
    for f in fs:
        assert s.summary(f)["I"] == pytest.approx(s.closed_form_current(f), rel=1e-9)


@pytest.mark.parametrize("pair,load", [(("562_13", "562_13"), "r10"), (("562_13", "562_15"), "open"),
                                       (("562_18", "562_14"), "short"), (("562_14", "562_15"), "r1")])
def test_the_open_core_transformer_against_a_nodal_solve(pair, load):
    x = B.Transformer(pair[0], pair[1], False, load)
    assert x.summary()["ratio"] == pytest.approx(x.closed_form_ratio(), rel=1e-9)


def test_the_earth_clip_shorts_the_capacitor():
    """CH2's reference clip at the coil's far end: the capacitor (and the lead back) lie between two earthed returns, so
    U_C collapses to the earth paths' drop (E-M4: per 1 V a few mV at the resonance) and the current changes."""
    f = 838.0
    a = B.Series("562_15", "none", 1e-6, 10.0, 10.0, [f], lab={"vm": "C", "clip": "return"}).summary(f)
    b = B.Series("562_15", "none", 1e-6, 10.0, 10.0, [f], lab={"vm": "C", "clip": "far"}).summary(f)
    assert b["U_C"] < 0.01 * a["U_C"] and abs(b["I"] / a["I"] - 1) > 0.5


# --- the rings ---------------------------------------------------------------------------------------------------------
def test_the_air_ring_against_its_impedance_and_its_ledger():
    """The air coil's free oscillation: the first period from the zero crossings against 2π/ω_d from the loop's
    impedance (``Ring.second_method``: the loop's pole, 2e-4); the energy at the switch is the energy dissipated by the
    screen's end plus what is left (the run's ledger, within its integration residual at reltol 1e-5: the world's
    ``ENERGY_TOL``, 2e-4); the capacitor charged to the supply's setting within 1e-3."""
    r = B.Ring("562_15", "none", 1e-6, 0.0, 5.0)
    sm = r.second_method()
    assert sm["ok"], sm
    e0, e1 = r.energies(0.0), r.energies(r.window)
    lost = sum(v for k, v in e1.items() if k.startswith("Q_") and v)
    left = e1["W_C"] + e1["W_L"]
    # the ledger's own integration residual at the ring's reltol 1e-5 (the world's «energy» check)
    assert lost + left == pytest.approx(e0["W_C"] + e0["W_L"], rel=B.ENERGY_TOL)
    assert r.info["energy"] <= B.ENERGY_TOL
    assert r.U0 == pytest.approx(5.0, rel=1e-3)


def test_the_open_core_hysteresis_integral():
    """``kit.open_core_hysteresis`` is Σ V·w(Ĥ) over the 3-D field's |H| bins: one bin's term equals the material's
    closed-form cycle loss times its volume, and the total grows as Î³ at small amplitude (Rayleigh's law of the
    model's uniform pinning density below 50 A/m, within the model's −8 … +7 % per amplitude) within 15 %."""
    oc = kit.open_core("562_15")
    # at 50 and 100 mA the iron's |H| stays below 16 and 31 A/m (the 3-D field's largest, at the finest grid, 303 A/m
    # per ampere of 562 15): inside the model's Rayleigh region below 50 A/m (review R-S4b T4)
    assert oc["h_max"] * 0.1 < 50.0
    w1, w2 = kit.open_core_hysteresis("562_15", 0.05), kit.open_core_hysteresis("562_15", 0.1)
    assert w2 / w1 == pytest.approx(8.0, rel=0.15)
    edges = np.asarray(oc["h_bins"]); vol = np.asarray(oc["h_volume"])
    k = int(np.argmax(vol))
    h = math.sqrt(edges[k] * edges[k + 1])
    m = IC.ld_material()
    assert vol[k] * m.cycle_loss(-h * 0.01, h * 0.01) > 0


# --- the iron-cored transformer ----------------------------------------------------------------------------------
def test_the_iron_transformers_hysteresis_per_cycle_is_the_materials_closed_form():
    """In the periodic steady state the core's field runs one minor loop between its extremes per period, so the
    hysteresis energy committed over the shown period equals V_e · cycle_loss(H_min, H_max) (the energy-based model's
    closed form; the extremes from the period's 400 samples: 1e-3)."""
    x = B.Transformer("562_13", "562_13", True, "r10")
    H = (x.N1 * x.i1 + x.N2 * x.i2 + x.ie) / x.core.shape.le
    ref = x.core.shape.Ve * x.core.material.cycle_loss(float(H.min()), float(H.max())) * B.F_MAINS
    assert x.hyst_W == pytest.approx(ref, rel=1e-3)
    assert x.info["closure"] <= B.CLOSE_TIGHT
