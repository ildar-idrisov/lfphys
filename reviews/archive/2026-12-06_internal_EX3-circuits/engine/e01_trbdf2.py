"""E01: TR-BDF2 as implemented in lfphys.theories.approx.circuits (commit 7eaa6d6).

(a) the Butcher tableau's order conditions (2nd order main, 3rd order embedded), stiff accuracy, L-stability;
(b) tolerance proportionality: global error of an under-damped RLC against its closed form at reltol 1e-3 … 1e-9;
(c) an ideal LC tank over 200 periods at the default tolerances: the amplitude lost to the method's damping, and what
    the run's own energy ledger and Tellegen residual say about it;
(d) error_norm="states" on a rectifier: the accuracy of the algebraic unknowns (the diode's current) that the norm
    leaves out, against a tight reference.
Run: drun.sh e1 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e01_trbdf2.py
"""
import math

import numpy as np

from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD

print("== (a) tableau")
g, d, w = K.GAMMA, K.D_TRBDF2, K.W_TRBDF2
A = np.array([[0, 0, 0], [d, d, 0], [w, w, d]])
c = A.sum(1)
b, bh = K.B_TRBDF2, K.B_HAT_TRBDF2
print("c =", c, " (expect 0, gamma, 1)")
print("b:  sum", b.sum(), " b.c", b @ c, " (1, 1/2)  b.c^2", b @ c**2, " b.A.c", b @ A @ c, "(3rd order would be 1/3, 1/6)")
print("bh: sum", bh.sum(), " bh.c", bh @ c, " bh.c^2", bh @ c**2, " bh.A.c", bh @ A @ c, " (1, 1/2, 1/3, 1/6)")
print("stiffly accurate (last row of A == b):", np.allclose(A[2], b))
# stability function R(z) = 1 + z b^T (I - zA)^-1 1
for z in (-1e2, -1e4, -1e8):
    R = 1 + z * b @ np.linalg.solve(np.eye(3) - z * A, np.ones(3))
    print(f"R({z:.0e}) = {R:.3e}")
for y in (0.1, 1.0, 3.0):
    z = 1j * y
    R = 1 + z * b @ np.linalg.solve(np.eye(3) - z * A, np.ones(3))
    print(f"|R(i*{y})| = {abs(R):.12f}  (1 - |R|: per-step amplitude loss of an undamped mode)")

print("\n== (b) tolerance proportionality, under-damped series RLC, step 1 V, 20 periods")
L, C, R = 1e-3, 1e-6, 2.0


def vc(t):
    a, w0 = R / (2 * L), 1 / math.sqrt(L * C)
    wd = math.sqrt(w0 * w0 - a * a)
    return 1 - np.exp(-a * t) * (np.cos(wd * t) + a / wd * np.sin(wd * t))


Tp = 2 * math.pi * math.sqrt(L * C)
ts = np.linspace(0.05 * Tp, 20 * Tp, 400)
for rt in (1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9):
    c_ = K.Circuit()
    c_.add(K.VSource("V1", "in", "0", K.Step(0.0, 0.0, 1.0)), K.Resistor("R1", "in", "a", R),
           K.Inductor("L1", "a", "b", L), K.Capacitor("C1", "b", "0", C))
    tr = c_.transient(ts[-1], t_points=ts, reltol=rt)
    out = tr.run()
    err = np.max(np.abs(out["v"]["b"] - vc(ts)))
    print(f"reltol {rt:.0e}: max |v_C error| {err:.3e} V  (amplitude ~1 V)  steps {tr.stats['steps']:6d}  "
          f"rejected {tr.stats['rejected_error']:5d}  err/reltol {err/rt:8.2f}  tellegen {tr.tellegen:.1e}  "
          f"ledger rel {tr.energy()['relative']:.1e}")

print("\n== (c) ideal LC tank (no resistance), 200 periods, default tolerances")
L, C = 1e-3, 1e-6
Tp = 2 * math.pi * math.sqrt(L * C)
for rt in (1e-6, 1e-4, 1e-3):
    c_ = K.Circuit()
    c_.add(K.Inductor("L1", "a", "0", L), K.Capacitor("C1", "a", "0", C), K.ISource("I0", "0", "a", 0.0))
    # start: capacitor at 1 V, inductor at 0 A
    c_.compile()
    x0 = np.zeros(c_.N)
    x0[c_.node("a")] = 1.0
    tr = c_.transient(200 * Tp, start=x0, reltol=rt, t_points=np.array([200 * Tp]))
    tr.run()
    xe = np.append(tr.x, 0.0)
    E1 = 0.5 * C * tr.x[c_.node("a")] ** 2 + 0.5 * L * tr.x[c_.node("L1.i")] ** 2
    E0 = 0.5 * C
    en = tr.energy()
    print(f"reltol {rt:.0e}: energy after 200 periods / start = {E1/E0:.9f}  steps {tr.stats['steps']}  "
          f"ledger: generated {en['generated']:.3e} dissipated {en['dissipated']:.3e} dstored {en['delta_stored']:.3e} "
          f"residual {en['residual']:.3e} relative {en['relative']:.3e}  tellegen {tr.tellegen:.1e}")

print("\n== (d) error_norm='states': half-wave rectifier, 1N4007, 470 uF || 1 kOhm, ideal 12.73 V peak 50 Hz")


def rect(norm, rt):
    c_ = K.Circuit()
    c_.add(K.VSource("V1", "in", "0", K.Sine(50.0, rms=9.0)),
           CD.as_element(CD.Diode(CD.D1N4007), "D1", "in", "out"),
           K.Capacitor("C1", "out", "0", 470e-6), K.Resistor("RL", "out", "0", 1e3))
    ts = np.linspace(0.06, 0.08, 4001)
    tr = c_.transient(0.08, t_points=ts, reltol=rt, error_norm=norm)
    out = tr.run()
    return ts, out["i"]["D1"], out["v"]["out"], tr


ts, iref, vref, _ = rect("all", 1e-9)
for norm, rt in (("all", 1e-6), ("states", 1e-6), ("states", 1e-4), ("all", 1e-4)):
    _, i, v, tr = rect(norm, rt)
    print(f"{norm:6s} reltol {rt:.0e}: steps {tr.stats['steps']:5d}  max|dV_out| {np.max(np.abs(v-vref)):.2e} V  "
          f"peak i_D {i.max():.6f} A (ref {iref.max():.6f})  max|di_D| {np.max(np.abs(i-iref)):.2e} A  "
          f"charge per cycle {np.trapezoid(i, ts)/1:.6e} (ref {np.trapezoid(iref, ts):.6e})")
