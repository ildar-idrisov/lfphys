# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to R-S38, F6: the aluminium lines' true truncation error, measured against a much wider window.

For each model grating of aluminium lines (100, 300, 600 lines/mm) at the He-Ne's line, the diode's 625–645 nm and the
lamp's wavelengths (400–700 nm every 10 nm), in s and p light: the world's window (at least −80…80,
``optics.grating_orders``), the engine's default window (``gratings.solve(orders=None)``) and a window of ±400; the
largest change of any reflected or transmitted efficiency (the orders of the world's window) against ±400, and the
engine's own truncation estimate. LD 469 98 (125 µm; its default window is already about ±300 orders) is compared with
its window widened by 200 orders on each side, at 632.8 nm only (the cost). Run in the lfphys-viz image with the
repository at /lf on PYTHONPATH:

  python3 truncation_400.py --out out/truncation_400.json [--quick]
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="out/truncation_400.json", help="the JSON output")
    ap.add_argument("--quick", action="store_true", help="only 632.8 nm (a smoke run)")
    a = ap.parse_args()
    from lfphys.core.optics import gratings as G
    from s38_wave_optics.engine import kit, optics as O

    lams = [632.81646, 625.0, 630.0, 635.0, 640.0, 645.0] + [float(x) for x in range(400, 701, 10)]
    if a.quick:
        lams = [632.81646]
    rows, t0 = [], time.time()
    for g in ("g100", "g300", "g600"):
        d = kit.GRATINGS[g]["d_um"]
        for lam_nm in lams:
            layers, ng = O.grating_layers(g, "lines", lam_nm)
            lam = lam_nm / 1000
            lo0, hi0 = O.default_window(layers, d, lam, ng)
            win = (min(lo0, -kit.METAL_ORDERS), max(hi0, kit.METAL_ORDERS))
            for pol in "sp":
                rw = G.solve(layers, d, lam, 1.0, ng, 0.0, pol, orders=win, estimate=True)
                rd = G.solve(layers, d, lam, 1.0, ng, 0.0, pol, estimate=True)
                rb = G.solve(layers, d, lam, 1.0, ng, 0.0, pol, orders=400)
                ms = range(win[0], win[1] + 1)

                def err(r):
                    return max(max(abs(G.order(r, m, "T") - G.order(rb, m, "T")),
                                   abs(G.order(r, m, "R") - G.order(rb, m, "R"))) for m in ms)
                rows.append({"grating": g, "lam_nm": lam_nm, "pol": pol, "window": list(win),
                             "default_window": list(rd["window"]), "default_equals_ours": tuple(rd["window"]) == (lo0, hi0),
                             "err_world_vs_400": err(rw), "err_default_vs_400": err(rd),
                             "estimate_world": rw["truncation"], "estimate_default": rd["truncation"],
                             "err_T_m3_3_world": max(abs(G.order(rw, m) - G.order(rb, m)) for m in range(-3, 4))})
                print(g, lam_nm, pol, f"{rows[-1]['err_world_vs_400']:.2e} {rows[-1]['err_default_vs_400']:.2e} "
                      f"est {rw['truncation']:.2e}", round(time.time() - t0), flush=True)
    # LD 469 98 at 632.8 nm: its window against 200 more orders on each side
    ld = []
    layers, ng = O.grating_layers("ld_46998", "lines", 632.8)
    lo0, hi0 = O.default_window(layers, 125.0, 0.6328, ng)
    win = (min(lo0, -kit.METAL_ORDERS), max(hi0, kit.METAL_ORDERS))
    for pol in "sp":
        rw = G.solve(layers, 125.0, 0.6328, 1.0, ng, 0.0, pol, orders=win, estimate=True)
        rb = G.solve(layers, 125.0, 0.6328, 1.0, ng, 0.0, pol, orders=(win[0] - 200, win[1] + 200))
        e = max(max(abs(G.order(rw, m, "T") - G.order(rb, m, "T")), abs(G.order(rw, m, "R") - G.order(rb, m, "R")))
                for m in range(-30, 31))
        ld.append({"pol": pol, "window": list(win), "wider": [win[0] - 200, win[1] + 200], "err_orders_m30_30": e,
                   "estimate": rw["truncation"], "default_window": list(rw["window"])})
        print("ld_46998", pol, f"{e:.2e}", round(time.time() - t0), flush=True)
    summ = {}
    for pol in "sp":
        sel = [r for r in rows if r["pol"] == pol]
        summ[pol] = {"max_err_world_vs_400": max(r["err_world_vs_400"] for r in sel),
                     "argmax_world": max(sel, key=lambda r: r["err_world_vs_400"])["grating"] + " " +
                     str(max(sel, key=lambda r: r["err_world_vs_400"])["lam_nm"]),
                     "max_err_default_vs_400": max(r["err_default_vs_400"] for r in sel),
                     "argmax_default": max(sel, key=lambda r: r["err_default_vs_400"])["grating"] + " " +
                     str(max(sel, key=lambda r: r["err_default_vs_400"])["lam_nm"]),
                     "max_estimate_world": max(r["estimate_world"] for r in sel),
                     "max_err_T_m3_3_world_at_632_8": max(r["err_T_m3_3_world"] for r in sel
                                                          if abs(r["lam_nm"] - 632.81646) < 1e-9)}
    out = {"rows": rows, "ld_46998": ld, "summary": summ, "all_default_windows_equal": all(r["default_equals_ours"]
                                                                                           for r in rows),
           "seconds": time.time() - t0}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"summary": summ, "ld_46998": ld, "all_default_windows_equal": out["all_default_windows_equal"]},
                     indent=1))


if __name__ == "__main__":
    main()
