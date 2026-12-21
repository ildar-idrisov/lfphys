"""Review R-E3 (2026-12-19): the eight-closure families run for the far-field floor checks, with F3's own bench
(``lfphys/sources/explore_RB1_2026-12-14/r03_floor_bench.py``, imported read-only, its functions unchanged), so that
only the knobs named below differ from F3's runs.

Families (S1 at h = 1/8, energies 0.8..1.2 E0 (81), lines z_f = w/2 + 1.5 and w/2 + 4, as F3's):
  q6_W1      F3's W1 (window -25..17, quadratic z faces at -19 and 10, 2 E0, low ramp 6, high ramp 7)   [reproduction]
  q6_F1      F3's F1 (the low face moved by lambda/8 to -19.125)                                            [reproduction]
  q12_base   the dose test: quadratic z faces at the same places, but 4 E0 over 12 lambda (both ramps): the Born face
             reflection W0/(4 w^2 k^4) is exactly half of q6's (4/144 against 2/36), its phase the same
  q12_F1     the same, the low face moved by lambda/8
  s4f_G0     the world's smooth faces (power 4, 8 lambda, 4 E0; F3's G0) on W1's front1 geometry (a mask 1 lambda before
             the closed slit) instead of S1's plugs
  s4f_G1     the same, the low face moved by lambda/8 (F3's G1 on front1)
  s4_dt05    F3's G0 (S1, smooth faces) with the time step halved (E0 dt = 0.05): the one numerical choice F3's
             decision-rule set did not vary
  s4_dt025   the same at E0 dt = 0.025 (the order of the time step's error)

Usage: python re3_floor_runs.py --only q6_W1 q6_F1 [--outdir /work/runs] [--jobs 4]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

BENCH_DIR = "/lf/lfphys/sources/explore_RB1_2026-12-14"  # root path: the repository mounted read-only at /lf

Q6 = dict(zwin=[-25.0, 17.0], abs_wh=7.0)
Q12 = dict(zwin=[-32.0, 23.0], abs_wh=12.0, abs_wz=12.0, abs_Wz=4.0, abs_pz=2)
S4 = dict(zwin=[-27.5, 18.5], abs_wh=8.0, abs_wz=8.0, abs_Wz=4.0, abs_pz=4)
FRONT1 = dict(closure="front", mask_gap=1.0, mask_t=1.0, mask_over=0.5)
FAMILIES = {  # in the order of their weight for the review (the last ones may be dropped if the lock is short)
    "q12_base": dict(Q12, faces=[-19.0, 10.0]),
    "q12_F1": dict(Q12, faces=[-19.125, 10.0]),
    "s4f_G0": dict(S4, faces=[-19.0, 10.0], **FRONT1),
    "s4f_G1": dict(S4, faces=[-19.125, 10.0], **FRONT1),
    "s4_dt05": dict(S4, faces=[-19.0, 10.0], dtE=0.05),
    "s4_dt025": dict(S4, faces=[-19.0, 10.0], dtE=0.025),
    "q6_W1": dict(Q6, faces=[-19.0, 10.0]),
    "q6_F1": dict(Q6, faces=[-19.125, 10.0]),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", default=list(FAMILIES), choices=list(FAMILIES))
    ap.add_argument("--outdir", default="/work/runs")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    import numpy as np
    sys.path.insert(0, BENCH_DIR)
    import r03_floor_bench as B
    Es = list(np.linspace(0.8, 1.2, 81))
    for name in a.only:
        p = B.params(energies=Es, **FAMILIES[name])
        t0 = time.time()
        t_end, res = B.run_family(p, a.jobs)
        meta = B.save(name, p, t_end, res, a.outdir)
        z, meta = B.load(name, a.outdir)
        i1 = int(np.argmin(np.abs(np.asarray(Es) - 1.0)))
        kf = B.kappa_far(z, meta, 0, i1, thetas=np.arange(-30, 31, 1.0))[0]
        kn = B.kappa_near(z, meta, np.arange(-6.0, 6.5, 1.0))
        print(json.dumps({"name": name, "knobs": FAMILIES[name], "grid": meta["shape"],
                          "z_ends": [meta["z0"], meta["z1"]], "t_end": t_end, "wall_s": round(time.time() - t0, 1),
                          "s_per_run": round(sum(r["seconds"] for r in meta["runs"].values()) / 8, 1),
                          "t_tol": {c: r["t_tol"] for c, r in meta["runs"].items()},
                          "norm_left_max": max(r["norm_left"] for r in meta["runs"].values()),
                          "kappa_near_0": float(kn[6]), "kappa_far_0": float(kf[30]),
                          "kappa_far_maxabs30": float(np.max(np.abs(kf)))}), flush=True)


if __name__ == "__main__":
    main()
