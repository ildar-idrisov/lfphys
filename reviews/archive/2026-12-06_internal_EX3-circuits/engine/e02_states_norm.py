"""E02: error_norm="states" on a half-wave rectifier driven by an ideal source (no output resistance): where the run
departs from the "all" run, and why. Also the same circuit with r_out = 1 ohm (the repository test's set-up).
Run: drun.sh e2 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e02_states_norm.py
"""
import numpy as np

from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD


def build(r_out):
    c = K.Circuit()
    c.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0), r_out=r_out),
          CD.as_element(CD.Diode(CD.D1N4007), "D1", "in", "out"),
          K.Capacitor("C1", "out", "0", 470e-6), K.Resistor("RL", "out", "0", 1e3))
    return c


for r_out in (0.0, 1.0, 1e-3):
    ts = np.linspace(0.0, 0.04, 801)
    res = {}
    for norm, rt in (("all", 1e-9), ("states", 1e-6)):
        c = build(r_out)
        tr = c.transient(0.04, t_points=ts, reltol=rt, error_norm=norm)
        out = tr.run()
        res[norm] = (c, tr, out)
    vo_a, vo_s = res["all"][2]["v"]["out"], res["states"][2]["v"]["out"]
    d = np.abs(vo_s - vo_a)
    k = int(np.argmax(d > 1e-3)) if np.any(d > 1e-3) else None
    print(f"r_out {r_out:g} ohm: max |v_out(states) - v_out(all)| = {d.max():.3e} V; steps all {res['all'][1].stats['steps']}"
          f" states {res['states'][1].stats['steps']}; first sample off by > 1 mV: "
          f"{'none' if k is None else f't = {ts[k]*1e3:.2f} ms'}")
    if k is not None:
        c, tr, out = res["states"]
        sel = slice(max(k - 3, 0), k + 4)
        print("   t (ms)   v_in(states)  v_in(all)   v_out(states)  v_out(all)   i_D(states)  i_D(all)")
        for j in range(*sel.indices(len(ts))):
            print(f"   {ts[j]*1e3:6.2f}  {out['v']['in'][j]:11.5f}  {res['all'][2]['v']['in'][j]:10.5f}  "
                  f"{out['v']['out'][j]:12.6f}  {vo_a[j]:11.6f}  {out['i']['D1'][j]:11.6f}  {res['all'][2]['i']['D1'][j]:9.6f}")
        # which unknowns the states norm keeps
        c.compile()
        print("   unknowns:", c.unknowns)
        print("   linear state columns:", [c.unknowns[i] for i in np.nonzero(c._lin_state_cols[:c.N])[0]])
        st = tr.step_times
        hs = np.diff(np.concatenate([[0.0], st]))
        print(f"   largest steps (states run): {np.sort(hs)[-5:]}")
