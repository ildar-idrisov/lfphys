# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""One point of u45's «Soft switching» atlas through site/atlas.py's run_point (nothing written to recordings/):
every check with its value, tolerance and margin. Usage: python atlas_point.py <load %> <bridge>."""
import sys, time
sys.path.insert(0, "/lf/visualizations/site")
import atlas
from lfviz import headless, registry
V = "u45_power_electronics"
spec = next(a for a in registry.atlases_of(registry.load(V)) if a["id"] == "soft")
values = {"load_c": int(sys.argv[1]), "bridge_c": sys.argv[2]}
t_ = time.time()
try:
    msgs, oc = atlas.run_point(V, spec, values, log=lambda *a, **k: None)
    print(f"{values}: {time.time()-t_:.0f} s; failed {oc.failed_at}; errors {oc.errors}")
except headless.RunFailed as e:
    print(f"{values}: RUN FAILED {e}"); sys.exit(1)
except headless.PointRefused as e:
    print(f"{values}: REFUSED {e}"); sys.exit(1)
worst = {}
for m, _b in msgs:
    if m.get("type") != "check" or m.get("value") is None:
        continue
    tol = m.get("tol")
    mg = (1 - m["value"] / tol) if tol and m.get("ok") is not None else None
    k = m["id"]
    if k not in worst or (mg is not None and (worst[k][2] is None or mg < worst[k][2])):
        worst[k] = (m["value"], tol, mg, m.get("ok"), m.get("info"))
for k, (v, tol, mg, ok, info) in sorted(worst.items()):
    print(f"  {k:20s} value {v:.6g} tol {tol} ok {ok} info {info} margin {'' if mg is None else f'{mg:.3f}'}")
