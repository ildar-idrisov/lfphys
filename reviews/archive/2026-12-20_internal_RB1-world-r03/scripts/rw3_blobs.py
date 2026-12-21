# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W3 (RB1, world r03_sorkin_plate_2d): the built points' arrays (the ``r03_point`` message's blobs) read back.

For every built point of the four atlases: where the triple pattern P_ABC(x) on the screen has its largest value
against its value at x = 0 (Sawant et al.'s normaliser is «the intensity at the central maximum of the triple slit
interference pattern»: a centre that is not the maximum inflates κ), the largest |κ(x)| and where it sits, and
whether the far-field triple pattern |A_ABC(θ)|² peaks at θ = 0 per axis energy. A read-back, no computation of
physics.

Usage: python3 rw3_blobs.py --build /build
"""
from __future__ import annotations

import argparse
import gzip
import itertools
import json
from pathlib import Path

import numpy as np

W = "r03_sorkin_plate_2d"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", default="/build")
    a = ap.parse_args()
    from lfviz import protocol
    folder = Path(a.build) / W
    idx = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    print("atlas  values                         P_ABC(0)/max P_ABC  x of max  max|kn| at x   "
          "far: P_ABC(θ=0)/max over |θ|<=30 (min over the axis energies)")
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
                if meta.get("type") == "r03_point":
                    try:
                        meta, blobs = protocol.decode(m, pool=pool)
                    except Exception as e:  # noqa: BLE001 - a blob in the atlas's shared pool: report and go on
                        print(f"  {at['id']} p{i}: cannot decode ({e})")
                        break
                    x0, dx, n = meta["x"]
                    x = x0 + dx * np.arange(n)
                    P = np.asarray(blobs["P_ABC"], float)
                    kn = np.asarray(blobs["kn"], float)
                    core = np.abs(x) <= meta["d"] + meta["a"] + 1e-9
                    i0 = int(np.argmin(np.abs(x)))
                    im = int(np.argmax(P))
                    ik = int(np.argmax(np.abs(kn) * core))
                    th0, dth, nth = meta["theta"]
                    th = th0 + dth * np.arange(nth)
                    Pf = np.asarray(blobs["PfABC"], float).reshape(len(meta["E"]), nth)
                    j0 = int(np.argmin(np.abs(th)))
                    in30 = np.abs(th) <= 30.0001
                    farr = min(float(Pf[k, j0] / np.max(Pf[k, in30])) for k in range(len(meta["E"])))
                    vals = dict(zip([q for q, _v in ctl], combos[i]))
                    print(f"  {at['id']:7s} {str(vals):32s} {P[i0] / P[im]:10.4f}  {x[im]:+7.2f}   "
                          f"{abs(kn[ik]):.3e} at {x[ik]:+.2f}   {farr:.4f}")


if __name__ == "__main__":
    main()
