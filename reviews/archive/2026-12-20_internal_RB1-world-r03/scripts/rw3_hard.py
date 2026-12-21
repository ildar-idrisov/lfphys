# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W3 (RB1, world r03_sorkin_plate_2d): the hard-wall record's 20 E₀ row (``r03_w_hardwall.txt``) reproduced
and its time step halved.

The README's offline record gives S1's plate with a reflecting wall of 20 E₀ at λ/16 and E₀dt = 0.1 (one grid, one
time step) and reads «κ does not settle by 20 E₀: max|κ_near| grows 2.7 times from 10 to 20 E₀». The record varied
the grid for 5 and 10 E₀ only and the time step for none. Here: the same set-up (S1's «Closing a slit» point with
V₀ = 20 E₀ and the grid λ/16) by this review's own route (``rw3_runs.run_task``: the world's bench, this script's own
current, line spectrum and Sorkin analysis), at E₀dt = 0.1 to the record's end time and at 0.05 to the same end.

Usage: python3 rw3_hard.py --out runs/rw3 [--jobs 6] [--t-end 16.718] [--smoke T]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rw3_runs as R  # noqa: E402

#: the record's row (r03_w_hardwall.txt, V20_h16): kn0, kn_max, kf0 at 0.85 / 1 / 1.15, kf_max at 0.85 / 1 / 1.15
RECORD = {"kn0": -5.59504e-04, "kn_max": 2.8031e-03, "kf0": [9.9538e-05, -5.9125e-04, 1.4493e-03],
          "kf_max": [6.2512e-04, 1.1748e-03, 1.4493e-03], "t_end": 16.718}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--t-end", type=float, default=RECORD["t_end"])
    ap.add_argument("--smoke", type=float, default=None)
    a = ap.parse_args()
    # the point: S1's «Closing a slit» point with V₀ = 20 E₀ on the grid λ/16 (r03_w_sets.py's V20_h16)
    R.POINTS["hard20"] = ("closing", {"wallkind": "r25", "how": "plug"}, ("base", "dt2"))
    orig = R.params_of

    def params_of(screen, values):
        p = orig(screen, values)
        return {**p, "V0": 20.0, "grid": "16"}
    R.params_of = params_of
    t_end = a.smoke or a.t_end
    todo = [("hard20", v, c, t_end) for v in ("dt2", "base") for c in R.CLOSURES]
    from multiprocessing import get_context
    t0 = time.time()
    with get_context("fork").Pool(a.jobs) as pool:
        res = pool.map(R.run_task, todo, chunksize=1)
    runs = {}
    for r in res:
        runs.setdefault(r["variant"], {})[r["closure"]] = r
    an = {v: R.analyse(rr) for v, rr in runs.items()}
    b, h = an["base"], an["dt2"]
    ec = b["e_curve"]
    idx = [int(np.argmin(np.abs(ec - e))) for e in (0.85, 1.0, 1.15)]
    print(f"# rw3_hard.py (review R-W3; Docker lfphys-viz, CPU, {a.jobs} processes); wall {time.time() - t0:.0f} s, "
          f"CPU {sum(r['cpu_s'] for r in res):.0f} s; grid {runs['base']['ABC']['grid']}, h {runs['base']['ABC']['h']:.4f}, "
          f"steps {runs['base']['ABC']['n']} (E0dt 0.1) and {runs['dt2']['ABC']['n']} (0.05) to t {t_end}")
    print(f"  bench vs own construction: V {max(r['dV_own_E0'] for r in runs['base'].values()):.1e} E0, leftover "
          f"{b['left']:.2e} / {h['left']:.2e}")
    rows = [("kn0", b["kn0"], h["kn0"], RECORD["kn0"]), ("kn_max", b["kn_max"], h["kn_max"], RECORD["kn_max"])]
    rows += [(f"kf0@{e}", b["kf0"][i], h["kf0"][i], RECORD["kf0"][n]) for n, (e, i) in enumerate(zip((0.85, 1.0, 1.15), idx))]
    rows += [(f"kf_max@{e}", b["kf_max"][i], h["kf_max"][i], RECORD["kf_max"][n])
             for n, (e, i) in enumerate(zip((0.85, 1.0, 1.15), idx))]
    print(f"  {'':12s} {'E0dt 0.1 here':>16s} {'record':>14s} {'E0dt 0.05':>16s} {'change':>11s} {'rel':>8s}")
    for nm, x1, x2, rec in rows:
        print(f"  {nm:12s} {x1:+16.9e} {rec:+14.5e} {x2:+16.9e} {x2 - x1:+11.3e} {abs(x2 - x1) / abs(x1):8.1e}")
    d30 = float(np.max(np.abs(b["kf"] - h["kf"])))
    j0 = int(np.argmin(np.abs(R.THETA)))
    d0 = float(np.max(np.abs(b["kf"][:, j0] - h["kf"][:, j0])))
    m = np.abs(b["x"]) <= b["core"] + 1e-9
    print(f"  the time step halved: κ_far by {d30:.3e} (|θ| <= 30°, E {ec[0]:.2f}–{ec[-1]:.2f}), {d0:.3e} at θ = 0; "
          f"κ_near by {float(np.max(np.abs(b['kn'] - h['kn'])[m])):.3e} over |x| <= d + a")
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "rw3_hard.json").write_text(json.dumps({"rows": rows, "d30": d30, "d0": d0}, default=float),
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
