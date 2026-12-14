# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C05 (review R-S4d): a cold lamp switched straight on. The shown points nearest the melting point by their 100 Hz
ripple (1 : 4, 0 Ω, 8 V and 1 : 4, 10 Ω, 8 V; direct 0 Ω, 6 V; LD's own 1 : 4, 47 Ω, 8 V) are run as the switch-on
transient the bench would see: the world's own ``bench.PowerLine`` circuit (its steady-state search switched off),
every unknown 0 (the cores demagnetised, no current) and the filament at the ambient 293.15 K, from the source's zero
crossing and from its peak, for ``--periods`` periods at the build's loose tolerance. Reported: the filament's largest
temperature and when, whether the burn-out event fires, the temperature at the end against the steady state's mean.

Run (a few CPU-minutes): ./drun.sh c05 python /rv/c05_switch_on.py
"""
import argparse
import time

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--periods", type=int, default=15, help="periods to integrate (default 15)")
ap.add_argument("points", nargs="*", default=["x4:0:8", "x4:10:8", "direct:0:6", "x4:47:8"],
                help="points tr:R:U (default the four nearest the melting point)")
a = ap.parse_args()

import numpy as np  # noqa: E402

from lfphys.theories.models import circuit_devices as CD  # noqa: E402
from s46_oscillating_circuit.engine import bench as B  # noqa: E402

EV = []
_orig = CD.Filament.on_event


def _on_event(self, name, x=None, t=0.0):
    EV.append((name, float(t)))
    return _orig(self, name, x, t)


CD.Filament.on_event = _on_event
_steady = B.PowerLine._steady
B.PowerLine._steady = lambda self: None
print(f"{a.periods} periods from rest, the filament at 293.15 K; the source is U√2·sin(ωt + 90°), so t0 = 0 is its "
      f"peak and t0 = T/4 its zero crossing")
for s in a.points:
    tr, R, U = s.split(":")
    for label, t0 in (("zero crossing", 0.25 / B.F_MAINS), ("peak", 0.0)):
        EV.clear()
        b = B.PowerLine(tr, float(R), float(U))
        c = b.circuit
        Us = list(c.unknowns)
        k = Us.index("LP1.T")
        x = np.zeros(c.N)
        x[k] = 293.15
        t = time.process_time()
        trn = c.transient(t0 + a.periods / B.F_MAINS, t0=t0, start=x, **B.TOL_LOOSE)
        ch = trn.run()
        X = np.asarray(ch["x"])
        tt = np.asarray(ch["t"], float)
        T_ = X[:, k]
        j = int(np.argmax(T_))
        last = tt >= tt[-1] - 1.0 / B.F_MAINS
        print(f"  {s:<12} from the {label:<13}: T_max {T_[j]:.1f} K at {1e3 * (tt[j] - t0):.2f} ms; burn-out events "
              f"{[(n, round(1e3 * (tv - t0), 3)) for n, tv in EV]}; the last period's mean {T_[last].mean():.1f} K, "
              f"max {T_[last].max():.1f} K (the closed form's steady mean {b.closed['T']:.1f} K); "
              f"CPU {time.process_time() - t:.0f} s")
B.PowerLine._steady = _steady
