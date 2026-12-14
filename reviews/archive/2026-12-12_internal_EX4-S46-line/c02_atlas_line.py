# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C02 (review R-S4c): the implementers' built set of s46 read back (no recomputation), the «Power line» atlas above all.

The built recordings folder is mounted read-only at /rec46 (``REC46=… ./drun.sh …``).

(a) the build's world code hash against the working tree's (then the atlas is this code's outcome), the recorder hash;
(b) per «Power line» point: the last frame's readouts, every check (state, value, ref, tol, margin), the solver's
    numbers the header carries (the filament's thermal time, the rheostat, the leakage), the header's closed forms;
(c) the README's table (EN and RU) parsed and set against the atlas, cell by cell, at the README's digits;
(d) the sizes: every atlas and recording, the world against ``sitelib.BUDGET`` (12 MB target, 25 MB limit), the line
    atlas's points; the CPU the build's index states;
(e) the points' headers (netlist, slots) and frames' currents written to /out/c02_line_points.json for c04 (the
    schematic), when /out is mounted.

Run: REC46=… SCRATCH=… ./drun.sh c02 python /lf/reviews/2026-12-12_internal_EX4-S46-line/c02_atlas_line.py
"""
import argparse
import gzip
import itertools
import json
import os
import re
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec46", help="the built recordings folder (default /rec46)")
ap.add_argument("--out", default="/out/c02_line_points.json", help="where to write the points for c04")
a = ap.parse_args()

sys.path.insert(0, "/lf/visualizations/site")
import sitelib  # noqa: E402
from lfphys.i18n import render  # noqa: E402
from lfviz import headless, registry  # noqa: E402

V = "s46_oscillating_circuit"
root = Path(a.rec) / V
idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
now = registry.code_hash(V)
print(f"(a) build code_hash {idx['code_hash']} — working tree {now} ({'same' if now == idx['code_hash'] else 'DIFFERENT'});"
      f" recorder_hash {idx['recorder_hash']} — tree {sitelib.recorder_hash()}; made {idx['made']}")
try:
    want = {x["id"]: x["key"] for x in sitelib.planned_world(V)["atlases"]}
    print("    atlas keys against the tree's plan:",
          {x["id"]: ("same" if want.get(x["id"]) == x["key"] else "DIFFERENT") for x in idx["atlases"]})
except Exception as e:  # noqa: BLE001
    print("    plan not computed:", type(e).__name__, e)


def en(x):
    try:
        return render(x)
    except Exception:  # noqa: BLE001
        return str(x)


ent = next(x for x in idx["atlases"] if x["id"] == "line")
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
    """A delta header merged with the screen's base header ({...base, ...delta}, the $-keys and dropped keys out)."""
    if not h.get("$delta"):
        return h
    out = {**base_hd, **h}
    for k in h.get("$drop", []):
        out.pop(k, None)
    return {k: v for k, v in out.items() if not k.startswith("$")}


print(f"\n(b) the line atlas: {len(man['points'])} points (grid {len(grid)}), {ent['bytes_gz'] / 1e6:.4f} MB, "
      f"CPU {ent.get('cpu_s', 0):.0f} s")
points = {}
out_points = []
for i, (g, p) in enumerate(zip(grid, man["points"])):
    if not (p and p[0]):
        print(f"  point {i} {g}: REFUSED/absent")
        continue
    msgs = [(m, b) for m, b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
    hd = full_header(next(m for m, _ in msgs if m.get("type") == "header"))
    frames = [m for m, _ in msgs if m.get("type") == "frame"]
    checks = [m for m, _ in msgs if m.get("type") == "check"]
    last = frames[-1]["meas"]
    key = (g["tr"], float(g["rl"]), int(g["lp"]))
    points[key] = {"meas": last, "checks": checks, "bench": hd.get("bench", {}), "nframes": len(frames),
                   "size": p[1]}
    out_points.append({"params": g, "netlist": hd["circuit"]["netlist"], "slots": hd["circuit"]["slots"],
                       "frames": [{"t": f["circuit"]["t"], "i": f["circuit"]["i"]} for f in frames],
                       "meas": last, "closed": hd.get("bench", {}).get("closed", {})})
    b = hd.get("bench", {})
    print(f"  p{i} {key}: {len(frames)} frames, {p[1] / 1e3:.1f} kB; tau_filament {b.get('tau_filament')} s; "
          f"rheostat {b.get('rheostat')}; leakage {b.get('leakage')}")
    print("     meas: " + ", ".join(f"{k} {v:.6g}" if isinstance(v, float) else f"{k} {v}" for k, v in last.items()
                                    if k not in ("t_s", "u_sup", "u_lamp", "T_f")))
    for c in checks:
        st = headless.check_state(c)
        rel = c.get("rel")
        tol = c.get("tol")
        marg = ""
        if tol and st == "ok":
            v = abs(rel) if rel is not None else abs(c.get("value") or 0.0)
            marg = f", margin {(tol - v) / tol:.3f} of tol"
        print(f"     check {c['id']:<18} {st:<6} value {c.get('value')!s:<24} ref {c.get('ref')!s:<24} rel "
              f"{rel if rel is None else f'{rel:+.3e}'} tol {tol}{marg}")
    for m, cf in b.get("closed", {}).items():
        print(f"     closed[{m}]: " + ", ".join(f"{k} {v}" for k, v in cf.items()))

# --- (c) the README's table against the atlas ---
print("\n(c) the README's table against the atlas (each cell: direct / through the transformers)")
COLS = [("U_lamp", None), ("light_pct", None), ("I_line", None), ("P_line", None), ("P_xfmr", "x"),
        ("P_lamps", None), ("eff", None)]


def num(s):
    s = s.strip().replace(",", ".").replace("·10", "e").replace("⁻", "-")
    s = s.translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"))
    return float(s)


def agree(txt, val):
    """The README's number against the atlas's at the README's own digits (half a unit of the last digit shown)."""
    t = txt.strip().replace(",", ".")
    m = re.match(r"^([0-9.]+)(?:·10([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+))?$", t)
    if not m:
        return None
    mant = m.group(1)
    dec = len(mant.split(".")[1]) if "." in mant else 0
    exp = num("1·10" + m.group(2)) if m.group(2) else 1.0
    return abs(float(mant) * exp - val) <= 0.5 * 10 ** (-dec) * exp * (1 + 1e-9)


for fn in ("README.md", "README.ru.md"):
    text = (Path("/lf/visualizations") / V / fn).read_text(encoding="utf-8")
    rows = [ln for ln in text.splitlines() if re.match(r"^\| (0|10|47|100) (Ω|Ом) \| [12] \|", ln)]
    bad = 0
    for ln in rows:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        R, n = float(cells[0].split()[0]), int(cells[1])
        for (col, kind), cell in zip(COLS, cells[2:]):
            parts = [cell] if kind == "x" else cell.split(" / ")
            vals = [points[("xfmr", R, n)]["meas"][col]] if kind == "x" else \
                [points[("direct", R, n)]["meas"].get(col), points[("xfmr", R, n)]["meas"].get(col)]
            for ptxt, v in zip(parts, vals):
                ok = agree(ptxt, v)
                if not ok:
                    bad += 1
                    print(f"  {fn}: {R:g} Ω, {n} lamp(s), {col}: README «{ptxt}» — atlas {v:.6g}"
                          + (" (not parsed)" if ok is None else ""))
    print(f"  {fn}: {len(rows)} rows, {bad} cells off")

# the README's prose numbers (one lamp, 47 Ω and 0 Ω), the closed forms at 47 Ω, and the largest gap run/closed form
d47, x47 = points[("direct", 47.0, 1)], points[("xfmr", 47.0, 1)]
print(f"\n  prose: direct 47 Ω U_lamp {d47['meas']['U_lamp']:.4g} V, U_supply {d47['meas']['U_supply']:.4g} V, "
      f"light {d47['meas']['light_pct']:.3g} %, P_line {d47['meas']['P_line']:.4g} W, P_lamps {d47['meas']['P_lamps']:.4g} W;"
      f" xfmr 47 Ω U_lamp {x47['meas']['U_lamp']:.4g} V, light {x47['meas']['light_pct']:.3g} %, "
      f"P_line {x47['meas']['P_line']:.4g} W")
gap = []
for k, p in points.items():
    for c in p["checks"]:
        if c["id"] in ("lamp_closed", "lamp_magnetising"):
            gap.append((abs(c["value"] / c["ref"] - 1), k, c["id"]))
        if c["id"] in ("lamp_ideal", "lamp_series") and k == ("xfmr", 47.0, 1):
            print(f"  xfmr 47 Ω 1 lamp {c['id']}: {c['ref']:.4g} V")
gap.sort(reverse=True)
print("  largest |run/closed − 1|: " + "; ".join(f"{k} {cid} {g:.2e}" for g, k, cid in gap[:4]))
print("  direct points' |run/closed − 1|: " + ", ".join(
    f"{k[1]:g}/{k[2]} {g:.1e}" for g, k, cid in sorted(gap, key=lambda z: z[1]) if cid == "lamp_closed"))
print("  xfmr points' |run/closed − 1|: " + ", ".join(
    f"{k[1]:g}/{k[2]} {g:.1e}" for g, k, cid in sorted(gap, key=lambda z: z[1]) if cid == "lamp_magnetising"))
print("  the filament's ripple (T_max − T_min)/2 per point: " + ", ".join(
    f"{k[0][0]}{k[1]:g}/{k[2]} ±{(p['meas'].get('T_max', 0) or 0):.0f}" for k, p in sorted(points.items())
    if "T_max" in p["meas"]) or "(T_max not among the readouts)")

# --- (d) sizes ---
print("\n(d) sizes (gzip, decimal MB)")
tot = 0
for x in idx["atlases"]:
    tot += x["bytes_gz"]
    print(f"  atlas {x['id']:<13} {x['bytes_gz'] / 1e6:7.3f} MB  CPU {x.get('cpu_s', 0):7.0f} s")
for r in idx["recordings"]:
    tot += r["bytes_gz"]
    print(f"  recording {r['id']:<9} {r['bytes_gz'] / 1e6:7.3f} MB")
print(f"  world {tot / 1e6:.3f} MB against the target {sitelib.BUDGET['world'][0] / 1e6:g} MB and the limit "
      f"{sitelib.BUDGET['world'][1] / 1e6:g} MB; the line atlas {ent['bytes_gz'] / 1e6:.3f} MB (design §6: 0.25 MB), "
      f"largest point {max(p['size'] for p in points.values()) / 1e3:.1f} kB; CPU of the build "
      f"{sum(x.get('cpu_s', 0) for x in idx['atlases']) / 3600:.2f} h")

if os.path.isdir(os.path.dirname(a.out)):
    Path(a.out).write_text(json.dumps({V: out_points}), encoding="utf-8")
    print(f"\n(e) {len(out_points)} points written to {a.out}")
