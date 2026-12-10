# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C02 (review R-S4a): the implementers' built sets of s24, s25 and s27 read back (no recomputation).

The built sets are mounted read-only at /rec24, /rec25, /rec27 (``REC24=… REC25=… REC27=… ./drun.sh …``). They were
made with a patched ``site/atlas.py``, so their keys do not match the clean repository's; this script says whether the
world's code hash recorded in each build is the working tree's (then the atlases are this code's outcomes).

(a) per world: the code hash of the build against the working tree's; per atlas: points, refused points and every
    distinct refusal text (rendered in English), the checks' counts by state, the failures, per check id the smallest
    margin tol − |rel| as a fraction of tol (and how many points it covers), the CPU and the size;
(b) the Watch recordings: every number the captions carry against the recording's own frames at the caption's moment
    and at the world's end, and the frames' check messages;
(c) the budget: sizes per atlas and world against RULES.md §10 (6 MB an atlas, 12 MB a world);
(d) the rheostats' currents: every point whose «rheostat» check (the winding's largest current against PHYWE's rating;
    the safety note's 0.95 A) is above 0.95 A, with the point's grid values.

Run: REC24=… REC25=… REC27=… ./drun.sh c02 python /lf/reviews/2026-12-10_internal_EX4-S24-S25-S27/c02_atlas_scan.py
"""
import argparse
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--worlds", default="s24_ohms_law:/rec24,s25_connections:/rec25,s27_emf_internal_resistance:/rec27",
                help="world:folder pairs, comma-separated")
a = ap.parse_args()

from lfphys.i18n import render  # noqa: E402
from lfviz import headless, registry  # noqa: E402


def en(x):
    try:
        return render(x)
    except Exception:  # noqa: BLE001
        return str(x)


def read_point(mf_dir, man, pool, fname):
    return [(m, b) for m, b in headless.read_stream(gzip.decompress((mf_dir / fname).read_bytes()), pool=pool)]


budget = {}
for pair in a.worlds.split(","):
    vid, folder = pair.split(":")
    root = Path(folder) / vid
    idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
    now = registry.code_hash(vid)
    print(f"=== {vid}: build code_hash {idx['code_hash']} — working tree {now} ({'same' if now == idx['code_hash'] else 'DIFFERENT'}); "
          f"recorder_hash {idx['recorder_hash']}; made {idx['made']}")
    tot_bytes = 0
    tot_cpu = 0.0
    for at in idx["atlases"]:
        mf = root / at["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        states = defaultdict(int)
        margin = {}
        fails = []
        nref = 0
        texts = set()
        largest = 0
        for i, p in enumerate(man["points"]):
            if not (p and p[0]):
                nref += 1
                continue
            largest = max(largest, p[1])
            for m, _b in read_point(mf.parent, man, pool, p[0]):
                if m.get("type") != "check":
                    continue
                st = headless.check_state(m)
                states[st] += 1
                if st == "failed":
                    fails.append((i, m["id"], m.get("value"), m.get("ref"), m.get("tol")))
                if st == "ok" and m.get("tol"):
                    if m.get("ok") is not None and m.get("rel") is None:
                        v = abs(m["value"] or 0.0)
                    else:
                        v = abs(m.get("rel") if m.get("rel") is not None else (m.get("value") or 0.0))
                    fr = (m["tol"] - v) / m["tol"]
                    if m["id"] not in margin or fr < margin[m["id"]][0]:
                        margin[m["id"]] = (fr, i, v, m["tol"])
        for r in man.get("refusals", []):
            texts.add(en(r))
        tot_bytes += at["bytes_gz"]
        tot_cpu += at.get("cpu_s", 0.0)
        print(f"  atlas {at['id']}: {len(man['points'])} points, {nref} refused, {at['bytes_gz'] / 1e6:.3f} MB (largest point "
              f"{largest / 1e3:.1f} kB), CPU {at.get('cpu_s', 0):.0f} s; checks {dict(states)}")
        for t in sorted(texts):
            print(f"    refusal: {t[:260]}")
        for f in fails[:10]:
            print(f"    FAILED point {f}")
        for cid, (fr, i, v, tol) in sorted(margin.items(), key=lambda kv: kv[1][0])[:6]:
            print(f"    smallest margin {cid}: {fr:.3f} of tol (|value| {v:.3g}, tol {tol:.3g}, point {i})")
    for r in idx["recordings"]:
        tot_bytes += r["bytes_gz"]
        tot_cpu += r.get("cpu_s", 0.0)
        print(f"  recording {r['id']}: {r['bytes_gz'] / 1e6:.3f} MB, checks {r['checks']}, captions {r.get('captions')}, "
              f"worlds {r.get('worlds')}")
    budget[vid] = (tot_bytes, tot_cpu)
    print(f"  world total {tot_bytes / 1e6:.3f} MB, CPU {tot_cpu:.0f} s")

    # (b) the Watch's captions against the recording's frames
    viz = registry.load(vid)
    for r in idx["recordings"]:
        spec = next(x for x in viz["recordings"] if x["id"] == r["id"])
        raw = gzip.decompress((root / r["file"]).read_bytes())
        msgs = [m for m, _b in headless.read_stream(raw)]
        frames, worlds = [], []
        for m in msgs:
            if m.get("type") == "header":
                worlds.append([])
            elif m.get("type") == "frame":
                worlds[-1].append(m)
                frames.append(m)
        checks = [m for m in msgs if m.get("type") == "check"]
        bad = [c["id"] for c in checks if headless.check_state(c) == "failed"]
        print(f"  [{r['id']}] {len(worlds)} worlds, {len(frames)} frames; failed checks {bad}")
        for c in spec.get("captions", []):
            print(f"    caption at {c['at']:g}: {en(c['text'])[:200]}")
        for k, w in enumerate(worlds):
            if not w:
                continue
            last = w[-1]
            meas = last.get("meas") or {}
            keep = {x: meas[x] for x in ("t_s", "U_V", "I_A", "U", "I", "T_el", "R_el", "E", "E_V") if x in meas}
            print(f"    world {k}: {len(w)} frames, last t {last['t']:.6g}: {keep}; readings {last.get('readings')}")

print("\n(d) the rheostats' largest currents above PHYWE's safety note (0.95 A)")
import itertools  # noqa: E402
for pair in a.worlds.split(","):
    vid, folder = pair.split(":")
    root = Path(folder) / vid
    idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
    specs = {x["id"]: x for x in registry.atlases_of(registry.load(vid))}
    for at in idx["atlases"]:
        mf = root / at["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        grid = list(itertools.product(*[c["values"] for c in specs[at["id"]]["controls"]]))
        rows = []
        for i, p in enumerate(man["points"]):
            if not (p and p[0]):
                continue
            for m, _b in read_point(mf.parent, man, pool, p[0]):
                if m.get("type") == "check" and m.get("id") == "rheostat" and (m.get("value") or 0) > 0.95:
                    rows.append((grid[i], round(m["value"], 3), m.get("ref"), "info" if m.get("info") else "check"))
                    break
        if rows:
            print(f"  {vid}/{at['id']}: {len(rows)} points; the winding's largest current (A), rating:")
            for r in rows:
                print(f"    {r}")

print("\n(c) the budget (RULES.md §10: 6 MB an atlas, 12 MB a world)")
for vid, (b, c) in budget.items():
    print(f"  {vid}: {b / 1e6:.2f} MB, CPU {c / 3600:.2f} h")
