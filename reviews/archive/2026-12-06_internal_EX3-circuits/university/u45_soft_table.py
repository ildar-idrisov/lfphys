"""Read the built u45 'soft' and 'inverter' atlases (visualizations/recordings, built 2026-12-05 from 7eaa6d6's code per
its manifest) and tabulate the leading/lagging leg's V_DS at the gate command, the valley V_DS before it, the primary
current at turn-off, the body-diode charge; thresholds by several criteria."""
import itertools, json
from pathlib import Path
from lfviz import headless

ROOT = Path("/lf/visualizations/recordings/u45_power_electronics")

def atlas(aid):
    index = json.loads((ROOT / "index.json").read_text())
    entry = next(e for e in index["atlases"] if e["id"] == aid)
    folder = ROOT / "atlas" / aid
    man = json.loads((folder / Path(entry["file"]).name).read_text())
    pool = headless.read_pool_file((folder / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    grid = [c["values"] for c in man["controls"]]
    pts = {}
    for k, combo in enumerate(itertools.product(*grid)):
        p = man["points"][k]
        pts[combo] = None if not p or not p[0] else headless.read_stream((folder / p[0]).read_bytes(), pool=pool)
    return man, pts

def frames(msgs):
    return [m for m, _ in msgs if m["type"] == "frame"]

man, pts = atlas("soft")
print("soft atlas code_hash", man["code_hash"], "key", man["key"])
loads = [10, 24, 40, 58, 75, 89, 100]
rows = {}
for br in ("cfd7_lr", "p7_lr", "cfd7_none"):
    print(f"\n== bridge {br}")
    print(" load  dead | i_lead  vds_lead vmin_lead qrr_lead e_lead | i_lag  vds_lag vmin_lag | shift_us eff")
    for L in loads:
        msgs = pts[(L, br)]
        if msgs is None:
            print(L, "refused"); continue
        for fr in frames(msgs):
            m = fr["meas"]; d = fr["t"]
            rows[(br, L, d)] = m
            print(f"{L:5d} {d:5.0f} | {m.get('i_lead', float('nan')):6.3f} {m.get('vds_lead'):8.2f} {m.get('vmin_lead'):8.2f}"
                  f" {m.get('qrr_lead', 0):8.1f} {m.get('e_lead', 0):6.3f} | {m.get('i_lag'):6.3f} {m.get('vds_lag'):8.2f}"
                  f" {m.get('vmin_lag'):8.2f} | {m.get('shift_us'):.4f} {m.get('efficiency')}")

def thr(br, leg, dead, key, lim):
    ok = []
    for L in loads:
        m = rows.get((br, L, dead))
        ok.append(m is not None and abs(m[key]) <= lim)
    for k in range(len(loads)):
        if all(ok[k:]):
            return loads[k]
    return None

print("\nThresholds (lowest load from which every larger load is soft), CFD7 + 21 uH:")
for dead in (50.0, 100.0, 200.0, 300.0, 400.0):
    out = []
    for key, lim in (("vds_lead", 4.0), ("vds_lead", 10.0), ("vds_lead", 20.0), ("vmin_lead", 4.0), ("vmin_lead", 10.0),
                     ("vds_lag", 4.0)):
        out.append(f"{key}<={lim:g}V: {thr('cfd7_lr', None, dead, key, lim)}")
    print(f"  dead {dead:.0f} ns: " + "; ".join(out))

# inverter atlas: i_through and the fundamentals
man, pts = atlas("inverter")
print("\ninverter atlas")
for combo, msgs in pts.items():
    if msgs is None:
        print(combo, "refused"); continue
    fr = frames(msgs)
    m0 = fr[0]["meas"]
    print(combo, {k: m0.get(k) for k in ("dead_set", "v1_amp", "v1_ideal", "thd", "i_through")})
