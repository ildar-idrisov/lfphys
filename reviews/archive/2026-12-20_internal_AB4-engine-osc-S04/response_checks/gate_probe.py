# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to R-AB4a S-1: the light gate (bench.Gate) on the lab's 16 set-ups: the first missed pass, the gate's periods against the
lap-based turns, the edges' lead. Usage: python gate_probe.py [--turns 21]"""
import argparse, math, time
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--turns", type=int, default=21)
a = ap.parse_args()
from s04_circular_motion.engine import bench as B
for kind in ("steel", "wood"):
    for l in (0.5, 1.0):
        for r in (0.1, 0.15, 0.2, 0.25):
            t0 = time.process_time()
            T = B.pendulum(kind, l, drag=False).conical_period(math.degrees(math.asin(r / l)))
            sp = B.Spiral(kind, l, r, first_s=(a.turns + 2) * 1.05 * T)
            g = B.Gate(sp)
            ps = g.passes_until(sp.lap(a.turns))
            miss = [p["k"] for p in ps if not p["hit"]]
            laps = sp.laps_until(sp.lap(a.turns))
            dT = [p["T"] - (laps[p["k"] - 1] - laps[p["k"] - 2]) for p in ps if p["T"] is not None]
            lead = [laps[p["k"] - 1] - p["t"] for p in ps if p["hit"]]
            print(f"{kind:5s} l={l} r={r}: first miss k={miss[0] if miss else None}, d_min(1,10,20) mm "
                  f"{[round(1e3 * ps[k-1]['d_min'], 2) for k in (1, 10, 20) if k <= len(ps)]}, gate T - lap T max "
                  f"{max(abs(x) for x in dT) * 1e3 if dT else float('nan'):.4f} ms, lead {min(lead)*1e3:.2f}-{max(lead)*1e3:.2f} ms,"
                  f" cpu {time.process_time() - t0:.1f}s")
