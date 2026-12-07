"""E03: error_norm="states" when no reported time bounds the steps (t_points only in the last periods): the
half-wave rectifier of E01 (d). Prints the steps taken in the first periods and the output against the "all" run.
Run: drun.sh e3 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e03_states_norm_coarse.py
"""
import numpy as np

from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD


def build(r_out=0.0):
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0), r_out=r_out),
          CD.as_element(CD.Diode(CD.D1N4007), "D1", "in", "out"),
          K.Capacitor("C1", "out", "0", 470e-6), K.Resistor("RL", "out", "0", 1e3))
    return c


for r_out in (0.0, 1.0):
    print(f"--- r_out = {r_out} ohm")
    for norm, rt, hmax in (("all", 1e-9, None), ("states", 1e-6, None), ("states", 1e-6, 1e-4), ("all", 1e-6, None)):
        c = build(r_out)
        tr = c.transient(0.08, t_points=np.array([0.02, 0.04, 0.06, 0.07, 0.075, 0.08]), reltol=rt, error_norm=norm,
                         hmax=hmax)
        out = tr.run()
        st = np.array(tr.step_times)
        h = np.diff(np.concatenate([[0.0], st]))
        first = st < 0.02
        print(f"{norm:6s} reltol {rt:.0e} hmax {hmax}: v_out at 20/40/60/70/75/80 ms = "
              + " ".join(f"{v:.5f}" for v in out["v"]["out"])
              + f"; steps {len(st)} (first 20 ms: {first.sum()}, largest step there {h[first].max()*1e3:.3f} ms)")
    # the steps of the coarse states run during the first period
    c = build(r_out)
    tr = c.transient(0.08, t_points=np.array([0.08]), reltol=1e-6, error_norm="states")
    tr.run()
    st = np.array(tr.step_times)
    h = np.diff(np.concatenate([[0.0], st]))
    big = h > 5e-4
    print("states run, steps longer than 0.5 ms (t_end in ms, h in ms):",
          [(round(t * 1e3, 3), round(x * 1e3, 3)) for t, x in zip(st[big], h[big])][:20])
