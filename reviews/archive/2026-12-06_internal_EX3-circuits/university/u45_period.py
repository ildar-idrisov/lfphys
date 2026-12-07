"""From each built 'soft' point's header (the steady-state period, 1000 samples: t, v_a, v_c, i_primary, i_choke, v_s1,
v_s2), read the primary current at the leading leg's turn-off (A off at T/2) and at the lagging leg's (C off at
shift + T/2), the choke's current there, and compare with the textbook PSFB estimate
i_p = (i_choke at the end of the transfer)/n + i_m,peak."""
import numpy as np, sys
sys.path.insert(0, "/lf/reviews/archive/2026-12-06_internal_EX3-circuits/university")
from u45_soft_table import atlas  # noqa  (re-runs the table print; harmless)

man, pts = atlas("soft")
n = 22.0
for br in ("cfd7_lr",):
    for L in (10, 24, 40, 58, 75, 89, 100):
        msgs = pts[(L, br)]
        hdr = [(m, b) for m, b in msgs if m["type"] == "header"][0]
        m, b = hdr
        ps = m["psfb"]
        arr = np.asarray(b["period"], float).reshape(-1, 7)
        t, va, vc, ip, ich, vs1, vs2 = arr.T
        T = ps["period"]; sh = ps["shift"]
        def at(x, tt):
            return float(np.interp(tt % T, t, x))
        im_pk = 400 * sh / (2 * 2.1e-3)
        print(f"load {L:3d}% shift {sh*1e6:.4f} us | i_p at T/2 (lead off) {at(ip, T/2):+.3f} A, at sh+T/2 (lag off) {at(ip, sh+T/2):+.3f} A,"
              f" at sh (lag off, 1st half) {at(ip, sh):+.3f} A, at 0/T {at(ip, 0.0):+.3f} | i_choke min {ich.min():.2f} max {ich.max():.2f} mean {ich.mean():.2f}"
              f" | est. (i_choke_max/n + i_m) {ich.max()/n + im_pk:.3f} A")
        if L in (24, 100):
            print("   t(us)   v_a     v_c     i_p    i_choke")
            for k in range(0, t.size, 25):
                print(f"   {t[k]*1e6:6.3f} {va[k]:7.1f} {vc[k]:7.1f} {ip[k]:+7.3f} {ich[k]:7.2f}")
