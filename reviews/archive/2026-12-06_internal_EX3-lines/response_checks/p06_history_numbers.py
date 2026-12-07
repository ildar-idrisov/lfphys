# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p06 (response to E1, E3, E4, W6, T1): r14's whole history (preset given: «copper» or «lossless», optionally values
such as gap_m=0.5 radius_mm=5), 1 ns to 10⁴ s,
through the world's own Simulation after the fixes: every check, the README's table, the lamp's energy (now the
piecewise power law) beside the old trapezoid in ln t, the warming bound, the late agreement, and for «lossless» the
filament's temperature and light."""
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations/r14_long_circuit/tests")
import test_r14_long_circuit as TR  # noqa: E402

preset = sys.argv[1]
values = {k: float(v) for k, v in (a.split("=") for a in sys.argv[2:])}     # e.g. gap_m=0.5 radius_mm=5
t0 = time.time()
params, errors = TR.VIZ["schema"].resolve(preset, values)
assert not errors, errors
msgs = []
sim = TR.MOD.Simulation(params, 1, lambda m, b=None: msgs.append(m))
sim.header()
sim.after_header()
for z in sim.axis_values():
    sim.advance(z)
    sim.frame()
ch = TR.checks_of(msgs)
for cid, c in sorted(ch.items()):
    print(f"check {cid:12s} value {c['value']!s:>24}  ref {c.get('ref')!s:>22}  tol {c.get('tol')!s:>7}  "
          f"ok {c.get('ok')}  info {c.get('info')}")
    print(f"      {c['label']} | {c['note']}")
S = [m for m in msgs if m.get("type") == "sample"]
t = np.array([m["t"] for m in S])
print(f"\n{preset}: {len(S)} samples ({time.time() - t0:.0f} s)")
for m in S:
    v = m["v"]
    print(f"t {m['t']:.6e}  " + "  ".join(f"{k} {v[k]}" for k in ("i_lamp", "i_tl", "ratio", "i_comm", "i_lumped",
                                                                    "e_lamp", "dT_lamp", "T_fil", "lumens",
                                                                    "i_far_tw", "i_far_tl") if k in v))
r = sim.res
if "I_load" in r:
    il = r["I_load"]
    ok = np.isfinite(il)
    p = il[ok] ** 2 * r["R"]
    tt = r["t"][ok]
    lt = np.log(tt)
    y = p * tt
    trap = np.concatenate([[0.0], np.cumsum(0.5 * (y[1:] + y[:-1]) * np.diff(lt))])
    print(f"lamp energy to {tt[-1]:g} s: power law {r['E_lamp'][ok][-1] * 1e6:.6f} uJ, old trapezoid in ln t "
          f"{trap[-1] * 1e6:.6f} uJ")
    it = r["I_tem"]
    pt = it ** 2 * r["R"]
    from r14_long_circuit.engine import bench as B
    print(f"line theory's lamp energy (power law, same samples): {B.power_law_integral(pt, r['t'])[-1] * 1e6:.6f} uJ")
TR.assert_checks_pass(msgs)
print(f"all checks pass ({time.time() - t0:.0f} s)")
