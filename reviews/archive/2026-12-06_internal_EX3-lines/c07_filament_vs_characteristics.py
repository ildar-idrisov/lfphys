"""c07: the lossless light-second loop with the 12 V 5 W filament: the circuit solver against the independent
method-of-characteristics solution of tests/test_tline.py (copied here: round trip by round trip, Radau per trip).
The test compares an ideal step at reltol 1e-8 to 50 s (bound 0.1 K, «measured 0.03 K»); r14's header states the same
0.03 K for the world, which drives the loop with the 1.67 ns rise table (bench.rise_waveform). Here: the step and the
rise table at reltol 1e-8, and the step at 1e-9 and 1e-7 (the solver's convergence in its tolerance), the largest
|dT| and |dJ| at the test's reported times."""
import math
import sys
import time

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline

sys.path.insert(0, "/lf/visualizations")
from lfphys.core import data as D  # noqa: E402
from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.approx import tline as TL  # noqa: E402
from lfphys.theories.models import circuit_devices as CD  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

ln = TL.Line.two_wire(1.0, 1e-3, B.HALF_LIGHT_SECOND)
Z, P, V, t_end = ln.z0, 2 * ln.delay, 12.0, 50.0
tp = 10 ** (np.arange(-24, 14) / 8.0)
tp = tp[tp <= t_end]

# the reference (tests/test_tline.py, verbatim in substance)
fil = CD.lamp("lamp_12v_5w")
s = np.linspace(0.0, P, 401)
G, T0, ref = np.zeros(s.size), fil.Ta, {}
for k in range(int(math.ceil(t_end / P))):
    gs = CubicSpline(s, G)

    def rhs(x, y):
        R = fil.resistance(y[0])
        J = (V - gs(x)) / (R + 2 * Z)
        return [(J * J * R - fil.radiated_power(y[0])) / (fil.mass * D.tungsten_cp(y[0]))]
    sol = solve_ivp(rhs, (0.0, P), [T0], method="Radau", rtol=1e-11, atol=1e-9, dense_output=True)
    for t in tp[(tp > k * P) & (tp < (k + 1) * P)]:
        Tt = float(sol.sol(t - k * P)[0])
        ref[float(t)] = (Tt, (V - float(gs(t - k * P))) / (fil.resistance(Tt) + 2 * Z))
    Ts = sol.sol(s)[0]
    G = -G - 4 * Z * (V - G) / (np.array([fil.resistance(x) for x in Ts]) + 2 * Z)
    T0 = Ts[-1]
J_max = max(j for _, j in ref.values())


def run(src, reltol):
    lamp = CD.lamp("lamp_12v_5w")
    c = TL.loop_circuit(src, None, ln, ln, load_element=CD.as_element(lamp, "load", "L", "Rt"))
    t0 = time.time()
    out = TL.transient(c, t_end, t_points=tp, reltol=reltol).run()
    cpu = time.time() - t0
    T_e = np.asarray(out["x"])[:, list(out["names"]).index("load.T")]
    J_e = -np.asarray(out["i"]["load"]).reshape(len(out["t"]), -1)[:, 0]
    rows = []
    for t, T_, J_ in zip(out["t"], T_e, J_e):
        if float(t) in ref:
            rows.append((float(t), T_ - ref[float(t)][0], (J_ - ref[float(t)][1]) / J_max, T_))
    return cpu, rows


cases = [("ideal step", K.Step(0.0, 0.0, V), 1e-7), ("ideal step", K.Step(0.0, 0.0, V), 1e-8),
         ("ideal step", K.Step(0.0, 0.0, V), 1e-9), ("rise table (r14)", B.rise_waveform(V, B.FIELD["rise"] / B.C0), 1e-8)]
for name, src, rt in cases:
    cpu, rows = run(src, rt)
    dT = np.array([r[1] for r in rows])
    dJ = np.array([r[2] for r in rows])
    k = int(np.argmax(np.abs(dT)))
    print(f"{name:18s} reltol {rt:g}: {cpu:6.0f} s;  max|dT| = {np.max(np.abs(dT)):.4f} K at t = {rows[k][0]:.4g} s "
          f"(T = {rows[k][3]:.2f} K);  max|dJ|/J_max = {np.max(np.abs(dJ)):.2e};  points {len(rows)}")
    for t, a, b, T_ in rows:
        if t >= 10:
            print(f"      t = {t:8.4g} s  T = {T_:9.3f} K  dT = {a:+.4f} K  dJ/J_max = {b:+.2e}")
    sys.stdout.flush()
