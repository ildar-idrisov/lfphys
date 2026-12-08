# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u45 steady state of one «Soft switching» set-up with a per-period log (the slow residuals over their scales, the
fast residual), optionally the start state perturbed by a relative 1e-12 (seeded), with the world's own t_points.
Usage: python ss_probe.py <load> <bridge> <perturb 0|1> [seed]."""
import sys, time
import numpy as np
from u45_power_electronics.engine import psfb as F
import u45_power_electronics.viz as V
load, bridge, pert = float(sys.argv[1]) / 100, sys.argv[2], sys.argv[3] == "1"
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
dev, lr = V.BRIDGES[bridge]
if pert:
    rng = np.random.default_rng(seed)
    orig = F.Bench.initial
    def initial(self, *a, **k):
        x = orig(self, *a, **k)
        return x * (1.0 + 1e-12 * rng.standard_normal(x.size))
    F.Bench.initial = initial
s = F.Setup(load, V.SS_DEAD, dev, lr)
sim = V.Simulation.__new__(V.Simulation)
def tps(shift):
    return (sim._display_times() + [x for leg in F.LEGS for x in F.window_starts(leg, shift)]
            + [shift % F.PERIOD, (shift + F.HALF) % F.PERIOD] + sim._ring_times() + sim._lag_times(shift))
t_ = time.time()
def log(m):
    print(f"{time.time()-t_:6.0f} s {m}", flush=True)
ss = F.steady_state(s, t_points=tps, log=log)
ratio = float(np.max(np.abs(ss["residual"]) / ss["scale"]))
print(f"RESULT load {load} {bridge} pert {pert}: converged {ss['converged']} slow ratio {ratio:.4f} fast {ss['fast_residual']:.4g} "
      f"periods {ss['iterations']} shown {ss.get('period_shown')} of {ss.get('periods_run')} shift {ss['shift']*1e6:.6f} us", flush=True)
