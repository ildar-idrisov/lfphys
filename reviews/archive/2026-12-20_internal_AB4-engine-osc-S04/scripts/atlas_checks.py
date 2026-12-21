# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-AB4a (S04): the checks' values over every built point (README §4, §5): the drag-free turn's relative
error, the energy balance's largest residual, the history force's bound over the drags' loss, the thread's share outside
its correlation's range, the ball's largest Reynolds number; and the largest sinking of the ball below its starting
height at the lab's «timed» event (a light gate's beam at the start height is missed once it exceeds the ball's radius).

Usage (Docker, snapshot at /lf, the build at /rec):  python atlas_checks.py --rec /rec [--out FILE]
"""
import argparse
import gzip
import itertools
import json
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec", help="the recordings folder of a private build")
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

from lfviz import headless, registry  # noqa: E402

V = "s04_circular_motion"
VIZ = registry.load(V)
SPECS = {s["id"]: s for s in registry.atlases_of(VIZ)}
idx = json.loads((Path(args.rec) / V / "index.json").read_text())
have = {a["id"]: a for a in idx.get("atlases") or []}
RB = 0.0127


def grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def points(aid):
    mf = Path(args.rec) / V / have[aid]["file"]
    man = json.loads(mf.read_text())
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    return {i: [m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
            for i, p in enumerate(man["points"]) if p and p[0]}


out = {}
agg = {}
for aid in ("cone", "lab.force", "cut"):
    pts = points(aid)
    for i, values in enumerate(grid(SPECS[aid])):
        for m in pts[i]:
            if m.get("type") != "check":
                continue
            k = m["id"]
            v = m.get("rel") if m.get("rel") is not None else m.get("value")
            if isinstance(v, (int, float)):
                a = agg.setdefault(k, {"min": v, "max": v, "n": 0})
                a["min"], a["max"], a["n"] = min(a["min"], v), max(a["max"], v), a["n"] + 1
out["checks"] = agg
# the light gate: the ball's sinking and the radius's shrinking at the «timed» event of the lab
lab = points("lab.force")
miss = []
for i, values in enumerate(grid(SPECS["lab.force"])):
    msgs = lab[i]
    te = [m for m in msgs if m.get("type") == "event" and m.get("kind") == "timed"][0]["t"]
    laps = [m for m in msgs if m.get("type") == "event" and m.get("kind") == "lap"]
    f = next(m for m in msgs if m.get("type") == "frame" and m["t"] >= te - 1e-12)["meas"]
    lastlap = [x for x in laps if x["t"] <= te + 1e-9][-1]["data"]
    sink = lastlap["h"] - f["h0"]
    inward = f["r0"] - lastlap["r"]
    miss.append({**values, "sink_mm": 1e3 * sink, "inward_mm": 1e3 * inward, "beam_missed": sink > RB})
out["lab_gate"] = miss
out["lab_gate_missed"] = [x for x in miss if x["beam_missed"]]
print(json.dumps(out["checks"], indent=1))
for x in miss:
    print(x)
if args.out:
    Path(args.out).write_text(json.dumps(out, indent=1))
