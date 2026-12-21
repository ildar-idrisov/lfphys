# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-AB4a (S04): the README's ranges read off the private build's atlases, every point (not the tests' subset).

For every point of Explore «Conical pendulum»: F_turn / F_cone − 1 at every frame after the first turn (the readout the
README says agrees «within 0.1 % for the steel ball, 0.3 % for the wooden one»), the radius at 30 s; Explore «Cut the
thread»: the angle to the radius at the landing; Lab work part 1: at the frame of the «timed» event, m·g·r/H against
m·4π²r/T² (gate), the gate's T with r and h of the frame (exact and to the instruments' divisions), the stopwatch's
20 turns against h₀ and against h then. Readings as the world's own test reads them (r₀, H, h to 1 mm, T to 1 ms, m to
0.01 g, the stopwatch to 0.01 s without reaction).

Usage (Docker, snapshot at /lf, the build at /rec):  python atlas_ways.py --rec /rec [--out FILE]
"""
import argparse
import gzip
import itertools
import json
import math
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec", help="the recordings folder of a private build (holds s04_circular_motion/)")
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

sys.path.insert(0, "/lf/visualizations/site")
import sitelib  # noqa: E402
from lfviz import headless, registry  # noqa: E402

V = "s04_circular_motion"
VIZ = registry.load(V)
SPECS = {s["id"]: s for s in registry.atlases_of(VIZ)}
G = float(__import__("s04_circular_motion.viz", fromlist=["G_TEXT"]).G_TEXT)

idx = json.loads((Path(args.rec) / V / "index.json").read_text())
have = {a["id"]: a for a in idx.get("atlases") or []}
want = sitelib.expected(sitelib.planned_world(V))
stale = [aid for aid, key in want["atlases"].items() if (have.get(aid) or {}).get("key") != key]


def grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def points(aid):
    mf = Path(args.rec) / V / have[aid]["file"]
    man = json.loads(mf.read_text())
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    out = {}
    for i, p in enumerate(man["points"]):
        if p and p[0]:
            out[i] = [m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
    return out


def rd(x, d):
    return d * round(x / d)


res = {"stale_keys": stale}
# --- cone -----------------------------------------------------------------------------------------------------------
cone = points("cone")
rows = []
for i, values in enumerate(grid(SPECS["cone"])):
    fr = [m for m in cone[i] if m.get("type") == "frame"]
    rel = [m["meas"]["F_turn"] / m["meas"]["F_cone"] - 1 for m in fr if m["meas"].get("F_turn")]
    last = fr[-1]["meas"]
    rows.append({**values, "max_abs_rel_pct": 100 * max(abs(x) for x in rel), "last_rel_pct": 100 * rel[-1],
                 "r30_over_r0_pct": 100 * (last["r"] / last["r0"] - 1), "turns": last["turns"]})
res["cone"] = rows
for ball in ("steel", "wood"):
    sel = [r for r in rows if r["ball"] == ball]
    res[f"cone_{ball}_max_abs_rel_pct_any_frame"] = max(r["max_abs_rel_pct"] for r in sel)
    res[f"cone_{ball}_max_abs_rel_pct_last_frame"] = max(abs(r["last_rel_pct"]) for r in sel)
# --- cut ------------------------------------------------------------------------------------------------------------
cut = points("cut")
angs = []
for i, values in enumerate(grid(SPECS["cut"])):
    ld = [m for m in cut[i] if m.get("type") == "event" and m.get("kind") == "landing"][0]["data"]
    angs.append({**values, "angle": ld["angle"], "flown": ld["flown"]})
res["cut"] = angs
res["cut_angle_range"] = [min(a["angle"] for a in angs), max(a["angle"] for a in angs)]
# --- lab part 1 -----------------------------------------------------------------------------------------------------
lab = points("lab.force")
lr = []
for i, values in enumerate(grid(SPECS["lab.force"])):
    msgs = lab[i]
    n = values["n_turns"]
    te = [m for m in msgs if m.get("type") == "event" and m.get("kind") == "timed"][0]["t"]
    f = next(m for m in msgs if m.get("type") == "frame" and m["t"] >= te - 1e-12)["meas"]
    r, H, h, h0 = rd(f["r0"], 1e-3), rd(f["H"], 1e-3), rd(f["h"], 1e-3), rd(f["h0"], 1e-3)
    Tg, m, Ts = rd(f["T_turn"], 1e-3), rd(f["m_kg"], 1e-5), rd(te, 0.01) / n
    Fg = m * 4 * math.pi ** 2 * r / Tg ** 2
    Fs = m * 4 * math.pi ** 2 * r / Ts ** 2
    Fh, FH, Fh0 = m * G * r / h, m * G * r / H, m * G * r / h0
    exact = (4 * math.pi ** 2 / f["T_turn"] ** 2) / (G / f["h"]) - 1
    lr.append({**values, "FH_vs_Fg_pct": 100 * (FH / Fg - 1), "Fg_vs_Fh_pct": 100 * (Fg / Fh - 1),
               "exact_gate_vs_h_pct": 100 * exact, "Fs_vs_Fh0_pct": 100 * (Fs / Fh0 - 1),
               "Fs_vs_Fh_pct": 100 * (Fs / Fh - 1), "r_end_over_r0_pct": 100 * (f["r"] / f["r0"] - 1)})
res["lab"] = lr
res["lab_FH_vs_Fg_range_pct"] = [min(x["FH_vs_Fg_pct"] for x in lr), max(x["FH_vs_Fg_pct"] for x in lr)]
for ball in ("steel", "wood"):
    sel = [x for x in lr if x["ball"] == ball]
    res[f"lab_{ball}_exact_gate_max_abs_pct"] = max(abs(x["exact_gate_vs_h_pct"]) for x in sel)
    res[f"lab_{ball}_read_gate_max_abs_pct"] = max(abs(x["Fg_vs_Fh_pct"]) for x in sel)
    s20 = [x for x in sel if x["n_turns"] == 20]
    res[f"lab_{ball}_20turns_Fs_vs_Fh0_range_pct"] = [min(x["Fs_vs_Fh0_pct"] for x in s20),
                                                      max(x["Fs_vs_Fh0_pct"] for x in s20)]
    s1 = [x for x in sel if x["n_turns"] == 1]
    res[f"lab_{ball}_1turn_stopwatch_Fs_vs_Fh_range_pct"] = [min(x["Fs_vs_Fh_pct"] for x in s1),
                                                             max(x["Fs_vs_Fh_pct"] for x in s1)]
print(json.dumps({k: v for k, v in res.items() if k not in ("cone", "cut", "lab")}, indent=1))
for r in rows:
    print("cone", r)
for x in lr:
    print("lab", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()})
if args.out:
    Path(args.out).write_text(json.dumps(res, indent=1))
