# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-E1, check S1: r12's own runs (the world, through the test harness) with the engine of HEAD 63f6e46 and with
the engine after step E, in two separate processes; every array the run keeps is saved, and ``--compare`` says whether
the two are bit for bit equal.

Runs: the presets "ab" (a static flux tube: gauge phases, the current with A, Bohm with A), "mark90" (a spinor) and
"narrow" with r12's small test geometry, each for a fixed number of the world's time units, then a live change of the
flux (``rebuild``) and more steps for "ab" if it has not ended (in the recorded run it had ended at tau 7.09: no steps).
Usage (Docker, repository snapshot at /lf):  python r12_static_same.py --out <file.npz>
                                             python r12_static_same.py --compare a.npz b.npz"""
import argparse
import json
import sys

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--out")
ap.add_argument("--compare", nargs=2)
ap.add_argument("--tau", type=float, default=6.0, help="the world's time units to run (default 6)")
args = ap.parse_args()

if args.compare:
    a, b = np.load(args.compare[0]), np.load(args.compare[1])
    keys = sorted(set(a.files) | set(b.files))
    same = True
    for k in keys:
        if k not in a.files or k not in b.files:
            print(f"{k}: missing in one file"); same = False; continue
        x, y = a[k], b[k]
        num = np.issubdtype(x.dtype, np.number)
        eq = x.shape == y.shape and (np.array_equal(x, y, equal_nan=True) if num else np.array_equal(x, y))
        same &= eq
        diff = ""
        if not eq:
            diff = f"  max|diff| {np.nanmax(np.abs(x - y))}" if (num and x.shape == y.shape) else f"  {x} | {y}"
        print(f"{k:28s} shape {str(x.shape):14s} bit-identical: {eq}" + diff)
    print("ALL BIT-IDENTICAL:", same)
    sys.exit(0 if same else 1)

sys.path.insert(0, "/lf/visualizations/tests")
from harness import Harness  # noqa: E402

SMALL = {"a": 1.5, "d": 4.0, "w": 1.0, "L": 12.0, "sigma_x": 3.0, "sigma_z": 2.0, "grid": "coarse", "n_bohm": 300,
         "n_tracks": 20}
out = {}
for preset in ("ab", "mark90", "narrow"):
    h = Harness("r12_double_slit_2d", preset, SMALL)
    tu = h.sim.tunit
    while not h.sim.done and h.sim.tau < args.tau:
        h.run_to(h.sim.t + 1.0 * tu)
    if preset == "ab":
        h.set(flux=0.3)                      # a live change: rebuild with another tube
        t1 = h.sim.tau + 2.0
        while not h.sim.done and h.sim.tau < t1:
            h.run_to(h.sim.t + 1.0 * tu)
    s = h.sim
    out[f"{preset}_psi"] = np.asarray(s.prop.get(s.psi))
    out[f"{preset}_flux"] = np.asarray(s.flux)
    out[f"{preset}_X"] = np.asarray(s.X)
    ab = s.prop.absorbed()
    out[f"{preset}_absorbed"] = np.zeros(1) if ab is None else np.asarray(ab)
    chk = {k: (v.get("value"), v.get("ok")) for k, v in h.checks().items()}
    out[f"{preset}_checks"] = np.array(json.dumps(chk, sort_keys=True, default=str))
    out[f"{preset}_t"] = np.array([s.t, s.tau])
    print(preset, "tau", round(s.tau, 3), "done", s.done, "norm", s.prop.norm(s.psi), flush=True)
np.savez(args.out, **out)
print("saved", args.out)
