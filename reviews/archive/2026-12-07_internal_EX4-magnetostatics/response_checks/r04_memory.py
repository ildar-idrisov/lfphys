# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-E4b, r04: the memory and time of a problem (N6).

``--one MAT H`` runs one case in this process and prints a JSON line: LD's U-core with 562 14 (left) and 562 15
(right) at cells of H metres, MAT ``ld`` (the fitted curve, nonlinear), ``lin`` (µr 2500) or ``air``; a solve at
(0.1, −0.03) A and both inductance matrices; peak RSS (``ru_maxrss``, a high-water mark: one case per process).
``--fit FILE`` fits peak = C0 + A·nodes + B·(nonlinear octants) to the JSON lines by least squares and prints each
case against the fit and against ``magnetostatics.memory_estimate``. The cases were run one per container
(``--memory 8g``) by a shell loop; their lines are in ``out/r04_memory.jsonl``.
"""
import argparse
import json
import resource
import time

import numpy as np

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--one", nargs=2, metavar=("MAT", "H"))
ap.add_argument("--fit")
a = ap.parse_args()
if a.one:
    from lfphys.core.em import magnetostatics as ms
    from lfphys.theories.models.iron_core import ld_field_problem, ld_winding
    mat, h = a.one[0], float(a.one[1])
    t0 = time.time()
    ws = [ld_winding("562_14"), ld_winding("562_15", leg="right")]
    p = ms.u_core_problem(ws, None, h) if mat == "air" else ld_field_problem(
        ws, h=h, material=ms.Linear(2500.0) if mat == "lin" else None)
    setup = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    t1 = time.time()
    s = p.solve([0.1, -0.03])
    t2 = time.time()
    s.inductance("incremental"), s.inductance("secant")
    t3 = time.time()
    print(json.dumps({"mat": mat, "h": h, "nodes": p.grid.n_nodes, "cells": int(p.mat.size // 8),
                      "nl_oct": int(p.nl.size), "rss_setup_kB": setup,
                      "rss_peak_kB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, "setup_s": t1 - t0,
                      "solve_s": t2 - t1, "matrices_s": t3 - t2, "newton": len(s.history), "cg": s.cg_iterations}))
if a.fit:
    from lfphys.core.em import magnetostatics as ms
    rows = [json.loads(line) for line in open(a.fit) if line.startswith("{")]
    X = np.array([[1.0, r["nodes"], r["nl_oct"]] for r in rows])
    y = np.array([r["rss_peak_kB"] * 1e3 for r in rows])
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    print("least squares: C0 %.1f MB, A %.0f B/node, B %.0f B/nonlinear octant" % (c[0] / 1e6, c[1], c[2]))
    print("case        nodes   nl octants  peak GB   fit      estimate  est/peak  solve+matrices")
    for r, yy, f in zip(rows, y, X @ c):
        e = ms.memory_estimate(r["nodes"], r["nl_oct"])
        print("%-3s %.2f mm %8d %10d  %7.3f  %+6.1f %%  %7.3f   %5.2f    %6.0f s" % (
            r["mat"], r["h"] * 1e3, r["nodes"], r["nl_oct"], yy / 1e9, (f / yy - 1) * 100, e / 1e9, e / yy,
            r["solve_s"] + r["matrices_s"]))
