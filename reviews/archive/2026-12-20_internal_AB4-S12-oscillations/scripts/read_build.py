# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S12: the numbers S12's README, captions and screens show, read from the private build (recordings and
atlases), through the framework's own readers (``lfviz.headless``, ``lfviz.protocol``); nothing is recomputed here.

Reads: the lab atlases' points used by the README's ways (the release's real angle, the gate's last period, the
bob's diameter, the stretch, the spring's mass); every resonance point's frames (the amplitude, Q, the lag, the motor's
power, the checks' values: the power balance against the disc's own power), its strobe (``cycle``: the coil's top
against the support's displacement); the pendulum Explore points' checks; the recordings' captions.

Usage: python3 read_build.py --rec <recordings folder> [--out FILE] [--angles FILE]
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
from lfviz import headless, protocol

V = "s12_oscillations"


def load_atlas(rec: Path, aid: str):
    d = rec / V / "atlas" / aid
    mf = sorted(d.glob("atlas.*.json"))[0]
    man = json.loads(mf.read_text(encoding="utf-8"))
    pool = headless.read_pool_file((d / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    return d, man, pool


def index_of(man, vals):
    i = 0
    for c in man["controls"]:
        i = i * len(c["values"]) + c["values"].index(vals[c["param"]])
    return i


def point(rec, aid, vals, cache={}):
    if aid not in cache:
        cache[aid] = load_atlas(rec, aid)
    d, man, pool = cache[aid]
    full = {c["param"]: c.get("default", c["values"][0]) for c in man["controls"]}
    full.update(vals)
    p = man["points"][index_of(man, full)]
    if not p or not p[0]:
        return None
    return list(headless.read_stream(gzip.decompress((d / p[0]).read_bytes()), pool=pool))


def frames(msgs):
    return [m for m, _b in msgs if m.get("type") == "frame"]


def checks(msgs):
    out = {}
    for m, _b in msgs:
        if m.get("type") == "check":
            out.setdefault(m["id"], []).append(m)
    return out


def release(msgs):
    return [m for m, _b in msgs if m.get("type") == "event" and m.get("kind") == "release"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rec", required=True, help="the recordings folder of a private build (holds s12_oscillations/)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--angles", default=None, help="write the lab points' real release angles here (JSON)")
    a = ap.parse_args(argv)
    rec = Path(a.rec)
    out, angles = {}, {}
    g = None
    # --- lab part 1: the ways' points ---
    lab1 = {}
    for key, vals in {"steel5": {"thread_m": 1.0, "bb": "steel", "theta0": 5.0},
                      "steel30": {"thread_m": 1.0, "bb": "steel", "theta0": 30.0},
                      "wood5": {"thread_m": 1.0, "bb": "wood", "theta0": 5.0},
                      "wood30": {"thread_m": 1.0, "bb": "wood", "theta0": 30.0}}.items():
        msgs = point(rec, "lab.length", vals)
        fr = frames(msgs)
        rel = release(msgs)[0]
        angles[key] = rel["data"]["theta0"]
        lab1[key] = {"real_angle": rel["data"]["theta0"], "T_gate_last": fr[-1]["meas"]["T_gate"],
                     "n_gate": fr[-1]["meas"]["n_gate"], "amp_last": fr[-1]["meas"]["amp"], "d_bob": fr[-1]["meas"]["d_bob"],
                     "t_end": fr[-1]["t"]}
    out["lab_length"] = lab1
    # --- lab part 2 ---
    lab2 = {}
    for pl in ("moscow", "nicosia"):
        for L in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
            msgs = point(rec, "lab.g", {"thread_m": L, "bb": "steel", "pl": pl})
            fr = frames(msgs)
            rel = release(msgs)[0]
            angles[f"g_{pl}_{L:g}"] = rel["data"]["theta0"]
            lab2[f"{pl}_{L:g}"] = {"real_angle": rel["data"]["theta0"], "T_gate_last": fr[-1]["meas"]["T_gate"],
                                   "n_gate": fr[-1]["meas"]["n_gate"]}
    out["lab_g"] = lab2
    # --- lab part 3 ---
    lab3 = {}
    for sid in ("352_07", "352_08", "352_10"):
        for mg in (50.0, 100.0, 150.0, 200.0, 250.0, 300.0):
            msgs = point(rec, "lab.spring", {"sp": sid, "mass_g": mg})
            if msgs is None:
                lab3[f"{sid}_{mg:g}"] = None
                continue
            m = frames(msgs)[-1]["meas"]
            lab3[f"{sid}_{mg:g}"] = {k: m.get(k) for k in ("x_static", "T_gate", "m_spring", "T_fund", "T_rule")}
    out["lab_spring"] = lab3
    # --- Explore «Resonance»: every point, every frame ---
    res = {}
    d, man, pool = load_atlas(rec, "resonance")
    for dm in ("air", "water"):
        for dr in man["controls"][0]["values"]:
            msgs = point(rec, "resonance", {"dr": dr, "dm": dm})
            if msgs is None:
                res[f"{dm}_{dr}"] = None
                continue
            fr = frames(msgs)
            ck = checks(msgs)
            cyc = [(m, b) for m, b in msgs if m.get("type") == "cycle"]
            Xs = [f["meas"]["X"] for f in fr if f["meas"].get("f")]
            # the power balance against the disc's own mean power (the check normalises by ½kYXω)
            pw = []
            for c in ck.get("power", []):
                note = c["note"]
                args = note.get("a", {}) if isinstance(note, dict) else {}
                Ps, Pd = args.get("a"), args.get("b")
                if Ps is not None and Pd:
                    pw.append({"f": c["t"], "P_s_mW": Ps, "P_d_mW": Pd, "rel_swing": c["value"],
                               "rel_Pd": abs(Ps - Pd) / abs(Pd)})
            # the strobe: the coil's top (prof[0]) against the support's displacement at the same phase
            strobe = []
            for m, b in cyc:
                prof = np.asarray(b["prof"], float).reshape(-1, 11)
                ysup = np.asarray(b["ysup"], float) / 1e3
                strobe.append({"f": m["f"], "top_plus_y_max_m": float(np.max(np.abs(prof[:, 0] + ysup))),
                               "y_max_m": float(np.max(np.abs(ysup))),
                               "end_depth_range_mm": 1e3 * float(prof[:, 10].max() - prof[:, 10].min()),
                               "end_depth_minus_y_range_mm": 1e3 * float((prof[:, 10] + ysup).max() - (prof[:, 10] + ysup).min())})
            res[f"{dm}_{dr}"] = {"Q": fr[-1]["meas"]["Q"], "f_peak": fr[-1]["meas"]["f_peak"], "X_max": max(Xs),
                                 "X_hb_max": max(f["meas"]["X_hb"] for f in fr if f["meas"].get("f")),
                                 "lag_at_max": [f["meas"]["lag"] for f in fr if f["meas"].get("X") == max(Xs)][0],
                                 "KC_max": max(f["meas"]["KC"] for f in fr if f["meas"].get("f")),
                                 "power_worst_rel_Pd": max(pw, key=lambda x: x["rel_Pd"]) if pw else None,
                                 "power_worst_rel_swing": max(pw, key=lambda x: x["rel_swing"]) if pw else None,
                                 "re_share_max": max(c["value"] for c in ck.get("re", [])),
                                 "hb_worst": max(abs(c["rel"]) for c in ck.get("hb", []) if c.get("rel") is not None),
                                 "settled_worst": max(c["value"] for c in ck.get("settled", [])),
                                 "strobe_worst": max(strobe, key=lambda x: x["top_plus_y_max_m"]) if strobe else None,
                                 "strobe_at_peak": [s for s in strobe if abs(s["f"] - fr[-1]["meas"]["f_peak"]) ==
                                                    min(abs(x["f"] - fr[-1]["meas"]["f_peak"]) for x in strobe)][0]}
    out["resonance"] = res
    # --- Explore «Pendulum»: the checks' worst values ---
    d, man, pool = load_atlas(rec, "pendulum")
    worst = {}
    for i, p in enumerate(man["points"]):
        if not p or not p[0]:
            continue
        msgs = list(headless.read_stream(gzip.decompress((d / p[0]).read_bytes()), pool=pool))
        for cid, cs in checks(msgs).items():
            c = cs[-1]
            v = c.get("rel") if c.get("rel") is not None else c.get("value")
            if isinstance(v, (int, float)):
                if cid not in worst or abs(v) > abs(worst[cid]["v"]):
                    worst[cid] = {"v": v, "point": i, "vals": None}
    out["pendulum_checks_worst"] = worst
    # the history force's bound at every point of Explore «Pendulum» (README §5 quotes E-OSC's 10° on 1 m)
    hist = []
    grid = [c["values"] for c in man["controls"]]
    import itertools
    for i, combo in enumerate(itertools.product(*grid)):
        p = man["points"][i]
        if not p or not p[0]:
            continue
        msgs = list(headless.read_stream(gzip.decompress((d / p[0]).read_bytes()), pool=pool))
        c = checks(msgs).get("history", [None])[-1]
        if c is None:
            continue
        args = c["note"].get("a", {}) if isinstance(c["note"], dict) else {}
        hist.append({"point": dict(zip([cc["param"] for cc in man["controls"]], combo)), "bound_over_drag": c["value"],
                     "basset_pct": args.get("b")})
    out["pendulum_history"] = sorted(hist, key=lambda x: -x["bound_over_drag"])
    # --- the recordings: captions and their numbers ---
    idx = json.loads((rec / V / "index.json").read_text(encoding="utf-8"))
    recs = {}
    for r in idx["recordings"]:
        data = gzip.decompress((rec / V / r["file"]).read_bytes())
        ms = [protocol.peek_meta(m) for _o, m in protocol.iter_stream(data, len(protocol.MAGIC))]
        fr = [m for m in ms if m.get("type") == "frame"]
        per = [m for m in ms if m.get("type") == "event" and m.get("kind") == "period"]
        recs[r["id"]] = {"frames": len(fr), "t_last": fr[-1]["t"], "first_periods": [p["data"]["T"] for p in per[:2]],
                         "last_pend": fr[-1].get("pend"), "last_meas": {k: fr[-1]["meas"].get(k) for k in
                                                                         ("T_gate", "amp", "X_now", "X_hb", "f")}}
    out["recordings"] = recs
    txt = json.dumps(out, indent=1, default=float)
    if a.angles:
        Path(a.angles).write_text(json.dumps(angles, indent=1))
    if a.out:
        Path(a.out).write_text(txt + "\n")
    else:
        sys.stdout.write(txt + "\n")


if __name__ == "__main__":
    main()
