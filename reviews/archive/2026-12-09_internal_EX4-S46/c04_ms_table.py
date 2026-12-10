# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C04 (review R-S4b): the offline 3-D table of S46 (``engine/ms_tables.py`` → ``engine/ms_table_data.py``).

(a) two cheap entries recomputed at the coarsest grid (5 mm, growth 1.3) by ``ms_tables.case`` and compared with the
    table's first value: a pair with the yoke on (562 18 : 562 13, the leakages) and a single coil with the yoke removed
    (562 14: L, the eddy forms, |H|'s largest value and the iron's volume); CPU seconds;
(b) from the table alone: the observed order per entry, the order ``richardson`` actually used (the observed one
    clipped to 1…2, not always 1), the extrapolation's step that the README quotes, and the limit the same three values
    give if the observed order (below 1 for most leakages) is taken as it is — the size of the extrapolation's own
    uncertainty that the table does not state;
(c) L_σ/N² per coil and partner (the README's «about 2.5·10⁻⁷ H × N² … the same for every partner within 0.2 %»).

Run: ./drun.sh c04 python /lf/reviews/2026-12-09_internal_EX4-S46/c04_ms_table.py
"""
import argparse
import math
import time

import numpy as np
from scipy.optimize import brentq

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--no-solve", action="store_true", help="skip (a)")
a = ap.parse_args()

from s46_oscillating_circuit.engine import kit  # noqa: E402
from s46_oscillating_circuit.engine import ms_tables as MT  # noqa: E402

TB = kit.TABLE
H = np.array(MT.H_GRIDS)

if not a.no_solve:
    print("(a) entries recomputed at 5 mm, growth 1.3")
    t0 = time.process_time()
    r = MT.case("on", ("562_18", "562_13"), MT.H_GRIDS[0], MT.GROWTH)
    e = TB["on:562_18:562_13"]
    for q in ("Ls1", "Ls2"):
        v = e[q]["values"][0]
        print(f"  on:562_18:562_13 {q}: {r[q]:.12g} vs table {v:.12g} (rel {r[q] / v - 1:+.2e})")
    print(f"    CPU {time.process_time() - t0:.1f} s, nodes {r['nodes']}, Newton {r['newton']}")
    t0 = time.process_time()
    r = MT.case("single", ("562_14",), MT.H_GRIDS[0], MT.GROWTH)
    e = TB["single:562_14"]
    for q, got in (("L", r["L"][0][0]), ("G_xy", r["G_xy"][0][0]), ("G_z", r["G_z"][0][0])):
        v = e[q]["values"][0]
        print(f"  single:562_14 {q}: {got:.12g} vs table {v:.12g} (rel {got / v - 1:+.2e})")
    print(f"    h_max {r['h_max']:.6g} A/m per A (table, 2.5 mm: {e['h_max']:.6g}); V_iron {r['V_iron']:.6g} m³; "
          f"R_p {r['R_p']:.6g} Ω; CPU {time.process_time() - t0:.1f} s")

print("\n(b) the extrapolation per scalar entry: observed order p, order used, the README's step, and the limit with p")
print("  entry                     q      p_obs   p_used  step(used)  step(p_obs)")
worst = []
for k, e in TB.items():
    for q, v in e.items():
        if not isinstance(v, dict) or isinstance(v.get("richardson"), list) or "values" not in v:
            continue
        vals = np.array(v["values"], float)
        d1, d2 = vals[1] - vals[0], vals[2] - vals[1]
        p_obs = v["order"]
        p_used = min(max(p_obs, 1.0), 2.0) if p_obs is not None and math.isfinite(p_obs) else 1.0
        step_used = v["step"] / v["richardson"]
        if p_obs is not None and math.isfinite(p_obs):
            b = d2 / (H[2] ** p_obs - H[1] ** p_obs)
            ext = vals[2] - b * H[2] ** p_obs
            st = (ext - vals[2]) / ext
        else:
            st = float("nan")
        worst.append((abs(st) if math.isfinite(st) else 0, k, q))
        if q.startswith("Ls") or q == "L":
            print(f"  {k:24s} {q:5s} {p_obs if p_obs is not None else float('nan'):7.3f}  {p_used:5.2f}  "
                  f"{step_used:+.3%}    {st:+.3%}" if math.isfinite(st) else
                  f"  {k:24s} {q:5s}     nan   {p_used:5.2f}  {step_used:+.3%}    (d1/d2 = {d1 / d2:.3f}: no order)")
worst.sort(reverse=True)
print("  largest |step| with the observed order: " + "; ".join(f"{k} {q} {s:.2%}" for s, k, q in worst[:4]))

print("\n(c) L_σ/N² (H) per winding of every pair with the yoke on")
cs = {}
for p in MT.PRIMARIES:
    for s in MT.SECONDARIES:
        l1, l2 = kit.leakage(p, s)
        cs.setdefault(p, []).append(l1 / kit.turns(p) ** 2)
        cs.setdefault(s, []).append(l2 / kit.turns(s) ** 2)
for c, xs in sorted(cs.items()):
    xs = np.array(xs)
    print(f"  {c}: {xs.min():.4e} … {xs.max():.4e} (spread over partners {xs.max() / xs.min() - 1:.3%})")
allv = np.concatenate([np.array(x) for x in cs.values()])
print(f"  all: {allv.min():.4e} … {allv.max():.4e} (spread {allv.max() / allv.min() - 1:.2%})")
