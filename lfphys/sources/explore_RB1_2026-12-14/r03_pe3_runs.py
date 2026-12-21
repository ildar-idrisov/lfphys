# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step P-E3 (the processing of review R-E3, finding E3-2): the eight-closure families that measure the far
field's resolution beyond F3's set — the time step (its order, by four halvings), the line's span at a fixed window,
the faces and the grid over a wider band of energies (0.6..1.4 E0, step 0.005 E0: F3's 81 energies 0.8..1.2 among
them, so the run with F3's knobs reproduces F3's G0 there). Every family is F3's G0 (``r03_floor_bench``, imported
unchanged: set S1 at h = 1/8, smooth z faces W0 (s/w)^4 over 8 lambda at 4 E0 with inner faces at -19 and 10, the
window -27.5..18.5, lines w/2 + 1.5 and w/2 + 4 spanning the free width) with one knob changed:

  D20, D10, D05, D025, D0125   E0 dt = 0.2, 0.1 (= G0), 0.05, 0.025, 0.0125
  X40                          the window's half-width 40 (span +-34; the span's share by narrowing it in the analysis)
  G1w                          the low face moved by lambda/8 (F3's G1)
  H16w                         h = 1/16 (F3's H16)

Saves <outdir>/<name>.npz and .json (run data, not kept in the repository) and prints one summary line per family.
The analysis: ``r03_pe3_resolution.py``.

Usage: python r03_pe3_runs.py --only D10 D05 [--outdir runs] [--jobs 4]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))

S4 = dict(zwin=[-27.5, 18.5], abs_wh=8.0, faces=[-19.0, 10.0], abs_wz=8.0, abs_Wz=4.0, abs_pz=4)
FAMILIES = {
    "D10": dict(S4),
    "D05": dict(S4, dtE=0.05),
    "D025": dict(S4, dtE=0.025),
    "D20": dict(S4, dtE=0.2),
    "X40": dict(S4, X=40.0),
    "G1w": dict(S4, faces=[-19.125, 10.0]),
    "D0125": dict(S4, dtE=0.0125),
    "H16w": dict(S4, h=1 / 16),
}


def energies():
    """0.6..1.4 E0 in steps of 0.005 E0 (161 energies; F3's 0.8..1.2 grid is a subset)."""
    return [round(0.6 + 0.005 * i, 10) for i in range(161)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", default=list(FAMILIES), choices=list(FAMILIES))
    ap.add_argument("--outdir", default="runs")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    import numpy as np
    sys.path.insert(0, _HERE)
    import r03_floor_bench as B
    Es = energies()
    for name in a.only:
        p = B.params(energies=Es, **FAMILIES[name])
        t0 = time.time()
        t_end, res = B.run_family(p, a.jobs)
        B.save(name, p, t_end, res, a.outdir)
        z, meta = B.load(name, a.outdir)
        i1 = int(np.argmin(np.abs(np.asarray(Es) - 1.0)))
        kf = B.kappa_far(z, meta, 0, i1, thetas=np.arange(-30, 31, 1.0))[0]
        kn = B.kappa_near(z, meta, np.arange(-6.0, 6.5, 1.0))
        print(json.dumps({"name": name, "knobs": FAMILIES[name], "grid": meta["shape"],
                          "z_ends": [meta["z0"], meta["z1"]], "t_end": t_end, "wall_s": round(time.time() - t0, 1),
                          "s_per_run": round(sum(r["seconds"] for r in meta["runs"].values()) / 8, 1),
                          "steps": meta["runs"]["ABC"]["steps"],
                          "norm_left_max": max(r["norm_left"] for r in meta["runs"].values()),
                          "kappa_near_0": float(kn[6]), "kappa_far_0": float(kf[30]),
                          "kappa_far_maxabs30": float(np.max(np.abs(kf)))}), flush=True)


if __name__ == "__main__":
    main()
