# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U2: the soft-switching thresholds of the computed points (u2_point.py's JSON, one folder per bridge) by criterion:
V_DS where the gate crosses V_GS(th) ≤ 0, 4, 10, 40 V (AN201709's «absence of the Miller Plateau» is ≤ 0: no charge
left on C_oss), the old criterion (V_DS ≤ 4 V at the gate's command), and the valley of the free swing (AN201709 §4.3's
adaptive dead time for the leading leg). Usage: python u2_table.py <folder> [...]."""
import json, sys
from pathlib import Path
LOADS = [10, 24, 40, 58, 75, 89, 100]
DEADS = [50, 100, 200, 300, 400]
for folder in sys.argv[1:]:
    pts = {}
    for L in LOADS:
        p = Path(folder) / f"p{L}.json"
        if p.exists():
            msgs = json.load(open(p))
            pts[L] = {round(m["t"]): m["meas"] for m in msgs if m["type"] == "frame"}
            pts[L]["checks"] = {m["id"]: m for m in msgs if m["type"] == "check"}
            pts[L]["all"] = [m for m in msgs if m["type"] == "check"]
    print(f"== {folder}: loads {sorted(pts)}")
    print(" load dead | V_DS@cmd lead lag lag2 | V_DS@Vth lead lead2 lag lag2 | Q_M lead lead2 lag lag2 nC | i_off lead lead2 lag lag2 | valley lead (t) | e_on lead | e_1x/e_10x lead | qrr")
    for L in sorted(pts):
        for d in DEADS:
            m = pts[L].get(d)
            if not m:
                continue
            g = lambda k: m.get(k, float("nan"))
            print(f" {L:4d} {d:4d} | {g('vds_lead'):8.2f} {g('vds_lag'):8.2f} {g('vds_lag2'):8.2f} | {g('vth_lead'):8.2f} "
                  f"{g('vth_lead2'):8.2f} {g('vth_lag'):8.2f} {g('vth_lag2'):8.2f} | {g('qm_lead'):5.2f} {g('qm_lead2'):5.2f} "
                  f"{g('qm_lag'):5.2f} {g('qm_lag2'):5.2f} | {g('i_lead'):+6.3f} {g('i_lead2'):+6.3f} {g('i_lag'):+6.3f} "
                  f"{g('i_lag2'):+6.3f} | {g('valley_lead'):7.2f} ({g('tvalley_lead'):4.0f}) | {g('e_lead'):7.3f} | "
                  f"{g('e_lead_1x') / g('e_lead_10x') if g('e_lead_10x') else float('nan'):5.2f} | {g('qrr_lead'):6.1f}")
    def thr(ok):
        for k, L in enumerate(LOADS):
            if all(L2 in pts and ok(L2) for L2 in LOADS[k:]):
                return LOADS[k] if all(L2 in pts for L2 in LOADS) else f"{LOADS[k]}?"
        return None
    print(" thresholds (the lowest load from which every larger load is soft):")
    for d in DEADS:
        row = []
        for name, key, cut in [("Vth<=0", "vth", 0.0), ("Vth<=4", "vth", 4.0), ("Vth<=10", "vth", 10.0),
                               ("Vth<=40", "vth", 40.0), ("cmd<=4 (old)", "vds", 4.0)]:
            lead = thr(lambda L: pts[L][d][f"{key}_lead"] <= cut and (key == "vds" or pts[L][d].get(f"{key}_lead2", -1e9) <= cut))
            lag = thr(lambda L: pts[L][d][f"{key}_lag"] <= cut and (key == "vds" or pts[L][d].get(f"{key}_lag2", -1e9) <= cut))
            row.append(f"{name}: lead {lead} lag {lag}")
        print(f"  {d} ns: " + "; ".join(row))
    for cut in (0.0, 4.0):
        print(f"  valley <= {cut} V (the leading leg's adaptive dead time): from {thr(lambda L: pts[L][400]['valley_lead'] <= cut)}")
    for L in sorted(pts):
        c = pts[L]["checks"]
        bad = [k for k, v in c.items() if v.get("ok") is False]
        info = {k: (round(v["value"], 4) if isinstance(v.get("value"), float) else v.get("value")) for k, v in c.items()
                if k in ("periodic_full", "halfwave", "halfwave_lag", "sr_peak", "clamps", "efficiency", "steady")}
        bad = sorted({m["id"] for m in pts[L]["all"] if m.get("ok") is False})
        worst = {}
        for m in pts[L]["all"]:
            if m["id"].startswith(("tellegen_", "ledger_")) and m.get("value") is not None:
                worst[m["id"]] = max(worst.get(m["id"], 0.0), m["value"])
        print(f"  {L}%: failed {bad}; {info}")
        print("       worst: " + ", ".join(f"{k} {v:.3g}" for k, v in sorted(worst.items())))
