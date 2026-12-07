"""c02: tline's history tolerance on a long line. ``_LineElement._tol`` = 1e-9 tau; for the light-second line
(tau = 0.5 s) that is 0.5 ns, while r14's source rises in 1.67 ns as a table of 32 pieces of 52 ps
(``bench.rise_waveform``). ``_record`` drops a corner within that tolerance of one already queued, and
``_History.at`` returns the first (or last) sample within it instead of interpolating. Here: the lossless
light-second loop with a fixed resistor (the lamp's 28.8 Ohm and the cold 1.8745 Ohm), driven by r14's rise table,
in the circuit solver at r14's reltol 1e-8, against the exact round-trip recursion of the same network
    J(t) (Z0 + R/2) = (V(t) + V(t - T))/2 + (Z0 - R/2) J(t - T),   T = 2 tau = 1 s
(from Z_in = Z0 tanh(s tau) of a shorted lossless line and V = R J + 2 v), sampled across the returning ramps."""
import sys
import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import tline as TL  # noqa: E402
from r14_long_circuit.engine import bench as B  # noqa: E402

V0, rise = 12.0, B.FIELD["rise"] / B.C0
tab = B.rise_waveform(V0, rise)
ts_tab = np.linspace(0.0, rise, 33)
vs_tab = 0.5 * V0 * (1.0 - np.cos(np.pi * ts_tab / rise))


def Vt(t):
    return 0.0 if t <= 0 else (V0 if t >= rise else float(np.interp(t, ts_tab, vs_tab)))


ln = TL.Line.two_wire(1.0, 1e-3, B.HALF_LIGHT_SECOND)
Z0, tau = ln.z0, ln.delay
T = 2 * tau
print(f"Z0 = {Z0:.6f} Ohm, tau = {tau!r} s, line tol 1e-9 tau = {1e-9*tau:.3e} s, rise {rise:.4e} s, "
      f"table piece {rise/32:.3e} s")


def exact(t, R):
    if t < 0:
        return 0.0
    return ((Vt(t) + Vt(t - T)) / 2 + (Z0 - R / 2) * exact(t - T, R)) / (Z0 + R / 2)


for R in (28.8, 1.8745):
    for reltol in (1e-6, 1e-8):
        dts = np.array([-0.2, 0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 2.0, 3.0]) * 1e-9
        ns = [1, 2, 3, 6]
        tp = np.sort(np.concatenate([[0.5e-9, 1e-9, 2e-9], np.concatenate([n * T + dts for n in ns])]))
        c = TL.loop_circuit(tab, R, ln, ln)
        tr = TL.transient(c, ns[-1] * T + 5e-9, t_points=tp, reltol=reltol)
        out = tr.run()
        keep = np.isin(out["t"], tp)
        tt = out["t"][keep]
        J = ((out["v"]["L"] - out["v"]["Rt"]) / R)[keep]
        # the loop current through the load in the sense of the source's push (sign as in bench: -i_load)
        J = np.abs(J)
        ref = np.array([exact(x, R) for x in tt])
        step = (V0 / (2 * Z0 + R))
        print(f"\nR = {R} Ohm, reltol {reltol:g}: steps {tr.steps if hasattr(tr, 'steps') else '?'}; "
              f"the first-interval current V/(2Z0+R) = {step*1e3:.6f} mA")
        print("   t - nT [ns]   n   solver [mA]     exact [mA]     diff / (V/(2Z0+R))")
        worst = 0.0
        for x, j, e in zip(tt, J, ref):
            n = int(round(x / T))
            d = (j - e) / step
            worst = max(worst, abs(d))
            print(f"   {(x - n*T)*1e9:+8.3f}   {n:2d}   {j*1e3:.9f}   {e*1e3:.9f}   {d:+.3e}")
        print(f"   largest |diff| / (V/(2Z0+R)) = {worst:.3e}")
