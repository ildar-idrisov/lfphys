"""E04: does anything flag the wrong "states" run of E03? Tellegen's residual and the energy ledger of that run, and
Circuit.periodic(..., error_norm="states") on the same rectifier (its default shooting on the adaptive run's grid).
Run: drun.sh e4 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e04_states_norm_checks.py
"""
import numpy as np

from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD


def build():
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0)),
          CD.as_element(CD.Diode(CD.D1N4007), "D1", "in", "out"),
          K.Capacitor("C1", "out", "0", 470e-6), K.Resistor("RL", "out", "0", 1e3))
    return c


for norm in ("all", "states"):
    c = build()
    tr = c.transient(0.08, t_points=np.array([0.08]), reltol=1e-6, error_norm=norm)
    out = tr.run()
    en = tr.energy()
    print(f"transient {norm:6s}: v_out(80 ms) {out['v']['out'][-1]:.5f} V; tellegen {tr.tellegen:.2e}; ledger relative "
          f"{en['relative']:.2e} (generated {en['generated']:.4e} J, dissipated {en['dissipated']:.4e} J, "
          f"unaccounted {en['unaccounted']:.4e} J)")

for norm in ("all", "states"):
    c = build()
    try:
        ps = c.periodic(0.02, tol=1e-6, reltol=1e-6, error_norm=norm, max_periods=200)
        last = ps["last"]
        v = np.asarray(last["v"]["out"])
        print(f"periodic {norm:6s}: residual {ps['residual']:.2e}, periods {ps['periods']}, mean of the samples "
              f"{v.mean():.5f} V, min {v.min():.5f}, max {v.max():.5f}, samples {v.size}")
    except Exception as exc:  # noqa: BLE001
        print(f"periodic {norm:6s}: {type(exc).__name__}: {exc}")
