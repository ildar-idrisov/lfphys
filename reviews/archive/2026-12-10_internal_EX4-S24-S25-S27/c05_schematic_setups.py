# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C05 (review R-S4a), step 1 of 2: every topology the three worlds' slots can draw, run headless for a fraction of a
second (``lfviz.headless.run_spec``), and its header's netlist and slots with every frame's currents and switches written
to ``/out/c05_setups.json`` for ``c05_schematic_check.mjs`` (step 2, in node), which composes the view's layout for the
slots and checks the drawing against the computed circuit with the player's own ``schematic.js`` (``nodesOf``: a part
drawn on other nodes, an element computed but not drawn, a node drawn twice; ``wireCurrents``: Kirchhoff's current law
on every drawn node with the frame's currents).

S24: the element bench (11 elements × ammeter in series or across × 3 voltmeter places × ohmmeter off or on) and the
rheostat bench (3 connections × slider 0, 0.5, 1 × 2 loads); S25: every connection × voltmeter place × ammeter place the
connection has (10 Ω set, mA input); S27: every source × the rheostat or the short × both voltmeter places × both
inputs, and the switch opened again.

Run: SCRATCH=<a writable folder> ./drun.sh c05 python /lf/reviews/2026-12-10_internal_EX4-S24-S25-S27/c05_schematic_setups.py
"""
import argparse
import itertools
import json

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out", default="/out/c05_setups.json", help="where to write the set-ups (default /out/c05_setups.json)")
a = ap.parse_args()

from lfviz import headless  # noqa: E402


def run(vid, preset, params, stop):
    msgs = []
    try:
        headless.run_spec(vid, preset, params, 1, {"frame_dt": 0.1}, {"world_s": stop},
                          emit=lambda m, b=None: msgs.append(m), end_reason="atlas")
    except headless.PointRefused as e:
        return {"params": params, "refused": str(e)}
    except Exception as e:  # noqa: BLE001 - a set-up the world cannot run at all is reported, not hidden
        from lfphys.codes import code_of
        return {"params": params, "error": f"{type(e).__name__} {code_of(e)}: {str(e)[:160]}"}
    hd = next(m for m in msgs if m.get("type") == "header")
    frames = [{"t": m["t"], "i": m["circuit"]["i"], "switches": m.get("switches", {})}
              for m in msgs if m.get("type") == "frame"]
    return {"params": params, "netlist": hd["circuit"]["netlist"], "slots": hd["circuit"]["slots"], "frames": frames}


out = {"s24_ohms_law": [], "s25_connections": [], "s27_emf_internal_resistance": []}
for el, am, vm, om in itertools.product(["r10", "r47", "c035", "c05", "c07", "c10", "brass", "pair_s", "pair_p"] + [],
                                        ["series", "across"], ["element", "element_ammeter", "series"], [False, True]):
    p = {"bench": "element", "element": el, "U": 1.0, "ammeter": am, "input": "A", "voltmeter": vm, "ohmmeter": om,
         "span": 0.5}
    out["s24_ohms_law"].append(run("s24_ohms_law", "explore", p, 1.3 if om else 0.3))
for conn, x, ld in itertools.product(["series", "divider", "ends"], [0.0, 0.5, 1.0], ["r10", "r47"]):
    p = {"bench": "rheostat", "connection": conn, "x": x, "load": ld, "span": 0.5}
    out["s24_ohms_law"].append(run("s24_ohms_law", "rheostat", p, 0.3))
for topo, vm, am in itertools.product(["series", "parallel", "mixed"], ["R1", "R2", "R3", "all", "none"],
                                      ["main", "R1", "R2", "R3", "none"]):
    p = {"U": 3.0, "topology": topo, "set": "low", "voltmeter": vm, "ammeter": am, "input": "mA"}
    r = run("s25_connections", "explore", p, 0.2)
    if "refused" not in r:
        out["s25_connections"].append(r)
for src, ld, vm, inp in itertools.product(["fresh", "half", "art", "supply"], ["r1", "short"], ["cell", "cell_am"],
                                          ["A", "mA"]):
    p = {"source": src, "load": ld, "vm": vm, "input": inp}
    out["s27_emf_internal_resistance"].append(run("s27_emf_internal_resistance", "complete", p, 0.2))
out["s27_emf_internal_resistance"].append(run("s27_emf_internal_resistance", "story", {"t_open": 0.15}, 0.3))
with open(a.out, "w", encoding="utf-8") as f:
    json.dump(out, f)
print({k: len(v) for k, v in out.items()}, "refused:", sum("refused" in r for v in out.values() for r in v))
for k, v in out.items():
    for r in v:
        if "error" in r:
            print(f"  {k} {r['params']}: FAILED TO RUN: {r['error']}")
