# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-S4b T1, processing: the leakage of two pairs with the yoke on at grids finer than the table's (5, 3.33, 2.5 mm):
562 13 : 562 13 (no observed order on the three) and 562 14 : 562 18 (the smallest order, p 0.07, step 25 %). Each
line printed is S46's ``ms_tables.case`` («on», growth 1.3) as JSON; the table's three values are printed beside."""
import argparse
import json
import sys

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--h", type=float, nargs="+", default=[0.002], help="cell sizes at the parts (m)")
ap.add_argument("--pairs", nargs="+", default=["562_13:562_13", "562_14:562_18"])
a = ap.parse_args()

from s46_oscillating_circuit.engine import ms_tables as M  # noqa: E402
from s46_oscillating_circuit.engine.ms_table_data import TABLE  # noqa: E402

for pair in a.pairs:
    p, s = pair.split(":")
    e = TABLE[f"on:{p}:{s}"]
    print(json.dumps({"pair": pair, "table_h": e["Ls1"]["h"], "Ls1": e["Ls1"]["values"], "Ls2": e["Ls2"]["values"]}))
    sys.stdout.flush()
    for h in a.h:
        r = M.case("on", (p, s), h, M.GROWTH)
        print(json.dumps({k: r[k] for k in ("kind", "coils", "h", "growth", "nodes", "Ls1", "Ls2", "newton", "cpu",
                                              "wall")}))
        sys.stdout.flush()
