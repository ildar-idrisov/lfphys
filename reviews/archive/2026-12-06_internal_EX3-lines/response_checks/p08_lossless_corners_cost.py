# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p08 (response to E1): r14's lossless light-second loop with the filament, driven by its 1.67 ns rise table, to
100 s at reltol 1e-8, with the line's old time tolerance (1e-9 τ, monkeypatched back) and the new one (8 ulp of t):
the CPU time, the solver's restarts, the filament's temperature and the lamp's current at r14's sample times."""
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import tline as TL  # noqa: E402
from lfphys.theories.models import circuit_devices as CD  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

t = B.TIMES[B.TIMES <= 100.0 * (1 + 1e-9)]
new_tol = TL._LineElement._tol
out = {}
for name, tol in (("new (8 ulp)", new_tol), ("old (1e-9 tau)", lambda self, t=0.0: 1e-9 * self.tau)):
    TL._LineElement._tol = tol
    ln = TL.Line.two_wire(1.0, 1e-3, B.HALF_LIGHT_SECOND)
    fil = B.lamp_device()
    c = TL.loop_circuit(B.rise_waveform(12.0, 0.5 / B.C0), None, ln, ln,
                        load_element=CD.as_element(fil, "load", "L", "Rt"))
    t0 = time.process_time()
    tr = TL.transient(c, float(t[-1]), t_points=t, reltol=B.LOSSLESS_RELTOL)
    res = tr.run()
    cpu = time.process_time() - t0
    keep = np.isin(res["t"], t)
    T = np.asarray(res["x"])[keep, list(res["names"]).index("load.T")]
    i = -np.asarray(res["i"]["load"]).reshape(len(res["t"]), -1)[keep, 0]
    out[name] = (T, i)
    print(f"{name}: CPU {cpu:.0f} s, steps {tr.stats['steps']}, restarts {tr.stats['restarts']}, "
          f"T(100 s) {T[-1]:.4f} K, T(31.6 s) {T[np.argmin(abs(res['t'][keep] - 31.62))]:.4f} K", flush=True)
TL._LineElement._tol = new_tol
(Tn, In), (To, Io) = out["new (8 ulp)"], out["old (1e-9 tau)"]
print(f"largest |T_new - T_old| {np.max(np.abs(Tn - To)):.4f} K; largest |i_new/i_old - 1| "
      f"{np.max(np.abs(In / Io - 1)):.2e}")
