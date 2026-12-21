# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S11: what the private build of ``s11_satellites`` holds, against the README's numbers.

For every atlas point: the checks' largest values per check id (and the point where it is reached), the failed
checks, the kinds, the play speeds; the files' sizes; Lab work's readings (division x round(value/division), as the
world's tests take them) and the fits of each part; the recordings' events.

Usage (Docker, snapshot at /lf, the build's recordings folder at /rec):
    python read_build.py --rec /rec
"""
import argparse
import gzip
import itertools
import json
import math
from pathlib import Path

import numpy as np

V = "s11_satellites"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rec", required=True, help="the build's recordings folder (holding s11_satellites/index.json)")
    a = ap.parse_args()
    from lfviz import headless, protocol, registry
    from s11_satellites import viz as VZ
    root = Path(a.rec) / V
    idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
    print(f"index: code_hash {idx.get('code_hash')}, made {idx.get('made')}; snapshot's registry code hash "
          f"{registry.code_hash(V) if hasattr(registry, 'code_hash') else '?'}")
    specs = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
    total = 0
    for r in idx["recordings"]:
        f = root / r["file"]
        total += f.stat().st_size
        print(f"recording {r['id']}: {f.stat().st_size} B")
    readings = {}
    for at in idx["atlases"]:
        aid = at["id"]
        mf = root / at["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
        files = [mf] + [mf.parent / p[0] for p in man["points"] if p and p[0]]
        if man.get("pool"):
            files.append(mf.parent / man["pool"]["file"])
        if man.get("base"):
            b = man["base"]
            files.append(mf.parent / (b["file"] if isinstance(b, dict) else b))
        size = sum(f.stat().st_size for f in set(files) if f.exists())
        total += size
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        spec = specs[aid]
        keys = [c.get("param") or c["id"] for c in spec["controls"]]
        grid = [dict(zip(keys, v)) for v in itertools.product(*[c["values"] for c in spec["controls"]])]
        worst, fails, kinds, largest = {}, [], {}, (0, None)
        rows = {}
        step = next((s for s in VZ.STEPS if "lab." + s["id"] == aid), None)
        for i, p in enumerate(man["points"]):
            pf = mf.parent / p[0]
            largest = max(largest, (pf.stat().st_size, i))
            msgs = [m for m, _b in headless.read_stream(gzip.decompress(pf.read_bytes()), pool=pool)]
            head = next(m for m in msgs if m.get("type") == "header")
            kinds[head.get("kind")] = kinds.get(head.get("kind"), 0) + 1
            last = {}
            for m in msgs:
                if m.get("type") == "check":
                    last[m["id"]] = m
            for cid, m in last.items():
                st = headless.check_state(m)
                if st not in ("ok", "info"):
                    fails.append((i, grid[i], cid, m.get("value"), m.get("ref")))
                if not m.get("info") and isinstance(m.get("value"), (int, float)):
                    v = abs(m["value"] / m["ref"] - 1) if (cid == "land_t" and m.get("ref")) else abs(m["value"])
                    if cid == "frame":
                        v = abs(m["value"] - m["ref"]) / m["ref"]
                    if v > worst.get(cid, (-1, None))[0]:
                        worst[cid] = (v, grid[i])
            if step:
                meas = [m for m in msgs if m.get("type") == "frame"][-1]["meas"]
                row = {}
                for iid in step["instruments"]:
                    d = VZ.INSTRUMENTS[iid]["division"]
                    row[iid] = d * round(meas[VZ.INSTRUMENTS[iid]["reads"]] / d)
                rows[tuple(grid[i].values())] = row
        readings[aid] = rows
        print(f"atlas {aid}: {len(man['points'])} points, {size / 1e6:.3f} MB, largest point {largest[0] / 1e3:.1f} kB "
              f"(#{largest[1]} {grid[largest[1]]}); kinds {kinds}; failed checks {len(fails)}")
        for f in fails[:10]:
            print(f"   FAIL {f}")
        for cid, (v, g) in sorted(worst.items()):
            print(f"   largest {cid:8s} {v:.3e} at {g}")
    print(f"world total {total / 1e6:.3f} MB")

    def fit0(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return float(x @ y / (x @ x))
    from lfphys.core.constants import GM_EARTH
    k0 = VZ.kepler_slope(GM_EARTH, "min")
    rows = readings.get("lab.kepler", {})
    for site in ("pole", "east"):
        pts = [r for (s, v), r in rows.items() if s == site]
        a3 = [((r["r_near"] + r["r_far"]) / 2) ** 3 for r in pts]
        k = fit0(a3, [r["clock_turn"] ** 2 for r in pts])
        km = fit0(a3, [r["clock_over"] ** 2 for r in pts])
        kf = fit0([r["r_far"] ** 3 for r in pts], [r["clock_turn"] ** 2 for r in pts])
        print(f"lab 1 {site}: star clock {k:.4f} ({k / k0 - 1:+.1e} of 4pi^2/GM = {k0:.4f}); mountain clock {km:.4f} "
              f"({100 * (km / k0 - 1):+.2f} %); r_far^3 {kf:.4f} ({100 * (kf / k0 - 1):+.2f} %)")
    rows = readings.get("lab.earth", {})
    if rows:
        kh = VZ.kepler_slope(GM_EARTH, "h")
        art = [rows[(w,)] for w in ("iss", "hubble", "geo")]
        a3 = [((r["r_near"] + r["r_far"]) / 2) ** 3 for r in art]
        k = fit0(a3, [r["clock_turn_h"] ** 2 for r in art])
        print(f"lab 2: the three satellites' slope from the readings {k:.7f} h^2/(10^3 km)^3; 4pi^2/GM_E {kh:.7f} "
              f"({k / kh - 1:+.1e}); readings: " + "; ".join(f"{w} {rows[(w,)]}" for w in ("iss", "hubble", "geo", "moon")))
        m = rows[("moon",)]
        km = m["clock_turn_h"] ** 2 / ((m["r_near"] + m["r_far"]) / 2) ** 3
        print(f"lab 2: the Moon's T^2/a^3 {km:.7f}: {100 * (km / kh - 1):+.3f} % from 4pi^2/GM_E")
    rows = readings.get("lab.jupiter", {})
    if rows:
        a3 = [((r["r_near_j"] + r["r_far_j"]) / 2) ** 3 for r in rows.values()]
        k = fit0(a3, [r["clock_turn_d"] ** 2 for r in rows.values()])
        gm = 4 * math.pi ** 2 * 1e27 / (k * 86400.0 ** 2)
        from lfphys.core import data as D
        print(f"lab 3: Jupiter's GM from the readings {gm:.6e} ({gm / D.PLANET_GM_JPL['Jupiter'][0] - 1:+.1e} of JPL's)")
    for r in idx["recordings"]:
        data = gzip.decompress((root / r["file"]).read_bytes())
        msgs = [protocol.peek_meta(m) for _o, m in protocol.iter_stream(data, len(protocol.MAGIC))]
        w = 0
        for m in msgs:
            if m.get("type") == "header":
                w += 1
                print(f"recording {r['id']} world {w}: {m.get('params')}")
            elif m.get("type") == "event" and m.get("kind") != "launch":
                d = m.get("data") or {}
                print(f"    {m['kind']:9s} t {m['t']:.6g}  " + ", ".join(f"{k} {v:.6g}" for k, v in d.items()
                                                                       if isinstance(v, (int, float))))
            elif m.get("type") == "event":
                d = m.get("data") or {}
                print(f"    launch    " + ", ".join(f"{k} {v:.6g}" for k, v in d.items() if isinstance(v, (int, float))))


if __name__ == "__main__":
    main()
