# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""One point of u45's «Soft switching» atlas run headless on the current code (the world as the atlas builds it):
every frame's psfb readings and every check. Usage: python u2_point.py <load %> <bridge> [out.json]."""
import json, os, sys, time
from lfviz import headless, registry
from u45_power_electronics.engine import psfb as F
if os.environ.get("U45_SMOKE"):          # a smoke run: two periods only (the code path, not the numbers)
    F.SS_MAX = F.FAST_MAX = 2
V = "u45_power_electronics"
VIZ = registry.load(V)
spec = next(a for a in registry.atlases_of(VIZ) if a["id"] == "soft")
load, bridge = int(sys.argv[1]), sys.argv[2]
params = {**spec["fixed"], **registry.expand_values(spec["controls"], {"load_c": load, "bridge_c": bridge})}
msgs = []
t_ = time.time()
try:
    out = headless.run_spec(V, spec["preset"], params, spec["seed"], {"axis": True}, spec["stop"], None,
                            lambda m, b=None: msgs.append(m), end_reason="atlas")
    print(f"load {load} % {bridge}: {time.time()-t_:.0f} s; errors {out.errors}; failed {out.failed_at}")
except headless.RunFailed as e:
    print(f"load {load} % {bridge}: {time.time()-t_:.0f} s; RUN FAILED: {e}")
keys = ["vds_lead", "vth_lead", "qm_lead", "vmin_lead", "valley_lead", "tvalley_lead", "e_lead", "qrr_lead", "i_lead",
        "vds_lag", "vth_lag", "qm_lag", "valley_lag", "tvalley_lag", "e_lag", "i_lag"]
for m in msgs:
    if m["type"] == "frame":
        mm = m["meas"]
        print(f"dead {m['t']:5.0f} | " + " ".join(f"{k} {mm.get(k)}" for k in keys))
for m in msgs:
    if m["type"] == "check":
        print(f"check {m['id']}: value {m['value']} ref {m.get('ref')} tol {m.get('tol')} ok {m.get('ok')} | {str(m['note'])[:500]}")
if len(sys.argv) > 3:
    json.dump([m for m in msgs if m["type"] in ("frame", "check")], open(sys.argv[3], "w"))
