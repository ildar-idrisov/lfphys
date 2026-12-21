# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""PW3 (processing of R-W3, W3-2): the built points' triple patterns near (screen) and far (per axis energy): is the
centre a local maximum; the nearest local maximum (the central fringe's peak by climbing from the centre); the largest
value over the core |x| <= d + a and over the free width; far: the same over |θ| <= 30°. A read-back.

Usage: python3 pw3_centre.py --build /build
"""
from __future__ import annotations

import argparse
import gzip
import itertools
import json
from pathlib import Path

import numpy as np

W = "r03_sorkin_plate_2d"


def climb(P, i0):
    """The local maximum reached by climbing from i0 on each side; returns (index, value) of the larger."""
    n = P.size
    best = []
    for step in (-1, 1):
        i = i0
        while 0 <= i + step < n and P[i + step] >= P[i]:
            i += step
        best.append((P[i], i))
    v, i = max(best)
    return i, v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", default="/build")
    a = ap.parse_args()
    from lfviz import protocol
    folder = Path(a.build) / W
    idx = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    print("near: P(0)/max_core, centre local max?, climb peak x and P/max_core, max_free/max_core, kn0, "
          "kn0 by climb, kn0 by max_core | far: per E: centre max? min P(0)/max30, min climb/max30")
    for at in idx["atlases"]:
        man_file = folder / at["file"]
        man = json.loads(man_file.read_text(encoding="utf-8"))
        ctl = [(c["param"], c["values"]) for c in man["controls"]]
        combos = list(itertools.product(*[v for _p, v in ctl]))
        pool = {}
        if man.get("pool"):
            pdata = gzip.decompress((man_file.parent / man["pool"]["file"]).read_bytes())
            for _off, m in protocol.iter_stream(pdata, len(protocol.MAGIC)):
                if protocol.peek_meta(m).get("type") == "pool":
                    pool.update(protocol.read_pool(m))
        for i, p in enumerate(man["points"]):
            data = gzip.decompress((man_file.parent / p[0]).read_bytes())
            for _off, m in protocol.iter_stream(data, len(protocol.MAGIC)):
                meta = protocol.peek_meta(m)
                if meta.get("type") != "r03_point":
                    continue
                meta, blobs = protocol.decode(m, pool=pool)
                x0, dx, n = meta["x"]
                x = x0 + dx * np.arange(n)
                P = np.asarray(blobs["P_ABC"], float)
                eps = np.asarray(blobs["eps"], float)
                core = np.abs(x) <= meta["d"] + meta["a"] + 1e-9
                i0 = int(np.argmin(np.abs(x)))
                ic, vc = climb(P, i0)
                mc = float(np.max(P[core]))
                cmax = P[i0] >= P[i0 - 1] and P[i0] >= P[i0 + 1]
                th0, dth, nth = meta["theta"]
                th = th0 + dth * np.arange(nth)
                Pf = np.asarray(blobs["PfABC"], float).reshape(len(meta["E"]), nth)
                j0 = int(np.argmin(np.abs(th)))
                in30 = np.abs(th) <= 30.0001
                fc = [bool(Pf[k, j0] >= Pf[k, j0 - 1] and Pf[k, j0] >= Pf[k, j0 + 1]) for k in range(len(meta["E"]))]
                f0 = min(float(Pf[k, j0] / np.max(Pf[k, in30])) for k in range(len(meta["E"])))
                fcl = min(float(climb(Pf[k], j0)[1] / np.max(Pf[k, in30])) for k in range(len(meta["E"])))
                vals = dict(zip([q for q, _v in ctl], combos[i]))
                print(f"{at['id']:7s} {str(vals):34s} near {P[i0] / mc:.4f} {'max' if cmax else 'MIN'} "
                      f"climb x={x[ic]:+.2f} {vc / mc:.4f} free/core {np.max(P) / mc:.4f} "
                      f"kn0 {eps[i0] / P[i0]:+.4e} climb {eps[i0] / vc:+.4e} core {eps[i0] / mc:+.4e} | far "
                      f"{sum(fc)}/{len(fc)} centre max, P0/max30 >= {f0:.3f}, climb/max30 >= {fcl:.3f}")


if __name__ == "__main__":
    main()
