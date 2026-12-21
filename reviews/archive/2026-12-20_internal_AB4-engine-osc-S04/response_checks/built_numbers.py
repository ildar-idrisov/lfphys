# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to R-AB4a (S04): the README's numbers read off a build of s04 after the processing, every point.

* Explore «Conical pendulum» (S-3): m·4π²r/T² against m·g·r/h at every frame after the first turn and at the last one,
  per ball; the radius after 30 s.
* Lab work part 1 (S-1, S-5, N-4, ways 1–6): the instruments read as the world's test reads them — r₀, H, h to 1 mm, the
  balance to 0.01 g, the stopwatch stopped at the «timed» event (no reaction), the light gate's display to 1 ms at the
  first frame at or after that event where the gate shows a period (its first period is the second turn); the gate's
  state at the «timed» event: «fresh» (its last period ends at the last pass), «stale» (the ball has passed clear of the
  beam since: the timer keeps an older period), «none» (no period at all).
* The checks' ranges over every point (the history bound, the energy balance, the drag-free turn, the Earth).

Usage (Docker, the repository at /lf, a build at --rec):  python built_numbers.py --rec /rec [--out FILE]
"""
import argparse
import gzip
import itertools
import json
import math
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec", help="the recordings folder of a build (holds s04_circular_motion/)")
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
have_r = {r["id"]: r for r in idx.get("recordings") or []}
want = sitelib.expected(sitelib.planned_world(V))
stale = [k for k, key in want["atlases"].items() if (have.get(k) or {}).get("key") != key] + \
    [k for k, key in want["recordings"].items() if (have_r.get(k) or {}).get("key") != key]


def grid(spec):
    return [dict(zip([c["param"] for c in spec["controls"]], v))
            for v in itertools.product(*[c["values"] for c in spec["controls"]])]


def points(aid):
    mf = Path(args.rec) / V / have[aid]["file"]
    man = json.loads(mf.read_text())
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    return {i: [m for m, _b in headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)]
            for i, p in enumerate(man["points"]) if p and p[0]}


def rd(x, d):
    return d * round(x / d)


def ev(msgs, kind):
    return [m for m in msgs if m.get("type") == "event" and m.get("kind") == kind]


res = {"stale_keys": stale, "keys": {k: (have.get(k) or have_r.get(k) or {}).get("key") for k in
                                     list(want["atlases"]) + list(want["recordings"])}}
# --- cone (S-3) -----------------------------------------------------------------------------------------------------
cone = points("cone")
rows = []
for i, values in enumerate(grid(SPECS["cone"])):
    fr = [m for m in cone[i] if m.get("type") == "frame"]
    rel = [m["meas"]["F_turn"] / m["meas"]["F_cone"] - 1 for m in fr if m["meas"].get("F_turn")]
    last = fr[-1]["meas"]
    rows.append({**values, "max_abs_rel_pct": 100 * max(abs(x) for x in rel), "last_rel_pct": 100 * rel[-1],
                 "r30_over_r0_pct": 100 * (last["r"] / last["r0"] - 1), "h30_minus_h0_mm": 1e3 * (last["h"] - last["h0"]),
                 "gate_last": last.get("T_gate"), "gate_misses_from":
                     next((e["data"]["k"] for e in ev(cone[i], "gate") if not e["data"]["hit"]), None)})
res["cone"] = rows
for ball in ("steel", "wood"):
    sel = [r for r in rows if r["ball"] == ball]
    res[f"cone_{ball}_max_abs_rel_pct_any_frame"] = max(r["max_abs_rel_pct"] for r in sel)
    res[f"cone_{ball}_max_abs_rel_pct_last_frame"] = max(abs(r["last_rel_pct"]) for r in sel)
    res[f"cone_{ball}_r30_range_pct"] = [min(r["r30_over_r0_pct"] for r in sel), max(r["r30_over_r0_pct"] for r in sel)]
    res[f"cone_{ball}_sink30_max_mm"] = max(r["h30_minus_h0_mm"] for r in sel)
# --- lab part 1 -----------------------------------------------------------------------------------------------------
lab = points("lab.force")
lr = []
for i, values in enumerate(grid(SPECS["lab.force"])):
    msgs = lab[i]
    n = values["n_turns"]
    te = ev(msgs, "timed")[0]["t"]
    frames = [m for m in msgs if m.get("type") == "frame"]
    f = next(m for m in frames if m["t"] >= te - 1e-12)
    gates = [e for e in ev(msgs, "gate") if e["t"] <= te + 1e-9]
    allg = ev(msgs, "gate")
    misses = [e["data"]["k"] for e in allg if not e["data"]["hit"]]
    fg = next((m for m in frames if m["t"] >= te - 1e-12 and m["meas"].get("T_gate") is not None), None)
    meas = f["meas"]
    r, H, h, h0 = rd(meas["r0"], 1e-3), rd(meas["H"], 1e-3), rd(meas["h"], 1e-3), rd(meas["h0"], 1e-3)
    m_, Ts = rd(meas["m_kg"], 1e-5), rd(te, 0.01) / n
    Tturn = meas["T_turn"]
    row = {**values, "first_miss": misses[0] if misses else None, "sink_mm": 1e3 * (meas["h"] - meas["h0"]),
           "inward_mm": 1e3 * (meas["r0"] - meas["r"])}
    row["FH_vs_Fturn_pct"] = 100 * ((m_ * G * r / H) / (m_ * 4 * math.pi ** 2 * r / rd(Tturn, 1e-3) ** 2) - 1)
    Fs, Fh, Fh0 = m_ * 4 * math.pi ** 2 * r / Ts ** 2, m_ * G * r / h, m_ * G * r / h0
    row.update(Fs_vs_Fh0_pct=100 * (Fs / Fh0 - 1), Fs_vs_Fh_pct=100 * (Fs / Fh - 1))
    if fg is None:
        row["gate"] = "none"
    else:
        gm = fg["meas"]
        Tg = rd(gm["T_gate"], 1e-3)
        hg = rd(gm["h"], 1e-3)
        Fg = m_ * 4 * math.pi ** 2 * r / Tg ** 2
        last_pass_hit = bool(allg and [e for e in allg if e["t"] <= fg["t"] + 1e-9][-1]["data"]["hit"])
        # «fresh» when the gate's last event by then is an interruption, else its display is an older period
        row["gate"] = "fresh" if last_pass_hit else "stale"
        row["gate_at_s"] = fg["t"]
        row["Fg_vs_Fh_pct"] = 100 * (Fg / (m_ * G * r / hg) - 1)
        row["Fg_exact_vs_h_pct"] = 100 * ((4 * math.pi ** 2 / gm["T_gate"] ** 2) / (G / gm["h"]) - 1)
        row["FH_vs_Fg_pct"] = 100 * ((m_ * G * r / rd(gm["H"], 1e-3)) / Fg - 1)
        row["Tgate_minus_Tturn_ms"] = 1e3 * (gm["T_gate"] - gm["T_turn"])
    lr.append(row)
res["lab"] = lr
res["lab_FH_vs_Fturn_range_pct"] = [min(x["FH_vs_Fturn_pct"] for x in lr), max(x["FH_vs_Fturn_pct"] for x in lr)]
fr_ = [x for x in lr if x["gate"] != "none"]
res["lab_FH_vs_Fg_range_pct"] = [min(x["FH_vs_Fg_pct"] for x in fr_), max(x["FH_vs_Fg_pct"] for x in fr_)]
res["lab_gate_states"] = {s: sum(1 for x in lr if x["gate"] == s) for s in ("fresh", "stale", "none")}
res["lab_gate_not_fresh"] = [{k: x[k] for k in ("l_m", "r_m", "ball", "n_turns", "gate", "first_miss")}
                             for x in lr if x["gate"] != "fresh"]
for ball in ("steel", "wood"):
    sel = [x for x in lr if x["ball"] == ball]
    fresh = [x for x in sel if x["gate"] == "fresh"]
    res[f"lab_{ball}_fresh_gate_exact_max_abs_pct"] = max(abs(x["Fg_exact_vs_h_pct"]) for x in fresh) if fresh else None
    res[f"lab_{ball}_fresh_gate_read_max_abs_pct"] = max(abs(x["Fg_vs_Fh_pct"]) for x in fresh) if fresh else None
    stl = [x for x in sel if x["gate"] == "stale"]
    res[f"lab_{ball}_stale_gate_read_range_pct"] = ([min(x["Fg_vs_Fh_pct"] for x in stl), max(x["Fg_vs_Fh_pct"] for x in stl)]
                                                    if stl else None)
    for nn in (1, 10, 20):
        s = [x for x in fresh if x["n_turns"] == nn]
        res[f"lab_{ball}_n{nn}_fresh_exact_max_abs_pct"] = max(abs(x["Fg_exact_vs_h_pct"]) for x in s) if s else None
    s20 = [x for x in sel if x["n_turns"] == 20]
    res[f"lab_{ball}_20turns_Fs_vs_Fh0_range_pct"] = [min(x["Fs_vs_Fh0_pct"] for x in s20), max(x["Fs_vs_Fh0_pct"] for x in s20)]
    res[f"lab_{ball}_sink_max_mm"] = max(x["sink_mm"] for x in sel)
    res[f"lab_{ball}_inward_max_mm"] = max(x["inward_mm"] for x in sel)
# --- the checks over every point ------------------------------------------------------------------------------------
agg = {}
for aid in ("cone", "lab.force", "cut"):
    pts = cone if aid == "cone" else lab if aid == "lab.force" else points("cut")
    for i in pts:
        for m in pts[i]:
            if m.get("type") != "check":
                continue
            v = m.get("rel") if m.get("rel") is not None else m.get("value")
            if isinstance(v, (int, float)):
                a = agg.setdefault(m["id"], {"min": v, "max": v, "n": 0})
                a["min"], a["max"], a["n"] = min(a["min"], v), max(a["max"], v), a["n"] + 1
res["checks"] = agg
print(json.dumps({k: v for k, v in res.items() if k not in ("cone", "lab")}, indent=1))
for x in lr:
    print("lab", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()})
for r in rows:
    print("cone", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
if args.out:
    Path(args.out).write_text(json.dumps(res, indent=1))
