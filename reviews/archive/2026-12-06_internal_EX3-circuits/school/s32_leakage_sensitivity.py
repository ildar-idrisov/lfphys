"""S32: how much of the half-wave bench's shown numbers rests on the transformer's leakage inductance, which
instruments_electric derives as the residue sqrt(Z_k^2 - R_k^2) of three rounded data-sheet numbers (u_k, eta, P0):
L_k = 5.64 mH, against the 0.133 mH «secondary leakage inductance» of Hagerman's 12.6 V 1 A transformer that the same
module quotes for C_w. The T-network's series halves are rescaled to a total L_k (R and everything else unchanged).
This changes the Thevenin equivalent at 50 Hz (so it is a sensitivity probe, not a corrected model).
Run: drun.sh a3 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/school/s32_leakage_sensitivity.py"""
import numpy as np
from lfphys.theories.models import instruments_electric as M
from s32_ac_filter.engine import bench as B

orig = M.transformer_t_equivalent
e = M.transformer_equivalent(B.SUPPLY, 50.0)
print(f"derived: V20 {e['V20']:.4f} V (sheet: about 1.25 x 9 = 11.25), R_k {e['R_k']:.4f} ohm, X_k {e['X_k']:.4f} ohm, "
      f"L_k {e['L_k']*1e3:.3f} mH, Z_k {e['Z_k']:.4f}")
# sensitivity of X_k to the data: eta 0.74 -> 0.72 / 0.76, uk 0.24 -> 0.22 / 0.26
d = M.INSTRUMENTS[B.SUPPLY]["data"]
saved = dict(d)
for k, vals in (("eta", (0.72, 0.76)), ("uk", (0.22, 0.26)), ("P0", (1.4, 1.8))):
    for v in vals:
        d[k] = v
        ee = M.transformer_equivalent(B.SUPPLY, 50.0)
        print(f"  {k}={v}: R_k {ee['R_k']:.3f}, X_k {ee['X_k']:.3f} ohm, L_k {ee['L_k']*1e3:.2f} mH, V20 {ee['V20']:.3f}")
        d.update(saved)

for Lk in (None, 1.0e-3, 0.266e-3, 0.133e-3):
    def patched(key=B.SUPPLY, f=50.0, Lk=Lk):
        t = orig(key, f)
        if Lk is not None:
            t = dict(t, L_half=Lk / 2.0)
        return t
    M.transformer_t_equivalent = patched
    for C in (47, 100, 470):
        b = B.Rectifier(B.Setup("ac", "diode_c", C, "r1k"))
        st = b.stats()
        vpk = float(np.max(b.v["a"]))
        print(f"L_k={'model 5.64e-3' if Lk is None else Lk:>12} H, C={C:4d} uF: out_mean {st['out_mean']:.3f} V, "
              f"ripple {st['out_pp']:.4f} V, out_max {st['out_max']:.3f} V, crest v_a {vpk:.3f} V, "
              f"src_rms {st['src_rms']:.3f} V, d_peak {st['d_peak']:.3f} A, angle {st['d_angle']:.1f} deg, "
              f"closed form (crest-0.7)/RfC {(vpk-0.7)/(1000*50*C*1e-6):.3f} V")
    M.transformer_t_equivalent = orig
