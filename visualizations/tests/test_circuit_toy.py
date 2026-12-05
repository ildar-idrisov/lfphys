# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 step F-S (design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §1.4, §6): the toy world
``tests/site_worlds/s96_circuit_toy``, the fixture of the shared schematic (``player/js/schematic.js``) and
oscilloscope (``player/js/scope.js``): its screens pass the registry and the view's overlays are read; every
combination of its slots (the supply × the element × the ammeter's place, the wrong place included) is a point whose
checks hold (the capacitor against the closed form of the bench's Thevenin equivalent, the lamp against its steady
state, Tellegen's balance); every point's header carries the netlist the schematic checks its drawing against and the
slots chosen; the oscilloscope's samples arrive in order, include every frame's moment, and the frame's state is the
sample at that moment (so the scope's cursor and the meters read the same computed values); the ammeter across the
element is the near short circuit it is on a bench."""

from __future__ import annotations

import itertools

import numpy as np
import pytest

from lfviz import headless, registry

VIZ = registry.ROOT
SITE_WORLDS = VIZ / "tests" / "site_worlds"
W = "s96_circuit_toy"


@pytest.fixture(autouse=True)
def _extra(monkeypatch):
    monkeypatch.setenv("LFVIZ_EXTRA", str(SITE_WORLDS))


def _run(values, stop=3.0, dt=0.05):
    msgs = []
    oc = headless.run_spec(W, "bench", values, 1, {"frame_dt": dt}, {"world_s": stop},
                           emit=lambda m, b=None: msgs.append((m, b)), end_reason="atlas")
    return msgs, oc


def test_the_toys_screens_pass_the_registry_and_its_view_declares_its_overlays():
    viz = registry.load(W)
    assert registry.check_screens(viz) == []
    assert registry.view_declarations(viz)["overlays"] == ["voltages", "electrons"]


@pytest.mark.parametrize("U,element,ammeter", list(itertools.product([2.0, 3.5], ["rc", "lamp"], ["series", "across"])))
def test_every_slot_combination_is_a_point_whose_checks_hold(U, element, ammeter):
    msgs, oc = _run({"U": U, "element": element, "ammeter": ammeter})
    assert not oc.errors, oc.errors
    assert oc.checks and all(s == "ok" for s in oc.checks.values()), (oc.checks, [m for m, _ in msgs if m.get("type") == "check"])
    header = next(m for m, _ in msgs if m["type"] == "header")
    c = header["circuit"]
    assert c["slots"] == {"element": element, "ammeter": ammeter}
    nl = c["netlist"]
    assert nl["A"] == (["a", "b"] if ammeter == "series" else ["b", "0"])
    assert nl["S"] == ["p", "a" if ammeter == "series" else "b"]
    assert ("R" in nl and "C" in nl) == (element == "rc") and ("L" in nl) == (element == "lamp")
    assert c["probes"]["CH2"] == ("c" if element == "rc" else "b")
    # the scope's samples: in order, every frame's moment among them, the frame's state the sample at that moment
    rows = np.concatenate([b["s"].reshape(-1, 3) for m, b in msgs if m["type"] == "scope"])
    assert np.all(np.diff(rows[:, 0]) > 0) and rows[0, 0] == 0.0
    frames = [m for m, _ in msgs if m["type"] == "frame"]
    assert len(frames) >= 60
    for f in frames:
        k = np.searchsorted(rows[:, 0], f["circuit"]["t"])
        assert abs(rows[k, 0] - f["t"]) <= 1e-9 and rows[k, 0] == f["circuit"]["t"]
        assert rows[k, 2] == f["circuit"]["v"][c["probes"]["CH2"]] and rows[k, 1] == f["circuit"]["v"]["p"]
        assert f["meas"]["U_V"] == f["circuit"]["v"]["b"] and f["meas"]["I_A"] == f["circuit"]["i"]["A"]
        # Kirchhoff's current law at the node b, from the frame's currents (what the schematic's wires are drawn from)
        i = f["circuit"]["i"]
        into_b = i["S"] if ammeter == "across" else i["A"]
        out_b = i["V"] + (i["A"] if ammeter == "across" else 0.0) + (i["R"] if element == "rc" else i["L"])
        assert abs(into_b - out_b) <= 1e-9 * max(abs(into_b), 1e-3)
    # the switch closes at 0.1 s (its event); the time since then is «—» before it
    ev = [m for m, _ in msgs if m["type"] == "event" and m.get("kind") == "switch"]
    assert len(ev) == 1 and ev[0]["t"] == 0.1
    assert all((f["meas"]["t_s"] is None) == (f["t"] < 0.1) for f in frames)
    assert all(abs(f["circuit"]["i"]["S"]) < 1e-12 for f in frames if f["t"] < 0.1)
    last = frames[-1]
    if ammeter == "across":  # the shunt across the element: nearly the supply's short-circuit current
        assert last["meas"]["I_A"] > 0.85 * U / (0.5 + 0.01 + 0.1) and last["meas"]["U_V"] < 0.2 * U
    else:
        assert last["meas"]["I_A"] < 0.3
    if element == "lamp":
        lamp = last["lamps"]["L"]
        assert 0.0 <= lamp["level"] <= 1.0 and len(lamp["rgb"]) == 3 and max(lamp["rgb"]) == pytest.approx(1.0, abs=1e-3)
        assert lamp["T_K"] == last["meas"]["T_lamp"]
    w = last["wire"]
    assert len(w["x_um"]) == 40 and all(0 <= x <= w["span_um"] for x in w["x_um"]) and w["v_d_um_s"] < 0  # electrons: against I
