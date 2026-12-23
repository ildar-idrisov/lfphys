# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review AB4-S37 (2026-12-23): the README's numbers read off a private build of s37 — the slit table (S3,
S4), the parabola of Lab part 1 (E2), part 1's ranges (S9), the white light's interpolation check over every built
point (S10), the «light» column (S5), the ways 1–3, every point's checks, the sizes and costs of the index.

Run in the lfphys-viz image with the repository's PYTHONPATH (CPU):
  python3 read_build.py --recordings <folder of site/record.py --world s37_dispersion> --out build.json
"""
from __future__ import annotations

import argparse
import gzip
import itertools
import json
import math
from pathlib import Path

import numpy as np

from lfviz import headless, registry
from lfphys.tools import stats
from s37_dispersion.engine import prism_bench as PB
from s37_dispersion.engine import worlds as W

V = "s37_dispersion"


def points(folder, idx, aid):
    a = next(x for x in idx["atlases"] if x["id"] == aid)
    mf = folder / a["file"]
    man = json.loads(mf.read_text(encoding="utf-8"))
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    out = []
    for p in man["points"]:
        out.append([m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)])
    return man, out


def grid(spec):
    return [dict(zip([c.get("param") or c["id"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def nf(d):
    return math.sin(math.radians((60 + d) / 2)) / math.sin(math.radians(30))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--recordings", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    folder = Path(a.recordings) / V
    idx = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    specs = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
    out = {"index": {"recordings": [{k: r.get(k) for k in ("id", "bytes_gz", "cpu_s", "frames_recorded", "key")}
                                    for r in idx.get("recordings", [])],
                     "atlases": [{k: x.get(k) for k in ("id", "bytes_gz", "cpu_s", "points", "largest_gz", "key")}
                                 for x in idx.get("atlases", [])]}}
    checks = {}
    for aid in specs:
        _man, pts = points(folder, idx, aid)
        for i, msgs in enumerate(pts):
            for m in msgs:
                if m.get("type") == "check":
                    c = checks.setdefault(f"{aid}:{m['id']}", {"n": 0, "failed": 0, "max": None})
                    c["n"] += 1
                    bad = m.get("ok") is False or (m.get("ok") is None and not m.get("info") and m.get("rel") is not None
                                                   and abs(m["rel"]) > (m.get("tol") or 1e-9))
                    c["failed"] += int(bad)
                    v = m.get("value")
                    if isinstance(v, (int, float)):
                        c["max"] = v if c["max"] is None else max(c["max"], v)
                    if m["id"] == "interp":
                        c.setdefault("notes", []).append(str(m.get("note")))
    out["checks"] = checks
    # the slit table
    _man, pts = points(folder, idx, "lab.slit")
    rows = []
    for i, v in enumerate(grid(specs["lab.slit"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame"]
        cells = " | ".join("0" if f["dip"] < 0.05 else ("100" if round(f["dip"], 1) == 100.0 else f"{f['dip']:.1f}")
                           for f in fr)
        name = {"schott_n_bk7": "N-BK7", "schott_n_f2": "N-F2", "schott_n_sf11": "N-SF11", "schott_n_sf66": "N-SF66"}
        rows.append(f"| {name[v['slit_glass']]}, {'Hg' if v['slit_light'] == 'hg' else 'Na'} ({fr[0]['sep']:.3f} mm) | {cells} |")
    out["slit_rows"] = rows
    # part 1: ranges and the parabola
    _man, pts = points(folder, idx, "lab.minimum")
    part1 = {}
    for i, v in enumerate(grid(specs["lab.minimum"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame"]
        rows_ = sorted({(round(m["inc"]), round(m["dev_546"] / 0.05) * 0.05) for m in fr
                        if all(m.get(f"dev_{k}") is not None for k in ("405", "436", "546", "577"))})
        x, y = np.array([r[0] for r in rows_], float), np.array([r[1] for r in rows_])
        i0 = PB.min_dev_incidence(float(PB.glass_n(v["min_glass"], W.LINES["546"])))
        f_all = stats.linear_fit(x, y, 0.5, 0.05, "quadratic")
        j = int(np.argmin(y))
        sel = np.abs(x - x[j]) <= 5
        f5 = stats.linear_fit(x[sel], y[sel], 0.5, 0.05, "quadratic")
        gone = {k: next((m["inc"] for m in fr if m[f"dev_{k}"] is None), None) for k in ("405", "436", "546", "577")}
        part1[v["min_glass"]] = {"first": fr[0]["inc"], "last": fr[-1]["inc"], "n": len(fr), "rows_all_four": len(rows_),
                                 "i_min_green": i0, "vertex_all": f_all["vertex"], "vertex_5": f5["vertex"],
                                 "off_all": f_all["vertex"] - i0, "off_5": f5["vertex"] - i0, "gone_first_at": gone}
    out["part1"] = part1
    # the prism atlas: the table at the minimum, ways 1-3
    _man, pts = points(folder, idx, "prism")
    table, err1, dd3, w2, w3 = {}, [], [], {}, {}
    for i, v in enumerate(grid(specs["prism"])):
        fr = [m["meas"] for m in pts[i] if m.get("type") == "frame"]
        g = v["prism_glass"]
        b = PB.build({"glass": g})
        f = min(fr, key=lambda m: abs(m["inc"] - b["i_min"]))
        if v["prism_light"] == "lamp":
            lit = [m["inc"] for m in fr if m.get("dev_546") is not None]
            table[g] = {k: f.get(k) for k in ("inc", "dev_588", "dev_405", "dev_546", "dev_656", "spread", "light")}
            table[g]["green_lit"] = [min(lit), max(lit)]
        else:
            for k in ("405", "436", "546", "577"):
                dv = [m[f"dev_{k}"] for m in fr if m.get(f"dev_{k}") is not None]
                if dv:
                    err1.append(abs(nf(min(dv)) - float(PB.glass_n(g, W.LINES[k]))))
            fmin = min((m for m in fr if m.get("dev_546") is not None), key=lambda m: m["dev_546"])
            if fmin.get("dev_405") is not None:
                w2[g] = nf(fmin["dev_405"]) - float(PB.glass_n(g, W.LINES["405"]))
            fa = min(fr, key=lambda m: abs(m["inc"] - (fmin["inc"] + 10)))
            dd3.append(fa["dev_546"] - fmin["dev_546"])
            w3[g] = nf(fa["dev_546"]) - float(PB.glass_n(g, W.LINES["546"]))
            table[g + " hg light"] = f.get("light")
    out["prism"] = {"table": table, "way1_max": max(err1), "way2": w2, "way3_dd": [min(dd3), max(dd3)], "way3": w3}
    Path(a.out).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("slit_rows", "part1", "checks")}, indent=1, default=float))
    print(json.dumps(out["prism"], indent=1, default=float))
    print(json.dumps(out["index"], indent=1, default=float))


if __name__ == "__main__":
    main()
