"""S32: the bridge on AC has no second method in the world nor in tests/test_s32_bench.py. Cheap sanity probes on the
engine's steady state: (1) the two half-periods carry equal charge (D1+D4 against D2+D3; only CH1's probe on a and the
multimeter break the symmetry, by ~1e-5 of the load current); (2) the ripple's period is half the mains' (the output's
fundamental at 100 Hz, no 50 Hz line above a small fraction); (3) mean and ripple against the half-wave bench at the same C,
and the crude closed form V_out,max(1 - exp(-t_d/RC)) with the run's own discharge interval t_d.
Run: drun.sh a10 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/school/s32_bridge_sanity.py"""
import math
import numpy as np
from s32_ac_filter.engine import bench as B

trap = getattr(np, "trapezoid", None) or np.trapz
for C in (470, 1000):
    br = B.Rectifier(B.Setup("ac", "bridge_c", C, "r1k"))
    hw = B.Rectifier(B.Setup("ac", "diode_c", C, "r1k"))
    t = br.t
    q = {d: trap(np.maximum(br.i[d], 0.0), t) for d in ("D1", "D2", "D3", "D4")}
    vo = br.v["p"][:-1]
    n = vo.size
    k = np.arange(n)
    c50 = abs(2.0 / n * np.sum(vo * np.exp(-2j * np.pi * k / n)))
    c100 = abs(2.0 / n * np.sum(vo * np.exp(-4j * np.pi * k / n)))
    sb, sh = br.stats(), hw.stats()
    # the discharge interval: from the output's maximum to its next minimum
    kmax = int(np.argmax(vo)); kmin = int(np.argmin(np.roll(vo, -kmax))) + kmax
    td = (kmin - kmax) * (t[1] - t[0])
    cf = sb["out_max"] * (1 - math.exp(-td / (1000.0 * C * 1e-6)))
    print(f"C {C} uF bridge: out_mean {sb['out_mean']:.4f} V, ripple {sb['out_pp']:.4f} V, out_max {sb['out_max']:.4f}, "
          f"charges D1 {q['D1']:.6e} D2 {q['D2']:.6e} D3 {q['D3']:.6e} D4 {q['D4']:.6e} C, "
          f"(D1-D2)/D1 {(q['D1'] - q['D2']) / q['D1']:+.2e}; output's 50 Hz line {c50 * 1e3:.3f} mV, 100 Hz {c100 * 1e3:.3f} mV; "
          f"discharge interval {td * 1e3:.3f} ms, V_max(1-exp(-t_d/RC)) {cf:.4f} V (rel {cf / sb['out_pp'] - 1:+.3f}); "
          f"half-wave: out_mean {sh['out_mean']:.4f} V, ripple {sh['out_pp']:.4f} V; "
          f"checks: residual {br.info['residual']:.2e}, slow {br.info['slow_change']:.2e}, tellegen {br.info['tellegen']:.2e}")
