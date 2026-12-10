# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-S4b T1, processing: the 3-D leakage's uncertainty carried to way 8. With the restated table (first-order limits,
``kit.LEAK_U`` the largest |step| over every pair), the transformer's loaded ratio U₂/U₁ with both leakages times
1 − u, 1 and 1 + u (``Transformer(leak_scale=…)``); and the seven-grid study of ``t1_finer_grid*.txt`` against the
table's three-grid limits."""
import argparse
import json
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__)
ap.parse_args()

import numpy as np  # noqa: E402

from s46_oscillating_circuit.engine import bench as B, kit  # noqa: E402
from s46_oscillating_circuit.engine import ms_tables as MT  # noqa: E402

print(f"leakage uncertainty u = {kit.LEAK_U:.4%} (the largest |step| of the first-order limit over the pairs)")
for p, s, ld in (("562_13", "562_13", "r10"), ("562_13", "562_13", "r1"), ("562_13", "562_15", "r100")):
    r = [B.Transformer(p, s, True, ld, leak_scale=f).summary()["ratio"] for f in (kit.LEAK_BAND[0], 1.0, kit.LEAK_BAND[1])]
    print(f"  {p} → {s}, {ld}: U₂/U₁ {r[0]:.4f} (L_σ × {kit.LEAK_BAND[0]:.4f}), {r[1]:.4f}, {r[2]:.4f} "
          f"(× {kit.LEAK_BAND[1]:.4f})")

here = Path(__file__).parent
rows = {}
for f in ("t1_finer_grid.txt", "t1_finer_grid2.txt"):
    for line in (here / f).read_text().splitlines():
        d = json.loads(line)
        if "pair" in d:
            for q in ("Ls1", "Ls2"):
                rows.setdefault((d["pair"], q), {}).update(dict(zip(d["table_h"], d[q])))
        else:
            for q in ("Ls1", "Ls2"):
                rows.setdefault((":".join(d["coils"]), q), {})[d["h"]] = d[q]
print("the finer grids (first-order least squares; mH):")
for (pair, q), hv in sorted(rows.items()):
    h = np.array(sorted(hv, reverse=True))
    v = np.array([hv[x] for x in h]) * 1e3
    A = np.vstack([np.ones_like(h), h]).T
    a_all = np.linalg.lstsq(A, v, rcond=None)[0][0]
    a3 = float(MT.first_order(h[:3], v[:3])[0])
    res = np.max(np.abs(v - A @ np.linalg.lstsq(A, v, rcond=None)[0]))
    print(f"  {pair} {q}: grids {', '.join(f'{x * 1e3:.3g}' for x in h)} mm; finest {v[-1]:.4f}; three-grid limit "
          f"{a3:.4f} (table {kit.TABLE['on:' + pair][q]['value'] * 1e3:.4f}); {h.size}-grid limit {a_all:.4f} "
          f"({a3 / a_all - 1:+.3%}); largest residual {res:.4f} ({res / a_all:.3%}); "
          f"three-grid step {a3 / v[2] - 1:+.3%}")
