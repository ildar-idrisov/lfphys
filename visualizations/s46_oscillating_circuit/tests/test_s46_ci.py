# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The Watch's caption numbers and the ways on the iron, computed without recordings (review R-S4b R3): CI's
``viz-tests`` job has no built atlas, so these run the benches themselves, the cheap subset:

* the free ring's captions from the loop's pole (no run);
* one iron ring, 562 15 on the closed core, 10 µF charged to 10 V (the Watch recording ``iron`` and Lab part 2's
  point are this same run): the captions' periods, loss shares and field, and way 7's period over five peaks;
* the transformer under load (the Watch's 10 Ω and 1 Ω, way 8's 250 : 1000 at 100 Ω), and way 8's ratios at the ends
  of the 3-D leakage's numerical band (review R-S4b T1);
* the open secondaries 250 : 250 (the Watch's U₂/U₁ and no-load current) and 250 : 1000 (way 11).

What stays with a built atlas (``tests/test_s46_screens.py``; ``LFVIZ_S46_SLOW=1`` computes it): the 2 V iron ring,
the Lab parts' instruments and way 9 (the 50-turn primary's open secondary takes 100–200 s alone, its core near the
knee at every step). About three minutes of one CPU here."""

import math

import numpy as np
import pytest

from s46_oscillating_circuit import viz as VZ
from s46_oscillating_circuit.engine import bench as B
from s46_oscillating_circuit.engine import kit

W = VZ.WATCH


def test_the_free_rings_captions_from_its_pole():
    """f, Q, the e-folding time and the swing after one and ten periods from 5 V: the loop's pole (``ring_pole``, the
    parts' laws, the capacitor's R_s included) rounded as the captions round them."""
    _el, cap = kit.capacitor("C1", 1e-6, "c", "0")
    s = B.ring_pole("562_15", "none", cap, 0.0)
    a, T = -s.real, 2 * math.pi / s.imag
    got = {"f": 1 / T, "Q": abs(s) / (2 * a), "tau": 1e3 / a, "U1": 5 * math.exp(-a * T),
           "U10": 5 * math.exp(-10 * a * T)}
    for k, v in got.items():
        assert v == pytest.approx(W["free"][k], abs=0.05 + 1e-9), (k, v)


@pytest.fixture(scope="module")
def iron():
    return B.Ring("562_15", "closed", 10e-6, 0.0, 10.0)


def test_the_iron_rings_captions(iron):
    """The first and the last period (upward zero crossings of U_C), the loss shares at the screen's end (the run's
    ledger; the hysteresis committed per step) and the core's largest field: the captions' numbers."""
    z = iron.crossings()
    assert 1e3 * (z[1] - z[0]) == pytest.approx(W["iron"]["T0"], abs=0.05 + 1e-9)
    assert 1e3 * iron.last_period(iron.window) == pytest.approx(W["iron"]["T1"], abs=0.05 + 1e-9)
    e = iron.energies(iron.window)
    lost = sum(v for k, v in e.items() if k.startswith("Q_") and v)
    for k, q in (("hyst", "Q_hyst"), ("eddy", "Q_eddy"), ("cu", "Q_cu")):
        assert 100 * e[q] / lost == pytest.approx(W["iron"][k], abs=0.5 + 1e-9), (k, e[q] / lost)
    hm = float(np.max(np.abs(iron.H)))
    assert W["iron"]["H"] - 1 < hm <= W["iron"]["H"], hm
    assert hm < 26.0       # below the field where LD's published data begin (review R-S4b P1)


def test_way_7_on_the_iron_without_recordings(iron):
    """Lab part 2's cursors on peak n and n + 5 (the record's samples; peaks above 2 % of the charge): Δt₅/5 shortens
    along the ring by more than three times the cursors' resolution, from the README's 52.64 to 51.04 ms (the last
    pair of peaks above 2 % of the charge; each value within one record point)."""
    pk = [k for k in iron.peaks() if iron.u_c[k] >= 0.02 * abs(iron.U0)][:VZ.PEAKS_MAX + VZ.PEAKS_SPAN]
    n = VZ.PEAKS_SPAN
    t5 = [(iron.t[pk[j + n]] - iron.t[pk[j]]) / n for j in range(len(pk) - n)]
    res = iron.dt / n
    assert t5[0] - t5[-1] > 3 * res
    assert 1e3 * t5[0] == pytest.approx(52.64, abs=1e3 * res + 1e-6)
    assert 1e3 * t5[-1] == pytest.approx(51.04, abs=1e3 * res + 1e-6)


@pytest.mark.parametrize("load", ["r10", "r1"])
def test_the_loaded_transformers_captions(load):
    x = B.Transformer("562_13", "562_13", True, load).summary()
    assert x["ratio"] == pytest.approx(W["transformer"][load], abs=0.0005 + 1e-9)
    assert x["I1"] == pytest.approx(W["transformer"]["I10" if load == "r10" else "I1"], abs=0.0005 + 1e-9)


def test_way_8_with_the_leakages_band():
    """250 : 1000 at 100 Ω reads about 2 (the README's 1.98), and the loaded ratios move with the 3-D leakage across
    its numerical band (``kit.LEAK_BAND``) by the README's amounts."""
    assert B.Transformer("562_13", "562_15", True, "r100").summary()["ratio"] == pytest.approx(1.98, abs=0.005 + 1e-9)
    for load, want in VZ.WAY8_BAND.items():
        p, s, ld = load
        r = [B.Transformer(p, s, True, ld, leak_scale=f).summary()["ratio"] for f in kit.LEAK_BAND]
        assert r == pytest.approx(list(want), abs=0.0005 + 1e-9), (load, r)


@pytest.mark.parametrize("pri, sec", [("562_13", "562_13"), ("562_13", "562_15")])
def test_the_open_secondaries(pri, sec):
    """The Watch's open 250 : 250 (U₂/U₁ 0.968, the no-load current 0.070 A); way 11: 250 : 1000 gives 41.7 V."""
    x = B.Transformer(pri, sec, True, "open").summary()
    if sec == "562_15":
        assert x["U2"] == pytest.approx(41.7, abs=0.05 + 1e-9)
    else:
        assert x["ratio"] == pytest.approx(W["transformer"]["open"], abs=0.0005 + 1e-9)
        assert x["I1"] == pytest.approx(W["transformer"]["I0"], abs=0.0005 + 1e-9)
