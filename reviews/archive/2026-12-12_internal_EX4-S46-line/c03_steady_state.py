# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C03 (review R-S4c): the «Power line» bench's circuit and its steady-state method, re-run on single points with the
world's own ``bench.PowerLine`` (no atlas).

(a) the circuit the solver gets against the netlist the schematic draws (``viz.Simulation.line_netlist``), for the
    eight topologies, with the steady-state solve switched off: every element's outer nodes (its internal nodes, with a
    «.», left out) against the netlist's; the rheostat's terminal order (a, wiper, b);
(b) the steady state at the tolerances of the build against tighter ones: ``TOL_LAMP`` 10⁻⁵ → 10⁻⁷ with
    ``MAX_TIGHT_LINE`` 16 → 60, on «xfmr 0 Ω, one lamp» and «direct 100 Ω, two lamps» (the point whose filament is
    slowest): the lamp's rms voltage and the filament's mean temperature, the periods and steps it took;
(c) the solver-only parts: «xfmr 47 Ω, one lamp» with the line's capacitance ×10 and ×0.1 and with R_FLOAT 10⁹ Ω
    instead of 10¹² Ω: the lamp's voltage, the ISO resistor's current, the steps; the LC ring the 2.9 pF makes with the
    two 1000-turn leakages (its frequency and damping by hand).

Run (several CPU-minutes; under the heavy lock): ./drun.sh c03 python /lf/reviews/2026-12-12_internal_EX4-S46-line/c03_steady_state.py
"""
import argparse
import math
import time

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--only", default="abc", help="which parts to run (default abc)")
a = ap.parse_args()

import numpy as np  # noqa: E402

from s46_oscillating_circuit import viz as VZ  # noqa: E402
from s46_oscillating_circuit.engine import bench as B  # noqa: E402

# --- (a) the circuit against the drawn netlist ---
if "a" in a.only:
    print("(a) the solver's circuit against the drawn netlist")
    orig = B.PowerLine._steady
    B.PowerLine._steady = lambda self: None
    try:
        for tr in ("direct", "xfmr"):
            for R in (0.0, 47.0):
                for n in (1, 2):
                    b = B.PowerLine(tr, R, n)

                    class _S:
                        pass
                    s = _S()
                    s.b = b
                    net = VZ.Simulation.line_netlist(s)
                    groups = {}
                    for e in b.circuit.elements:
                        top = e.name.split(".")[0]
                        groups.setdefault(top, set()).update(x for x in e.nodes if "." not in x)
                    probs = []
                    for top, nodes in groups.items():
                        if top not in net:
                            probs.append(f"{top} computed on {sorted(nodes)} but not in the netlist")
                        elif set(net[top]) != nodes:
                            probs.append(f"{top}: computed {sorted(nodes)}, drawn {sorted(net[top])}")
                    for k in net:
                        if k not in groups and k != "PE":
                            probs.append(f"{k} drawn but not computed")
                    rl = b.rheostat
                    rorder = f"; RL nodes (a, w, b) = {tuple(rl.nodes)}, drawn (a, b, w) = {tuple(net['RL'])}" if rl else ""
                    print(f"  {tr} {R:g} Ω {n}: {len(groups)} element groups; "
                          + ("; ".join(probs) if probs else "all match") + rorder)
    finally:
        B.PowerLine._steady = orig


def run(tr, R, n, label, **patch):
    saved = {k: getattr(B, k) for k in patch}
    for k, v in patch.items():
        setattr(B, k, v)
    try:
        t0 = time.process_time()
        b = B.PowerLine(tr, R, n)
        cpu = time.process_time() - t0
    finally:
        for k, v in saved.items():
            setattr(B, k, v)
    sm = b.summary()
    i_iso = float(np.max(np.abs(b.i_full["ISO"]))) if "ISO" in b.i_full else None
    print(f"  {label}: U_lamp {sm['U_lamp']:.7f} V, T mean {sm['T_lamp']:.4f} K, I_line {sm['I_line']:.7f} A; "
          f"closure {b.info['closure']:.2e}, lamp_change {b.info['lamp_change']:.2e}; periods loose {b.info['loose']}, "
          f"tight {b.info['tight']}, anderson {b.info.get('anderson', 0)}, secant {b.info.get('secant', 0)}, steps "
          f"{b.info['steps']}; CPU {cpu:.0f} s" + (f"; |i_ISO| max {i_iso:.2e} A" if i_iso is not None else ""))
    return sm


if "b" in a.only:
    print("\n(b) the steady state at the build's tolerances and at tighter ones")
    for tr, R, n in (("xfmr", 0.0, 1), ("direct", 100.0, 2)):
        s0 = run(tr, R, n, f"{tr} {R:g} Ω {n}, TOL_LAMP 1e-5 (build)")
        s1 = run(tr, R, n, f"{tr} {R:g} Ω {n}, TOL_LAMP 1e-7", TOL_LAMP=1e-7, MAX_TIGHT_LINE=60)
        print(f"    change: U_lamp {s1['U_lamp'] / s0['U_lamp'] - 1:+.2e}, T {s1['T_lamp'] - s0['T_lamp']:+.4f} K")

if "c" in a.only:
    print("\n(c) the parts added for the solver, on xfmr 47 Ω, one lamp")
    C0 = B.line_capacitance()
    Ls = 2 * 0.2518971064263348
    w0 = 1 / math.sqrt(Ls * C0)
    print(f"  the ring of C_line {C0 * 1e12:.3f} pF with the two 1000-turn leakages {Ls:.4f} H: {w0 / 2 / math.pi / 1e3:.1f} kHz;"
          f" damped by the windings and line (9.5 + 9.5 + 47 Ω + leads): time constant 2L/R "
          f"{2 * Ls / 66.03 * 1e3:.1f} ms")
    base = run("xfmr", 47.0, 1, "as built")
    for lab, patch in (("C_line × 10", {"line_capacitance": lambda: 10 * C0}),
                       ("C_line × 0.1", {"line_capacitance": lambda: 0.1 * C0}),
                       ("R_FLOAT 1e9 Ω", {"R_FLOAT": 1e9})):
        s = run("xfmr", 47.0, 1, lab, **patch)
        print(f"    change: U_lamp {s['U_lamp'] / base['U_lamp'] - 1:+.2e}")
