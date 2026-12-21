# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""PW3 (W3-13): the cost guard's estimate (viz._cost, LENGTH_FACTOR) for every Explore point, against COST_LIMIT.
Usage: python3 pw3_cost.py"""
import argparse, itertools
argparse.ArgumentParser(description=__doc__).parse_args()
from lfviz import registry
from r03_sorkin_plate_2d import viz as W
viz = registry.load("r03_sorkin_plate_2d")
rows = []
for sc in [s for s in viz["screens"] if s["kind"] == "explore"]:
    ctl = sc["controls"]
    for combo in itertools.product(*[c["values"] for c in ctl]):
        vals = dict(zip([c["id"] for c in ctl], combo))
        p, err = viz["schema"].resolve(sc["preset"], {**sc.get("fixed", {}), **registry.expand_values(ctl, vals)})
        est = W._cost(W._geometry(p), bool(p.get("companion", True)))
        rows.append((est, sc["id"], vals))
rows.sort(key=lambda r: -r[0])
print(f"LENGTH_FACTOR {W.LENGTH_FACTOR}, COST_LIMIT {W.COST_LIMIT:.0f} s; the largest estimates:")
for est, sid, vals in rows[:5]:
    print(f"  {est:8.0f} s  {sid} {vals}")
print(f"  all {len(rows)} below the limit: {all(r[0] < W.COST_LIMIT for r in rows)}")
