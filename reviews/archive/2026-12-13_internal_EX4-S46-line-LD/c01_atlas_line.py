# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C01 (review R-S4d): the implementers' built «Power line» atlas (LD's VP3.4.5.8 bench) read back, no recomputation.

The built recordings folder is mounted read-only at /rec46.

(a) the build's world code hash against the reviewed tree's, the atlas key against the tree's plan;
(b) per grid point (transmission × R_line × U_set, 24): refused (with the refusal's text) or shown; for a shown point
    the last frame's readouts, the header's lamp, leakage, the thermal time and closed forms, and every check (state,
    value, ref, rel, tol, the margin);
(c) a table of the shown points: U_lamp, P/P_rated, T_lamp (mean), T_max, the ripple, the second method's gap;
(d) the points written to /out/c01_points.json (for c03) when /out is mounted.

Run: REC46=… SCRATCH=… ./drun.sh c01 python /rv/c01_atlas_line.py
"""
import argparse
import gzip
import itertools
import json
import os
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec46", help="the built recordings folder (default /rec46)")
ap.add_argument("--out", default="/out/c01_points.json", help="where to write the points (default /out/c01_points.json)")
a = ap.parse_args()

sys.path.insert(0, "/lf/visualizations/site")
import sitelib  # noqa: E402
from lfphys.i18n import render  # noqa: E402
from lfviz import headless, registry  # noqa: E402

V = "s46_oscillating_circuit"
root = Path(a.rec) / V
idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
now = registry.code_hash(V)
print(f"(a) build code_hash {idx['code_hash']} — reviewed tree {now} ({'same' if now == idx['code_hash'] else 'DIFFERENT'});"
      f" recorder_hash {idx['recorder_hash']} — tree {sitelib.recorder_hash()}; made {idx.get('made')}")
ent = next(x for x in idx["atlases"] if x["id"] == "line")
try:
    want = {x["id"]: x["key"] for x in sitelib.planned_world(V)["atlases"]}
    print(f"    line atlas key {ent['key']} — tree's plan {want.get('line')} "
          f"({'same' if want.get('line') == ent['key'] else 'DIFFERENT'})")
except Exception as e:  # noqa: BLE001
    print("    plan not computed:", type(e).__name__, e)
mf = root / ent["file"]
man = json.loads(mf.read_text(encoding="utf-8"))
pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
spec = next(s for s in registry.atlases_of(registry.load(V)) if s["id"] == "line")
grid = [dict(zip([c["param"] for c in spec["controls"]], v))
        for v in itertools.product(*[c["values"] for c in spec["controls"]])]
base_hd = None
if man.get("base"):
    base_hd = next(m for m, _ in headless.read_stream(gzip.decompress((mf.parent / man["base"]["file"]).read_bytes()),
                                                         pool=pool) if m.get("type") == "header")


def full_header(h):
    if not h.get("$delta"):
        return h
    out = {**base_hd, **h}
    for k in h.get("$drop", []):
        out.pop(k, None)
    return {k: v for k, v in out.items() if not k.startswith("$")}


print(f"\n(b) {len(man['points'])} points (grid {len(grid)}), {ent['bytes_gz'] / 1e6:.4f} MB, CPU {ent.get('cpu_s', 0):.0f} s;"
      f" checks {man.get('checks')}")
refusals = man.get("refusals", [])
rows, out = [], []
for i, (g, p) in enumerate(zip(grid, man["points"])):
    key = (g["tr"], float(g["rl"]), float(g["us"]))
    if not (p and p[0]):
        r = refusals[p[2] - 1] if p and p[2] and p[2] - 1 < len(refusals) else None
        print(f"  p{i} {key}: REFUSED — {render(r) if r else '?'}")
        out.append({"key": key, "refused": True, "refusal": r})
        continue
    msgs = list(headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool))
    hd = full_header(next(m for m, _ in msgs if m.get("type") == "header"))
    frames = [m for m, _ in msgs if m.get("type") == "frame"]
    checks = [m for m, _ in msgs if m.get("type") == "check"]
    last = frames[-1]["meas"]
    b = hd.get("bench", {})
    Tf = [f["meas"].get("T_f") for f in frames if f.get("meas", {}).get("T_f") is not None]
    print(f"  p{i} {key}: {len(frames)} frames, {p[1] / 1e3:.1f} kB; tau {b.get('tau_filament')} s; lamp {b.get('lamp')};"
          f" leakage {b.get('leakage')}; C_line {b.get('C_line')}")
    print("     meas: " + ", ".join(f"{k} {v:.6g}" if isinstance(v, float) else f"{k} {v}" for k, v in last.items()
                                    if k not in ("t_s", "u_lamp", "T_f")))
    cs = {}
    for c in checks:
        st = headless.check_state(c)
        tol, rel = c.get("tol"), c.get("rel")
        marg = ""
        if tol and st == "ok":
            v = abs(rel) if rel is not None else abs(c.get("value") or 0.0)
            marg = f", margin {(tol - v) / tol:.3f} of tol"
        cs[c["id"]] = {"state": st, "value": c.get("value"), "ref": c.get("ref"), "tol": tol}
        print(f"     check {c['id']:<18} {st:<6} value {c.get('value')!s:<22} ref {c.get('ref')!s:<22} rel "
              f"{rel if rel is None else f'{rel:+.3e}'} tol {tol}{marg}")
    for m, cf in b.get("closed", {}).items():
        print(f"     closed[{m}]: " + ", ".join(f"{k} {v}" for k, v in cf.items()))
    sec = cs.get("lamp_ripple") or cs.get("lamp_closed")
    gap = sec["value"] / sec["ref"] - 1 if sec else float("nan")
    rows.append((key, last.get("U_lamp"), last.get("P_rated"), last.get("T_lamp"), max(Tf) if Tf else None,
                 (max(Tf) - min(Tf)) / 2 if Tf else None, gap, last.get("light_pct")))
    out.append({"key": key, "refused": False, "meas": last, "checks": cs, "bench": b, "T_f": Tf})

print("\n(c) the shown points (T_max, ripple: over the frames' T_f, 2 periods sampled at the frame rate)")
print(f"  {'point':<24} {'U_lamp':>8} {'P/0.25W':>8} {'T_mean':>8} {'T_max':>8} {'±ripple':>8} {'gap 2nd':>10} {'light%':>9}")
for k, u, pr, tm, tx, rp, gp, lp in rows:
    print(f"  {str(k):<24} {u:8.4f} {pr:8.3f} {tm:8.1f} {tx if tx is None else f'{tx:8.1f}'} "
          f"{rp if rp is None else f'{rp:8.1f}'} {gp:+10.2e} {lp:9.3g}")
if os.path.isdir(os.path.dirname(a.out)):
    Path(a.out).write_text(json.dumps(out), encoding="utf-8")
    print(f"\n(d) {len(out)} points written to {a.out}")
