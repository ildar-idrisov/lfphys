# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-E4a processing, the equivalence of the existing worlds: run every grid point of a world's atlases headless
(``site/atlas.py``'s ``run_point``) in the tree mounted at /lf and write one sha256 per point of its messages (meta as
canonical JSON, every blob's bytes with dtype and shape) to a JSON file, with the hashes of its measured fields.
Nothing is written into visualizations/recordings/. Usage (Docker, the tree read-only at /lf): python run_points.py
--world s26_lamp_circuit --out s26.json [--atlas ID] [--every K] [--jobs 4]."""
import argparse
import hashlib
import json
import sys
import time
from multiprocessing import Pool

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--world", default="s26_lamp_circuit")
ap.add_argument("--atlas", action="append", default=[])
ap.add_argument("--jobs", type=int, default=4)
ap.add_argument("--limit", type=int, default=0, help="only the first N points of each atlas (0: all)")
ap.add_argument("--every", type=int, default=1, help="only every k-th point of each atlas (after --limit)")
ap.add_argument("--list", action="store_true", help="only list the atlases and their sizes")
ap.add_argument("--out", required=True)
ap.add_argument("--dump", default="", help="also pickle the messages of these comma-separated '<atlas>:<i>' points")
a = ap.parse_args()

sys.path.insert(0, "/lf/visualizations/site")
import numpy as np  # noqa: E402
import atlas as A  # noqa: E402


def _feed(h, x):
    if isinstance(x, np.ndarray):
        h.update(f"nd|{x.dtype.str}|{x.shape}|".encode())
        h.update(np.ascontiguousarray(x).tobytes())
    elif isinstance(x, (bytes, bytearray, memoryview)):
        h.update(b"b|" + bytes(x))
    elif isinstance(x, dict):
        h.update(b"{")
        for k in sorted(x, key=str):
            h.update(f"k|{k}|".encode())
            _feed(h, x[k])
        h.update(b"}")
    elif isinstance(x, (list, tuple)):
        h.update(b"[")
        for v in x:
            _feed(h, v)
        h.update(b"]")
    else:
        h.update(("j|" + json.dumps(x, sort_keys=True, default=repr)).encode())


def one(job):
    vid, aid, i, values = job
    spec = SPECS[aid]
    t0 = time.process_time()
    h = hashlib.sha256()
    try:
        msgs, _oc = A.run_point(vid, spec, values, log=lambda *x: None)
        fields = {}
        for m, b in msgs:
            _feed(h, m)
            _feed(h, b)
            for key in ("meas", "meas_note"):
                if isinstance(m.get(key), dict):
                    for k, v in m[key].items():
                        fields.setdefault(f"{key}.{k}", []).append(v)
        fh = {k: hashlib.sha256(json.dumps(v, sort_keys=True, default=repr).encode()).hexdigest()[:16]
              for k, v in fields.items()}
        last = {k: v[-1] for k, v in fields.items()}
        status = "ok"
        if f"{aid}:{i}" in DUMP:
            import pickle
            with open(f"{a.out}.{aid}.{i}.pkl", "wb") as f:
                pickle.dump(msgs, f)
    except Exception as e:  # a refusal is an outcome too
        h.update(f"{type(e).__name__}|{e}".encode())
        status = type(e).__name__
        fh, last = {}, {}
    return aid, i, h.hexdigest(), status, time.process_time() - t0, fh, last


viz = A.registry.load(a.world)
SPECS = {s["id"]: s for s in A.registry.atlases_of(viz)}
DUMP = set(x for x in a.dump.split(",") if x)
jobs = []
for aid, spec in SPECS.items():
    if a.atlas and aid not in a.atlas:
        continue
    names = [c["param"] for c in spec["controls"]]
    pts = A.grid(spec["controls"])
    if a.list:
        print(aid, len(pts), names, file=sys.stderr)
        continue
    if a.limit:
        pts = pts[: a.limit]
    idx = list(range(len(pts)))[:: max(1, a.every)]
    jobs += [(a.world, aid, i, dict(zip(names, pts[i]))) for i in idx]
print(f"{len(jobs)} points", file=sys.stderr, flush=True)
if a.list:
    sys.exit(0)
res = {}
with Pool(a.jobs) as pool:
    for n, (aid, i, hx, st, cpu, fh, last) in enumerate(pool.imap_unordered(one, jobs, chunksize=1)):
        res[f"{aid}:{i}"] = {"sha256": hx, "status": st, "cpu_s": round(cpu, 2), "fields": fh,
                             "last": json.loads(json.dumps(last, default=repr))}
        if n % 25 == 0:
            print(f"{n + 1}/{len(jobs)}", file=sys.stderr, flush=True)
            json.dump(res, open(a.out + ".partial", "w"), indent=1, sort_keys=True)
json.dump(res, open(a.out, "w"), indent=1, sort_keys=True)
print("done", len(res), file=sys.stderr)
