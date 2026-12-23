# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4-S34: the built atlases' numbers that the README prints but the world's tests do not pin.

Reads a private build (``--rec``: the recordings folder holding ``s34_mirrors/index.json``) with the repository's
own stream reader (``lfviz.headless``) and prints per point of «plane», «curved» and «lab.focal» the header's bench
(positions, what was left out) and the last frame's readouts, the totals of positions left out, and per point the
share of screens whose image is entirely black (no light: the card's shadow). Needs PYTHONPATH with
``visualizations`` and ``visualizations/server``.
"""
import argparse
import gzip
import json
from pathlib import Path

import numpy as np
from lfviz import headless, registry
import sys

HERE = Path(__file__).resolve()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rec", required=True, help="the recordings folder of a private build")
    ap.add_argument("--site", required=True, help="the repository's visualizations/site folder (atlas.py)")
    a = ap.parse_args()
    sys.path.insert(0, a.site)
    import atlas as A  # noqa: E402
    root = Path(a.rec) / "s34_mirrors"
    idx = json.loads((root / "index.json").read_text())
    specs = {s["id"]: s for s in registry.atlases_of(registry.load("s34_mirrors"))}
    tot = {"direct": 0, "lightbox": 0, "near": 0}
    for at in idx["atlases"]:
        if at["id"] not in ("plane", "curved", "lab.focal"):
            continue
        spec = specs[at["id"]]
        mf = root / at["file"]
        man = json.loads(mf.read_text())
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        names = [c.get("param", c.get("id")) for c in spec["controls"]]
        vals = [c["values"] for c in spec["controls"]]
        combos = np.array(np.meshgrid(*[range(len(v)) for v in vals], indexing="ij")).reshape(len(vals), -1).T
        print(f"\n== {at['id']} ({len(man['points'])} points)")
        for i, p in enumerate(man["points"]):
            combo = {n: v[j] for n, v, j in zip(names, vals, combos[i])}
            msgs = list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool))
            hdr = next(m for m, _ in msgs if m.get("type") == "header")
            bench = hdr.get("bench") or hdr.get("header", {}).get("bench")
            if bench is None:
                bench = next((v for k, v in hdr.items() if isinstance(v, dict) and "positions" in v), {})
            frames = [m for m, _ in msgs if m.get("type") == "frame"]
            planes = [(m, b) for m, b in msgs if m.get("type") == "plane"]
            black = sum(1 for m, b in planes if b and "img" in b and float(np.max(b["img"])) == 0.0)
            meas = frames[-1]["meas"] if frames else {}
            left = bench.get("left", {})
            for k in tot:
                tot[k] += int(left.get(k, 0))
            pos = bench.get("positions", [])
            print(f"  {i:2d} {combo}: positions {len(pos)} ({pos[0] if pos else None}…{pos[-1] if pos else None}), "
                  f"left {left}, black screens {black}/{len(planes)}; s_best {meas.get('s_best')}, s_bx "
                  f"{meas.get('s_bx')}, s_by {meas.get('s_by')}, s_t {meas.get('s_t')}, s_s {meas.get('s_s')}, "
                  f"s_formula {meas.get('s_formula')}, m_img {meas.get('m_img')}, s_front {meas.get('s_front')}, "
                  f"sep2 {meas.get('sep2')}")
    print(f"\nleft out over the three atlases: {tot}")


if __name__ == "__main__":
    main()
