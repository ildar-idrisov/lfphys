"""S32 part 1: where does CH1's crest (the student's V_peak) come from, and how does the closed-form ripple compare
with the computed one when V_peak is the sine's crest rather than a ringing overshoot?
Run: drun.sh a2 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/school/s32_ripple_crest.py"""
import math
import numpy as np
from s32_ac_filter import viz as VZ
from s32_ac_filter.engine import bench as B

for C in (47, 100, 220, 470, 1000, 2200):
    sim_params = {"bench": "rectifier", "source": "ac", "filter": "diode_c", "C_uF": C, "load": "r1k",
                  "meter": "87v", "coupling2": "dc"}
    msgs = []
    s = VZ.Simulation(sim_params, 1, lambda m, b=None: msgs.append(m))
    b = s.b
    st = b.stats()
    # the frames a student reads: every 0.8 ms over 0.1 s
    tf = np.arange(0, int(round(B.SHOW / 8e-4)) + 1) * 8e-4
    j = np.clip(np.rint(tf / (B.PERIOD / B.N_PER)).astype(int), 0, s.t5.size - 1)
    v1f = s.tr1[j]
    kmax = int(np.argmax(v1f))
    # the terminal's voltage over the steady period, and a fit of its fundamental (the «sine» the student expects)
    va = b.v["a"][:-1]
    n = va.size
    k = np.arange(n)
    c1 = 2.0 / n * np.sum(va * np.exp(-2j * np.pi * k / n))
    fund_pk = abs(c1)
    i_d = b.i["D1"]
    k_on = np.nonzero(i_d > 0.01 * i_d.max())[0]
    t_off = b.t[k_on[-1]]
    t_max_a = b.t[int(np.argmax(b.v["a"]))]
    vpp = s.vpp2
    vfwd = b.v["a"][int(np.argmax(i_d))] - b.v["p"][int(np.argmax(i_d))]
    print(f"C={C:5d} uF: out_mean {st['out_mean']:.4f} V, ripple pp {st['out_pp']:.4f} V (scope Pk-Pk {vpp:.4f}), "
          f"CH1 max over frames {v1f.max():.4f} V at frame t={tf[kmax]*1e3:.2f} ms (mod T {math.fmod(tf[kmax],B.PERIOD)*1e3:.2f} ms), "
          f"v_a max {b.v['a'].max():.4f} V at {t_max_a*1e3:.3f} ms, diode stops at {t_off*1e3:.3f} ms, "
          f"fundamental's peak {fund_pk:.4f} V, src_rms {st['src_rms']:.4f}, out_max {st['out_max']:.4f}, "
          f"diode drop at its peak current {vfwd:.3f} V, d_peak {st['d_peak']:.3f} A, angle {st['d_angle']:.1f} deg")
    for lab, vp in (("CH1 frames max", v1f.max()), ("v_a max", b.v['a'].max()), ("out_max+0.7", st['out_max'] + 0.7)):
        cf = (vp - 0.7) / (1000 * 50 * C * 1e-6)
        print(f"     closed form (V_peak-0.7)/(RfC) with V_peak={lab}: {cf:.4f} V, ratio to Pk-Pk {cf / vpp:.3f}")
    # where is the max of v_a relative to the diode's conduction: in a ringing after turn-off?
    ring = (b.t > t_off) & (b.t < t_off + 1.5e-3)
    if ring.any():
        print(f"     v_a max within 1.5 ms after the diode stops: {b.v['a'][ring].max():.4f} V; "
              f"v_a max while it conducts: {b.v['a'][k_on].max():.4f} V")
