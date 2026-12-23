# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing of review AB4-S34: the processed build's numbers for README §5 and the shared texts — per recording and
atlas its points, gzip size, largest point, CPU; the positions left out over the strips' atlases (each point's full
header: its delta merged with the base, ``headless.merge_header``; the review's ``atlas_numbers.py`` read the deltas, so
a default point's counts were not in its sums); per point of the strips the positions, what was left out, the dark
strips and the sharpest-place readouts. Run from ``visualizations`` with the repository's PYTHONPATH:

    python3 atlas_summary.py --rec <recordings folder>
"""
import argparse
import gzip
import json
from pathlib import Path

import numpy as np

from lfviz import headless, registry


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rec", required=True, help="the recordings folder of a private build")
    a = ap.parse_args()
    root = Path(a.rec) / "s34_mirrors"
    idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
    specs = {s["id"]: s for s in registry.atlases_of(registry.load("s34_mirrors"))}
    total, cpu = 0, 0.0
    for r in idx["recordings"]:
        total += r["bytes_gz"]
        cpu += float(r.get("cpu_s") or 0.0)
        print(f"recording {r['id']}: {r['bytes_gz']} B gzip, cpu {r.get('cpu_s')} s, key {r.get('key')}")
    left_tot = {"near": 0, "lightbox": 0, "direct": 0}
    for at in idx["atlases"]:
        total += at["bytes_gz"]
        cpu += float(at.get("cpu_s") or 0.0)
        mf = root / at["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        big = max(p[1] for p in man["points"])
        print(f"atlas {at['id']}: {len(man['points'])} points, {at.get('refused')} refused, {at['bytes_gz']} B gzip "
              f"({at['bytes_gz'] / 1000:.0f} kB), largest point {big / 1000:.1f} kB, cpu {at.get('cpu_s')} s, checks "
              f"{at.get('checks')}")
        over = sorted(p[1] for p in man["points"] if p[1] > 150_000)
        if over:
            print(f"   over the 150 kB target: {[round(x / 1000, 1) for x in over]}")
        if at["id"] not in ("plane", "curved", "lab.focal"):
            continue
        bm = headless.read_stream(gzip.decompress((mf.parent / man["base"]["file"]).read_bytes()), pool=pool)
        base = next((m, b) for m, b in bm if m.get("type") == "header")
        spec = specs[at["id"]]
        names = [c.get("param", c.get("id")) for c in spec["controls"]]
        vals = [c["values"] for c in spec["controls"]]
        combos = np.array(np.meshgrid(*[range(len(v)) for v in vals], indexing="ij")).reshape(len(vals), -1).T
        for i, p in enumerate(man["points"]):
            msgs = list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool))
            h = headless.merge_header(base, next((m, b) for m, b in msgs if m.get("type") == "header"))[0]
            bench = h["bench"]
            for k in left_tot:
                left_tot[k] += int(bench["left"].get(k, 0))
            planes = [b for m, b in msgs if m.get("type") == "plane"]
            black = sum(1 for b in planes if float(np.max(b["img"])) == 0.0)
            meas = [m for m, _ in msgs if m.get("type") == "frame"][-1]["meas"]
            combo = {n: v[j] for n, v, j in zip(names, vals, combos[i])}
            pos = bench["positions"]
            print(f"   {i:2d} {combo}: {len(pos)} positions {pos[0]}…{pos[-1]}, left {bench['left']}, dark "
                  f"{bench.get('dark')}, black {black}/{len(planes)}, best {bench.get('best')}, s_t {meas.get('s_t')}, "
                  f"{p[1] / 1000:.1f} kB")
    print(f"left out over plane, curved, lab.focal: {left_tot}")
    print(f"total {total} B gzip = {total / 1e6:.3f} MB; cpu {cpu:.0f} s = {cpu / 3600:.3f} h")


if __name__ == "__main__":
    main()
