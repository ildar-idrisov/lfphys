# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31: every check of every point of a build of S31: the worst |rel| per id, the ones not ok, and the notes whose placeholder has
no value. Run with visualizations/site on PYTHONPATH: scan.py --rec DIR (the folder that holds s31_induction/)."""
import argparse, gzip, json, re, sys
from pathlib import Path
from lfviz import headless
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--rec", required=True); a = ap.parse_args()
root = Path(a.rec) / "s31_induction"; idx = json.loads((root / "index.json").read_text())
for at in idx["atlases"]:
    mf = root / at["file"]; man = json.loads(mf.read_text())
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    W = {}; bad = set(); n = 0; ph = {}; big = 0
    for p in man["points"]:
        if not p or not p[0]: continue
        n += 1; raw = (mf.parent / p[0]).read_bytes(); big = max(big, len(raw))
        for m, _b in headless.read_stream(gzip.decompress(raw), pool=pool):
            if m.get("type") == "check":
                w = W.setdefault(m["id"], [0, 0, m.get("tol")]); w[0] = max(w[0], abs(m.get("rel") or 0)); w[1] = max(w[1], abs(m.get("value") or 0))
                if m.get("ok") is False: bad.add(m["id"])
            for fld in ("note", "label", "text"):
                v = m.get(fld)
                if isinstance(v, dict):
                    need = set(re.findall(r"\{(\w+)[:}]", v.get("msgid", v.get("k", "")) or "")); have = set((v.get("args") or v.get("a") or {}))
                    if need - have: ph.setdefault((m.get("type"), m.get("id"), fld), [0, v])[0] += 1
                elif isinstance(v, str) and re.search(r"\{\w+[:}]", v): ph.setdefault((m.get("type"), m.get("id"), fld), [0, v])[0] += 1
    print(at["id"], n, "largest", big, "not ok", bad)
    for k, w in W.items(): print("   ", k, "rel %.2e val %.4g tol %s" % tuple(w))
    for k, v in ph.items(): print("  PLACEHOLDER", k, v)
