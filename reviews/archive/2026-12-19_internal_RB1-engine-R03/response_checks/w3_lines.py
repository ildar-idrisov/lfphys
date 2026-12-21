# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""P-E3 (the processing of review R-E3, E3-4): every Explore atlas point's set-up of the world r03_sorkin_plate_2d (step
W3's tree as it stood, read-only; nothing is run), the far-field line's check by the changed
``LineRecorder.check_free`` (the whole width, the faces' reflection) for each of the eight closures, with the faces'
largest reflection within the world's curve band (``apparatus.curve_energies``) and at any recorded energy.

Usage: python w3_lines.py [--screens closing width] [--closures all|ABC,0]
"""
import argparse, itertools, time
import numpy as np
from lfviz import registry
from lfphys.core.quantum import line_spectrum as LS
ap = argparse.ArgumentParser(); ap.add_argument("--screens", nargs="*", default=None); ap.add_argument("--closures", default="all")
a = ap.parse_args()
V = "r03_sorkin_plate_2d"
viz = registry.load(V)
W = __import__(V + ".viz", fromlist=["x"])
AP = W.AP
worst = {}
t0 = time.time()
for sc in viz["screens"]:
    if sc["kind"] != "explore" or (a.screens and sc["id"] not in a.screens):
        continue
    ctl = sc["controls"]
    for combo in itertools.product(*[c["values"] for c in ctl]):
        vals = registry.expand_values(ctl, {c["id"]: v for c, v in zip(ctl, combo)})
        p, err = viz["schema"].resolve(sc["preset"], {**sc.get("fixed", {}), **vals})
        try:
            W.Simulation.check_params(p)
        except Exception as e:
            print(sc["id"], combo, "REFUSED by the world", e); continue
        plate = W._plate(p); geo = W._geometry(p, plate)
        b = AP.Bench(geo, geo.h, AP.DT_E0 / AP.E0, geo.energies(), None)
        cE = AP.curve_energies(geo.sz, b.energies)
        band = (cE.min() * AP.E0 - 1e-9, cE.max() * AP.E0 + 1e-9)
        res = []
        closures = AP.CLOSURES if a.closures == "all" else a.closures.split(",")
        for c in closures:
            rec = LS.LineRecorder(b.g, 1, b.iF, b.energies * AP.E0, span=b.span, order=0)
            try:
                r = rec.check_free(b.hamiltonian(c))
                m = (rec.energies >= band[0]) & (rec.energies <= band[1])
                res.append((c, "ok", float(np.max(r["reflection"][m])), float(np.max(r["reflection_behind"][m])),
                            float(np.max(r["reflection"])), float(np.max(r["reflection_behind"]))))
            except ValueError as e:
                res.append((c, f"REFUSED {getattr(e, 'code', '')} {getattr(e, 'data', {})}", None, None, None, None))
        bad = [r for r in res if r[1] != "ok"]
        rb = max(r[2] for r in res if r[2] is not None) if len(bad) < len(res) else float("nan")
        rh = max(r[3] for r in res if r[3] is not None) if len(bad) < len(res) else float("nan")
        ra = max(max(r[4], r[5]) for r in res if r[4] is not None) if len(bad) < len(res) else float("nan")
        print(f"{sc['id']:8s} {str(combo):24s} sz {geo.sz:g} band {cE.min():.2f}-{cE.max():.2f} line z {b.zF:.3f}: "
              f"{'all ' + str(len(res)) + ' closures pass' if not bad else bad}; face reflection in the band: beyond "
              f"{rb:.1e}, behind {rh:.1e}; at any recorded energy {ra:.1e} ({time.time() - t0:.0f} s)", flush=True)
