# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C03 (review R-E4a): LD's iron core in the circuit solver (``IronTransformer`` + the solver's commit hook).

(a) the 500-turn coil fed through 100 Ω by 50 Hz, at the solver's working tolerances (reltol 1e-3 … 1e-7): the
    committed hysteresis energy over 0.1 s against the tightest run, and the ledger's relative residual — how the
    once-per-step commit (each step a monotone move of H) converges when steps are coarse;
(b) the eddy branch against the classical lamination formula π²σd²f²B̂²V/6 (sinusoidal flux imposed by an ideal
    source on a resistance-free winding), and the skin factor at the bench's frequencies;
(c) a free LC ring: 562 15 (1000 turns, 9.5 Ω) on the closed core with 1 µF charged to 600 V: the amplitude's
    logarithmic decrement per cycle against the core's field amplitude; below Ĥ = 5 A/m (the smallest pinning field
    of the fit) only the winding and the eddy currents damp.
Run: ./drun.sh c03 python /lf/reviews/2026-12-07_internal_EX4-devices/c03_core_circuit.py
"""
import argparse
import math

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--quick", action="store_true", help="skip the slow LC ring (c)")
args = ap.parse_args()

from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.models import iron_core as ic  # noqa: E402

print("== (a) 500 turns (2.5 Ω) through 100 Ω, 50 Hz, 230 V peak, 0.1 s from a demagnetised core: the committed "
      "hysteresis energy against the tightest run (the commit takes each step as a monotone move of H)")
runs = {}
for reltol in (1e-7, 1e-5, 1e-4, 1e-3):
    core = ic.IronCore()
    dev = ic.IronTransformer((500,), (2.5,), (0.0,), core)
    c = K.Circuit()
    c.add(K.VSource("V1", "s", "0", K.Sine(50.0, peak=230.0)), K.Resistor("R1", "s", "a", 100.0),
          ic.as_iron_element(dev, "L1", "a", "0"))
    tr = K.Transient(c, 0.1, start="zero", reltol=reltol)
    tr.run()
    en = tr.energy()
    runs[reltol] = core.hysteresis_loss
    print(f"reltol {reltol:.0e}: steps {tr.stats['steps']:5d}, hysteresis energy {core.hysteresis_loss:.6f} J "
          f"(vs reltol 1e-7: {core.hysteresis_loss / runs[1e-7] - 1:+.1e}); ledger relative {en['relative']:.1e}")

print("\n== (b) eddy branch: sinusoidal flux imposed, winding without resistance (classical formula)")
for f, Bh in ((50.0, 0.8), (150.0, 0.5)):
    core = ic.IronCore()
    dev = ic.IronTransformer((500,), (0.0,), (0.0,), core)
    A = core.shape.Ae
    w = 2 * math.pi * f
    c = K.Circuit()
    c.add(K.VSource("V1", "a", "0", K.Sine(f, peak=500 * A * w * Bh, phase_deg=90.0)),
          ic.as_iron_element(dev, "L1", "a", "0"))
    tr = K.Transient(c, 3 / f, start="zero", reltol=1e-8)
    out = tr.run()
    t = out["t"]
    s = t >= 2 / f
    led = tr.ledger["L1"]
    # the eddy power as R_e i_e² over the last cycle, from the eddy winding's current
    ie = out["x"][:, c.names.index("L1.ie")]
    pe = core.R_eddy * ie ** 2
    P = float(np.trapezoid(pe[s], t[s]) * f)
    Pc = core.eddy_loss_sine(f, Bh)
    mu_amp = Bh / (ic.MU0 * 300.0)
    print(f"f {f:5.0f} Hz B̂ {Bh}: eddy power {P:.6f} W vs π²σd²f²B̂²V/6 {Pc:.6f} W (rel {P / Pc - 1:+.1e}); "
          f"skin factor (µr ~{mu_amp:.0f}) {core.skin_factor(f, mu_amp):.6f}")
print(f"R_eddy (one-turn equivalent) {core.R_eddy:.4e} Ω; for 0.35 mm / 25…59 µΩcm the eddy power scales by "
      f"(d/0.5 mm)²·(30/ρ): 0.49×(0.51…1.2)")

if not args.quick:
    print("\n== (c) free LC ring: 562 15 on the core, 1 µF charged to 600 V, switched at t = 1 µs")
    core = ic.IronCore()
    dev = ic.ld_coil_on_core("562_15")
    c = K.Circuit()
    c.add(K.VSource("V0", "s", "0", K.DC(600.0)),
          K.Switch("S1", "s", "a", r_on=1.0, r_off=math.inf, schedule=[(1e-6, False)], closed=True),
          K.Capacitor("C1", "a", "0", 1e-6),
          K.Switch("S2", "a", "b", r_on=1e-3, r_off=math.inf, schedule=[(1e-6, True)], closed=False),
          ic.as_iron_element(dev, "L1", "b", "0"))
    core = dev.core
    tr = K.Transient(c, 2.0, start="dc", reltol=1e-6)
    out = tr.run()
    t = out["t"]
    v = out["v"]["a"]
    i = out["i"]["L1"]
    i = i.reshape(i.shape[0], -1)[:, 0] if i.ndim > 1 else i
    le = core.shape.le
    pk = [k for k in range(1, len(v) - 1) if v[k] >= v[k - 1] and v[k] > v[k + 1] and v[k] > 0]
    print(" cycle   t (s)     V̂ (V)    Ĥ (A/m, from N î/l_e)   decrement ln(V̂_n/V̂_n+1)   copper + eddy alone (est.)")
    rows = []
    for n in range(len(pk) - 1):
        a, b = pk[n], pk[n + 1]
        ih = float(np.max(np.abs(i[a:b])))
        Hh = 1000 * ih / le
        dec = math.log(v[a] / v[b])
        T = t[b] - t[a]
        Lest = (T / (2 * math.pi)) ** 2 / 1e-6
        # the winding in series (R T / 2L) and the eddy winding in parallel, N²R_e (T / (2 N² R_e C))
        cu = 9.5 / (2 * Lest) * T + T / (2 * 1000 ** 2 * core.R_eddy * 1e-6)
        rows.append((n, t[a], v[a], Hh, dec, cu))
    for r in rows[:6] + rows[6::max(1, len(rows) // 25)]:
        print(f" {r[0]:4d}  {r[1]:.4f}  {r[2]:9.4f}  {r[3]:12.2f}             {r[4]:.4f}                 {r[5]:.4f}")
    print(f"cycles {len(rows)}; ledger relative {tr.energy()['relative']:.1e}; core hysteresis energy "
          f"{core.hysteresis_loss:.4f} J of ½CV² = {0.5e-6 * 600 ** 2:.4f} J")
