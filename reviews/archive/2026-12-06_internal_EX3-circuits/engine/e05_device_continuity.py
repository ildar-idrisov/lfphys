"""E05: continuity of the devices' f(x), q(x) and agreement of their Jacobians with central differences, scanned along
lines through the regions where the models change form: the diode at FC·VJ, the exp cap and breakdown; the MOSFETs'
channel through the threshold (I_sat -> 0), the C_oss knee and its 1 µV δ segment, reverse conduction; the filament
at its clip temperatures; the ferrite core at the end of its drawn curve; the meter fuse at the ends of its curve.
Reports the largest jump of f or q between neighbouring scan points relative to the local scale, and the worst
Jacobian mismatch.
Run: drun.sh e5 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e05_device_continuity.py
"""
import math

import numpy as np

from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import instruments_electric as M


def scan(name, fn, x0, k, lo, hi, n=20001):
    """f, q along x0 with x[k] from lo to hi; jumps and Jacobian check (central differences, relative step)."""
    xs = np.linspace(lo, hi, n)
    F, Q, worst = [], [], (0.0, None)
    for v in xs:
        x = np.array(x0, float)
        x[k] = v
        f, q, jf, jq = fn(x)
        F.append(f)
        Q.append(q)
        h = 1e-7 * max(abs(v), 1e-3)
        xp, xm = x.copy(), x.copy()
        xp[k] += h
        xm[k] -= h
        fp, qp, _, _ = fn(xp)
        fm, qm, _, _ = fn(xm)
        dfd = (fp - fm) / (2 * h)
        dqd = (qp - qm) / (2 * h)
        for a, b in ((jf[:, k], dfd), (jq[:, k], dqd)):
            sc = np.maximum(np.abs(a), np.abs(b)).max()
            if sc > 0:
                m = np.max(np.abs(a - b)) / sc
                if m > worst[0]:
                    worst = (m, v)
    F, Q = np.array(F), np.array(Q)
    out = []
    for nm, A in (("f", F), ("q", Q)):
        d = np.abs(np.diff(A, axis=0))                 # neighbour differences
        if not np.any(d):
            continue
        med = np.median(d[d > 0]) if np.any(d > 0) else 1.0
        j = np.unravel_index(np.argmax(d), d.shape)
        dd = np.abs(np.diff(A, 2, axis=0))
        out.append(f"{nm}: largest neighbour step {d[j]:.3e} at x={xs[j[0]]:.6g} (row {j[1]}), median step "
                   f"{med:.3e}, ratio {d[j]/med:.1f}")
    print(f"{name}: jacobian worst rel mismatch {worst[0]:.2e} at x={worst[1]}")
    for s in out:
        print("    " + s)


d = CD.Diode(CD.D1N4007)
vfc = CD.D1N4007.FC * CD.D1N4007.VJ
scan("diode v_j across FC*VJ (anode 0.36, cathode 0)", d.evaluate, [0.36, 0.0, 0.0], 2, vfc - 0.02, vfc + 0.02)
nvt = d.nvt
scan("diode v_j across the exp cap (80 NVt)", d.evaluate, [0.0, 0.0, 0.0], 2, 80 * nvt - 0.05, 80 * nvt + 0.05)
scan("diode v_j near breakdown -BV", d.evaluate, [0.0, 0.0, 0.0], 2, -1100.5, -1099.5)

for key in ("ipa60r280cfd7", "ipp60r180p7"):
    m = CD.Mosfet(CD.MOSFETS[key])
    # x = [vd, vg, vs, vgi, vbi]
    scan(f"{key} v_gi through threshold, v_ds 20 V", m.evaluate, [20.0, 0.0, 0.0, 0.0, 20.0], 3, 0.0, 6.0)
    scan(f"{key} v_gi through threshold, v_ds -0.3 V (reverse)", m.evaluate, [-0.3, 0.0, 0.0, 0.0, -0.3], 3, 0.0, 6.0)
    vk = m.v_knee
    scan(f"{key} v_d across the C_oss knee {vk:.4f} V (gate off)", m.evaluate, [vk, 0.0, 0.0, 0.0, vk], 0,
         vk - 2e-6, vk + 3e-6, n=4001)
    scan(f"{key} v_d from -1 to 450 V (gate off, body diode node following)", m.evaluate,
         [0.0, 0.0, 0.0, 0.0, 0.0], 0, -1.0, 450.0)
    scan(f"{key} v_d at v_gi = 10 V through 0", m.evaluate, [0.0, 10.0, 0.0, 10.0, 0.0], 0, -2.0, 2.0)

f = CD.lamp("mn_3_5_0_26")
scan("filament T across 293.15 K (clip)", f.evaluate, [1.0, 0.0, 293.15], 2, 250.0, 330.0)
scan("filament T across 3695 K (clip)", f.evaluate, [3.5, 0.0, 3695.0], 2, 3600.0, 3800.0)

tr = CD.etd39_transformer()
W = 2
Ae = tr.core.shape.Ae
Bend = tr.core.B_tab[-1]
x0 = np.zeros(3 * W + 1)
scan("ETD39 core: phi across the curve's end", tr.evaluate, x0, 3 * W, 0.9 * Bend * Ae, 1.1 * Bend * Ae)
scan("ETD39 core: phi through 0", tr.evaluate, x0, 3 * W, -0.01 * Ae, 0.01 * Ae)


class _Ctx(K.Ctx):
    pass


fu = M.TimeCurrentFuse("F", "a", "b", r=1.8, curve="dmm_b_44_100")


def fuse_eval(x):
    q, f, Jq, Jf = fu.evaluate(x, 0.0, K.Ctx(nolimit=True))
    return f, q, Jf, Jq


I_min = fu.curve.I_min
scan("meter fuse 0.44 A: current across the curve's lowest current", fuse_eval, [1.8 * I_min, 0.0, 0.0], 0,
     1.8 * I_min * 0.99, 1.8 * I_min * 1.01)
scan("meter fuse 0.44 A: current across the curve's 10 ms point", fuse_eval, [1.8 * fu.curve.I_max, 0.0, 0.0], 0,
     1.8 * fu.curve.I_max * 0.99, 1.8 * fu.curve.I_max * 1.01)
print("fuse rate just below and at I_min:", fu.curve.rate(I_min * (1 - 1e-12)), fu.curve.rate(I_min))
