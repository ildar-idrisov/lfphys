# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W3 (RB1, world r03_sorkin_plate_2d): what the Watch recordings' images show next to their captions.

Reads both recordings of a private build and, for every ``waves8`` message (the eight closures' images, and with
show «looped» the looped waves c_AB, c_AC, c_ABC as log10 of their amplitude over the triple wave's peak, six
decades in 8 bits), prints the world time, the largest and the median (over the pixels where the triple wave is above
10⁻³ of its peak) of |c_AB| / max|ψ_ABC| as drawn, next to the caption shown at that moment; and the recordings'
headers' far-field thresholds. A read-back, no computation of physics.

Usage: python3 rw3_watch.py --build /build
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

W = "r03_sorkin_plate_2d"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", default="/build")
    a = ap.parse_args()
    from lfviz import protocol, registry
    viz = registry.load(W)
    folder = Path(a.build) / W
    idx = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    for rec in idx["recordings"]:
        caps = [c for c in viz["recordings"] if c["id"] == rec["id"]][0]["captions"]
        data = gzip.decompress((folder / rec["file"]).read_bytes())
        print(f"== {rec['id']} (speed {rec.get('speed')}, script {rec.get('script')})")
        for c in caps:
            print(f"   caption at {c['at']} s: {str(c['text'])[:150]}")
        for _off, m in protocol.iter_stream(data, len(protocol.MAGIC)):
            meta = protocol.peek_meta(m)
            if meta.get("type") == "header" and meta.get("r03"):
                r = meta["r03"]
                print(f"   header: show {r.get('show')}, closure {r.get('plate', {}).get('closure')}, companion "
                      f"{r.get('companion')}, res_far0 {r.get('res_far0')}, res_far {r.get('res_far')}")
            if meta.get("type") != "waves8":
                continue
            meta, blobs = protocol.decode(m)
            if "c_AB" not in blobs:
                continue
            nx, nz = meta["shape"]
            u = np.asarray(blobs["c_AB"], float).reshape(nx, nz)
            w = np.asarray(blobs["w_ABC"], float).reshape(nx, nz)
            lg = u / 255 * 6.0 - 6.0                  # log10 of |c_AB| / max|ψ_ABC| (floored at 10⁻⁶)
            on = (w / 255) ** 2 > 1e-3                 # where |ψ_ABC|² is above 10⁻³ of its peak
            med = float(np.median(lg[on])) if np.any(on) else float("nan")
            print(f"   t {meta['t']:7.3f} (tau {meta.get('tau', float('nan')):7.3f}): |c_AB|/max|ψ_ABC| largest "
                  f"{10 ** lg.max():.2e}, median where the triple wave is bright {10 ** med:.2e}")


if __name__ == "__main__":
    main()
