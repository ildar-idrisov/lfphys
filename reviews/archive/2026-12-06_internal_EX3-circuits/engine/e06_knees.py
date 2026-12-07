"""E06: the size of the two kinks E05 found: (1) the MOSFETs' C_oss at the knee, where honour_coss joins the curve
scaled by s1 below and s2 above over a 1 µV segment; (2) the N87 magnetisation curve's slope at the end of the drawn
curve against the 1/µ0 continuation; (3) the residual gap that makes the ungapped ETD 39 meet its A_L, and the
initial permeability the curve's first segment implies (the sheet: µ_i 2200).
Run: drun.sh e6 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e06_knees.py
"""
import numpy as np
from scipy import constants as sc

from lfphys.core import data as D
from lfphys.theories.models import circuit_devices as CD

for key in ("ipp60r180p7", "ipa60r280cfd7"):
    m = CD.Mosfet(CD.MOSFETS[key])
    vk = m.v_knee
    c_lo, c_hi = m.coss.C(vk - 1e-9), m.coss.C(vk + 2e-6)
    print(f"{key}: s1 = {m.s_low:.4f} (below the knee), s2 = {m.s_high:.4f} (above), knee {vk:.4f} V; C_oss just "
          f"below {c_lo*1e12:.1f} pF, 2 µV above {c_hi*1e12:.1f} pF (jump x{c_lo/c_hi:.2f} in 1 µV beyond the curve's own)")
    raw = CD.PiecewiseExpCapacitance([v for v, _ in CD.MOSFETS[key].curves["coss"]],
                                     [c * 1e-12 for _, c in CD.MOSFETS[key].curves["coss"]])
    print(f"    the curve's own: C(knee-) {raw.C(vk - 1e-9)*1e12:.1f} pF, C(knee+2µV) {raw.C(vk + 2e-6)*1e12:.1f} pF; "
          f"Q(400) {raw.charge(400)*1e9:.2f} nC vs Co(tr)*400 {CD.MOSFETS[key].printed['Co_tr']*400*1e9:.2f} nC; "
          f"E(400) {raw.energy(400)*1e6:.3f} µJ vs E_oss {CD.MOSFETS[key].printed['Eoss_400']*1e6:.3f} µJ")
    print(f"    Q_oss share below 25 V: {m.qoss(25.0)/m.qoss(400.0):.3f}; Q_oss(400)·400 / (2 E_oss) = "
          f"{m.qoss(400.0)*400/(2*m.eoss(400.0)):.2f}")

for T_C in (25.0, 100.0):
    core = CD.FerriteCore(CD.ETD39_20_13, 0.0, T_C)
    Bt = core.B_tab[-1]
    h_in, dh_in = core.H_of_B(Bt - 1e-9)
    h_out, dh_out = core.H_of_B(Bt + 1e-9)
    mu_end = 1 / (dh_in * sc.mu_0)
    print(f"N87 {T_C:.0f} °C: drawn curve ends at B {Bt*1e3:.1f} mT, H {core.H_tab[-1]:.0f} A/m; dH/dB inside "
          f"{dh_in:.4g} (µ_r,diff {mu_end:.1f}), beyond {dh_out:.4g} (µ_r,diff 1): slope jumps x{dh_out/dh_in:.0f}")
    print(f"    µ_c from the curve's first segment {core.mu_c:.0f} (sheet µ_i {D.N87['mu_i']:.0f}); residual gap "
          f"{core.g_res*1e6:.1f} µm; small-signal A_L {core.AL()*1e9:.0f} nH (sheet {CD.ETD39_20_13.AL*1e9:.0f})")
    # what B at 2·H_end would be with the curve's end slope continued vs the 1/µ0 continuation
    H2 = 2 * core.H_tab[-1]
    print(f"    at H = {H2:.0f} A/m: B with the µ0 continuation {(Bt + sc.mu_0*(H2-core.H_tab[-1]))*1e3:.1f} mT; "
          f"with the end slope held {(Bt + (H2-core.H_tab[-1])/dh_in)*1e3:.1f} mT; the sheet's B_S at 1200 A/m "
          f"{D.N87['Bs'][T_C]*1e3:.0f} mT")
