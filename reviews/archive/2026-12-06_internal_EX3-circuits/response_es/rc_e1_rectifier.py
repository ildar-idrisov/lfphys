# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""E1 (response): the 1N4007 rectifier and a diode without junction charges, reported at 20/40/60/80 ms, "all" and
"states", and v_out(80 ms) over reltol. Run: reviews/.../drun.sh es1 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/response_es/rc_e1_rectifier.py"""
import numpy as np
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
def build(model):
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0)),
          CD.as_element(CD.Diode(model), "D1", "in", "out"),
          K.Capacitor("C1", "out", "0", 470e-6), K.Resistor("RL", "out", "0", 1e3))
    return c
m0 = CD.DiodeModel(**{**CD.D1N4007.__dict__, "CJO": 0.0, "TT": 0.0})
m1 = CD.DiodeModel(**{**CD.D1N4007.__dict__, "CJO": 0.0, "TT": 0.0, "RS": 0.0})
for name, m in (("1n4007", CD.D1N4007), ("no charge", m0), ("no charge no RS", m1)):
    for norm in ("all", "states"):
        c = build(m)
        tr = c.transient(0.08, t_points=np.array([0.02, 0.04, 0.06, 0.08]), reltol=1e-6, error_norm=norm)
        out = tr.run()
        print(name, norm, [round(v, 5) for v in out["v"]["out"]], tr.stats["steps"])
print("--- reltol sweep, 1n4007, states/all, steps, v_out(80ms)")
for rt in (1e-3, 1e-4, 1e-6):
    for norm in ("all", "states"):
        for m in (CD.D1N4007, m1):
            c = build(m)
            tr = c.transient(0.08, t_points=np.array([0.08]), reltol=rt, error_norm=norm)
            out = tr.run()
            print(rt, norm, "1n4007" if m is CD.D1N4007 else "bare", round(float(out["v"]["out"][-1]), 6), tr.stats["steps"], tr.stats["rejected_source"])
