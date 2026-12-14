# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C02 (review R-S4d): does a «Power line» point depend on the process's history or on the solver's branch?

Runs ``bench.PowerLine`` (the world's own bench, no atlas) for the points given, in the order given, in ONE process,
and logs per run: the outcome (shown; refused by the closed form; refused by the run's burn-out event; another
exception), the filament's burn-out events (their time), the steady state's numbers (U_lamp, T_mean, T_min, T_max,
the periods and steps, which phase ran out, q, τ), the closure and «steady» values, and the second method: for a shown
transformed point ``ripple_closed_form`` with the gap the check «lamp_ripple» tests, for a direct one the closed form.
With ``--trace``: every period of the search (the filament's temperature at its start and end, its extremes, the
closure, the burn-out flag) and a sha256 over every period's x(0) and x(T), to compare runs bit for bit.

The build's values (c01's /out/c01_points.json, when present) are printed next to each shown point.

Run: SCRATCH=… ./drun.sh c02 python /rv/c02_reproduce.py x8:47:8 x4:0:8 …   (a point is tr:R_line:U_set)
"""
import argparse
import hashlib
import json
import os
import time
import traceback

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("points", nargs="+", help="points tr:R:U, e.g. x8:47:8 (run in this order in one process)")
ap.add_argument("--build", default="/out/c01_points.json", help="c01's points (default /out/c01_points.json)")
ap.add_argument("--no-ripple", action="store_true", help="skip ripple_closed_form for the shown transformed points")
ap.add_argument("--trace", action="store_true",
                help="print every period of the steady-state search: the filament's temperature at its start, end, "
                     "maximum and minimum, the closure, the burn-out flag")
a = ap.parse_args()

import numpy as np  # noqa: E402

from lfphys.theories.models import circuit_devices as CD  # noqa: E402
from s46_oscillating_circuit.engine import bench as B  # noqa: E402

built = {}
if os.path.exists(a.build):
    for p in json.load(open(a.build, encoding="utf-8")):
        built[tuple(p["key"])] = p

EVENTS = []
_orig_on_event = CD.Filament.on_event


def _on_event(self, name, x=None, t=0.0):
    EVENTS.append((name, float(t), getattr(self, "name", "")))
    return _orig_on_event(self, name, x, t)


CD.Filament.on_event = _on_event

if a.trace:
    _orig_steady, _orig_closure = B.PowerLine._steady, B.closure
    CUR = {}

    def _steady(self):
        CUR["ix"] = list(self.circuit.unknowns).index("LP1.T")
        CUR["f"], CUR["n"], CUR["h"] = self.filament, 0, hashlib.sha256()
        try:
            return _orig_steady(self)
        finally:
            print(f"     {CUR['n']} periods; sha256 of every period's x(0), x(T) (bit-identity): "
                  f"{CUR['h'].hexdigest()[:16]}", flush=True)

    def _closure(X, x0, x1, atol, tol):
        cl = _orig_closure(X, x0, x1, atol, tol)
        CUR["h"].update(np.asarray(x0, float).tobytes() + np.asarray(x1, float).tobytes())
        k = CUR["ix"]
        CUR["n"] += 1
        col = np.asarray(X)[:, k]
        print(f"     period {CUR['n']:3d}: T(0) {x0[k]:9.3f}  T(T) {x1[k]:9.3f}  max {col.max():9.3f}  min {col.min():9.3f}"
              f"  closure {cl:.2e}  burnt {CUR['f'].burnt}", flush=True)
        return cl

    B.PowerLine._steady, B.closure = _steady, _closure

def run(tr, R, U):
    EVENTS.clear()
    t0 = time.process_time()
    key = (tr, float(R), float(U))
    print(f"\n== {key}  (process CPU so far {time.process_time():.0f} s)")
    cf = B.line_closed_form(tr, R, U, "network" if tr == "direct" else "magnetising")
    print(f"   closed form: U {cf['U']:.6f} V, T {cf['T']:.2f} K, P/0.25 W {cf['P_lamps'] / 0.25:.3f}")
    b = None
    try:
        b = B.PowerLine(tr, R, U)
        out = "shown"
    except B.LampBurnsOut as e:
        out = f"LampBurnsOut(run={e.run})"
    except Exception as e:  # noqa: BLE001
        out = f"{type(e).__name__}: {e}"
        traceback.print_exc(limit=3)
    print(f"   outcome: {out}; burn-out events {[(n, repr(t)) for n, t, _ in EVENTS]}; CPU {time.process_time() - t0:.0f} s")
    if b is None:
        return None
    i = b.info
    sm = b.summary()
    print(f"   U_lamp {sm['U_lamp']!r} V (repr), T_mean {sm['T_lamp']:.3f} K, T_min {sm['T_min']:.2f}, T_max {sm['T_max']:.2f};"
          f" filament.burnt {b.filament.burnt}")
    print(f"   loose {i['loose']}, tight {i['tight']}, steps {i['steps']}, anderson {i.get('anderson')}, secant "
          f"{i.get('secant')}, ran_out {i['ran_out']}, q {i['q']:.6g} (measured {i['q_measured']}), tau {i['tau']:.4g} s,"
          f" tau_voltage {b.tau_voltage:.4g} s; closure {i['closure']:.3e}, lamp_change {i['lamp_change']:.3e}")
    if key in built and not built[key]["refused"]:
        m = built[key]["meas"]
        print(f"   build:  U_lamp {m['U_lamp']:.7f} V, T_mean {m['T_lamp']:.3f} K  →  run/build − 1 = "
              f"{sm['U_lamp'] / m['U_lamp'] - 1:+.2e}")
    elif key in built:
        print("   build: REFUSED")
    if b.xfmr and not a.no_ripple:
        r = B.ripple_closed_form(tr, R, U)
        print(f"   ripple_closed_form: U {r['U']:.7f} V, T {r['T']:.2f} K, ±{r['ripple']:.1f} K; R_th {r['R_th']:.4f} Ω, "
              f"L_th {r['L_th']:.5g} H, E_th {r['E_th']:.5f} V; gap run/2nd − 1 = {sm['U_lamp'] / r['U'] - 1:+.3e} "
              f"(tol {B.LINE_MAG_TOL})")
    elif not b.xfmr:
        print(f"   gap run/closed − 1 = {sm['U_lamp'] / cf['U'] - 1:+.3e} (tol {B.LINE_CF_TOL})")
    return b


for s in a.points:
    tr, R, U = s.split(":")
    run(tr, float(R), float(U))
print(f"\ntotal process CPU {time.process_time():.0f} s")
