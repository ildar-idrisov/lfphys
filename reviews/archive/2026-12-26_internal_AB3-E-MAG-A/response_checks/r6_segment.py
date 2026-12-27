# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""N4: `_segment_B` and `reciprocal_linkage` before (base) and after E-MAG-A (the reviewer's pin_seg.py with its comparison). `save FILE`, then `cmp FILE FILE`."""
import argparse
import numpy as np
A = argparse.ArgumentParser(description=__doc__); A.add_argument("do", choices=("save", "cmp")); A.add_argument("files", nargs="+"); A = A.parse_args()
if A.do == "save":
    from lfphys.core.em import induction as ind
    rng = np.random.default_rng(99); P = rng.normal(size=(4000, 3)) * .05; out, rl = [], []
    for _ in range(200):
        a, b = rng.normal(size=(2, 3)) * .03; out.append(ind._segment_B(a, b, P))
    for x in np.linspace(.0, .0121, 60):
        for w in (ind.Winding("square", .02, .005, .03, 100), ind.Winding("square", .02, 0., .0, 1)):
            try: rl.append(ind.reciprocal_linkage(ind.Cylinder(.0075, .03, 1.3), w, (x, 0, .004), (0, 0, 1)))
            except Exception as e: rl.append(np.nan)
    np.savez(A.files[0], s=np.array(out), rl=np.array(rl, float))
else:
    p, q = (np.load(f) for f in A.files); d = p["s"] != q["s"]; n = np.linalg.norm(p["s"], axis=-1, keepdims=True)
    print(f"_segment_B: {d.sum()} of {d.size} components differ, by up to {np.max(np.abs(p['s'] - q['s']) / n):.1e} of |B|")
    e = ~((p["rl"] == q["rl"]) | (np.isnan(p["rl"]) & np.isnan(q["rl"])))
    print(f"reciprocal_linkage: {e.sum()} of {e.size} values differ, by up to {np.nanmax(np.abs(p['rl'] / q['rl'] - 1)):.1e}; refused {np.isnan(p['rl']).sum()}, {np.isnan(q['rl']).sum()}")
