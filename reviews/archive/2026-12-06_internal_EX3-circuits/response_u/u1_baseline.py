# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U1 reproduced on the code under review: one steady state of u45's converter (CFD7, 21 µH, 200 ns) at a given load,
sampled every 10 ns: the off SR's drain peak, the primary current's ripple during the transfer and its frequency, the
current at the four turn-offs; the run's time. Usage: python u1_baseline.py <load> [bench module]."""
import importlib, sys, time
import numpy as np
mod = sys.argv[2] if len(sys.argv) > 2 else "u45_power_electronics.engine.psfb"
F = importlib.import_module(mod)
load = float(sys.argv[1])
s = F.Setup(load, 200e-9, "cfd7", True)
t0 = time.time()
tp = list(np.round(np.arange(1, 1001) * F.PERIOD / 1000, 15))
ss = F.steady_state(s, t_points=tp, log=lambda m: print(m, flush=True))
ch = ss["chunk"]; t = np.asarray(ch["t"]); sh = ss["shift"]; T = F.PERIOD
ip = np.asarray(ch["i"]["TX"])[:, 0]
v1, v2 = np.asarray(ch["v"]["s1"]), np.asarray(ch["v"]["s2"])
print(f"load {load} converged {ss['converged']} iterations {ss['iterations']} shift {sh*1e6:.4f} us  time {time.time()-t0:.0f} s")
print(f"SR drain peaks: s1 {v1.max():.1f} V, s2 {v2.max():.1f} V")
sel = (t > 0.3e-6) & (t < sh - 0.2e-6)
x = ip[sel] - np.polyval(np.polyfit(t[sel], ip[sel], 1), t[sel])
f = np.fft.rfftfreq(x.size, t[1] - t[0]); X = np.abs(np.fft.rfft(x * np.hanning(x.size)))
print(f"primary ripple in the transfer {np.ptp(x):.3f} A pp at {f[np.argmax(X[1:]) + 1] / 1e6:.2f} MHz")
at = lambda tt: float(np.interp(tt % T, t, ip))
print(f"i_p at A-off (T/2) {at(T/2):+.3f}  B-off (T) {float(ip[-1]):+.3f}  D-off (sh) {at(sh):+.3f}  C-off (sh+T/2) {at(sh+T/2):+.3f}")
ich = np.asarray(ch["i"]["LO"])
print(f"textbook i_choke,max/n + i_m: {ich.max()/22 + 400*sh/(2*2.1e-3):.3f} A")
if "r" in ch["v"]:
    vr = np.asarray(ch["v"]["r"]); print(f"clamp node: {vr.min():.1f} .. {vr.max():.1f} V")
for k in [k for k in ch["i"] if k.startswith("DC")]:
    i = np.asarray(ch["i"][k]); print(f"{k}: peak {i.max():.3f} A, mean {np.trapezoid(i, t)/T:.4f} A")
print(f"tellegen {ss['transient'].tellegen:.3g}")
