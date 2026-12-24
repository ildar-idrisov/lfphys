# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W08: scan every built S08 atlas point's checks (largest |rel| per check id) and the frames' readouts against
the review's own closed forms (incline zeroed hanging: the reference labels)."""
import argparse, gzip, json, math
from pathlib import Path
from lfviz import headless, protocol
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("rec"); a = ap.parse_args()
root = Path(a.rec) / "s08_simple_machines"
idx = json.loads((root / "index.json").read_text())
worst = {}
labels = []
for at in idx["atlases"]:
    mf = root / at["file"]; man = json.loads(mf.read_text())
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    base = [protocol.peek_meta(m) for _o, m in protocol.iter_stream(gzip.decompress((mf.parent / man["base"]["file"]).read_bytes()), len(protocol.MAGIC))] if man.get("base") else []
    for i, p in enumerate(man["points"]):
        msgs = list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool))
        metas = [m for m, _b in msgs]
        for m in metas:
            if m.get("type") == "check" and m.get("rel") is not None:
                k = (at["id"], m["id"]); worst[k] = max(worst.get(k, 0.0), abs(m["rel"]))
        frames = [m for m in metas if m.get("type") == "frame"]
        if at["id"] in ("lab.incline",) and frames:
            last = frames[-1]["meas"]
            labels.append((at["id"], i, last.get("F_mean"), last.get("F_mean_cf"), last.get("F_start"), last.get("F_start_cf"), last.get("W"), last.get("alpha")))
for k, v in sorted(worst.items()):
    print("worst", k, f"{v:.3g}")
for r in labels[:8]:
    print("lab", r)
