# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The browser check of 2026-12-09 (processed with R-S4b): on the built atlas (LFVIZ_RECORDINGS, the key the code
under test builds), for every Lab part and every set-up of its grid, at every position (an axis step) or at the end,
whether each of the step's instruments has a reading; a set-up with a reading missing gives no row (the player's rule
«a null with a reason»). Printed: per part the set-ups and positions with a row and without, the reasons, and the paths
the shared browser check takes (the step's first control over its values, the others at their defaults; an axis step's
seven positions spread over the axis)."""
import argparse
import collections
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__)
ap.parse_args()

sys.path.insert(0, str(Path("/lf/visualizations/s46_oscillating_circuit/tests")))
import test_s46_screens as TS  # noqa: E402
from s46_oscillating_circuit import viz as VZ  # noqa: E402

for st in VZ.STEPS:
    aid = f"lab.{st['id']}"
    built = TS._built(aid)
    if built is None:
        print(f"{aid}: no built atlas with the key of the code under test")
        continue
    spec = TS.SPECS[aid]
    reads = [VZ.INSTRUMENTS[i]["reads"] for i in st["instruments"] if "reads" in VZ.INSTRUMENTS[i]]
    grid = TS._grid(spec)
    rows, refused, why = 0, 0, collections.Counter()
    per = {}
    for k, vals in enumerate(grid):
        frames = [m for m, _b in (built[k] or []) if m.get("type") == "frame"]
        use = frames if st.get("time") == "axis" else frames[-1:]
        ok = []
        for fr in use:
            miss = [r for r in reads if fr["meas"].get(r) is None]
            ok.append(not miss)
            for r in miss:
                why[(r, str((fr.get("meas_note") or {}).get(r))[:90])] += 1
        rows += sum(ok)
        refused += len(ok) - sum(ok)
        per[tuple(sorted(vals.items()))] = ok
    print(f"{aid}: {len(grid)} set-ups, {rows} positions with a row, {refused} without")
    for (r, n), c in why.most_common(6):
        print(f"    {c:4d} × {r}: {n}")
    lc = spec["controls"][0]
    dflt = {c["param"]: c.get("default", c["values"][0]) for c in spec["controls"]}
    path = []
    for v in lc["values"]:
        key = tuple(sorted({**dflt, lc["param"]: v}.items()))
        ok = per[key]
        if st.get("time") == "axis":
            n = len(ok)
            ks = sorted({round(j * (n - 1) / 6) for j in range(7)})
            path.append(f"{v}: {sum(ok[k] for k in ks)}/{len(ks)}")
        else:
            path.append(f"{v}: {'row' if ok[0] else 'no row'}")
    print(f"    the browser check's path ({lc['param']} over its values, the rest at {dflt}): {'; '.join(path)}")
