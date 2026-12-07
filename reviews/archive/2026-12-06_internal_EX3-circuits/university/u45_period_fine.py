"""The 24 % and 100 % steady-state periods (CFD7 + 21 uH) sample by sample: the primary current, the choke current and
both secondary halves' voltages; the dominant frequency of the primary current's ripple during the power transfer."""
import contextlib, io, sys
import numpy as np
sys.path.insert(0, "/lf/reviews/archive/2026-12-06_internal_EX3-circuits/university")
with contextlib.redirect_stdout(io.StringIO()):
    from u45_soft_table import atlas
man, pts = atlas("soft")
for L in (24, 58, 100):
    m, b = [(m, b) for m, b in pts[(L, "cfd7_lr")] if m["type"] == "header"][0]
    arr = np.asarray(b["period"], float).reshape(-1, 7)
    t, va, vc, ip, ich, vs1, vs2 = arr.T
    sh = m["psfb"]["shift"]
    sel = (t > 0.3e-6) & (t < sh - 0.2e-6)
    x = ip[sel] - np.polyval(np.polyfit(t[sel], ip[sel], 1), t[sel])
    dt = t[1] - t[0]
    f = np.fft.rfftfreq(x.size, dt); X = np.abs(np.fft.rfft(x * np.hanning(x.size)))
    print(f"load {L}%: shift {sh*1e6:.4f} us; primary-current ripple during the transfer: peak-to-peak {np.ptp(x):.3f} A,"
          f" dominant frequency {f[np.argmax(X[1:])+1]/1e6:.3f} MHz (dt {dt*1e9:.1f} ns, {x.size} samples)")
    if L == 24:
        print("   t(us)   v_a     v_c     i_p     i_choke  v_s1    v_s2")
        for k in range(0, 400, 5):
            print(f"   {t[k]*1e6:6.3f} {va[k]:7.1f} {vc[k]:7.1f} {ip[k]:+7.3f} {ich[k]:7.2f} {vs1[k]:7.2f} {vs2[k]:7.2f}")
